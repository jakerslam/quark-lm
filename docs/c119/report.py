"""Recompute claims from the frozen raw trails."""

import json, gzip, statistics as st
from collections import Counter

rows = list(map(json.loads, gzip.open("raw.jsonl.gz", "rt")))
worlds = list(map(json.loads, open("worlds.jsonl")))
assert len(rows) == 6 * len(worlds) == 648
distinct = len({json.dumps(p, sort_keys=True) for f, s, p in worlds})
print(len(worlds), "requests", distinct, "distinct worlds", len(rows), "arm records")
status = Counter(r[3][0] for r in rows if r[2] == "baseline")
print("outcomes", status)
for f, n, m, r, metrics, dispatch, times, peak, witness in rows:
    if f in ("sparse", "dense", "mixed") and n in (16, 256, 1024, 16384, 64):
        print(
            f,
            n,
            m,
            "exp",
            sum(x["expanded"] for x in metrics),
            "gen",
            sum(x["generated"] for x in metrics),
            "cpu ms",
            round(st.median(sum(x[:2]) for x in times) / 1e6, 4),
            "wall",
            round(st.median(x[2] for x in times) / 1e6, 4),
            "derive",
            round(sum(x.get("derive_ns", 0) for x in metrics) / 1e6, 4),
            "peak KiB",
            None if peak is None else round(peak / 1024, 1),
            "witness",
            witness[:2],
            "unroll ms",
            round(witness[2] / 1e6, 4),
            "calls",
            dispatch,
        )
