from trial import *
from collections import defaultdict
import statistics as st

d = defaultdict(dict)
for s, n, a, c, l, p, g, tab in map(json.loads, gzip.open(sys.argv[1] + ".gz")):
    c = Counter(c)
    c["exact"] = set(g) == set(world(s, horizon=1)[2]) if n == "base" else 0
    c["early"] = sum(len(x[0]) for x in l[:16]) / 16
    c["late"] = sum(len(x[0]) for x in l[-16:]) / 16
    d[n, a][s] = c
fields = "solved attempts calls cert transfer warm wcalls first edges compiled reuse proposals splits exact bytes working early late setup run learn save cpu price".split()
print("world arm", *fields)
for k, v in sorted(d.items()):
    print(*k, *[round(st.mean(c[f] for c in v.values()), 4) for f in fields])


def ci(n, a, b, f):
    x = [100 * (1 - c[f] / d[n, b][s][f]) for s, c in d[n, a].items() if d[n, b][s][f]]
    rng = random.Random(97)
    z = sorted(sum(rng.choices(x, k=len(x))) / len(x) for _ in range(5000))
    print(n, a, b, f, *[round(v, 3) for v in (st.mean(x), z[125], z[4874])])


for b in (
    "index",
    "sparse",
    "library",
    "frequency",
    "cse",
    "drop",
    "flush",
    "reset",
    "raw",
    "decoy",
    "irrelevant",
):
    ci("base", "pressure", b, "price")
for b in ("index", "flush", "reset", "drop", "sparse"):
    ci("base", "pressure", b, "wcalls")
for n in (
    "novel",
    "n512",
    "short",
    "noise",
    "change",
    "deep",
    "copies",
    "cap",
    "large",
):
    ci(n, "pressure", "index", "price")
ci("novel", "parts", "index", "wcalls")
