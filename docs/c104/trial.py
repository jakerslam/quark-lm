import study as m
from study import *


def checkdata(data, family):
    graphs, phases = data
    assert not (set(phases[0]) & set(phases[1]))
    for G in graphs:
        if family != "partial":
            assert all(tree(G, 0))
        if len(G) <= 32:
            pairs = list(itertools.product(range(len(G)), repeat=2))
            lengths = oracle(G, pairs)
            _, maps, _ = discover(G, "auto")
            for h in maps.values():
                assert all(
                    lengths[x * len(G) + y] == lengths[h[x] * len(G) + h[y]]
                    for x, y in pairs
                )
            back = [
                [(a, i) for i, row in enumerate(G) for a, w in enumerate(row) if w == v]
                for v in range(len(G))
            ]
            for (x, y), cost in zip(pairs, lengths):
                path = meet(G, back, x, y) if x != y else []
                assert (len(path) if path is not None else -1) == cost
        if family in ("partial", "noise"):
            for f in zip(*G):
                v = 0
                visited = set()
                while v >= 0 and v not in visited:
                    visited.add(v)
                    v = f[v]
                assert v != 0 or len(visited) < len(G)
        if family == "noise":
            assert any(sum(y < 0 for y in f) == 1 for f in zip(*G))


def oracle(G, tasks):
    # Independently relax all reachable labels by layers.
    from collections import deque

    dd = {}
    for x, y in tasks:
        if x in dd:
            continue
        vals = {x: 0}
        q = deque([x])
        while q:
            z = q.popleft()
            for w in G[z]:
                if w != -1 and w not in vals:
                    vals[w] = vals[z] + 1
                    q.append(w)
        dd[x] = vals
    return [dd[x].get(y, -1) for x, y in tasks]


def one(seed, family, n, passes):
    data = fixture(seed, family, n)
    checkdata(data, family)
    goals = data[1]
    expected = [oracle(data[0][int(k == 2)], p) for k, p in enumerate(goals)]
    results = {a: [] for a in arms}
    ref = None
    rng = random.Random(seed)
    order = arms.copy()
    rng.shuffle(order)
    for j in range(passes):
        for a in order[j:] + order[:j]:
            r, e, c = run(data, a, seed)
            if ref is None:
                ref = e
                assert [
                    [len(w) if w != None else -1 for w in phase] for phase in e
                ] == expected
            assert ref == e
            results[a].append([r, c])
    return dict(seed=seed, family=family, n=n, results=results, paths=ref)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2, 256 * 1024**2))
    dev = sys.argv[1].startswith("dev")
    seeds = list(range(4)) if dev else json.load(open("seeds.json"))
    with gzip.open(sys.argv[1] + ".gz", "xt") as f:
        for j, s in enumerate(seeds):
            family = ["native", "exact", "partial", "noise"][j % 4]
            n = (
                16
                if family == "native"
                else (512 if dev else [32, 128, 512][(j // 4) % 3])
            )
            row = one(s, family, n, 1 if dev else 5)
            print(json.dumps(row), file=f, flush=True)
            print(
                j,
                family,
                n,
                *(round(r[0][0]["cpu"] / 1e6, 2) for r in row["results"].values()),
                flush=True,
            )
