"""Post-freeze diagnostic upper bounds, never used to acquire or select knowledge."""

from itertools import combinations
import json
from .blind import acquire, run_one, make, SEEDS, retrieve


def diagnose(seed):
    lr, blob, _ = acquire(seed)
    keys = [i for _, i in retrieve(lr, "all", ())]
    rows = []
    for task, data in make(seed):
        choices = []
        for n in range(len(keys) + 1):
            for keep in combinations(keys, n):
                r = run_one(lr, blob, data, "oracle", seed, set(keys) - set(keep))
                choices.append(
                    dict(
                        keep=keep,
                        verified=r["correct"],
                        examined=r["constructed"],
                        used=r["parents"],
                    )
                )
        best = min(
            choices, key=lambda q: (not q["verified"], q["examined"], len(q["keep"]))
        )
        # Deliberately reverse lexical order without changing graph observations.
        names = sorted(data[0][0][1])
        alias = dict(zip(names, reversed(names)))
        renamed = [
            [(n, {alias[k]: v for k, v in e.items()}, b) for n, e, b in part]
            for part in data
        ]
        results = {}
        for m in ("all", "primitive", "shallow", "requirements", "exact"):
            q = run_one(lr, blob, data, m, seed)
            exposed = set(q["exposed"])
            useful = set(best["used"]) if best["verified"] else set()
            results[m] = dict(
                found=len(exposed & useful),
                useful=len(useful),
                exposed=len(exposed),
                correct=q["correct"],
                renamed=run_one(lr, blob, renamed, m, seed)["correct"],
            )
        rows.append(dict(task=task, best=best, subsets=choices, results=results))
    return dict(seed=seed, rows=rows)


if __name__ == "__main__":
    print(json.dumps([diagnose(s) for s in SEEDS]))
