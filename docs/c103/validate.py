from trial import *


def preflight():
    for m in [[bytes([0, 0, 1]), bytes([1, 2, 0])], [bytes([0, 1]), bytes([1, 0])]]:
        D = len(m[0])
        v = Masks(m, 4)
        for k in range(1, 5):
            for x in range(D):
                for y in range(D):
                    truth = 0
                    for i, p in enumerate(it.product(range(len(m)), repeat=k)):
                        if execute(p, m, x) == y:
                            truth |= 1 << i
                    assert v.mask(k, x, y) == truth
        a = v.restrict(v.initial, 0, 0)
        assert not any(v.restrict(a, 0, 1))
    for d in [1, 2, 3]:
        raw, tasks = fixture(44, 6, d)
        for f in tasks:
            A = Enumerated(raw, d)
            B = Masks(raw, d)
            J = Join(raw, d)
            assert (
                query(A, oracle(f), A.ordering(), "enum")[:3]
                == query(B, oracle(f), B.ordering(), "active")[:3]
            )
            assert (
                query(B, oracle(f), B.ordering(), "warm")[:3]
                == query(J, oracle(f), J.ordering(), "join")[:3]
            )


def audit(name):
    seen = {}
    n = 0
    keys = set()
    parents = {}
    for s, d, a, r in map(json.loads, gzip.open(name + ".gz")):
        assert (s, d, a) not in keys
        keys.add((s, d, a))
        if a in ("warm", "delete"):
            ps = [[(x, y) for x, y, w in l[-1]] for l in r["logs"]]
            assert parents.setdefault((s, d), ps) == ps
        raw, tasks = fixture(s, d=d)
        key = (
            s,
            d,
            "bulk"
            if a == "bulk"
            else "adaptive"
            if a in ("enum", "active")
            else "fixed"
            if a == "fixed"
            else "static",
        )
        records = []
        assert len(r["logs"]) == 8
        for f, (_, _, _, tr, w, first, *tail) in zip(tasks, r["logs"]):
            assert len(set(x for x, y, c in tr)) == len(tr)
            assert all(f[x] == y for x, y, c in tr)
            if w:
                assert (
                    len(tr) == 16
                    and 1 <= len(w) <= d
                    and all(execute(w, raw, x) == f[x] for x in range(16))
                )
            else:
                assert tr[-1][-1] == 0
            assert bool(w) == (len(set(f)) == 16)
            records.append((tr, w, first))
            n += 1
        assert seen.setdefault(key, records) == records
    for (s, d, a), rs in seen.items():
        if a == "bulk":
            assert [(t[-1][-1], w) for t, w, _ in rs] == [
                (t[-1][-1], w) for t, w, _ in seen[s, d, "static"]
            ]
    seeds = [5] if name.startswith("dev") else json.load(open("seeds.json"))
    assert keys == {
        (s, d, a)
        for s in seeds
        for d in range(3, 8)
        for a in (
            ["warm", "join", "flat", "bulk", "fixed", "delete", "cold"]
            + ([] if d > 5 else ["enum", "active", "sham", "unrelated"])
        )
    }
    print(n, "queries checked")


if __name__ == "__main__":
    preflight()
    audit(sys.argv[1])
