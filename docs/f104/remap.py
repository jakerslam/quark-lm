"""Separate geometry as proof from geometry as storage. Arbitrary relabels."""

from periods import *
import statistics as st


def test(seed, kind, shuffle):
    m = fixture(seed, kind)
    n = len(m[0])
    r = random.Random(seed)
    queries = [(r.randrange(n), r.randrange(n)) for _ in range(256)]
    t = clock()
    p, ids, c = discover(m, "offset")
    addr = list(range(n))
    if shuffle:
        r.shuffle(addr)
    rev = {a: i for i, a in enumerate(addr)}
    vectors = [tuple((addr[f[rev[x]]] - x) % n for x in range(n)) for f in m]
    targets = [tuple((x + delta) % n for x, delta in enumerate(v)) for v in vectors]
    coord = [addr[i] for i in ids]
    loc = {a: i for i, a in enumerate(coord)}
    cache = {}
    out = []
    for a, b in queries:
        x = addr[a]
        y = addr[b]
        shift = loc[x] // p * p
        u = coord[loc[x] - shift]
        v = coord[(loc[y] - shift) % n]
        if u not in cache:
            cache[u] = paths(targets, u, 6)
        path = cache[u].get(v)
        if path != None:
            z = x
            for j in path:
                z = (z + vectors[j][z]) % n
            assert z == y
        out.append(path)
    size = len(pickle.dumps((vectors, addr, coord, p, cache)))
    return out, (len(cache), size, (clock() - t) / 1e6)


for kind in ("intact", "periodic", "broken"):
    for sh in (False, True):
        rows = []
        for s in range(20, 32):
            out, row = test(s, kind, sh)
            rows.append(row)
            if sh:
                assert out == test(s, kind, False)[0]
        print(kind, sh, *map(st.median, zip(*rows)))
