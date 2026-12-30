"""Exact reuse for deterministic, labeled, partial transition systems."""

import json, random, sys, time, itertools, pickle, gzip, statistics as st, resource
from pathlib import Path

sys.path.insert(0, str(Path("../c98").resolve()))
from substrate import PRIM_FWD_TABLES

clock = time.process_time_ns
arms = (
    "memo bfs components auto conventional invest cyclic shuffle placebo bidir".split()
)


def fixture(seed, family, n):
    r = random.Random(seed)
    if family == "native":
        fs = [list(m) for m in PRIM_FWD_TABLES]
        for _ in range(3):
            a, b = r.sample(fs, 2)
            fs.append([a[b[x]] for x in range(n)])
    else:
        # A generator of two rings, and a second operation connecting them.
        fs = [[(i + 2) % n for i in range(n)], [i ^ 1 for i in range(n)]]
        if family == "exact":
            fs[0] = [(i + 1) % n for i in range(n)]
            fs += [[(x + k) % n for x in range(n)] for k in r.sample(range(2, n), 4)]
        else:
            w = 8
            for _ in range(4):
                z = [r.randrange(n) for j in range(w)]
                z[1] = z[0]
                z[2] = -1
                fs.append(
                    [
                        -1 if z[x % w] < 0 else (z[x % w] + x - x % w) % n
                        for x in range(n)
                    ]
                )
            if family == "noise":
                for i in range(2, 6):
                    fs[i] = [-1 if x == 0 else r.randrange(n) for x in range(n)]
            else:
                for f in fs[1:]:
                    for i in range(1, n, 2):
                        if f[i] >= 0 and f[i] % 2 == 0:
                            f[i] = -1
    # Hold out an additional composed operation and one guard change.
    while True:
        a, b = r.sample(fs, 2)
        new = [-1 if v < 0 else b[v] for v in a]
        if family != "native" or new not in fs:
            break
    if family != "native":
        new[0] = -1 if new[0] >= 0 else 0
    r.shuffle(fs)
    perm = r.sample(range(n), n)

    def relabel(f):
        g = [-1] * n
        for x, y in enumerate(f):
            g[perm[x]] = perm[y] if y >= 0 else -1
        return g

    old = list(zip(*map(relabel, fs)))
    edit = list(zip(*map(relabel, fs + [new])))
    pairs = [divmod(i, n) for i in r.sample(range(n * n), min(384, n * n))]
    return [old, edit], [pairs[:64], pairs[64:320], pairs[320:] or pairs[:64]]


def tree(G, x, goal=None):
    par = [None] * len(G)
    par[x] = (-1, -1)
    q = [x]
    for v in q:
        if v == goal:
            break
        for a, w in enumerate(G[v]):
            if w >= 0 and par[w] is None:
                par[w] = (v, a)
                q.append(w)
    return par


def discover(G, method):
    n = len(G)
    ids = list(range(n))
    # Partition by weak connectivity. Disconnected goals cannot share a path.
    if method == "components":
        from collections import defaultdict

        links = defaultdict(set)
        for i, row in enumerate(G):
            for v in row:
                if v >= 0:
                    links[i].add(v)
                    links[v].add(i)
        for i in range(n):
            if ids[i] != i:
                continue
            q = [i]
            for v in q:
                for j in links[v]:
                    if ids[j] != i:
                        ids[j] = i
                        q.append(j)
        return ids, {}, 0
    maps = {}
    attempts = 0
    if method == "cyclic":
        for f in zip(*G):
            path = []
            x = 0
            seen = set()
            while x >= 0 and x not in seen:
                path.append(x)
                seen.add(x)
                x = f[x]
            if x != 0 or len(path) < n:
                continue
            for k in range(1, n):
                if n % k:
                    continue
                attempts += 1
                h = dict(zip(path, path[k:] + path[:k]))
                h[-1] = -1
                if all(
                    h[w] == G[h[i]][a]
                    for i, row in enumerate(G)
                    for a, w in enumerate(row)
                ):
                    for j in (k,):
                        m = [0] * n
                        for v, u in zip(path, path[j:] + path[:j]):
                            m[v] = u
                        maps[path[j]] = m
                    break
            if maps:
                break
    elif method in ("auto", "conventional", "invest", "shuffle", "placebo"):
        # Each admissible image of state zero forces the remaining images.
        for b in range(1, n):
            attempts += 1
            h = {0: b, -1: -1}
            used = {b, -1}
            q = [0]
            valid = True
            for v in q:
                for x, y in zip(G[v], G[h[v]]):
                    if x in h:
                        if h[x] != y:
                            valid = False
                            break
                    elif y in used:
                        valid = False
                        break
                    else:
                        h[x] = y
                        used.add(y)
                        q.append(x)
                if not valid:
                    break
            if valid and len(q) == n:
                maps[b] = [h[i] for i in range(n)]
                break
    return ids, maps, attempts


