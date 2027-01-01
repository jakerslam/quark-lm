"""A second integrated task and a small exploratory typed-expression search."""

from pathlib import Path
from itertools import product
from fractions import Fraction
from time import process_time_ns as clock
import json, tracemalloc
from test_model import load, encode, delivery


def assembly(load_model, seed):
    voltage = 6 + seed % 13
    resistance = 2 + seed % 7
    duration = 1 + seed % 11
    force = 3 + seed % 17
    distance = 2 + seed % 5
    other = 1 + seed % 7
    lever_arm = 1 + seed % 4
    load = load_model
    p = dict(
        facts={
            "v": ["V", voltage],
            "r": ["ohm", resistance],
            "dt": ["s", duration],
            "f": ["N", force],
            "x": ["m", distance],
            "lever": ["m", lever_arm],
            "counter": ["N", other],
            "prepA": ["s", seed % 4],
            "prepB": ["s", seed % 6],
        },
        goals=["arm", "enough", "finish"],
        steps=[],
    )
    for name, recipe, *inputs in [
        ("moment", "mechanics.moment_si", "f", "lever"),
        ("arm", "mechanics.required_arm", "moment", "counter"),
        ("work", "mechanics.work", "f", "x"),
        ("current", "electrical.current", "v", "r"),
        ("power", "electrical.power", "v", "current"),
        ("energy", "electrical.energy", "power", "dt"),
        ("enough", "electrical.energy_within", "work", "energy"),
        ("ready", "temporal.join", "prepA", "prepB"),
        ("finish", "temporal.finish", "ready", "dt"),
    ]:
        p["steps"].append(dict(out=name, concept=recipe, **{"in": inputs}))
    r = load.solve(p)
    assert r["values"] == dict(
        arm=encode(Fraction(force * lever_arm, other)),
        enough=force * distance <= Fraction(voltage**2 * duration, resistance),
        finish=max(seed % 4, seed % 6) + duration,
    )
    return p, r


def synthesis(lib):
    # Observation-driven search within a supplied grammar of ohmic subcircuits.
    train = [(6, 3, 2), (12, 6, 3), (9, 9, 3)]

    def truth(v, a, b):
        return v * v * (Fraction(1, a) + Fraction(1, b))

    def candidates(v, a, b):
        resistances = [a, b, a + b, lib.call("electrical.parallel", a, b)]
        return [
            lib.call("electrical.power", v, lib.call("electrical.current", v, r))
            for r in resistances
        ]

    matches = [
        i for i in range(4) if all(candidates(*x)[i] == truth(*x) for x in train)
    ]
    assert matches == [3]
    assert all(
        candidates(v, a, b)[3] == truth(v, a, b)
        for v, a, b in product(range(1, 9), repeat=3)
    )
    print(
        "supplied grammar identified parallel-load power, 512 bounded checks; no new expression family"
    )


def main():
    load_model = load()
    with open("hoist.jsonl", "w") as out:
        for seed in range(114200, 114248):
            p, r = assembly(load_model, seed)
            print(json.dumps([seed, p, r]), file=out)
    print("48 integrated lift/charge/schedule queries match independent equations")
    synthesis(load_model)
    task, _ = delivery(1)
    for n in (1, 8, 32, 128):
        batch = {"facts": {}, "steps": [], "goals": []}
        for j in range(n):
            suffix = f"/{j}"
            batch["facts"].update({k + suffix: v for k, v in task["facts"].items()})
            batch["steps"].extend(
                dict(
                    out=r["out"] + suffix,
                    concept=r["concept"],
                    **{"in": [x + suffix for x in r["in"]]},
                )
                for r in task["steps"]
            )
            batch["goals"].extend(k + suffix for k in task["goals"])
        t = clock()
        ans = load_model.solve(batch)
        elapsed = clock() - t
        tracemalloc.start()
        audit = load_model.solve(batch)
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert ans == audit and ans["status"] == "evaluated"
        print(
            n,
            "independent assets, calls",
            sum(ans["calls"].values()),
            "CPU ms",
            elapsed / 1e6,
            "allocated retained/peak",
            current,
            peak,
        )


if __name__ == "__main__":
    main()
