"""Cycle 56 replay audit. Oracles here never participate in autonomous scores."""

from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random
from unittest.mock import patch
from concept.benchmarks import autoresearch_cycle56 as c
from concept.benchmarks import cycle56_controls, cycle56_procedures, cycle56_baseline


def fingerprints():
    groups = {}
    for logic in (True, False):
        grid = list(
            product((False, True) if logic else range(-4, 5), repeat=5 if logic else 2)
        )
        seen = set()
        shapes = set()
        for seed, idx in product(range(71, 76), range(30)):
            if (idx % 5 == 0) != logic:
                continue
            rng = Random(seed * 1000 + idx)
            names = list("uvwxy" if logic else "sa")
            coords = list(
                product((False, True) if logic else range(-9, 10), repeat=len(names))
            )
            rng.shuffle(coords)
            points = coords[:32] + grid
            cols = {v: tuple(p[i] for p in points) for i, v in enumerate(names)}
            past = {v[:32] for v in cols.values()}
            first = rng.choice(names)
            vals = cols[first]
            key = first
            for task in c.workload(seed, idx):
                while True:
                    op = rng.choice(("AND", "OR") if logic else ("ADD", "SUB", "MUL"))
                    v = rng.choice(names)
                    flip = rng.randrange(2)
                    ys = tuple(
                        c.apply(op, a, b) if flip else c.apply(op, b, a)
                        for a, b in zip(cols[v], vals)
                    )
                    if len(set(ys[:10])) > 1 and ys[:32] not in past:
                        break
                assert ys[:32] == tuple(y for split in task[1:] for _, y in split)
                key = (op, v, key) if flip else (op, key, v)
                past.add(ys[:32])
                vals = ys
                seen.add(ys[32:])
                shapes.add(key)
        groups[task[0]] = dict(structures=len(shapes), functions=len(seen))
    return groups


def trace(n, last, mode):
    s, a = c.LEAVES[:2]
    target = c.E("MUL", (c.E("MUL", (a, a)), a))
    bank = c.Store()
    items = [c.E("MUL", (c.E("MUL", (a, a)), c.E("CONST", (i + 5,)))) for i in range(n)]
    items.insert(n if last else 0, target)
    for x in items:
        bank.add_structure(x, episode_id="1")
    demos = [
        ({"s": c.F(i), "a": c.F(i * i - 3)}, c.F(i * (i * i - 3) ** 3))
        for i in range(1, 11)
    ]
    stats = Counter()
    rec = bank.records[target.pretty()]

    def rank(it, key):
        pool = list(it)
        stats["pool_hit"] = rec in pool
        if mode == "pool" and rec not in pool:
            pool[-1] = rec
        ranked = sorted(pool, key=key)
        if mode == "rank" and rec in ranked:
            ranked.remove(rec)
            ranked.insert(0, rec)
        if mode in ("both", "binding"):
            ranked = [rec] + [r for r in ranked if r != rec]
        stats["rank"] = ranked.index(rec) + 1 if rec in ranked else None
        return ranked

    orig = c.combinations

    def bind(parts, *args):
        if mode == "binding":
            yield c.E("MUL", (target, s))
        yield from orig(parts, *args)

    with (
        patch.object(c, "sorted", rank, create=True),
        patch.object(c, "combinations", bind),
    ):
        expr = c.solve(bank, "constraint", "number", demos, stats, Random(0))
    ok = bool(
        expr
        and all(
            c.run_expression(expr, {"s": c.F(i), "a": c.F(j)}, None) == i * j**3
            for i, j in product((-2, 4, 7), (1, -5, 3))
        )
    )
    return dict(
        stats,
        n=n,
        last=last,
        mode=mode,
        answer=expr.pretty() if expr else None,
        correct=ok,
    )


def run(controls, proc, base):
    return dict(
        fingerprints=fingerprints(),
        legacy=base["legacy_promoted"],
        generations=[
            [len(p[m]["rows"]) for m in ("eager", "lazy")] for p in base["corrected"]
        ],
        tournament=controls["repeats"],
        stress=controls["stress"],
        procedures={
            k: [
                sum(r["arms"][k]["correct"] for r in proc),
                sum(
                    r["arms"][k].get("distinct", False)
                    and r["arms"][k]["correct"]
                    and r["arms"][k]["reuse"]["correct"]
                    for r in proc
                ),
            ]
            for k in proc[0]["arms"]
        },
        autopsy=[
            trace(*args)
            for args in product(
                (0, 10, 100, 1000),
                (True, False),
                ("actual", "pool", "rank", "both", "binding"),
            )
        ],
    )


if __name__ == "__main__":
    trials = json.loads(Path("docs/concept_autoresearch_cycle56.json").read_text())[
        "trials"
    ]
    print(
        json.dumps(
            run(
                dict(
                    repeats=[cycle56_controls.replay(trials) for _ in range(3)],
                    stress=cycle56_controls.stress(),
                ),
                cycle56_procedures.run(),
                cycle56_baseline.run(),
            ),
            indent=1,
        )
    )
