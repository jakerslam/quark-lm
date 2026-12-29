"""Explore a single activated record across the entire trajectory."""

import json
from concept.benchmarks.depth84_double import build, d


def run():
    results = []
    for seed in range(8401, 8406):
        for mirror in [False, True]:
            for arm in ("bounded", "macro", "reverse", "rewrite"):
                lr = d._make_learner()
                for n in (1, 2, 4, 8, 16):
                    p = build(seed, n, False, mirror)
                    q = build(seed, n, True, mirror)
                    after, a = d.request(lr, p, arm, True, "last")
                    _, b = d.request(after, q, arm, False, "last")
                    row = dict(
                        seed=seed, n=n, mirror=mirror, arm=arm, train=a, transfer=b
                    )
                    if arm == "bounded" and lr.dep_ledger.strategy_records:
                        _, row["drop"] = d.request(lr, p, arm, True, "drop")
                    results.append(row)
                    lr = after
    (d.OUT / "latest.json").write_text(json.dumps(results))


if __name__ == "__main__":
    run()
