"""Locked scaling workload, exact independent witnesses and phase accounting."""

import argparse
from collections import defaultdict
import gc
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns, process_time_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "synthetic" / "cumulative"
sys.path.insert(0, str(RUNTIME))
from model import encode, load
from activation import Catalog, Investigation, Rule


ARMS = ("scan", "role", "composite", "incremental")


def library(family, size, regime, canonical_count):
    if family == "electric":
        base = [
            Rule("power", None, ("v", "i"), "electrical.dissipation_vi"),
            Rule("power", None, ("i", "r"), "electrical.dissipation_ir"),
            Rule("power", None, ("v", "r"), "electrical.dissipation_vr"),
            Rule("energy", None, ("power", "time"), "electrical.energy"),
            Rule("decision", None, ("energy", "budget"), "electrical.energy_within"),
        ]
        template = base[1]
    else:
        base = [
            Rule("net", None, ("in", "out"), "temporal.net_inflow"),
            Rule("net", None, ("in2", "out2"), "temporal.net_inflow"),
            Rule("change", None, ("net", "time", "constant"), "temporal.volume_change"),
        ]
        template = base[0]
    base.append(Rule(template.output, 1, template.inputs, template.operation))
    for index in range(max(0, size - canonical_count - len(base))):
        column = f"other.{index}" if regime == "unrelated" else template.output
        context = 1 if regime == "wide" else index + 2
        base.append(Rule(column, context, template.inputs, template.operation))
    return base


def stream(family, seed):
    rng = Random(seed)
    for block in range(3):
        duration = rng.randint(2, 12)
        # Independent arithmetic oracle over the original observables.
        if family == "electric":
            current, resistance = rng.randint(1, 9), rng.randint(1, 11)
            voltage = current * resistance
            total = voltage * current * duration
            base = dict(v=voltage, i=current, r=resistance, time=duration, budget=total)
            goal, intermediate = "decision", "energy"
            correct = [("value", True), ("value", total)]
            changed = [{"budget": total-1}, [("value", False), ("value", total)]]
            conflicting = {"v": voltage + 1}
            missing = {"v", "r"}
        else:
            inward, outward = rng.randint(2, 15), rng.randint(2, 15)
            total = inward * duration - outward * duration
            base = {"in": inward, "out": outward, "in2": inward + 1,
                    "out2": outward + 1, "time": duration, "constant": True}
            goal, intermediate = "change", "net"
            correct = [("value", total), ("value", inward-outward)]
            changed = [{"time": duration + 1},
                       [("value", total + inward-outward), ("value", inward-outward)]]
            conflicting = {"in2": inward + 2}
            missing = {"in", "in2"}
        scenarios = [
            (base, 1, correct),
            (base | {"unrelated_note": block}, 1, correct),
            (base | changed[0], 1, changed[1]),
            (base | conflicting, 1, [("inconsistent", None)] * 2),
            ({k: v for k, v in base.items() if k not in missing}, 1, [("unknown", None)] * 2),
            (base, None, [("unknown_scope", None)] * 2),
            (base, 0, correct),
        ]
        for observations, context, expected in scenarios:
            yield observations, context, [goal, intermediate], expected


def timed(function):
    cpu, wall = process_time_ns(), perf_counter_ns()
    value = function()
    return value, [process_time_ns() - cpu, perf_counter_ns() - wall]


def play(engine, cases):
    answers = []
    phases = defaultdict(lambda: [0, 0])
    for facts, context, goals, reference in cases:
        _, update = timed(lambda: engine.update(facts, context))
        values, query = timed(lambda: [engine.need(goal) for goal in goals])
        def verify():
            assert encode(values) == encode(reference), (values, reference, facts)
        _, verification = timed(verify)
        for name, times in (("maintenance", update), ("query", query), ("verification", verification)):
            for i, elapsed in enumerate(times):
                phases[name][i] += elapsed
        answers.append(values)
    return answers, dict(phases)


def experiment(model, rows, arm, cases, memory):
    gc.collect()
    engine, setup = timed(lambda: Investigation(Catalog(model, rows, arm)))
    answers, phases = play(engine, cases)
    counters = dict(engine.cost)
    blob, serialize = timed(lambda: json.dumps([(r.output, r.context, r.inputs, r.operation) for r in rows],
                                          separators=(",", ":")))
    def restore():
        rules = [Rule(output, context, tuple(inputs), operation)
                 for output, context, inputs, operation in json.loads(blob)]
        return Investigation(Catalog(model, rules, arm))
    revived, restoration = timed(restore)
    restored_answers, replay = timed(lambda: play(revived, cases[:1])[0])
    assert restored_answers == answers[:1]
    allocation = None
    if memory:
        tracemalloc.start()
        tracked = Investigation(Catalog(model, rows, arm))
        play(tracked, cases)
        allocation = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert tracked.memory
    phases.update(setup=setup, serialize=serialize, restore=restoration, replay=replay)
    return dict(ns=phases, counters=counters, portable_bytes=len(blob), allocations=allocation,
                total=[sum(phase[i] for phase in phases.values()) for i in range(2)])


def run(seeds, out):
    model, canonical = timed(load)
    print("Canonical loading CPU and wall ns", canonical)
    with out.open("w") as stream_file:
        for size in (51, 100, 1_000, 10_000, 100_000):
            for family in ("electric", "flow"):
                regimes = ("unrelated", "crowded", "wide") if size == 1000 else ("unrelated", "crowded")
                for regime in regimes:
                    rows, generation = timed(lambda: library(family, size, regime, len(model.records)))
                    for position, seed in enumerate(seeds[:2] if size == 100_000 else seeds):
                        cases, input_cost = timed(lambda: list(stream(family, seed)))
                        arms = list(ARMS)
                        Random(seed + size).shuffle(arms)
                        for arm in arms:
                            sample = experiment(model, rows, arm, cases, memory=position == 0)
                            report = dict(size=len(rows)+len(model.records), target=size, family=family,
                                          regime=regime, arm=arm, seed=seed, generation_ns=generation,
                                          canonical_load_ns=canonical, input_ns=input_cost,
                                          requests=len(cases), **sample)
                            print(json.dumps(report), file=stream_file)
        for family in ("electric", "flow"):
            rows = library(family, 1000, "crowded", len(model.records))
            investigation = Investigation(Catalog(model, rows, "incremental"), trace=True)
            for observations, context, goals, _ in list(stream(family, seeds[0]))[:7]:
                investigation.trace.clear()
                investigation.update(observations, context)
                result = [investigation.need(goal) for goal in goals]
                trace = dict(family=family, evidence=observations, context=context,
                             goals=goals, outcome=encode(result), activity=encode(investigation.trace),
                             cumulative=dict(investigation.cost))
                print("TRACE", json.dumps(trace))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(json.loads(args.seeds.read_text()) if args.seeds else [11, 29], args.output)
