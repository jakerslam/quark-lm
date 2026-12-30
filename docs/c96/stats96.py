import json, gzip, random, statistics as st, sys
from collections import defaultdict

D = defaultdict(dict)
for s, n, a, c, l in map(json.loads, gzip.open(sys.argv[1] + ".gz")):
    D[n, a][s] = defaultdict(int, c)


def avg(x):
    return round(st.mean(x), 4)


fields = "solved transfer attempts units activate depth first hits correct_hint bad recovery rejected revision bytes temp index_ns learn_ns verify_ns cpu price".split()
print("case arm", *fields)
for k, v in sorted(D.items()):
    print(*k, *[avg([c[f] for c in v.values()]) for f in fields])


def interval(n, a, f):
    x = [f(c, D[n, a][s]) for s, c in D[n, "loop"].items()]
    r = random.Random(96)
    z = sorted(sum(r.choices(x, k=len(x))) / len(x) for _ in range(5000))
    print(n, a, avg(x), round(z[125], 4), round(z[4874], 4))


for a in "once fixed blind noise cold memo scan refine planner".split():
    interval("main", a, lambda c, b: 100 * (c["solved"] - b["solved"]) / 96)
for a in "scan refine planner weighted memo".split():
    interval("main", a, lambda c, b: 100 * (1 - c["price"] / b["price"]))
for j in (1, 2, 3, 5):
    f = "new" + str(min(j + 1, 4))
    interval("chain", "delete" + str(j), lambda c, b: (b[f] or 97) - (c[f] or 97))
for n in ["main", "change", "dense", "small", "dense8", "flat"]:
    interval(n, "loop", lambda c, b: 100 * c["solved"] / 96)
    interval(n, "loop", lambda c, b: 100 * c["recovery"] / max(1, c["bad"]))
