"""Cross-check dynamic activation and persistent executable knowledge."""

from dataclasses import replace
from engine import Binder, Dynamic, Problem, Search
from worlds import World, fixture, schema
from oracle import solve
from pack import load
import time, gzip, json, random, sys, statistics, tracemalloc, pickle
from collections import Counter, defaultdict

clock = time.process_time_ns
MODES = ("static", "demand", "projected", "conventional", "join", "frozen")


def run(w, lib, mode, trace=True):
    start = clock()
    rules, init, domains, goal = schema(w, freeze=mode == "frozen")
    binder = Binder(rules, domains, lib, mode)
    p = Problem(init, goal, w.deadline, ())
    if mode == "static":
        p = replace(p, actions=tuple(binder.materialize()))
        q = Search(p, protect=False)
    else:
        q = Dynamic(p, binder)
    setup = clock() - start
    tick = clock()
    answer = q.run(10000)
    search = clock() - tick
    tick = clock()
    valid = True
    if answer[0] == "solved":
        try:
            assert solve(w, answer[2]) == answer[1]
        except (AssertionError, KeyError):
            valid = False
    check = clock() - tick
    tick = clock()
    packed = pickle.dumps((p, rules, binder.cache, q.parent, q.best, q.queue))
    save = clock() - tick
    expected = solve(w)
    if mode != "frozen":
        assert answer[:2] == expected and valid, (w, mode, answer, expected)
    return dict(
        answer=answer,
        truth=expected,
        valid=valid,
        count=dict(binder.count),
        expansions=q.expansions,
        inspected=q.inspections,
        cpu=[setup, search, check, save],
        bytes=len(packed),
        trace=binder.trace if trace else [],
    )


def main(name):
    t = clock()
    lib = load()
    print("validated cold load ms", (clock() - t) / 1e6)
    panel = (
        ("lever",)
        if name == "pilot"
        else ("lever", "clearance", "coupled", "unknown", "closed")
    )
    with gzip.open(name + ".gz", "wt") as out:
        for seed in range(8) if name == "pilot" else range(12700, 12724):
            for family in panel:
                w = fixture(seed, family)
                for mode in random.Random(seed).sample(MODES, len(MODES)):
                    a = run(w, lib, mode)
                    print(json.dumps([seed, family, mode, a]), file=out)
                if family == "coupled":
                    revised = replace(w, effort=1 + w.effort % 4)
                    a = run(revised, lib, "projected")
                    print(json.dumps([seed, family, "revision", a]), file=out)
    if name != "pilot":
        reviewer = World(
            "coupled",
            1,
            3,
            ((0, 2, 4, 5), (2, 1, 4, 4), (1, 3, 4, 5), (2, 3, 2, 5), (0, 3, 2, 3)),
            5,
            True,
            3,
            4,
        )
        with open("reviewer.jsonl", "w") as out:
            for i, case in enumerate(
                (
                    reviewer,
                    replace(reviewer, deadline=4),
                    replace(reviewer, sensor=None),
                    replace(
                        reviewer,
                        arcs=(*reviewer.arcs[:3], (2, 3, 3, 5), reviewer.arcs[-1]),
                    ),
                )
            ):
                for arm in MODES:
                    print(json.dumps([i, arm, run(case, lib, arm)]), file=out)
        print("allocation including traces, 1 example per arm")
        for mode in MODES[:-1]:
            tracemalloc.start()
            run(fixture(12700, "coupled"), lib, mode)
            print(mode, tracemalloc.get_traced_memory())
            tracemalloc.stop()


if __name__ == "__main__":
    main(sys.argv[1])
