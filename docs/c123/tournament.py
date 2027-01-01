"""Compare scoped shared bodies, expanded specialized bodies and exact references."""

from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import sys
from time import process_time_ns

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "synthetic" / "cumulative"
sys.path.insert(0, str(RUNTIME))
from formulation import catalog, execute, formulate, solve
from model import Model, encode, load


def request(goal, *facts):
    prefix, _ = goal.split(".")
    return dict(objective=goal, facts=[
        dict(id=f"obs-{i}", role=f"{prefix}.{role}", type=kind, value=encode(value))
        for i, (role, kind, value) in enumerate(facts)
    ])


def reference_factor(quantity, coefficient, strict=False):
    # Independent exhaustive line/domain intersection.
    if coefficient:
        candidate = Fraction(quantity, coefficient)
        if candidate < 0 or (strict and candidate == 0):
            return ["empty"]
        assert coefficient * candidate == quantity
        return ["singleton", encode(candidate)]
    if quantity:
        return ["empty"]
    return ["domain", "positive" if strict else "nonnegative"]


def cases():
    rng = random.Random(123704)
    for force, acceleration in product((-14, -3, 0, 5, 23), repeat=2):
        yield request("mass.solutions", ("net_force", "N", force),
                      ("acceleration", "m/s2", acceleration)), reference_factor(force, acceleration, True)
    for quantity, duration in product((0, 1, Fraction(5, 3), 29), (0, 1, 3, Fraction(7, 2))):
        for goal, quantity_role, quantity_kind in (
            ("flow.required_rate", "target_change", "m3"),
            ("power.solutions", "energy", "J"),
        ):
            yield request(goal, (quantity_role, quantity_kind, quantity), ("duration", "s", duration),
                          ("constant", "bool", True)), reference_factor(quantity, duration)
    for displacement, velocity in product((-19, -3, 0, 2, Fraction(9, 4)), repeat=2):
        yield request("motion.elapsed", ("displacement", "m", displacement), ("velocity", "m/s", velocity),
                      ("uniform", "bool", True)), reference_factor(displacement, velocity)
    for i in range(48):
        inward, outward, duration = (rng.randrange(1, 75) for _ in range(3))
        yield request("netflow.change", ("in", "m3/s", inward), ("out", "m3/s", outward),
                      ("duration", "s", duration), ("constant", "bool", True)), (
                          inward * duration - outward * duration)
        power_1, power_2, duration_2 = (rng.randrange(1, 75) for _ in range(3))
        expected = power_1 * duration + power_2 * duration_2
        available = expected + (i % 3 - 1)
        yield request("plan.within_budget", ("power_1", "W", power_1), ("power_2", "W", power_2),
                      ("duration_1", "s", duration), ("duration_2", "s", duration_2),
                      ("steady_1", "bool", True), ("steady_2", "bool", True),
                      ("budget", "J", available)), expected <= available


def specialized(model):
    """Inline only Cycle 123 helpers in each typed wrapper, preserving the laws."""
    shared = {"math.proportional_factor"}

    def substitute(expression, bindings):
        tag, *rest = expression
        if tag == "arg":
            return bindings[rest[0]] if bindings is not None else expression
        if tag == "literal":
            return expression
        name, *inputs = rest
        expanded = [substitute(child, bindings) for child in inputs]
        if tag == "call" and name in shared:
            return substitute(model.records[name]["body"], expanded)
        return [tag, name, *expanded]

    def dependencies(expression):
        tag, *rest = expression
        if tag in ("arg", "literal"):
            return set()
        name, *children = rest
        return ({name} if tag == "call" else set()).union(
            *(dependencies(child) for child in children)
        )

    records = []
    for record in model.export():
        if record["id"] not in shared:
            body = substitute(record["body"], None)
            records.append(dict(record, body=body, dependencies=sorted(dependencies(body))))
    return Model(records)


def answer(result, goal):
    assert result["status"] == "formulated", result
    assert result["answer"]["status"] == "evaluated", result
    return result["answer"]["values"]["derived:" + goal]


def run():
    shared = load()
    standalone = specialized(shared)
    arms = {"shared": shared, "specialized": standalone}
    registries = {name: catalog(model) for name, model in arms.items()}
    corpus = list(cases())
    totals, counts = Counter(), Counter()
    output = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "measurements.jsonl"
    with output.open("w") as stream:
        for i, (query, expected) in enumerate(corpus):
            goal = query["objective"]
            for arm in arms if i % 2 else reversed(arms):
                model = arms[arm]
                start = process_time_ns()
                plan = formulate(model, query, registries[arm])
                ready = process_time_ns()
                result = execute(model, plan)
                executed = process_time_ns()
                actual = answer(result, goal)
                assert actual == expected and type(actual) is type(expected)
                checked = process_time_ns()
                durations = ready-start, executed-ready, checked-executed
                for phase, ns in zip(("formulation", "execution", "verification"), durations):
                    totals[arm, phase] += ns
                counts[arm, goal] += 1
                print(json.dumps([arm, query, expected, actual, durations]), file=stream)
                if arm == "shared":
                    recipe = plan["recipe"]
                    roots = [step["concept"] for step in recipe["steps"]]
                    portable = json.loads(json.dumps(model.export(roots)))
                    assert Model(portable).solve(recipe) == result["answer"]
    for label, model in arms.items():
        rows = model.export()
        body_bytes = sum(len(json.dumps(r["body"], separators=(",", ":"))) for r in rows)
        portable_bytes = len(json.dumps(rows, separators=(",", ":")))
        print(label, "records / executable body bytes / portable bytes", len(rows), body_bytes, portable_bytes)
    print(f"{len(corpus)} correct per arm and portable recipe replays")
    print(*sorted(counts.items()), sep="\n")
    print(*[(key, round(ns / 1e6, 3)) for key, ns in sorted(totals.items())], sep="\n")


if __name__ == "__main__":
    run()
