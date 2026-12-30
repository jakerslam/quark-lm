"""Post-lock streaming synthesis with counterexamples, no shortlist tracking."""

from trial import *


def solve(raw, tasks, d):
    t = clock()
    auth, m = acquire(raw)
    attempts = ops = probes = 0
    for target in tasks:
        read = oracle(target)
        known = {}
        ok = False
        for k in range(1, d + 1):
            for p in it.product(range(len(m)), repeat=k):
                attempts += 1
                for x in range(16):
                    ops += k
                    if x not in known:
                        known[x] = read(x)
                        probes += 1
                    if execute(p, m, x) != known[x]:
                        break
                else:
                    ok = True
                    break
            if ok:
                break
        assert ok == (len(set(target)) == 16)
    size = len(pickle.dumps((auth, m)))
    return attempts, ops, probes, (clock() - t) / 1e6, size


if __name__ == "__main__":
    import statistics as st

    for d in (3, 4, 5):
        print(
            d,
            *map(
                st.mean,
                zip(
                    *(solve(*fixture(s, d=d), d) for s in json.load(open("seeds.json")))
                ),
            ),
        )
