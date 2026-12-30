"""Frozen follow-up. Only the evaluator and data source know the hidden laws."""

import json
from collections import Counter, deque
from random import Random
from time import process_time_ns as now

from domains import DX, jobs, robot
from models import ABC, fit, predict, words
from run import generate

SHORT = words(3)
LONG = words(6)


def short_rows(y):
    return {tuple(y[u + w] - y[u] for w in SHORT) for u in SHORT}


def machine_rows(y, probes):
    m = json.loads(json.dumps(fit("additive", y)))
    # One observed access path per control location.
    reps = {}
    for u in SHORT:
        s = 0
        for a in u:
            s = m["table"][s][int(a)][0]
        reps.setdefault(s, u)
    return {tuple(predict(m, u + w) - y[u] for w in probes) for u in reps.values()}


def menu(y, z, arm):
    if arm == "table":
        a, b = short_rows(y), short_rows(z)
    else:
        probes = SHORT if arm == "compiled" else LONG
        a, b = machine_rows(y, probes), machine_rows(z, probes)
    return sorted({tuple(x + y for x, y in zip(u, v)) for u in a for v in b})


def select(rows, groups, used):
    best, j = 0, None
    for i in range(1, len(rows[0])):
        if i in used:
            continue
        gain = 0
        for group in groups:
            if len(group) > 1:
                n = Counter(rows[r][i] for r in group)
                gain += len(group) ** 2 - sum(x * x for x in n.values())
        if gain > best:
            best, j = gain, i
    return j


def suite(rows):
    used = []
    for _ in range(4):
        groups = {}
        for r, row in enumerate(rows):
            groups.setdefault(tuple(row[i] for i in used), []).append(r)
        j = select(rows, groups.values(), used)
        if j is None:
            break
        used.append(j)
    return used


def ask(rows, reply, policy):
    pool = list(range(len(rows)))
    seq = []
    sizes = [len(pool)]
    for k in range(4):
        if len(pool) == 1:
            break
        if policy is None:
            i = select(rows, [pool], seq)
        else:
            i = policy[k] if k < len(policy) else None
        if i is None:
            break
        seq.append(i)
        y = reply(LONG[i])
        pool = [r for r in pool if rows[r][i] == y]
        assert pool
        sizes.append(len(pool))
    ids = {rows[r][: len(SHORT)] for r in pool}
    return seq, sizes, ids


def verify_contexts(c1, c2):
    # Show that no short-vector collision hides distinct later answers.
    def step(q, a):
        h, d = q
        i, j = int(c1[a]), int(c2[a])
        delta = max(0, j + 1 - d)
        return ((h + (0, 1, -1)[i]) % 4, delta), delta + (DX[h] if i == 0 else 0)

    def answer(q, w):
        v = 0
        for a in w:
            q, g = step(q, a)
            v += g
        return v

    groups = {}
    for h in range(4):
        for d in range(4):
            q = (h, d)
            groups.setdefault(tuple(answer(q, w) for w in SHORT), []).append(q)
    todo = deque((g[0], s) for g in groups.values() for s in g)
    seen = set()
    while todo:
        p, q = todo.popleft()
        if (p, q) in seen:
            continue
        seen.add((p, q))
        for a in ABC:
            x, i = step(p, a)
            y, j = step(q, a)
            assert i == j
            todo.append((x, y))
    return set(groups)


def run(seed):
    c1 = generate(seed, 0)[0]
    c2 = generate(seed, 1)[0]
    t1, t2 = str.maketrans(c1), str.maketrans(c2)
    train = words(7)
    start = now()
    y = {w: robot(w.translate(t1)) for w in train}
    z = {w: jobs(w.translate(t2)) for w in train}
    evidence = now() - start
    classes = verify_contexts(c1, c2)
    contexts = [(u, v) for u in ("", "1", "11", "2") for v in ("", "0", "1", "2")]
    rng = Random(seed + 22)
    rng.shuffle(contexts)
    arms = ["table", "compiled", "long", "fixed", "random"]
    rng.shuffle(arms)
    for arm in arms:
        start = now()
        rows = menu(y, z, arm)
        fixed = suite(rows) if arm == "fixed" else None
        setup = now() - start
        assert {r[: len(SHORT)] for r in rows} == classes and len(rows) == len(classes)
        for panel in range(20 if arm == "random" else 1):
            start = now()
            policy = rng.sample(range(1, len(LONG)), 4) if arm == "random" else fixed
            prep = now() - start
            tests = []
            for i, (u, v) in enumerate(contexts):

                def reply(w, u=u, v=v, t1=t1, t2=t2):
                    return (
                        robot(u + w.translate(t1))
                        - robot(u)
                        + jobs(v + w.translate(t2))
                        - jobs(v)
                    )

                start = now()
                seq, sizes, ids = ask(rows, reply, policy)
                cost = now() - start
                true = tuple(reply(w) for w in SHORT)
                assert true in ids
                tests.append(
                    {
                        "i": i,
                        "questions": [LONG[j] for j in seq],
                        "sizes": sizes,
                        "cpu": cost,
                    }
                )
            total = evidence + setup + prep + sum(t["cpu"] for t in tests)
            assert total <= 5e9
            print(
                json.dumps(
                    {
                        "seed": seed,
                        "arm": arm,
                        "panel": panel,
                        "evidence": evidence,
                        "setup": setup + prep,
                        "total": total,
                        "classes": len(classes),
                        "tests": tests,
                    }
                )
            )


if __name__ == "__main__":
    for seed in range(8801, 8806):
        run(seed)
