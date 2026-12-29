"""Paired full-chain trials. All durations are ns. Profiling runs are separate."""

import json
import platform
import tracemalloc
from statistics import median
from time import perf_counter_ns as clock
from random import Random
from ..astra62.generations import attempt, episode, Learner
from ..astra62.pressure import task
from .composition import SEEDS

ARMS = ["stock", "all", "fresh", "wide", "power", "bounded", "preserved"]


def chain(data, arm):
    blob = ""
    rows = []
    start = clock()
    for k, role, parts in data:
        blob, row = attempt(blob, parts, role, arm)
        if row["accepted"]:
            t = clock()
            fork = Learner.restore(blob)
            fork.dep_ledger.revise_on_contradiction(row["tid"])
            assert not fork.graph.lib.authorized(row["tid"])
            row["revision_fork"] = clock() - t
        if arm in ("fresh", "power", "wide"):
            blob = ""
        rows.append(dict(row, k=k))
    return dict(
        arm=arm,
        total=clock() - start,
        correct=sum(r["correct"] for r in rows),
        rows=rows,
    )


def run(s):
    rng = Random(s)
    data = [(k, str(rng.getrandbits(42)), task(s, k)) for k in (1, 2, 4, 8, 16)]
    trials = []
    order = ARMS.copy()
    for repeat in range(4):
        rng.shuffle(order)
        for arm in order:
            result = chain(data, arm)
            if repeat:
                trials.append(dict(result, repeat=repeat))
    peaks = {}
    for arm in order:
        tracemalloc.start()
        chain(data, arm)
        peaks[arm] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    times = {a: median(t["total"] for t in trials if t["arm"] == a) for a in order}
    mixed = [
        episode(s, True, o, "all")
        for o in ["fixed", "shuffle", "size", "oracle", "policy"]
    ]
    mixed.extend(
        episode(s, True, "fixed", arm) for arm in ("power", "wide", "stock", "fresh")
    )
    return dict(
        seed=s,
        median_ns=times,
        trials=trials,
        peak_bytes=peaks,
        mixed=mixed,
        controls=episode(s, False, "fixed", "all", True),
    )


if __name__ == "__main__":
    print(json.dumps(dict(platform=platform.platform(), runs=[run(s) for s in SEEDS])))
