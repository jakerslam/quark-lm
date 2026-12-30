"""Post-lock diagnostics. Use logged candidate IDs, no re-ranking."""

from lab import *
import statistics as st
from collections import defaultdict

D = defaultdict(dict)
for s, n, a, c, l, p, g, tab in map(json.loads, gzip.open("locked.gz")):
    D[n, a][s] = (c, l, p)
seeds = json.load(open("seeds.json"))


def costs(row):
    c, l, p = row
    price = (c["setup"] + c["save"]) / 1e6
    out = []
    for ids, ok, calls, g, ns, cert in l:
        price += ns / 1e6 + 0.01 * len(ids) + 0.001 * calls
        out.append(price + 0.001 * cert)
    return out


for arm in ["sparse", "index", "library"]:
    stable = []
    for s in seeds:
        gaps = [
            b - a
            for a, b in zip(costs(D["base", "pressure"][s]), costs(D["base", arm][s]))
        ]
        stable.append(1 + max([0] + [i + 1 for i, x in enumerate(gaps) if x <= 0]))
    print("sustained break-even vs", arm, stable, "193 censored")
for n in ("base", "novel"):
    for a in ("pressure", "parts", "library"):
        stats = []
        for s in seeds:
            c, l, p = D[n, a][s]
            bank, stream, fields = world(s, kind=n)
            if n == "base":
                assert all(row[2] == 1 for row in l[128:]) if a != "parts" else True
                assert all(row[0] == b[0] for row, b in zip(l, D[n, "index"][s][1]))
            links = {tuple(q) for t, i, q, f in p}
            saved = Counter()
            for ids, ok, calls, *_ in l[128:]:
                assert ok
                work = 0
                for i in ids:
                    path = bank[i]
                    j = 0
                    while j < len(path):
                        k = max(
                            [1] + [len(q) for q in links if path[j : j + len(q)] == q]
                        )
                        saved["correct" if i == ids[-1] else "failed"] += k - 1
                        work += 1
                        j += k
                assert work == calls
            stats.append((saved["correct"], saved["failed"]))
        print(n, a, "correct,failed saved calls", list(map(st.mean, zip(*stats))))
for n in ("base", "novel"):
    for a in ("index", "library", "parts", "pressure"):
        print(
            n,
            a,
            "early/late price",
            *[
                round(st.mean(v), 3)
                for v in zip(
                    *[
                        (costs(r)[127], costs(r)[-1] - costs(r)[127])
                        for r in D[n, a].values()
                    ]
                )
            ],
        )
