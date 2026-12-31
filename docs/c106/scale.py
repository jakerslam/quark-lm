"""Fixed-task library scaling with colliding descriptions and exact dependencies."""

import json, statistics, time, tracemalloc
from collections import defaultdict

clock = time.process_time_ns


def make(n, relevant):
    return [
        (i, "move" if i % 2 == 0 else "other", i - 1 if 0 < i < relevant else None)
        for i in range(n)
    ]


def trial(n, relevant, mode):
    source = make(n, relevant)
    tracemalloc.start()
    if mode == "scan":
        index = source
    else:
        index = {record[0]: record for record in source}
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    start = clock()
    if mode != "scan":
        rebuilt = {r[0]: r for r in source}
    build = clock() - start
    times = []
    calls = 0
    for _ in range(32):
        t = clock()
        current = relevant - 1
        visited = 0
        while current is not None:
            if mode == "scan":
                # Adversarial placement: the relevant exact IDs are last.
                r = next(r for r in reversed(index) if r[0] == current)
            else:
                r = index[current]
            visited += 1
            current = r[2]
        assert visited == relevant
        calls += visited
        times.append(clock() - t)
    return [n, relevant, mode, build, statistics.median(times), calls, peak, times]


if __name__ == "__main__":
    with open("scale.jsonl", "w") as f:
        for n in (10, 100, 1000, 10000, 100000):
            for relevant in sorted({4, min(64, n)}):
                for mode in ("scan", "indexed", "concept-id"):
                    print(json.dumps(trial(n, relevant, mode)), file=f)
