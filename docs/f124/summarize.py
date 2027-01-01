"""Paired seed-block summaries of the archived tournament."""

from collections import defaultdict
import gzip
import json
from pathlib import Path
from random import Random
from statistics import median
import sys


def summarize(path):
    opening = gzip.open if path.suffix == ".gz" else open
    with opening(path, "rt") as stream:
        samples = list(map(json.loads, stream))
    grouped = defaultdict(dict)
    for row in samples:
        key = row["family"], row["regime"], row["target"]
        assert (row["seed"], row["arm"]) not in grouped[key]
        grouped[key][row["seed"], row["arm"]] = row
    print("rows", len(samples), "snapshots", sum(row["requests"] for row in samples))
    print("family regime size seeds arm examined calls warm_ms total_ms tracked_peak_bytes")
    for (family, regime, size), pairs in sorted(grouped.items()):
        seeds = sorted({seed for seed, _ in pairs})
        assert len(seeds) == (2 if size == 100000 else 24)
        for arm in ("scan", "role", "composite", "incremental"):
            rows = [pairs[seed, arm] for seed in seeds]
            summary = (median(r["counters"].get("examined", 0) for r in rows),
                       median(r["counters"].get("executed", 0) for r in rows),
                       round(median(sum(r["ns"][p][0] for p in ("maintenance", "query", "verification"))
                                    for r in rows) / 1e6, 3),
                       round(median(r["total"][0] for r in rows) / 1e6, 3),
                       next(r["allocations"][1] for r in rows if r["allocations"]))
            print(family, regime, size, len(seeds), arm, *summary)
        gains = [
            100 * (1 - pairs[seed, "incremental"]["total"][0] /
                   pairs[seed, "composite"]["total"][0]) for seed in seeds
        ]
        rng = Random(124)
        draws = sorted(median(rng.choices(gains, k=len(gains))) for _ in range(2000))
        print("paired incremental lifecycle saving % and descriptive 95% interval",
              round(median(gains), 2), round(draws[50], 2), round(draws[1949], 2))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
