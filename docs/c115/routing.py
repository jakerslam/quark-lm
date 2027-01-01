"""Run the cumulative model against independent small path enumeration."""

import random, json, time, sys
from pathlib import Path
from collections import defaultdict, Counter

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS / "synthetic" / "cumulative"))
from model import load, Model


def oracle(edges, source, target, budget, deadline, width):
    known = []
    bounds = []

    def walk(node, seen, t, e, observed):
        if t > deadline or e > budget:
            return
        if node == target:
            bounds.append((t, e))
            if observed:
                known.append((t, e))
            return
        for _, a, b, dt, de, w in edges:
            if a != node or b in seen or (w is not None and w < width):
                continue
            walk(
                b,
                seen | {b},
                t + (dt or 0),
                e + (de or 0),
                observed and None not in (dt, de) and (w is not None or width == 0),
            )

    walk(source, {source}, 0, 0, True)
    if not bounds:
        return "infeasible", None
    if not known:
        return "unknown", None
    best = min(known)
    return ("optimal" if best == min(bounds) else "feasible"), best


def replay(result, edges, source, target, budget, deadline, width):
    if len(result) == 1:
        return
    _, time, energy, witness = result
    table = {e[0]: e for e in edges}
    t = e = 0
    for key in witness:
        _, a, b, dt, de, w = table[key]
        assert (
            source == a
            and None not in (dt, de)
            and (w >= width if w is not None else width == 0)
        )
        source = b
        t += dt
        e += de
    assert (
        source == target and (t, e) == (time, energy) and t <= deadline and e <= budget
    )


def recipe(edges, source, target, budget, deadline, width, release=0):
    facts = {
        "graph": ["resource_graph", edges],
        "source": ["id", source],
        "target": ["id", target],
        "budget": ["J", budget],
        "deadline": ["s", deadline],
        "release": ["s", release],
        "objects": ["objects", [["parcel", width, 2]]],
        "id": ["id", "parcel"],
    }
    steps = [
        {
            "out": "remaining",
            "concept": "temporal.remaining",
            "in": ["deadline", "release"],
        },
        {"out": "width", "concept": "objects.width", "in": ["objects", "id"]},
        {
            "out": "route",
            "concept": "algorithms.resource_route",
            "in": ["graph", "source", "target", "budget", "remaining", "width"],
        },
    ]
    return dict(facts=facts, steps=steps, goals=["route"])


def controls():
    rows = [
        ["fast.a", "s", "m", 4, 9, 4],
        ["middle.a", "s", "m", 6, 3, 4],
        ["slow.a", "s", "m", 9, 1, 4],
        ["shared", "m", "t", 2, 2, 4],
    ]
    yield "tradeoff", rows, 7, 9, 1, 0
    yield "unknown-faster", rows + [["unread", "s", "t", None, 3, 4]], 7, 9, 1, 0
    yield "unknown-dominated", rows + [["unread", "s", "t", 9, None, 4]], 7, 9, 1, 0
    yield "only-unknown", [["gap", "s", "t", 1, None, 4]], 7, 9, 1, 0
    yield "zero-width", [["gap", "s", "t", 1, 1, None]], 7, 9, 0, 0
    yield "unknown-irrelevant", [["gap", "s", "t", None, None, 0]], 7, 9, 1, 0
    yield "available-too-late", rows, 7, 9, 1, 10
    yield (
        "zero-cycle",
        [["loop", "s", "s", 0, 0, 4], ["entry", "s", "t", 0, 0, 4]],
        0,
        0,
        1,
        0,
    )


def cases():
    yield from controls()
    for seed in range(11500, 11628):
        r = random.Random(seed)
        rows = []
        for i in range(16):
            a, b = r.sample("sabct", 2)
            t, e, w = r.randrange(7), r.randrange(7), r.randrange(1, 5)
            if seed % 3 == 0 and r.randrange(4) == 0:
                t, e, w = r.choice([(None, e, w), (t, None, w), (t, e, None)])
            rows.append([str(i), a, b, t, e, w])
        yield (
            str(seed),
            rows,
            r.randrange(10),
            r.randrange(2, 12),
            r.randrange(1, 5),
            r.randrange(4),
        )


def main():
    model = load()
    portable = Model(
        json.loads(
            json.dumps(
                model.export(
                    ["algorithms.resource_route", "temporal.remaining", "objects.width"]
                )
            )
        )
    )
    counts = Counter()
    raw = []
    for name, edges, cap, deadline, width, release in cases():
        case = recipe(edges, "s", "t", cap, deadline, width, release)
        t = time.process_time_ns()
        answer = model.solve(case)
        elapsed = time.process_time_ns() - t
        check = time.process_time_ns()
        result = answer["values"]["route"]
        assert portable.solve(case) == answer
        truth = oracle(edges, "s", "t", cap, deadline - release, width)
        assert (
            result[0] == truth[0]
            and (tuple(result[1:3]) if len(result) > 1 else None) == truth[1]
        ), (name, truth, result)
        replay(result, edges, "s", "t", cap, deadline - release, width)
        verified = time.process_time_ns() - check
        counts[result[0]] += 1
        raw.append([name, case, answer, elapsed, verified])
        if name == "tradeoff":
            assert result == ["optimal", 8, 5, ["middle.a", "shared"]]
            Path("route-example.json").write_text(json.dumps(case, indent=2) + "\n")
    assert model.call("algorithms.resource_route", [], "s", "s", 0, 0, 0) == (
        "optimal",
        0,
        0,
        (),
    )
    Path("route-results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in raw))
    print(counts)
    print("mean solver us", sum(r[3] for r in raw) / len(raw) / 1e3)


if __name__ == "__main__":
    main()
