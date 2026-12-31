"""Paired raw-physics, forward binding, and explicit intermediate investigations."""

import gzip, json, random, sys, time, pickle
from dataclasses import replace
from collections import Counter
from model import make, compile, library, AggregatingBinder
from engine import Search, Dynamic
from oracle import evaluate
from regression import Investigation
from constraint import solve as constraints
from reference import solve as minute, replay

clock = time.process_time_ns


def trial(w, lib, arm, shared):
    start = clock()
    if arm == "constraints":
        r = constraints(w)
        elapsed = clock() - start
        t = clock()
        assert r[0] != "solved" or evaluate(w, r[2]) == r[1]
        checked = clock() - t
        expected = evaluate(w)
        assert r[:2] == expected
        return [r, expected, True, {}, {}, [0, elapsed, checked, 0], 0, []]
    rules, domains, p = compile(w)
    binder = AggregatingBinder(rules, domains, lib, "projected")
    if arm not in ("dynamic", "drop-moment", "drop-clearance"):
        p = replace(p, actions=tuple(binder.materialize()))
    elif arm.startswith("drop"):
        target = "eq" if arm == "drop-moment" else "le"
        original = rules[-1]
        checks = tuple(
            c for c in original.checks if c[0] != target or c == original.checks[0]
        )
        if arm == "drop-moment":
            reads = tuple(
                i
                for i in original.reads
                if i <= len(w.components) - 1 or i == original.reads[-1]
            )
        else:
            reads = original.reads
        binder = AggregatingBinder(
            (*rules[:-1], replace(original, checks=checks, reads=reads)),
            domains,
            lib,
            "projected",
        )
    prepared = clock()
    resumed = 0
    if arm in ("regression", "resume", "reuse", "commit"):
        work = Investigation(
            p, reuse=shared if arm == "reuse" else None, commit=arm == "commit"
        )
        if arm == "resume":
            r = work.advance(2)
            if r[0] == "budget":
                tick = clock()
                work = pickle.loads(pickle.dumps(work))
                resumed = clock() - tick
                r = work.advance(9998)
        else:
            r = work.advance(10000)
        counters = dict(work.work)
        trace = work.trace
        snapshot = len(pickle.dumps((work.agenda, work.seen, work.reuse)))
    else:
        work = (
            Dynamic(p, binder)
            if arm in ("dynamic", "drop-moment", "drop-clearance")
            else Search(p, protect=False)
        )
        r = work.run(10000)
        counters = dict(expanded=work.expansions, attempts=work.inspections)
        trace = binder.trace
        snapshot = len(pickle.dumps((work.parent, work.best, binder.cache)))
    solved = clock()
    physical = True
    if r[0] == "solved":
        try:
            assert evaluate(w, r[2]) == r[1]
        except (AssertionError, KeyError):
            physical = False
    verified = clock()
    expected = evaluate(w)
    if arm not in ("commit", "drop-moment", "drop-clearance"):
        assert r[:2] == expected and physical, (arm, r, expected, w)
    if arm == "flat":
        assert r[:2] == minute(p)
    return [
        r,
        expected,
        physical,
        counters,
        dict(binder.count),
        [prepared - start, solved - prepared, verified - solved, resumed],
        snapshot,
        trace,
    ]


def main(name):
    lib = library()
    arms = [
        "constraints",
        "dynamic",
        "flat",
        "regression",
        "resume",
        "reuse",
        "commit",
        "drop-moment",
        "drop-clearance",
    ]
    panel = (
        [("pilot", 2, False, False)]
        if name == "pilot"
        else [
            ("three", 3, False, False),
            ("four", 4, False, False),
            ("split", 4, True, False),
            ("alternate", 3, True, True),
        ]
    )
    seeds = list(range(8)) if name == "pilot" else json.load(open("seeds.json"))
    with gzip.open(name + ".gz", "wt") as out:
        for family, n, split, bypass in panel:
            shared = {}
            for seed in seeds:
                w = make(seed, n, split, bypass)
                for arm in random.Random(seed).sample(arms, len(arms)):
                    row = trial(w, lib, arm, shared)
                    print(json.dumps([family, seed, arm, row]), file=out)


if __name__ == "__main__":
    main(sys.argv[1])
