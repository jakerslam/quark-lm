"""Paired synthetic operational streams using the cumulative route and plan engines."""

import argparse
from collections import Counter
from dataclasses import replace
import gzip
import json
from pathlib import Path
from random import Random
from time import process_time_ns, perf_counter_ns
import tracemalloc

from loop import Limits, Policy, load, solve

HERE = Path(__file__).resolve().parent
ARMS = ("direct", "fixed", "uniform", "uniform_cold", "restart", "last", "global", "success", "cost", "ucb")
REGIMES = ("stable", "gradual", "abrupt", "alternating", "unseen", "every", "return", "equal")


def conditions(regime, i, rng, width):
    first, second = 1, width - 2
    first, second = first % width, second % width
    if regime == "gradual":
        return first if rng.random() >= i / 127 else second, "base"
    if regime == "abrupt":
        return (first if i < 64 else second), "base"
    if regime == "alternating":
        return (first if i % 2 else second), str(i % 2)
    if regime == "unseen":
        return (first if i < 64 else second), ("base" if i < 64 else "new")
    if regime == "every":
        return rng.randrange(width), "base"
    if regime == "return":
        return (first if i < 42 or i >= 84 else second), ("base" if i < 42 or i >= 84 else "new")
    return first, "base"


def route(policy_count, depth, winner, offset, equal=False):
    prefix = [["p.a", "s", "check", 1, 1, 4], ["p.b", "s", "check", 2, 0, 4]]
    edges, arms = list(prefix), []
    for arm in range(policy_count):
        length = depth + (0 if equal else arm % 3)
        local = []
        for step in range(length):
            src = "check" if step == 0 else f"r{arm}.{step}"
            dest = "g" if step == length - 1 else f"r{arm}.{step+1}"
            cost = 1 + int(step == 0 and arm == winner and offset % 2 == 0)
            energy = (30 if arm != winner and arm != (winner+1) % policy_count
                      and not equal and step == length-1 else 1)
            local.append([f"e{arm}.{step}", src, dest, cost, energy, 4])
        edges.extend(local)
        arms.append(dict(key=f"arm{arm}", ids=[edge[0] for edge in local],
                         checkpoint="check", prefix_ids=[edge[0] for edge in prefix]))
    return dict(edges=edges, source="s", target="g", budget=depth+4,
                deadline=depth+5, width=2), arms


def schedule(policy_count, depth, winner, offset, equal=False):
    actions, arms = [], []
    for arm in range(policy_count):
        length = depth + (0 if equal else arm % 3)
        local = []
        for step in range(length):
            source = 0 if step == 0 else 1 + arm * (depth+3) + step
            dest = 9000 if step == length-1 else 1 + arm*(depth+3)+step+1
            gates = [["phase","eq",source], ["stock","ge",1]]
            if arm not in (winner, (winner+1) % policy_count) and not equal and step == length-1:
                gates.append(["stock","ge",depth+4])
            action = dict(id=f"a{arm}.{step}", duration=1, guards=gates,
                          effects=[["phase","set",dest],["stock","add",-1]])
            if step == 0 and arm == winner and offset % 2 == 0:
                action["earliest"] = 1
            local.append(action)
        actions.extend(local)
        arms.append(dict(key=f"arm{arm}", ids=[a["id"] for a in local]))
    return dict(bounds={"phase":[0,9000],"stock":[0,depth+4]},
                initial={"phase":0,"stock":depth+3}, goal=[["phase","eq",9000]],
                deadline=depth+5, actions=actions), arms


def requests(seed, family, regime, count=128, width=4, depth=3):
    rng = Random(seed)
    for i in range(count):
        winner, context = conditions(regime, i, rng, width)
        problem, arms = (route if family == "route" else schedule)(
            width, depth, winner, rng.randrange(200), equal=regime=="equal")
        yield dict(family=family, problem=problem, arms=arms, context=context)


def timed(function):
    cpu, wall = process_time_ns(), perf_counter_ns()
    result = function()
    return result, [process_time_ns()-cpu, perf_counter_ns()-wall]