def certify(G, maps):
    n = len(G)
    reps = list(range(n))
    transport = {}
    for h in maps.values():
        assert sorted(h) == list(range(n))
        for i, j in enumerate(h):
            assert all((-1 if v < 0 else h[v]) == w for v, w in zip(G[i], G[j]))
        seen = set()
        for i in range(n):
            if i in seen:
                continue
            ring = []
            v = i
            while v not in seen:
                seen.add(v)
                ring.append(v)
                v = h[v]
            for j, v in enumerate(ring):
                reps[v] = i
                transport[v] = (ring, j)
    return reps, transport


def translate(transport, x, y):
    if not transport:
        return y
    ring, j = transport[y]
    return ring[(j - transport[x][1]) % len(ring)]


def meet(G, back, x, y):
    # Layer-synchronous join. Stop at the first intersecting radius.
    left = {x: ()}
    right = {y: ()}
    u = [x]
    v = [y]
    while u and v:
        if len(u) <= len(v):
            new = []
            for i in u:
                for a, j in enumerate(G[i]):
                    if j >= 0 and j not in left:
                        left[j] = left[i] + (a,)
                        new.append(j)
            u = new
        else:
            new = []
            for j in v:
                for a, i in back[j]:
                    p = (a,) + right[j]
                    if i not in right:
                        right[i] = p
                        new.append(i)
                    elif len(p) == len(right[i]) and p < right[i]:
                        right[i] = p
            v = new
        match = left.keys() & right.keys()
        if match:
            return list(
                min((left[i] + right[i] for i in match), key=lambda t: (len(t), t))
            )
    return None


def run(data, mode, seed):
    graphs, phases = data
    t = clock()
    wall = time.perf_counter_ns()
    stats = []
    evidence = []
    probes = []
    lat = []
    total = []
    peak = 0
    cached = {}
    G = None
    for j, tasks in enumerate(phases):
        phase = clock()
        setup = proof = read = revision = 0
        if j != 1:
            u = clock()
            cached.clear()
            # The complete map is supplied to every method.
            G = [tuple(list(r)) for r in graphs[int(j == 2)]]
            n = len(G)
            addr = list(range(n))
            if mode == "shuffle":
                random.Random(seed + 13).shuffle(addr)
            inv = {a: i for i, a in enumerate(addr)}
            physical = (
                [tuple(addr[w] if w >= 0 else -1 for w in G[inv[i]]) for i in range(n)]
                if mode == "shuffle"
                else G
            )
            read = clock() - u
            u = clock()
            back = None
            if mode == "bidir":
                back = [[] for _ in G]
                for i, row in enumerate(G):
                    for a, z in enumerate(row):
                        if z >= 0:
                            back[z].append((a, i))
            gate = mode
            if mode == "invest":
                gate = "memo"
            comp, maps, attempts = discover(G, gate)
            if mode == "placebo":
                maps.pop(-99, None)
            setup = clock() - u
            u = clock()
            rep, transport = certify(G, maps)
            proof = clock() - u
        starts = 0
        out = []
        verify = 0
        search = 0
        for h, (x, y) in enumerate(tasks):
            s = clock()
            if mode == "invest" and h == 8 and j != 1 and starts >= 6:
                u = clock()
                comp, maps, attempts = discover(G, mode)
                setup += clock() - u
                u = clock()
                rep, transport = certify(G, maps)
                proof += clock() - u
                u = clock()
                cached = {k: v for k, v in cached.items() if rep[inv[k]] == inv[k]}
                revision += clock() - u
            u = clock()
            path = None
            if mode == "bidir":
                path = [] if x == y else meet(G, back, x, y)
                starts += 1
            elif comp[x] == comp[y] or mode != "components":
                v = addr[rep[x]]
                w = addr[translate(transport, x, y)]
                if v not in cached:
                    par = tree(physical, v, w if mode == "bfs" else None)
                    starts += 1
                    if mode != "bfs":
                        cached[v] = par
                else:
                    par = cached[v]
                if par[w] != None:
                    path = []
                    while w != v:
                        w, a = par[w]
                        path.append(a)
                    path.reverse()
            search += clock() - u
            u = clock()
            if path != None:
                p = x
                for a in path:
                    p = G[p][a]
                    assert p >= 0
                assert p == y
            verify += clock() - u
            out.append(path)
            lat.append(clock() - s)
            total.append(clock() - t)
        u = clock()
        size = len(
            pickle.dumps(
                (G, physical, addr, inv, comp, rep, transport, maps, cached, back)
            )
        )
        save = clock() - u
        peak = max(peak, size)
        cpu = clock() - phase
        assert size <= 256 * 1024**2 and cpu < 60e9
        stats.append(
            dict(
                read=read,
                setup=setup,
                proof=proof,
                revision=revision,
                save=save,
                verify=verify,
                search=search,
                cpu=cpu,
                starts=starts,
                bytes=size,
                failed=attempts - len(maps) if j != 1 else 0,
                accepted=len(maps) if j != 1 else 0,
            )
        )
        evidence.append(out)
    return (
        dict(
            cpu=clock() - t,
            wall=time.perf_counter_ns() - wall,
            peak=peak,
            p95=sorted(lat)[int(0.95 * len(lat))],
            prefix=total[7],
            stats=stats,
        ),
        evidence,
        total,
    )
