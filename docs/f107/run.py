"""Reference-model tournament and causal controls."""

import gzip, json, sys, time
from dataclasses import replace
from mechanics import model
from worlds import fixture, configuration
from relations import ground
from planner import Search
from reference import replay, solve as conventional
from oracle import solve
from collections import Counter


def evaluate(config, lib, arm):
    rows, init, goal, cap = config
    if arm == "reset-destinations":
        rows = [replace(r, writes=((1, 0),)) if r.kind == "slide" else r for r in rows]
    start = time.process_time_ns()
    p, counts = ground(
        rows,
        init,
        goal,
        cap,
        lib,
        remove=arm
        if arm
        in (
            "balance",
            "mechanics.traction",
            "spatial.rectangle",
            "temporal.window",
            "objects.admissible",
        )
        else None,
        memo=arm != "no-cache",
        flat=arm == "flat",
    )
    prep = time.process_time_ns() - start
    start = time.process_time_ns()
    s = Search(p, protect=False)
    initial = s.run(2)
    a = s.run(9998) if initial[0] == "budget" else initial
    elapsed = time.process_time_ns() - start
    if a[0] == "solved":
        assert replay(p, a[2]) == a[1]
    assert a[:2] == conventional(p), (arm, a, conventional(p))
    return a, [prep, elapsed, s.expansions, s.inspections, s.exclusions, counts]


def main(name):
    lib = model()
    panel = range(12) if name == "pilot" else range(11700, 11740)
    totals = Counter()
    with gzip.open(name + ".gz", "wt") as f:
        for seed in panel:
            for family in ("balance", "route", "coupled", "reconnect", "unknown"):
                w = fixture(seed, family)
                config = configuration(w, family)
                baseline = solve(w, family)
                for arm in (
                    "full",
                    "flat",
                    "no-cache",
                    "reset-destinations",
                    "balance",
                    "mechanics.traction",
                    "spatial.rectangle",
                    "temporal.window",
                    "objects.admissible",
                ):
                    a, m = evaluate(config, lib, arm)
                    if arm in ("full", "flat", "no-cache"):
                        assert a[:2] == baseline, (seed, family, arm, a, baseline)
                    physical = True
                    if a[0] == "solved":
                        try:
                            assert solve(w, family, a[2]) == a[1]
                        except (AssertionError, KeyError):
                            physical = False
                        if arm in ("full", "flat", "no-cache"):
                            assert physical
                    totals[family, arm, a[0], physical] += 1
                    print(
                        json.dumps([seed, family, arm, baseline, a, physical, m]),
                        file=f,
                    )
                if family == "reconnect":
                    tweaked = replace(
                        w, tracks=tuple((*e[:2], 1, 1, *e[4:]) for e in w.tracks)
                    )
                    a, m = evaluate(configuration(tweaked, family), lib, "full")
                    assert a[:2] == solve(tweaked, family)
                    print(
                        json.dumps(
                            [
                                seed,
                                family,
                                "revision",
                                solve(tweaked, family),
                                a,
                                True,
                                m,
                            ]
                        ),
                        file=f,
                    )
    for key, count in sorted(totals.items()):
        print(*key, count)


if __name__ == "__main__":
    main(sys.argv[1])
