"""Live map refinement. Adaptively ask for unknown outputs until exact or inconsistent."""

from doors import *


def trial(seed, mode, n=1000, shift=False):
    r = random.Random(seed + 4)
    t = clock()
    bank = programs(seed, n)
    maps = [evaluate(p) for p in bank]
    candidates = [(b, i) for b in range(8) for i in range(n)]

    def response(w, x):
        return F[w[0]][maps[w[1]][x]]

    def score(pool, x):
        return sum(v * v for v in Counter(response(w, x) for w in pool).values())

    index = defaultdict(set)
    for w in candidates:
        for x in D:
            index[x, response(w, x)].add(w)
    static = sorted(D, key=lambda x: score(candidates, x)) if mode == "global" else D
    setup = clock() - t
    tasks = [r.choice(candidates) for _ in range(16)]
    rows = []
    for j, w in enumerate(tasks):
        target = bytearray(maps[w[1]].translate(T[w[0]]))
        if j % 4 == 3:
            k = r.randrange(16) if shift else 15
            target[k] = target[(k + 1) % 16]
        t = clock()
        pool = set(candidates)
        unused = list(static)
        log = []
        sel = 0
        singleton = None
        while unused and pool:
            u = clock()
            x = (
                min(unused, key=lambda x: score(pool, x))
                if mode == "active"
                else unused[0]
            )
            sel += clock() - u
            unused.remove(x)
            pool.intersection_update(index[x, target[x]])
            log.append((x, target[x], len(pool)))
            if len(pool) == 1 and singleton is None:
                singleton = len(log)
        for b, i in pool:
            assert evaluate(bank[i]).translate(T[b]) == target
        ns = clock() - t
        assert (w in pool) == (j % 4 != 3)
        rows.append((log, ns, sel, singleton, sorted(pool)))
    t = clock()
    size = len(pickle.dumps((bank, maps, index, static)))
    save = clock() - t
    return dict(
        mode=mode,
        seed=seed,
        setup=setup,
        size=size,
        save=save,
        query=sum(l[1] for l in rows),
        select=sum(l[2] for l in rows),
        life=setup + save + sum(l[1] for l in rows),
        probes=sum(len(l[0]) for l in rows),
        short=sum(l[3] or 16 for l in rows if l[4]) / 12,
    ), rows


if __name__ == "__main__":
    with open("maps.jsonl" if len(sys.argv) == 1 else "maps-shift.jsonl", "w") as f:
        for s in range(4):
            for mode in ("fixed", "global", "active"):
                row, tr = trial(s, mode, shift=len(sys.argv) > 1)
                if mode == "fixed":
                    truth = [l[-1] for l in tr]
                assert [l[-1] for l in tr] == truth
                print(json.dumps(row))
                if not s:
                    print(json.dumps((mode, tr)), file=f)
