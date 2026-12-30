"""Post-observation follow-up. Can one damaged rule leave a smaller symmetry?
No claim of confirmatory replication. Inputs are independently permuted point IDs."""

from translation import *
from doors import F
import math


def fixture(seed, kind, n=128):
    r = random.Random(seed)
    order = r.sample(range(n), n)

    def synth(p):
        f = [0] * n
        for x, i in enumerate(order):
            f[i] = order[p[x]]
        return tuple(f)

    cycle = synth([(i + 1) % n for i in range(n)])
    ops = []
    for k in range(8):
        block = 1 if k != 7 or kind == "intact" else 8
        perm = r.sample(range(block), block)
        jump = [r.randrange(n // block) for i in perm]
        a = [
            (perm[x % block] + block * (x // block + jump[x % block])) % n
            for x in range(n)
        ]
        if k == 7 and kind == "broken":
            a[0], a[1] = a[1], a[0]
        if kind == "noise":
            a = r.sample(range(n), n)
        if kind == "shards":
            a = [(x + 2 * k + 2) % n for x in range(n)]
        ops.append(synth(a))
    if kind == "historical":
        return [tuple(f) for f in F]
    ops.append(cycle)
    r.shuffle(ops)
    return ops


def axes(ops):
    for f in ops:
        x = 0
        ids = []
        seen = set()
        while x not in seen:
            ids.append(x)
            seen.add(x)
            x = f[x]
        if len(ids) == len(f):
            yield ids


def period(ids, loc, f, method):
    n = len(ids)
    if method == "offset":
        a = [(loc[f[v]] - i) % n for i, v in enumerate(ids)]
        return next(p for p in range(1, n + 1) if n % p == 0 and a[p:] == a[:-p])
    # Commutation with a power of a full orbit.
    for p in range(1, n + 1):
        if n % p:
            continue
        rot = {v: ids[(j + p) % n] for j, v in enumerate(ids)}
        if all(f[rot[v]] == rot[f[v]] for v in ids):
            return p


def discover(m, mode):
    n = len(m[0])
    best = (n, list(range(n)), [])
    if mode not in ("memo", "bfs"):
        for ids in axes(m):
            loc = {v: i for i, v in enumerate(ids)}
            certs = [period(ids, loc, f, mode) for f in m]
            p = math.lcm(*certs)
            if p < best[0]:
                best = (p, ids, certs)
            if p == 1:
                break
    return best


def run(seed, kind, mode, horizon):
    m = fixture(seed, kind)
    n = len(m[0])
    rng = random.Random(seed + 800)
    queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(horizon)]
    t = clock()
    p, ids, certs = discover(m, mode)
    loc = {v: i for i, v in enumerate(ids)}
    build = clock() - t
    t = clock()
    cache = {}
    outs = []
    seen = 0
    expanded = 0
    routes = 0
    for x, y in queries:
        offset = (loc[x] // p) * p
        source = ids[loc[x] - offset]
        target = ids[(loc[y] - offset) % n]
        if source not in cache:
            cache[source] = paths(m, source, 6)
            expanded += 1
            seen += len(cache[source])
        path = cache[source].get(target)
        if path is not None:
            v = x
            for a in path:
                v = m[a][v]
            assert v == y
            routes += len(path)
        outs.append(path)
        if mode == "bfs":
            cache.clear()
    solve = clock() - t
    t = clock()
    size = len(pickle.dumps((m, cache, ids, loc, p, certs)))
    save = clock() - t
    return dict(
        seed=seed,
        kind=kind,
        mode=mode,
        horizon=horizon,
        p=p,
        build=build,
        solve=solve,
        save=save,
        life=build + solve + save,
        size=size,
        expanded=expanded,
        seen=seen,
        routes=routes,
    ), outs


def revise(seed, kind):
    m = fixture(seed, kind)
    n = 128
    p, ids, certs = discover(m, "offset")
    if p == n:
        return
    loc = {v: i for i, v in enumerate(ids)}
    new = [*m]
    j = seed % len(m)
    f = list(new[j])
    f[0], f[1] = f[1], f[0]
    new[j] = tuple(f)
    t = clock()
    changed = certs[:]
    changed[j] = period(ids, loc, new[j], "offset")
    q = math.lcm(*changed)
    local = clock() - t
    t = clock()
    assert changed == [period(ids, loc, g, "offset") for g in new]
    alltime = clock() - t
    stale = sum(paths(m, x, 6) != paths(new, x, 6) for x in range(n))
    return (seed, kind, p, q, local, alltime, stale)


if __name__ == "__main__":
    with open("revision.jsonl", "w") as f:
        for s in range(20, 32):
            for kind in ("intact", "periodic", "broken", "noise", "historical"):
                for h in (8, 256):
                    for mode in ("memo", "offset", "commute", "bfs"):
                        row, out = run(s, kind, mode, h)
                        if mode == "memo":
                            ref = out
                        else:
                            assert ref == out
                        print(json.dumps(row))
                if kind in ("intact", "periodic"):
                    print(json.dumps(revise(s, kind)), file=f)
