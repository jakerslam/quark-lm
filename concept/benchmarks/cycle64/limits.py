"""Post-freeze controls. Same ceiling on actual operation misses through audit."""

import json
from unittest.mock import patch
from time import perf_counter_ns as now
from .blind import r, run_one, acquire, make, SEEDS


class Limit(Exception):
    pass


def capped(seed, data, mode, lr, blob, limit, canonical):
    raw = r._rel_operation
    count = 0

    def op(*args):
        nonlocal count
        if count >= limit:
            raise Limit
        count += 1
        return raw(*args)

    start = now()
    with patch.object(r, "_rel_operation", op):
        try:
            result = run_one(
                None if mode == "primitive" else lr,
                blob,
                data,
                "converse" if canonical else mode,
                seed,
            )
            status = "correct" if result["correct"] else "failed"
        except Limit:
            status = "limit"
    return dict(
        mode=mode,
        status=status,
        cap=limit,
        canonical=canonical,
        ops=count,
        elapsed=now() - start,
    )


def run(seed):
    lr, blob, setup = acquire(seed)
    rows = []
    for k, data in make(seed):
        for m in ("primitive", "all"):
            for limit in (256, 512, 1024, 2048):
                rows.append(
                    dict(task=k, **capped(seed, data, m, lr, blob, limit, False))
                )
            rows.append(dict(task=k, **capped(seed, data, m, lr, blob, 2048, True)))
    return dict(seed=seed, setup=setup, rows=rows)


if __name__ == "__main__":
    print(json.dumps([run(s) for s in SEEDS]))
