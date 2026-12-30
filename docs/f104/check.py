"""Recheck saved records plus an independent scalar path oracle."""

import json
from periods import fixture, discover
from doors import programs, run
from substrate import PRIMS
from collections import deque


def rows(name):
    return list(map(json.loads, open(name + ".jsonl")))


for name, n in [
    ("address", 165),
    ("growth", 64),
    ("doors", 167),
    ("threads", 248),
    ("translation", 216),
    ("periods", 480),
    ("placement", 20),
]:
    assert len(rows(name)) == n


def signatures(name):
    return {
        (v["seed"], v["n"], v["mode"], v["width"]): (
            v["solutions"],
            v["nav"],
            v["payload"],
        )
        for v in rows(name)
    }


assert signatures("pilot") == signatures("doors")
print("pilot and revised panel counters identical")
for row in rows("threads"):
    if row["mode"] != "beam":
        assert row["solved"] == row["possible"]
    if row["mode"] != "best":
        assert row["slots"] <= row["cap"]
for r in rows("growth"):
    if r["policy"] != "immutable":
        assert r["stale"] == 0
for r in rows("periods"):
    if r["mode"] == "offset":
        assert (
            r["p"]
            == dict(intact=1, periodic=8, broken=128, noise=128, historical=16)[
                r["kind"]
            ]
        )
print("thread caps, revision and periods verified")
# Compare all-pairs shortest distances to normalized-source reuse.
count = 0
for k in ("intact", "periodic", "broken", "noise", "historical"):
    m = fixture(211, k)
    p, ids, _ = discover(m, "offset")
    loc = {v: i for i, v in enumerate(ids)}

    def distances(x):
        q = deque([x])
        d = {x: 0}
        while q:
            x = q.popleft()
            for f in m:
                if f[x] not in d:
                    d[f[x]] = d[x] + 1
                    q.append(f[x])
        return d

    ds = [distances(i) for i in range(len(ids))]
    for x in ids:
        for y in ids:
            shift = loc[x] // p * p
            assert ds[x].get(y) == ds[ids[loc[x] - shift]].get(ids[loc[y] - shift])
            count += 1
print(count, "distance comparisons on additional seed")
# Explicit scalar labels against changed shuffle and grid
import random

n = 195
s = 123
bank = programs(s, n)
rng = random.Random(s + 7)


def scalar(p, x):
    for j in p:
        x = PRIMS[j](x)
    return x


maps = [tuple(scalar(p, x) for x in range(16)) for p in bank]
pairs = {}
for i, f in enumerate(maps):
    for j, op in enumerate(PRIMS):
        pairs.setdefault(tuple(map(op, f)), []).append((j, i))
expected = []
for t in range(16):
    f = maps[rng.randrange(n)]
    v = list(map(rng.choice(PRIMS), f))
    if t % 4 == 3:
        v[-1], v[-2] = v[-2], v[-1]
    expected.append(sorted(pairs.get(tuple(v), [])))
for mode in ("shuffle", "grid", "post", "memo", "view", "joint", "no-proof"):
    assert [sorted(log[0]) for log in run(s, n, mode)[1]] == expected
print("112 new scalar comparisons passed")
