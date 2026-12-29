"""Exploratory shuffled stream. Seeds 501..505, one pass, no retries."""

import json
from random import Random
from time import perf_counter_ns as clock
from .generations import attempt, draw
from .pressure import task


def symmetry2(s):
    parts = []
    for p in range(3):
        rng = Random(f"S2/{s}/{p}")
        counts = [0, 0]
        rows = []
        while min(counts) < 5:
            n, e = draw(rng, 5 + p, 0.19)
            reach = {(u, w) for u, v in e for x, w in e if x == v}
            b = all((v, u) in reach for u, v in reach)
            if counts[b] < 5:
                counts[b] += 1
                rows.append((n, e, b))
        parts.append(rows)
    return parts


def run(s):
    keys = list(range(1, 17)) + ["sym", "origin", "destination", "S2"]
    rng = Random(s)
    rng.shuffle(keys)
    data = {k: task(s, k) if k != "S2" else symmetry2(s) for k in keys}
    rows = []
    blob = ""
    for i, k in enumerate(keys):
        role = f"q{i}"
        blob, row = attempt(blob, data[k], role, "all")
        row["task"] = k
        if row["parent"]:
            _, row["without"] = attempt(previous, data[k], role, "all", [row["parent"]])
        previous = blob
        for arm in ["wide", "power", "fresh"]:
            _, row[arm] = attempt("", data[k], role, arm)
        rows.append(row)
    return dict(seed=s, rows=rows)


def higher(s):
    data = symmetry2(s)
    start = clock()
    b, first = attempt("", task(s, "sym"), "h", "stock")
    _, reuse = attempt(b, data, "z", "stock")
    elapsed = clock() - start
    _, none = attempt("", data, "z", "stock")
    _, wide = attempt("", data, "z", "wide")
    return dict(
        seed=s, initial=first, reuse=reuse, elapsed=elapsed, none=none, wide=wide
    )


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                stream=[run(s) for s in range(501, 506)],
                higher=[higher(s) for s in range(501, 506)],
            )
        )
    )
