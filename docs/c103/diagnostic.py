"""Separate diagnostic. No milestone credit."""

from trial import *


def memory():
    for d in (3, 4, 5, 6, 7):
        raw, tasks = fixture(5, d=d)
        for a in ("warm", "bulk"):
            tracemalloc.start()
            r = run(raw, tasks, d, a)
            print("peak", d, a, tracemalloc.get_traced_memory()[1], flush=True)
            tracemalloc.stop()


def stress():
    for D, n, d in [(16, 4, 6), (32, 4, 6), (64, 4, 6), (32, 8, 5), (32, 16, 4)]:
        for family in ("random", "shared", "identity"):
            r = random.Random(44)
            m = [bytes(r.randrange(D) for _ in range(D)) for _ in range(n)]
            if family == "shared":
                m = [
                    bytes(f[x] if x % 4 == 0 else m[0][x] for x in range(D)) for f in m
                ]
            if family == "identity":
                m = [bytes(range(D))] * n
            p = r.choices(range(n), k=d)
            target = bytes(execute(p, m, x) for x in range(D))
            t = clock()
            v = Masks(m, d)
            trace, w, one, *_ = query(v, oracle(target), v.ordering(), "warm")
            ms = (clock() - t) / 1e6
            assert w and all(execute(w, m, x) == target[x] for x in range(D))
            print(
                "diagnostic",
                D,
                n,
                d,
                family,
                trace[1][2],
                trace[-1][2],
                v.work,
                round(ms, 3),
            )


if __name__ == "__main__":
    stress()
    memory()
