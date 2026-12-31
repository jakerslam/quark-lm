import json, statistics
import gzip
from collections import defaultdict

rows = list(map(json.loads, gzip.open("results.jsonl.gz", "rt")))
assert len(rows) == 72
groups = defaultdict(list)
for seed, size, n, build, traces in rows:
    for depth, mode, visits, cost, acq, keep, tries, power in traces:
        overhead = (
            acq + keep + build
            if mode in ("scan", "indexed", "conductivity")
            else power
            if mode == "powers"
            else 0
        )
        groups[size, n, depth, mode].append(
            (visits, cost, overhead, tries, acq, keep, build)
        )
for (size, n, depth, mode), records in sorted(groups.items()):
    if depth != 16:
        continue
    mean = lambda f: round(statistics.mean(f(r) for r in records), 4)
    memo = groups[size, n, depth, "memo"]
    gains = [b[1][-1] - r[1][-1] - r[2] for b, r in zip(memo, records)]
    print(
        size,
        n,
        depth,
        mode,
        "probes",
        mean(lambda r: r[0]),
        "CPU ms",
        mean(lambda r: r[1][-1] / 1e6),
        "fully charged ms",
        mean(lambda r: (r[1][-1] + r[2]) / 1e6),
        "net vs memo ms",
        round(statistics.median(gains) / 1e6, 4),
        "wins",
        sum(v > 0 for v in gains),
    )
for d in (2, 4, 8, 16):
    key = 100000, 1024, d
    rec = groups[*key, "conductivity"]
    base = groups[*key, "memo"]
    marginal = [b[1][-1] - r[1][-1] - r[4] - r[5] for b, r in zip(base, rec)]
    cross = []
    for b, r in zip(base, rec):
        deficit = [
            i for i, (p, q) in enumerate(zip(b[1], r[1]), 1) if p - q <= r[4] + r[5]
        ]
        cross.append(
            max(deficit, default=0) + 1 if max(deficit, default=0) < len(b[1]) else None
        )
    print(
        "depth",
        d,
        "marginal net warm ms",
        round(statistics.median(marginal) / 1e6, 5),
        "sustained crossover of 320 queries",
        cross,
    )
