"""Learn a local frame from one observed successor; test an unseen operator.
The training graph is never generated from the learned labels."""

import random, time, json, pickle
from collections import Counter

clock = time.process_time_ns


def environment(seed, kind, n):
    r = random.Random(seed)
    perm = r.sample(range(n), n)

    def rotation(k):
        f = [0] * n
        for j, x in enumerate(perm):
            f[x] = perm[(j + k) % n]
        return tuple(f)

    backbone = rotation(1)
    ops = [rotation(k) for k in r.sample(range(2, n, 2), 8)]
    if kind == "random":
        ops = [tuple(r.sample(range(n), n)) for _ in ops]
    if kind == "defect":
        for j, f in enumerate(ops):
            a, b = r.sample(range(n), 2)
            p = list(f)
            p[a], p[b] = p[b], p[a]
            ops[j] = tuple(p)
    return backbone, ops


def frame(S):
    ids = []
    x = 0
    for _ in S:
        ids.append(x)
        x = S[x]
    assert x == 0 and len(set(ids)) == len(S)
    return ids


def paths(m, x, d):
    seen = {x: ()}
    front = [x]
    for _ in range(d):
        nxt = []
        for v in front:
            for j, f in enumerate(m):
                z = f[v]
                if z not in seen:
                    seen[z] = seen[v] + (j,)
                    nxt.append(z)
        front = nxt
    return seen


def trial(seed, kind, mode, n=128, d=8):
    S, m = environment(seed, kind, n)
    r = random.Random(seed + 10)
    samples = [r.sample(range(n), 8) for _ in m]
    tests = [(r.randrange(n), r.randrange(n)) for _ in range(128)]
    # Identical data across arms; reference outside price
    actual = {x: paths(m, x, d) for x in set(x for x, y in tests)}
    start = clock()
    if mode == "randomized":
        ids = r.sample(range(n), n)
    elif mode == "sequential":
        ids = list(range(n))
    else:
        ids = frame(S)
    loc = {x: i for i, x in enumerate(ids)}
    placement = clock() - start
    t = clock()
    correct = 0
    proposed = 0
    payload = []
    shifts = []
    repairs = 0
    trace = []
    for j, (f, sample) in enumerate(zip(m, samples)):

        def delta(x):
            return (loc[f[x]] - loc[x]) % n

        shift = Counter(delta(x) for x in sample).most_common(1)[0][0]
        # Structural analogue: follow the same number of successor links from an observed pair.
        exceptions = {}
        for x in range(n):
            pred = ids[(loc[x] + shift) % n]
            if x not in sample:
                correct += pred == f[x]
                proposed += 1
                if j == 7 and len(trace) < 8:
                    trace.append((x, pred, f[x]))
            if pred != f[x]:
                exceptions[x] = f[x]
        repairs += len(exceptions)
        payload.append(
            (shift, exceptions)
            if len(pickle.dumps((shift, exceptions))) < len(pickle.dumps(f))
            else f
        )
        if not exceptions:
            shifts.append(shift)
    learn = clock() - t
    t = clock()
    verified = len(shifts) == len(m)
    # Region-only quotient from connected components of the undirected transition relation.
    comp = list(range(n))
    if mode == "regions":
        for f in m:
            for i, k in enumerate(f):
                if comp[i] != comp[k]:
                    old = comp[k]
                    new = comp[i]
                    comp = [new if a == old else a for a in comp]
    path_index = None
    if mode in ("spatial", "structural", "randomized", "sequential") and verified:
        path_index = paths(m, ids[0], d)
        path_index = {loc[z]: p for z, p in path_index.items()}
    build = clock() - t
    t = clock()
    cache = {}
    solved = pruned = expansions = 0
    for x, y in tests:
        if path_index is not None:
            witness = path_index.get((loc[y] - loc[x]) % n)
            pruned += witness is None
        elif mode == "regions" and comp[x] != comp[y]:
            witness = None
            pruned += 1
        else:
            if x not in cache:
                cache[x] = paths(m, x, d)
                expansions += 1
            witness = cache[x].get(y)
        assert (witness is not None) == (y in actual[x])
        if witness is not None:
            v = x
            for j in witness:
                v = m[j][v]
            assert v == y
            solved += 1
    query = clock() - t
    # Compare packet lengths. Input graph always retained for certification.
    t = clock()
    compressed = len(pickle.dumps((S, payload, ids, loc)))
    raw = len(pickle.dumps((S, m)))
    size = len(
        pickle.dumps(
            (
                S,
                m,
                path_index,
                cache,
                comp if mode == "regions" else None,
                (ids, loc) if path_index else None,
            )
        )
    )
    save = clock() - t
    return dict(
        seed=seed,
        kind=kind,
        mode=mode,
        n=n,
        correct=correct,
        proposed=proposed,
        exact=len(shifts),
        repairs=repairs,
        pruned=pruned,
        solved=solved,
        sources=expansions + int(path_index != None),
        placement=placement,
        learn=learn,
        build=build,
        query=query,
        save=save,
        life=placement + learn + build + query + save,
        compressed=compressed,
        raw=raw,
        size=size,
        trace=trace,
    )


if __name__ == "__main__":
    for s in range(12):
        for k in ("cycle", "defect", "random"):
            for a in (
                "spatial",
                "structural",
                "randomized",
                "sequential",
                "regions",
                "memo",
            ):
                print(json.dumps(trial(s, k, a)))
