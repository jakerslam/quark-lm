import random, json, gzip, statistics as st
from collections import defaultdict
from study import arms

data = list(map(json.loads, gzip.open("locked.gz")))
assert [r["seed"] for r in data] == json.load(open("seeds.json")) and len(data) == 48


def med(row, a, f):
    return st.median(f(r) for r, t in row["results"][a])


def cpu(row, a):
    return med(row, a, lambda r: r["cpu"])


def saving(row, a, b):
    return 100 * (1 - cpu(row, a) / cpu(row, b))


fam = ["native", "exact", "partial", "noise"]


def interval(a, b, groups):
    vals = [[saving(row, a, b) for row in data if row["family"] == g] for g in groups]
    rng = random.Random(104)
    z = sorted(
        sum(sum(rng.choices(x, k=12)) for x in vals) / (12 * len(groups))
        for _ in range(10000)
    )
    return [round(i, 3) for i in (st.mean(map(st.mean, vals)), z[250], z[9749])]


print("invest vs arm, full, non-exact")
for a in arms:
    print(
        a,
        interval("invest", a, fam),
        interval("invest", a, ["native", "partial", "noise"]),
    )
print(
    "noise premium median",
    -st.median(
        saving(row, "invest", "memo") for row in data if row["family"] == "noise"
    ),
)
print(
    "arm family mean CPU, wall, prefix, p95, max snapshot, phase CPU, starts, attempts accepted, failed, read setup proof search verify revision save"
)
for a in arms:
    for g in fam:
        rows = []
        for item in data:
            if item["family"] != g:
                continue
            vals = [
                [r[k] / 1e6 for k in ("cpu", "wall", "prefix", "p95")]
                + [r["peak"]]
                + [p["cpu"] / 1e6 for p in r["stats"]]
                + [
                    sum(p[k] for p in r["stats"])
                    / (1 if k in ["starts", "accepted", "failed"] else 1e6)
                    for k in [
                        "starts",
                        "accepted",
                        "failed",
                        "read",
                        "setup",
                        "proof",
                        "search",
                        "verify",
                        "revision",
                        "save",
                    ]
                ]
                for r, t in item["results"][a]
            ]
            rows.append(list(map(st.median, zip(*vals))))
        print(a, g, *[round(st.mean(x), 4) for x in zip(*rows)])
for row in data:

    def curves(a):
        return list(map(st.median, zip(*(t for r, t in row["results"][a])))) + [
            cpu(row, a)
        ]

    diff = [x - y for x, y in zip(curves("invest"), curves("memo"))]
    print(
        "break-even",
        row["seed"],
        row["family"],
        row["n"],
        1 + max([0] + [j + 1 for j, v in enumerate(diff) if v >= 0]),
        len(diff),
    )
print(
    "negative answers", sum(w is None for row in data for p in row["paths"] for w in p)
)
