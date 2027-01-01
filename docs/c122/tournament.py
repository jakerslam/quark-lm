"""Generate independent exact references and exercise the canonical runtime."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import random
import sys
from time import process_time_ns

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "synthetic" / "cumulative"
sys.path.insert(0, str(RUNTIME))
from formulation import catalog, execute, formulate, observations, observed
from model import Model, encode, load


def fixtures(seed=122_128):
    randomizer = random.Random(seed)
    for i in range(48):
        mass = randomizer.randint(1, 25)
        force = randomizer.randint(-100, 100)
        accel = Fraction(randomizer.randint(1, 11), randomizer.randint(1, 7))
        current = Fraction(randomizer.randint(-12, 12), randomizer.randint(1, 11))
        resistance = Fraction(randomizer.randint(1, 35), randomizer.randint(1, 11))
        voltage = current * resistance
        volume, rate = randomizer.randint(0, 60), randomizer.randint(1, 11)
        weight, rise, power = [randomizer.randint(1, 35) for _ in range(3)]
        offset = i % 3 - 1
        elapsed = Fraction(weight * rise, power)
        deadline = elapsed + offset if elapsed + offset >= 0 else 0
        paths = [
            ("voltage", "V", voltage),
            ("current", "A", current),
            ("resistance", "ohm", resistance),
        ]
        subset = [observation for n, observation in enumerate(paths) if i % 4 != n]
        yield build("accel.value", [("net_force", "N", force), ("mass", "kg", mass)],
                    Fraction(force, mass))
        yield build("mass.value", [("net_force", "N", mass * accel),
                                   ("acceleration", "m/s2", accel)], mass)
        yield build("resistor.power", subset, voltage * current)
        yield build("fill.duration", [("volume", "m3", volume), ("rate", "m3/s", rate)],
                    Fraction(volume, rate))
        available = volume * 19 + mass
        draw = rate + power
        yield build("battery.runtime", [("usable_energy", "J", available),
                    ("load_power", "W", draw)], Fraction(available, draw))
        yield build("lift.on_time", [("weight", "N", weight), ("rise", "m", rise),
                    ("power", "W", power), ("available_time", "s", deadline)],
                    weight * rise <= deadline * power)


def build(goal, facts, expected):
    prefix, _ = goal.split(".")
    request = dict(objective=goal, facts=[
        dict(id=f"reading-{i}", role=prefix + "." + role, type=kind, value=encode(value))
        for i, (role, kind, value) in enumerate(facts)
    ])
    return request, encode(expected)


def forward_indexes(registry, goals):
    """Precompile conventional dataflow schedules once for the known objectives."""
    rules, _ = registry
    pending, ordered = dict(rules), {}
    while pending:
        ready = [
            role for role, producers in pending.items()
            if all(dep not in pending for _, inputs in producers for dep in inputs)
        ]
        if not ready:
            raise ValueError("cyclic role dependency")
        for role in ready:
            ordered[role] = pending.pop(role)
    indexes = {}
    for goal in goals:
        needed = {goal}
        for role, producers in reversed(list(ordered.items())):
            if role in needed:
                needed.update(dep for _, inputs in producers for dep in inputs)
        indexes[goal] = {role: producers for role, producers in ordered.items() if role in needed}
    return indexes


def forward_plan(request, registry, indexes):
    rules, kinds = registry
    facts = observations(request, rules, kinds)
    goal = request["objective"]
    order = indexes[goal]
    if any(len(producers) > 1 for producers in order.values()):
        return dict(status="alternatives", goal=goal, order=order, facts=facts)
    bindings, steps, resolved = {}, [], {}
    for role, ((name, inputs),) in order.items():
        keys = []
        for dependency in inputs:
            if dependency not in resolved:
                key, kind, value = observed(facts, dependency)
                bindings[key] = [kind, value]
                resolved[dependency] = key
            keys.append(resolved[dependency])
        key = "derived:" + role
        resolved[role] = key
        steps.append({"out": key, "concept": name, "in": keys})
    return dict(status="formulated", recipe=dict(facts=bindings, steps=steps,
                goals=[resolved[goal]]))


def value(result, goal):
    if result["status"] == "formulated":
        return result["answer"]["values"][f"derived:{goal}"]
    if result["status"] == "verified":
        return result["values"][goal]
    raise AssertionError(result)


def verify_closures(model, result):
    attempts = (part for records in result.get("attempts", {}).values() for part in records)
    checks = [result] if "recipe" in result else list(attempts)
    for part in checks:
        recipe = part["recipe"]
        roots = [step["concept"] for step in recipe["steps"]]
        portable = json.loads(json.dumps(model.export(roots)))
        assert Model(portable).solve(recipe) == part["answer"]


def run(output):
    model = load()
    registry = catalog(model)
    restored = Model(json.loads(json.dumps(model.export())))
    groups = list(fixtures())
    begin = process_time_ns()
    indexes = forward_indexes(registry, {request["objective"] for request, _ in groups})
    print("Forward schedule setup CPU ms", (process_time_ns() - begin) / 1e6)
    counts = Counter()
    totals = Counter()
    with output.open("w") as stream:
        for i, (request, expected) in enumerate(groups):
            goal = request["objective"]
            for arm in (("demand", "forward") if i % 2 else ("forward", "demand")):
                start = process_time_ns()
                plan = (formulate(model, request, registry) if arm == "demand"
                        else forward_plan(request, registry, indexes))
                boundary = process_time_ns()
                result = execute(model, plan)
                finish = process_time_ns()
                actual = value(result, goal)
                assert type(actual) is type(expected) and actual == expected
                end = process_time_ns()
                if arm == "demand":
                    assert execute(restored, plan) == result
                    verify_closures(model, result)
                elapsed = [boundary - start, finish - boundary, end - finish]
                for phase, ns in zip(("formulation", "execution", "verification"), elapsed):
                    totals[arm, phase] += ns
                counts[arm, goal] += 1
                print(json.dumps([i, arm, request, expected, actual, elapsed]), file=stream)
    print(*sorted(counts.items()), sep="\n")
    print(*[(key, round(ns / 1e6, 3)) for key, ns in sorted(totals.items())], sep="\n")
    print("Full-model and per-recipe portable restores replayed 288/288")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "tournament.jsonl")
    run(parser.parse_args().out)
