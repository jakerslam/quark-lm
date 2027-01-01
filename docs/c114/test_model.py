"""Independent exact checks and realistic shared-upstream demand."""

from pathlib import Path
import sys, random, json, time, statistics
from fractions import Fraction
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "synthetic" / "cumulative"))
from model import load, Model, encode
from dataclasses import dataclass


def delivery(seed):
    g = random.Random(seed)
    voltage = g.randint(6, 24)
    a, b = g.randint(1, 12), g.randint(1, 12)
    width, opening = g.randint(1, 8), g.randint(1, 8)
    budget = g.randint(20, 3000)
    deadline = g.randint(2, 15)
    setup = g.randint(0, 3)
    arcs = [
        [u, v, g.randint(1, 8)]
        for i, u in enumerate("abcd")
        for j, v in enumerate("abcd")
        if i != j and g.randrange(3)
    ]
    facts = dict(
        voltage=["V", voltage],
        ra=["ohm", a],
        rb=["ohm", b],
        items=["objects", [["load", width, 4]]],
        item=["id", "load"],
        aperture=["m", opening],
        limit=["J", budget],
        ready=["s", setup],
        deadline=["s", deadline],
        graph=["graph", arcs],
        source=["id", "a"],
        target=["id", "d"],
    )

    def step(output, concept, *arguments):
        return dict(out=output, concept=concept, **{"in": arguments})

    steps = [
        step("box", "objects.width", "items", "item"),
        step("fits", "spatial.fits_axis", "box", "aperture"),
        step("route", "algorithms.shortest_route", "graph", "source", "target"),
        step("travel", "algorithms.route_duration", "route"),
        step("finish", "temporal.finish", "ready", "travel"),
        step("on_time", "temporal.by_deadline", "finish", "deadline"),
        step("resistance", "electrical.parallel", "ra", "rb"),
        step("current", "electrical.current", "voltage", "resistance"),
        step("power", "electrical.power", "voltage", "current"),
        step("energy", "electrical.energy", "power", "travel"),
        step("in_budget", "electrical.energy_within", "energy", "limit"),
        step("ready_and_fit", "logic.and", "on_time", "fits"),
        step("allowed", "logic.and", "ready_and_fit", "in_budget"),
    ]
    # Independent Bellman-Ford; no shared route implementation.
    costs = {"a": 0}
    for _ in range(3):
        for src, dst, weight in arcs:
            if src in costs and costs[src] + weight < costs.get(dst, float("inf")):
                costs[dst] = costs[src] + weight
    goals = ["route", "energy", "allowed", "finish", "current"]
    expected = None
    if "d" in costs:
        t = costs["d"]
        current = Fraction(voltage, a) + Fraction(voltage, b)
        energy = voltage * current * t
        expected = [
            t,
            encode(energy),
            setup + t <= deadline and width <= opening and energy <= budget,
            setup + t,
            encode(current),
        ]
    return dict(facts=facts, steps=steps, goals=goals), expected


def main():
    tick = time.process_time_ns()
    lib = load()
    load_ms = (time.process_time_ns() - tick) / 1e6
    detached = json.loads(json.dumps(lib.export()))
    restored = Model(detached)
    assert lib.export() == restored.export()
    detached[0]["id"] = "mutated"
    assert lib.export() == restored.export()
    status = Counter()
    totals = Counter()
    with open("cases.jsonl", "w") as out:
        for seed in range(11400, 11496):
            task, e = delivery(seed)
            expected = None
            for mode in (False, True) if seed % 2 else (True, False):
                start = time.process_time_ns()
                r = restored.solve(task, memo=mode)
                elapsed = time.process_time_ns() - start
                v = r["values"]
                if e is None:
                    assert r["status"] == "blocked" and v["route"] is None
                else:
                    assert r["status"] == "evaluated"
                    asserted = [
                        v["route"][0],
                        v["energy"],
                        v["allowed"],
                        v["finish"],
                        v["current"],
                    ]
                    assert asserted == e
                    cost, path = v["route"]
                    assert path[0] == "a" and path[-1] == "d"
                    edges = task["facts"]["graph"][1]
                    assert (
                        sum(
                            min(w for a, b, w in edges if (a, b) == pair)
                            for pair in zip(path, path[1:])
                        )
                        == cost
                    )
                print(json.dumps([seed, mode, task, e, r, elapsed]), file=out)
                totals[mode, "calls"] += sum(r["calls"].values())
                totals[mode, "cpu_ns"] += elapsed
                if mode:
                    status[
                        "unreachable"
                        if e is None
                        else "eligible"
                        if e[2]
                        else "ineligible"
                    ] += 1
    print("model records", len(lib.records), "cold load ms", load_ms)
    print("cross-domain", status)
    print("matched CPU and execution", totals)
    for d in (
        "math",
        "logic",
        "algorithms",
        "spatial",
        "temporal",
        "objects",
        "mechanics",
        "electrical",
    ):
        sub = load(d)
        assert all(k in lib.records for k in sub.records)
    p, e = next(delivery(s) for s in range(200) if delivery(s)[1] is not None)
    (Path(__file__).with_name("delivery-example.json")).write_text(
        json.dumps(p, indent=2) + "\n"
    )
    del p["facts"]["voltage"]
    r = restored.solve(p)
    assert r["status"] == "unknown" and r["missing"] == "voltage"
    p = {
        "facts": {"resistance": ["V", 6], "v": ["V", 12]},
        "steps": [
            dict(out="a", concept="electrical.current", **{"in": ["v", "resistance"]})
        ],
        "goals": ["a"],
    }
    try:
        lib.solve(p)
    except ValueError:
        pass
    else:
        raise AssertionError("unit confusion")
    print("missing input and unit mismatch controls passed")
    assert (
        lib.call(
            "electrical.energy",
            lib.call(
                "electrical.power",
                12,
                lib.call(
                    "electrical.current", 12, lib.call("electrical.parallel", 6, 3)
                ),
            ),
            90,
        )
        == 6480
    )
    assert (
        lib.call("mechanics.required_arm", lib.call("mechanics.moment_si", 18, 4), 12)
        == 6
    )
    assert (
        lib.call(
            "temporal.fill_duration",
            lib.call("spatial.volume", 3, 4, 2),
            Fraction(1, 5),
        )
        == 120
    )
    print(
        "independently specified 6480 J, 6 m and 120 s cases passed (lever scaled consistently in metres)"
    )


if __name__ == "__main__":
    main()
