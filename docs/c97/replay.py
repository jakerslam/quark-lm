from trial import *


def replay(file):
    seen = set()
    prev = None
    for seed, name, arm, c, rows, proofs, g, tab in map(
        json.loads, gzip.open(file + ".gz")
    ):
        assert (seed, name, arm) not in seen
        seen.add((seed, name, arm))
        if prev != (seed, name):
            bank, stream, fields = world(seed, **cases[name])
            prev = seed, name
            signatures = {}
        assert len(rows) == len(stream)
        for (ids, ok, calls, guard, *rest), (x, goal) in zip(rows, stream):
            assert (
                len(ids)
                == len(set(ids))
                <= dict(cap=10, large=128).get(name, len(bank))
            )
            for j, i in enumerate(ids):
                if i not in signatures:
                    y = list(range(16))
                    for a in bank[i]:
                        y = [step(a, v) for v in y]
                    signatures[i] = tuple(y)
                assert (signatures[i] == goal) == (ok and j == len(ids) - 1)
        assert c["solved"] == sum(r[1] for r in rows)
        assert c["attempts"] == sum(len(r[0]) for r in rows)
        for t, i, q, n in proofs:
            assert rows[t][0][-1] == i and any(
                tuple(q) == bank[i][j : j + len(q)] for j in range(len(bank[i]))
            )
    print(len(seen), "rows checked")


if __name__ == "__main__":
    replay(sys.argv[1])