def block(model, data, policy, limits):
    rows = []
    for request in data:
        report, ns = timed(lambda: solve(model, request, policy, limits))
        assert report["status"] in ("verified", "exhausted"), report
        witness = report["witness"]
        rows.append([report["status"], ns, report["stats"], witness[1] if witness else None])
    return rows


def sample(model, data, arm, seed, *, memory=False, prior=None, limits=Limits()):
    policy, setup = timed(lambda: prior if prior is not None else Policy(arm, seed))
    before = policy.portable()
    rows = block(model, data, policy, limits)
    portable, export = timed(policy.portable)
    restored, restoration = timed(lambda: Policy.restore(portable))
    assert restored.portable() == portable
    allocation = None
    if memory:
        tracemalloc.start()
        duplicate = Policy.restore(before)
        block(model, data, duplicate, limits)
        allocation = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    return dict(rows=rows, setup=setup, export=export, restore=restoration,
                memory=allocation, portable_bytes=len(portable),
                preference_entries=sum(len(row) for row in policy.history.values()),
                state_payload_bytes=len(json.dumps(policy.history, separators=(",",":"))),
                lifecycle_ns=[sum(r[1][i] for r in rows)+setup[i]+export[i]+restoration[i] for i in (0,1)])


def run(seeds, out):
    model, load_cost = timed(load)
    limits = Limits()
    with gzip.open(out, "wt") as stream:
        def write(section, **fields):
            print(json.dumps(dict(section=section, **fields), separators=(",",":")), file=stream)
        write("setup", canonical_load=load_cost)
        for seed_index, seed in enumerate(seeds):
            for family in ("route","plan"):
                for regime in REGIMES:
                    data, generation = timed(lambda: list(requests(seed, family, regime)))
                    arms = list(ARMS)
                    Random(seed + len(regime)).shuffle(arms)
                    for arm in arms:
                        if family == "plan" and arm == "uniform_cold":
                            continue
                        write("stream", seed=seed, family=family, regime=regime, arm=arm,
                              input_ns=generation, **sample(model, data, arm, seed,
                                  memory=seed_index==0 and regime=="stable", limits=limits))
            training = list(requests(seed, "route", "stable", 100))
            learned = Policy("cost", seed)
            training_rows = block(model, training, learned, limits)
            for condition in ("aligned","reversed"):
                states = list(requests(seed+201, "plan", "stable", 32))
                if condition == "reversed":
                    for task in states:
                        for arm in task["arms"]:
                            arm["key"] = "arm" + str((int(arm["key"][3:])+2)%4)
                cold = sample(model, states, "cost", seed)
                warm = sample(model, states, "cost", seed, prior=Policy.restore(learned.portable()))
                write("transfer", seed=seed, condition=condition, warm=warm, cold=cold,
                      training_cpu=sum(row[1][0] for row in training_rows))
        for seed in seeds[:2]:
            for width, depth in ((4,12),(16,3),(64,3)):
                for family in ("route","plan"):
                    data = list(requests(seed, family, "stable", 32, width, depth))
                    for arm in ("direct","fixed","uniform","last","cost","ucb"):
                        write("scale", seed=seed, family=family, width=width, depth=depth, arm=arm,
                              **sample(model, data, arm, seed))
        for family in ("route","plan"):
            req = next(requests(seeds[0], family, "stable"))
            for mode in ("fixed","uniform","direct"):
                write("trace", family=family, mode=mode,
                      result=solve(model, req, Policy(mode,seeds[0]),trace=True))
            write("exact", family=family, default=solve(model, req, Policy("uniform",seeds[0]),
                                                       contract="exact"),
                  zero_budget=solve(model,req,Policy("uniform",seeds[0]),replace(limits,calls=0),
                                    contract="exact"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=Path)
    args = parser.parse_args()
    run(json.loads(args.seeds.read_text()) if args.seeds else [11,29], args.output)
