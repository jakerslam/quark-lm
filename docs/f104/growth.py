"""Sparse addresses, expansion, identity and reorganization."""

import pickle, random, json, time
from collections import Counter

clock = time.process_time_ns


def addr(r, i, form):
    if form == "axis":
        return r, i % 8, i // 8
    if form == "pages":
        return r, i // 64, i % 64
    if form == "scalar":
        return r, i
    a = [r, i % 8, i // 8 % 8]
    i //= 64
    while i:
        a.append(i % 8)
        i //= 8
    return tuple(a)


def vector(p, q):
    return (q[0],) + tuple(
        q[i] - (p[i] if i < len(p) else 0) if i < len(q) else -p[i]
        for i in range(1, max(len(p), len(q)))
    )


def resolve(p, v):
    a = [v[0]] + [
        (p[i] if i < len(p) else 0) + (v[i] if i < len(v) else 0)
        for i in range(1, max(len(p), len(v)))
    ]
    while len(a) > 3 and not a[-1]:
        a.pop()
    return tuple(a)


def simulate(seed, n, form, policy):
    rng = random.Random(seed)
    labels = rng.choices(range(16), weights=range(1, 17), k=n)
    edges = [(rng.randrange(i), rng.randrange(i)) if i else () for i in range(n)]
    # Fixed payload identities. Half of final layer retired. No dangling parents.
    dead = set(range(n // 2, n, 2))
    edges = [tuple(v - (v in dead) for v in e) for e in edges]
    assert not any(v in dead for e in edges for v in e)
    new = [(a + 1) % 16 if i % 5 == 0 else a for i, a in enumerate(labels)]
    t = clock()
    pos = {}
    occ = {}
    counts = Counter()
    for i, r in enumerate(labels):
        p = addr(r, counts[r], form)
        counts[r] += 1
        assert p not in occ
        pos[i] = p
        occ[p] = i
    adj = {p: tuple(vector(p, pos[j]) for j in edges[i]) for i, p in pos.items()}
    build = clock() - t
    t = clock()
    for i in dead:
        p = pos.pop(i)
        del occ[p]
        del adj[p]
    retire = clock() - t
    t = clock()
    move = []
    secondary = None
    if policy == "view":
        secondary = {i: new[i] for i in pos}
    if policy in ("selective", "rebuild"):
        move = [i for i, p in pos.items() if p[0] != new[i] or policy == "rebuild"]
    identify = clock() - t
    t = clock()
    # Rebuild publishes a new epoch; old references cannot be used unversioned.
    if policy == "rebuild":
        counts.clear()
    touched = 0
    if move:
        old = pos.copy()
        for i in move:
            r = new[i]
            pos[i] = addr(r, counts[r], form)
            counts[r] += 1
        occ = {p: i for i, p in pos.items()}
        nextadj = {}
        for i, p in pos.items():
            if p != old[i] or any(pos[j] != old[j] for j in edges[i]):
                touched += len(edges[i])
                nextadj[p] = tuple(vector(p, pos[j]) for j in edges[i])
            else:
                nextadj[p] = adj[old[i]]
        adj = nextadj
    rewrite = clock() - t
    t = clock()
    for i, p in pos.items():
        assert tuple(occ[resolve(p, v)] for v in adj[p]) == edges[i]
    verify = clock() - t
    t = clock()
    wrong = sum((secondary[i] if secondary else p[0]) != new[i] for i, p in pos.items())
    snapshot = len(pickle.dumps((pos, adj, counts, secondary)))
    save = clock() - t
    print(
        json.dumps(
            dict(
                seed=seed,
                n=n,
                form=form,
                policy=policy,
                maxdims=max(len(k) - 1 for k in occ),
                dead=len(dead),
                stale=wrong,
                moved=len(move),
                rewritten=touched,
                holes=sum(counts.values()) - len(pos),
                snapshot=snapshot,
                build=build,
                retire=retire,
                identify=identify,
                rewrite=rewrite,
                verify=verify,
                save=save,
                life=build + retire + identify + rewrite + verify + save,
            )
        )
    )


if __name__ == "__main__":
    for seed in range(4):
        for form in ("scalar", "axis", "pages", "dims"):
            for policy in ("immutable", "view", "selective", "rebuild"):
                simulate(seed, 10000, form, policy)
