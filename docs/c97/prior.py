import json, statistics as st, random
from collections import defaultdict

D = defaultdict(dict)
for k, d, s, a, rows in map(json.loads, open("../f97b/flow.jsonl")):
    if (k, d) != (64, 32):
        continue
    rng = random.Random(s)
    law = {(j, c): rng.randrange(k) for j in range(d) for c in range(2)}
    for t, c, x, y, *r in rows:
        assert (c, x) == (rng.randrange(2), rng.randrange(257))
        if t == 48:
            law[0, 0] = (law[0, 0] + 1) % k
        m, b = 1, 0
        for j, i in enumerate(r[-1]):
            assert i == law[j, c]
            m, b = m * (i + 1) % 257, (b * (i + 1) + j + 1) % 257
        assert (m * x + b) % 257 == y
    D[s][a] = [sum(row[i] for row in rows) for i in (4, 7, 12)]
print(len(D), "pairs")
for i in range(3):
    ratios = [v["both"][i] / v["sparse"][i] for v in D.values()]
    print(i, st.median(ratios), min(ratios), max(ratios))
