"""Transfer the first strategy across a direction change, then acquire the other via native BFS."""

import json
from unittest.mock import patch
from concept.benchmarks.depth84_repeat import d, build, repeat


def replay(p, g, arm, records):
    sig = str(d.rel.proof_strategy_signature(p, g))
    calls = 0
    for row in records:
        if row["sig"] != sig:
            continue
        seq, pf, _ = repeat(p, g, arm, [row])
        calls += 1
        if pf:
            return seq, pf, calls
    return [], None, calls


def run(arm="bounded"):
    data = []
    for seed in range(8401, 8406):
        for first in [False, True]:
            lr = d._make_learner()
            lr, a = d.request(lr, build(seed, 1, False, first), arm, True)
            with patch.object(d, "solve", replay):
                _, bad = d.request(lr, build(seed, 4, True, not first), "repeat", False)
            lr, b = d.request(lr, build(seed, 1, False, not first), arm, True)
            queries = []
            with patch.object(d, "solve", replay):
                for n in [2, 4, 8, 16]:
                    for mirror in [False, True]:
                        _, x = d.request(
                            lr, build(seed, n, True, mirror), "repeat", False
                        )
                        queries.append(x)
            data.append(
                dict(
                    seed=seed,
                    first=first,
                    a=a,
                    b=b,
                    negative=bad,
                    records=lr.dep_ledger.strategy_records,
                    queries=queries,
                )
            )
    (d.OUT / ("cross.json" if arm == "bounded" else "cross_macro.json")).write_text(
        json.dumps(data)
    )


if __name__ == "__main__":
    run()
    run("macro")
