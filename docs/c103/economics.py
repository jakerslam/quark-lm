from trial import *
from collections import defaultdict
import statistics as st

R = defaultdict(dict)
for s, d, a, r in map(json.loads, gzip.open("locked.gz")):
    R[d, a][s] = r


def horizon(row):
    cost = row["acq"] + row["setup"] + row["save"]
    for l in row["logs"]:
        cost += l[0] + 10000 * len(l[3])
        yield cost


for d in range(3, 8):
    for a in ("cold", "bulk", "flat"):
        cross = []
        for s, r in R[d, "warm"].items():
            gaps = [x - y for x, y in zip(horizon(r), horizon(R[d, a][s]))]
            cross.append(1 + max([0] + [i + 1 for i, v in enumerate(gaps) if v >= 0]))
        print(d, a, "sustained break even, 9 censored", cross)
for a in ("warm", "active", "fixed", "bulk", "enum", "cold", "delete", "flat"):
    rows = list(R[4, a].values())
    print(
        a,
        "total probes, misleading singletons, decoded hypotheses",
        sum(len(z[3]) for r in rows for z in r["logs"]),
        sum(z[5] != None and not z[4] for r in rows for z in r["logs"]),
        sum(z[5] != None or z[4] != None for r in rows for z in r["logs"]),
    )
s = next(iter(R[4, "warm"]))
for j, l in enumerate(R[4, "warm"][s]["logs"]):
    other = R[4, "delete"][s]["logs"][j]
    print("example", s, j, l[3][:3], l[4], l[-1], other[-1])
