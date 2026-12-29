"""Exploratory stress, not the preregistered ladder."""

import json
import random
from itertools import product
from concept.benchmarks import depth84 as d


def build(seed, n, transfer, mirror=False):
    rng = random.Random(1000 * seed + 2 * n + transfer)
    words = [
        ("+" if mirror else "-") + "".join(w) + "+" for w in product("+-", repeat=4)
    ]
    rng.shuffle(words)
    term = d._path(
        ("--" if mirror else "++") + ("+" if transfer else "") + rng.choice("+-") + "-"
    )
    for w in words[:n]:
        term = d.E("INTER", (d._path(w), term))
    return d.canon_rel_expr(d.E("SUBSET", (d.R, term)))


def run():
    result = []
    for seed in range(8401, 8406):
        for mode in ("bounded", "recent", "macro", "rewrite", "reverse"):
            lr = d._make_learner()
            for n in [1, 2, 4, 8, 16]:
                p = build(seed, n, False)
                q = build(seed, n, True)
                arm = "bounded" if mode == "recent" else mode
                rows = lr.dep_ledger.strategy_records
                if mode == "recent":
                    rows.reverse()
                after, a = d.request(lr, p, arm, True)
                if mode == "recent":
                    rows.reverse()
                    if after is not lr:
                        history = after.dep_ledger.strategy_records
                        prior = len(rows)
                        history[:prior] = reversed(history[:prior])
                _, b = d.request(after, q, arm, False)
                row = dict(seed=seed, mode=mode, n=n, train=a, transfer=b)
                if mode == "bounded" and rows:
                    for cut in ("drop", "last"):
                        _, row[cut] = d.request(lr, p, arm, True, cut)
                result.append(row)
                lr = after
        print(seed, flush=True)
    (d.OUT / "double.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run()
