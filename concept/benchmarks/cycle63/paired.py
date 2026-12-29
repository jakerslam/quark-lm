"""Exploratory all-in cost of the operand tournament, including retained prerequisites."""

import json
import tracemalloc
from random import Random
from time import perf_counter_ns as now
from unittest.mock import patch
from . import composition as c
from .transfer import control


def measure(s, arm, profile=False):
    rng = Random(s)
    prereq = [
        (k, str(rng.getrandbits(40)), c.task(s, k)) for k in (1, 2, 4, "origin", "sym")
    ]
    problems = []
    for k in (3, 5, 7, "mixed", "named", "sym2", "destination", "origin"):
        names = [str(rng.getrandbits(48)) for _ in range(2 if k == "named" else 1)]
        problems.append((k, names, c.examples(s, k, names)))
    if profile:
        tracemalloc.start()
    start = now()
    blob = ""
    setup = []
    if arm in ("pair", "grammar", "screen"):
        for k, role, data in prereq:
            blob, record = c.attempt(blob, data, role, "stock")
            setup.append(record)
    a = now()
    rows = []
    for k, names, data in problems:
        if arm == "multi":
            with patch.object(c, "candidates", control):
                row = c.trial("", names, data, "wide")
        else:
            row = c.trial(blob, names, data, arm)
        if arm in ("pair", "screen") and k == 3 and row["accepted"]:
            lr = c.Learner.restore(blob)
            expr, ids, schema = c.search(
                lr, names, arm, data[0], [], None, dict(examined=0, generated=0)
            )
            assert expr.pretty() == row["expr"]
            deps = (schema, *ids)
            tid, _, _ = c.r._promote_rel_token(
                lr, expr, names[0], sum(v for n, e, v in data[0]), dependencies=deps
            )
            lr.dep_ledger.record_logical_support(deps, tid)
            blob = lr.serialize()
        rows.append(dict(row, task=k))
    b = now()
    if blob:
        clone = c.Learner.restore(blob)
        clone.dep_ledger.revise_on_contradiction(setup[0]["tid"])
    end = now()
    if profile:
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        return peak
    return dict(
        arm=arm,
        seed=s,
        setup=a - start,
        problems=b - a,
        revision=end - b,
        total=end - start,
        correct=sum(r["correct"] for r in rows),
        initial=setup,
        rows=rows,
    )


if __name__ == "__main__":
    results = []
    for s in c.SEEDS:
        arms = ["pair", "grammar", "screen", "power", "wide", "multi"]
        Random(s).shuffle(arms)
        for arm in arms:
            row = measure(s, arm)
            row["peak"] = measure(s, arm, True)
            results.append(row)
    print(json.dumps(results))
