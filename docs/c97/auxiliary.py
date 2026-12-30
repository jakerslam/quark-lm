"""Separate terminal credit and goal controls. No shared reward with primary."""

import itertools as it, random, time, pickle
from collections import Counter


def credit(seed, mode):
    r = random.Random(seed)
    paths = list(it.product(range(4), repeat=3))
    r.shuffle(paths)
    rng = random.Random(seed + 4)
    start = time.process_time_ns()
    scores = Counter()
    tab = {}
    bad = set()
    traces = []
    for t in range(96):
        if t in (32, 64):
            bad.clear()

        # Hidden conjunction, middle action irrelevant. Two acceptable endpoints.
        def verify(p):
            return p[0] == (seed + t // 32) % 4 and p[-1] in (
                (seed // 4) % 4,
                (seed // 4 + 1) % 4,
            )

        tested = []
        while len(tested) < 12:
            rem = [p for p in paths if p not in bad and p not in tested]
            if not rem:
                break
            if mode == "sample":
                p = rng.choice(rem)
            elif mode == "sparse":
                p = tab.get(0) if tab.get(0) in rem else rem[0]
            elif mode == "exclude":
                p = rem[0]
            else:
                p = max(rem, key=lambda q: sum(scores[j, a] for j, a in enumerate(q)))
            tested.append(p)
            ok = verify(p)
            if mode == "exclude" and not ok:
                bad.add(p)
            if mode in ("td", "trace"):
                for j, a in enumerate(p):
                    target = int(ok) if j == 2 else scores[j + 1, p[j + 1]]
                    delta = target - scores[j, a]
                    for k in range(j + 1):
                        scores[k, p[k]] += (
                            0.4 * delta * (0.6 if mode == "trace" else 0) ** (j - k)
                        )
            if ok:
                tab[0] = p
                if mode in ("uniform", "local", "intervene"):
                    for j, a in enumerate(p):
                        if mode == "intervene":
                            if len(tested) >= 12:
                                break
                            q = list(p)
                            q[j] = (a + 1) % 4
                            tested.append(tuple(q))
                            if verify(q):
                                continue
                        scores[j, a] += 1 if mode != "local" else 1 / (1 + scores[j, a])
                break
        traces.append((any(verify(p) for p in tested), tested))
    size = len(pickle.dumps((scores, bad, tab)))
    return (
        sum(v for v, t in traces),
        sum(len(t) for v, t in traces),
        (time.process_time_ns() - start) / 1e6,
        size,
        traces,
    )


def goals():
    # Unknown two-step programs on a four-node graph including many-to-one edges.
    edges = [(1, 2, 3, 0), (0, 0, 1, 1), (3, 2, 1, 0), (0, 1, 2, 3)]
    for constraints in [
        ((1, 2),),
        ((1, 2), (2, 3)),
        ((0, 0), (0, 1)),
        ((0, 1), (1, 1)),
    ]:
        for mode in ("forward", "backward", "meet"):
            t = time.process_time_ns()
            if mode == "forward":
                answers = {
                    (i, j)
                    for i, a in enumerate(edges)
                    for j, b in enumerate(edges)
                    if all(b[a[x]] == y for x, y in constraints)
                }
            else:
                pre = {
                    (j, y): {x for x in range(4) if b[x] == y}
                    for j, b in enumerate(edges)
                    for y in range(4)
                }
                if mode == "backward":
                    answers = {
                        (i, j)
                        for j in range(4)
                        for i, a in enumerate(edges)
                        if all(a[x] in pre[j, y] for x, y in constraints)
                    }
                else:
                    prefixes = {}
                    for i, a in enumerate(edges):
                        prefixes.setdefault(
                            tuple(a[x] for x, y in constraints), []
                        ).append(i)
                    answers = {
                        (i, j)
                        for j in range(4)
                        for mid in it.product(*(pre[j, y] for x, y in constraints))
                        for i in prefixes.get(mid, [])
                    }
            elapsed = time.process_time_ns() - t
            if mode == "forward":
                expected = answers
            assert answers == expected
            print(constraints, mode, sorted(answers), elapsed)
