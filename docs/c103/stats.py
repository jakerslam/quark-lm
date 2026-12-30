from trial import *
import statistics as st
from collections import defaultdict

D = defaultdict(dict)
for s, d, a, r in map(json.loads, gzip.open(sys.argv[1] + ".gz")):
    l = r["logs"]
    pos = [row for row in l if row[4]]
    probes = sum(len(z[3]) for z in l)
    N = sum(10**k for k in range(1, d + 1))
    D[d, a][s] = dict(
        cpu=r["cpu"] / 1e6,
        price=r["cpu"] / 1e6 + 0.01 * probes,
        high=r["cpu"] / 1e6 + probes,
        acquire=r["acq"] / 1e6,
        setup=r["setup"] / 1e6,
        save=r["save"] / 1e6,
        cold=l[0][0] / 1e6,
        warm=sum(z[0] for z in l[1:]) / 1e6,
        prop=sum(z[7] for z in l[1:]) / 1e6,
        selection=sum(z[6] for z in l) / 1e6,
        transitions=sum(z[1] for z in l[1:]),
        child=sum(w for z in l[1:] for x, y, w in z[-1]),
        new=sum(len(z[-1]) for z in l[1:]),
        bytes=r["size"],
        probes=probes,
        short=st.mean(z[5] or 16 for z in pos),
        false_single=sum(z[5] is not None and z[4] == None for z in l),
        eliminated=0
        if a == "bulk"
        else 100 * st.mean(1 - z[3][min(1, len(z[3]) - 1)][2] / N for z in l),
        witness=sum(z[4] != None or z[5] != None for z in l),
    )
print("depth arm", *next(iter(D[4, "warm"].values())))
for k, v in sorted(D.items()):
    print(*k, *[round(st.mean(a), 5) for a in zip(*(r.values() for r in v.values()))])


def compare(d, a, b, f):
    x = [100 * (1 - r[f] / D[d, b][s][f]) for s, r in D[d, a].items() if D[d, b][s][f]]
    if not x:
        return
    rng = random.Random(103)
    z = sorted(st.mean(rng.choices(x, k=len(x))) for _ in range(5000))
    print(
        d,
        a,
        b,
        f,
        len(x),
        sum(i > 0 for i in x),
        *[round(i, 3) for i in (st.mean(x), z[125], z[4874])],
    )


for d in range(3, 8):
    for b in ("join", "bulk", "flat", "cold", "delete"):
        compare(d, "warm", b, "price")
for b in ("cold", "delete", "sham", "unrelated"):
    for f in ("child", "transitions", "prop", "warm"):
        compare(4, "warm", b, f)
for b in ("fixed", "warm"):
    compare(4, "active", b, "short")
