"""Hidden witness among programs under one more unknown primitive.
The map learns test inputs. Every accepted program is verified on all inputs."""

from address import clock
from substrate import PRIM_FWD_TABLES as F
import json, random, pickle, sys, tracemalloc, time
from collections import Counter, defaultdict

D = bytes(range(16))
T = [bytes(f) + bytes(240) for f in F]
INV = [bytes(f.index(j) for j in D) + bytes(240) for f in F]


def evaluate(p):
    v = D
    for a in p:
        v = v.translate(T[a])
    return v


def programs(seed, n):
    r = random.Random(seed)
    return [
        bytes((i >> (3 * j)) & 7 for j in range(10))
        for i in r.sample(range(1 << 30), n)
    ]


def choose(bank, width):
    # Greedy empirical smallest number of colliding pairs, from constituent behaviors only
    sample = [evaluate(p) for p in bank[:256]]
    tests = []
    for _ in range(width):

        def cost(j):
            hist = Counter(bytes(f[k] for k in tests + [j]) for f in sample)
            return sum(v * v for v in hist.values())

        tests.append(min((j for j in D if j not in tests), key=cost))
    return tuple(tests)


def key(f, tests):
    return bytes(f[x] for x in tests)


def run(seed, n, mode, width=2, q=16):
    rng = random.Random(seed + 7)
    t0 = clock()
    bank = programs(seed, n)
    source = clock() - t0
    tasks = []
    for j in range(q):
        target = evaluate(rng.choice(bank)).translate(rng.choice(T))
        if j % 4 == 3:
            # Absent, bijective, odd swap; replay checks membership on small sets.
            target = target[:-2] + target[-2:][::-1]
        tasks.append(target)
    start = clock()
    tests = (
        tuple(range(width))
        if mode in ("natural", "eager", "lazy", "header", "memo")
        else choose(bank, width)
    )
    selected = clock() - start
    t = clock()
    index = defaultdict(list)
    pos = {}
    compiled = []

    if mode in (
        "memo",
        "header",
        "no-proof",
        "grid",
        "shuffle",
        "region",
        "post",
        "natural",
        "joint",
        "view",
    ):
        for i, p in enumerate(bank):
            v = evaluate(p)
            z = key(v, tests)
            if mode == "memo":
                index[v].append(i)
            elif mode == "header":
                compiled.append(z)
            elif mode == "joint":
                for j, b in enumerate(z):
                    index[j, b].append(i)
            elif mode in ("grid", "shuffle", "view", "no-proof"):
                # A learned region, next free slot. Directory of outgoing vectors from origin.
                c = tuple(z) + (len(index[z]),)
                pos[c] = i
                index[z].append(c)
            else:
                index[z].append(i)
    if mode == "shuffle":
        coords = list(pos)
        rng.shuffle(coords)
        it = iter(coords)
        old = pos
        pos = {}
        for z, cells in index.items():
            remade = []
            for c in cells:
                a = next(it)
                pos[a] = old[c]
                remade.append(a)
            index[z] = remade
        assert old.keys() == pos.keys()
    if mode == "joint":
        index = {k: set(v) for k, v in index.items()}
    if mode == "view":
        # Reorder inside blocks and repair each locator. Identity and adjacency order preserved.
        for z, cs in index.items():
            ids = [pos[c] for c in cs]
            slots = sorted(ids, key=bank.__getitem__)
            remap = {i: tuple(z) + (j,) for j, i in enumerate(slots)}
            for i, c in remap.items():
                pos[c] = i
            index[z] = [remap[i] for i in ids]
    setup = clock() - t
    stats = Counter()
    logs = []
    for goal in tasks:
        t = clock()
        out = []
        opened = 0
        tested = 0
        full = 0
        partial = 0
        headers = 0
        probes = 0
        pre = []
        for inv in INV:
            pre.append(goal.translate(inv))
        zs = [key(v, tests) for v in pre]
        mapt = clock() - t
        for b, z in enumerate(zs):
            if mode in ("eager", "lazy", "header"):
                ids = range(n)
            elif mode == "no-proof":
                ids = (c for group in index.values() for c in group)
            elif mode == "memo":
                ids = index.get(pre[b], ())
            elif mode == "joint":
                lists = sorted(
                    [index.get((j, v), set()) for j, v in enumerate(z)], key=len
                )
                probes += len(lists[0])
                ids = sorted(set.intersection(*lists))
            else:
                ids = index.get(z, ())
            for token in ids:
                opened += 1
                i = pos[token] if pos else token
                if mode == "header":
                    headers += 1
                    if compiled[i] != z:
                        continue
                tested += 1
                if mode == "lazy":
                    good = True
                    for x in tests:
                        v = x
                        partial += 1
                        for a in bank[i]:
                            v = F[a][v]
                        if v != pre[b][x]:
                            good = False
                            break
                    if not good:
                        continue
                full += 1
                v = evaluate(bank[i])
                if v.translate(T[b]) == goal:
                    out.append((b, i))
        ns = clock() - t
        stats.update(
            nav=opened,
            header=headers,
            probes=probes,
            payload=tested,
            full=full,
            partial=partial,
            solutions=len(out),
            map=mapt,
            query=ns,
        )
        logs.append((out, opened, tested, ns))
    t = clock()
    size = len(pickle.dumps((bank, tests, index, pos, compiled)))
    save = clock() - t
    return dict(
        seed=seed,
        n=n,
        mode=mode,
        width=width,
        q=q,
        tests=tests,
        source=source,
        selected=selected,
        setup=setup,
        save=save,
        size=size,
        life=source + selected + setup + save + stats["query"],
        **stats,
    ), logs


def experiment():
    for n in [100, 1000, 10000, 100000, 1000000]:
        for seed in range(4 if n <= 10000 else 1):
            modes = "post natural memo".split()
            if n <= 100000:
                modes += " grid shuffle region view joint".split()
            if n <= 10000:
                modes += " eager lazy header no-proof".split()
            rng = random.Random(seed)
            rng.shuffle(modes)
            res = None
            for a in modes:
                row, logs = run(seed, n, a, q=16 if n < 100000 else 4)
                check = [sorted(r[0]) for r in logs]
                if res is None:
                    res = check
                assert res == check
                if seed == 0 and n == 1000:
                    with open("traces.jsonl", "a") as f:
                        print(json.dumps((a, row["tests"], logs)), file=f)
                print(json.dumps(row), flush=True)
            if n == 10000:
                for width in (1, 3, 4):
                    row, logs = run(seed, n, "post", width)
                    assert [sorted(r[0]) for r in logs] == res
                    print(json.dumps(row), flush=True)


if __name__ == "__main__":
    experiment()
