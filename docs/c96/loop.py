"""Private world, public operation interface and bounded learner."""

import random, pickle, time, math
from collections import Counter


def world(seed, n=100, w=8, d=6, b=8, h=2, m=0, r=1, kind="mixed"):
    rng = random.Random(seed)
    # Each port contains r alternative implementations of each transformation.
    library = [
        (i % w if i < w * r else None, 1 + i // w if i < w * r else 1) for i in range(n)
    ]
    keys = list(range(16))
    win = rng.sample(range(b), min(b, 16))
    win = [win[i % len(win)] for i in keys]
    rng.shuffle(win)
    route = rng.sample(keys, 16)
    episodes = []
    for i in range(96):
        if m and i and i % m == 0:
            win = [(a + 1) % b for a in win]
        if kind == "random":
            win = [rng.randrange(b) for _ in keys]
        seq = route[:d] if kind == "chain" else rng.sample(keys, d)
        if kind == "mixed":
            v = i + 31
            seq = []
            for _ in range(d):
                k = v % 16
                seq.append(k)
                v = (3 * (v + win[k] + 1)) % 65521
        if kind == "flat":
            seq = [seq[0]] * d
        episodes.append(
            (
                i + 31,
                [
                    (
                        tuple([k] + [(k + j) % 16 for j in range(1, h)]),
                        win[k] if kind != "impossible" else w,
                    )
                    for k in seq
                ],
            )
        )
    return library, episodes, kind


def bind(steps, x, kind):
    it = iter(steps)
    key, goal = next(it)

    def execute(op):
        nonlocal x, key, goal
        if op != goal:
            return None
        x = ((x + op + 1) * 3) % 65521
        key, goal = next(it, (None, None))
        if key and kind == "mixed":
            key = tuple((x + j) % 16 for j in range(len(key)))
        return key, x

    return key, execute


def reference(x, steps, path, library):
    if len(path) != len(steps):
        return None
    for (_, a), i in zip(steps, path):
        if library[i][0] != a:
            return None
        x = (3 * x + 3 * a + 3) % 65521
    return x


def run(data, arm, seed, drop=-1):
    lib, eps, kind = data
    rng = random.Random(seed + 999)
    clock = time.process_time_ns
    t = clock()
    ids = [i for i, (a, c) in enumerate(lib) if a != None]
    table = {}
    counts = Counter()
    logs = []
    evidence = {}
    index = clock() - t
    cut = None
    if drop == 5:
        table[(-1,)] = 0
        del table[(-1,)]
    seen = set()
    for ep, (x, steps) in enumerate(eps):
        key, execute = bind(steps, x, kind)
        start = clock()
        initial = key
        path = []
        trace = []
        attempts = 0
        bad = False
        y = None
        cap = len(steps) + 4
        while key is not None and attempts < cap:
            counts["activate"] += 1
            z = key
            if arm in ("fixed", "once"):
                z = initial
            if arm == "blind" and path:
                z = (len(path),)
            if arm == "noise" and path:
                z = (rng.randrange(16),)
            if arm == "hidden":
                z = (0,)
            if arm == "contradict":
                z = (ep % 2,)
            if arm == "reverse":
                z = ("back", key)
            hint = None if arm == "scan" else table.get(z)
            if arm in ("fixed","once") and path:hint=initial_hint
            if not path:initial_hint=hint
            if arm == "reverse":
                z = key
            if arm == "random":
                hint = rng.choice(ids)
            if arm == "scan":
                hint = next((v for k, v in table.items() if k == z), None)
            if arm == "weighted":
                hint = max(
                    ids,
                    key=lambda i: (
                        (evidence.get((z, i), 0) + 1) / (lib[i][1] * (evidence.get(("tries",z,i),0) + 2))
                    ),
                )
                counts["scored"] += len(ids)
            if arm == "delete" and key == cut:
                hint = None
            if arm == "cold":
                hint = None
            if arm == "memo":
                z = (initial, len(path))
                hint = table.get(z)
            if arm == "refine":
                z = key[0]
                hint = table.get(z)
            skip = evidence.get(z, ()) if arm == "planner" else ()
            if hint is not None:
                counts["hits"] += 1
            for i in (
                [hint]
                if arm == "once" and hint != None
                else [0]
                if arm == "once"
                else candidates(hint, ids, arm)
            ):
                if i in skip and i != hint:
                    continue
                if attempts >= cap:
                    break
                attempts += 1
                counts["units"] += lib[i][1]
                if arm=="weighted" and not 64<=ep<80:
                    evidence["tries",z,i]=evidence.get(("tries",z,i),0)+1
                ans = execute(lib[i][0])
                trace.append((key[0], i, int(ans != None)))
                if ans is None:
                    bad = True
                    if arm == "planner" and not 64 <= ep < 80:
                        if i == hint:
                            evidence[z] = set()
                        evidence.setdefault(z, set()).add(i)
                        if len(evidence[z]) == len(ids):
                            evidence[z].clear()
                    if i == hint:
                        counts["rejected"] += 1
                    continue
                if i == hint:
                    counts["correct_hint"] += 1
                path.append(i)
                if key not in seen:
                    seen.add(key)
                    if len(seen) == drop:
                        cut = key
                    counts["new" + str(len(seen))] = ep + 1
                if (ep < 64 or ep >= 80) and arm != "frozen":
                    u = clock()
                    if arm != "cold" and (arm not in ("fixed","once") or len(path)==1):
                        if z in table and table[z] != i:
                            counts["revision"] += 1
                        table[z] = i
                        if arm == "weighted":
                            evidence[z, i] = evidence.get((z, i), 0) + 1
                    counts["learn_ns"] += clock() - u
                key, y = ans
                break
            else:
                break
        counts["compute_ns"] += clock() - start
        v = clock()
        solved = key is None and y == reference(x, steps, path, lib)
        assert solved == (key is None)
        counts["verify_ns"] += clock() - v
        q = clock()
        counts["attempts"] += attempts
        counts["depth"] += len(path)
        counts["solved"] += solved
        counts["recovery"] += bad and solved
        counts["bad"] += bad
        counts["first"] += sum(
            ok for j, (_, i, ok) in enumerate(trace) if not j or trace[j - 1][2]
        )
        counts["transfer"] += solved and 64 <= ep < 80
        logs.append((solved, trace))
        counts["book_ns"] += clock() - q
    u = clock()
    counts["bytes"] = len(pickle.dumps((ids, table, evidence)))
    counts["temp"] = max(len(pickle.dumps(row)) for row in logs)
    counts["save_ns"] = clock() - u
    counts["index_ns"] = index
    counts["cpu"] = (
        sum(
            counts[k]
            for k in ("index_ns", "compute_ns", "verify_ns", "save_ns", "book_ns")
        )
        / 1e6
    )
    counts["price"] = counts["cpu"] + 0.1 * counts["units"]
    return dict(counts), logs


def candidates(hint, ids, arm):
    if hint != None:
        yield hint
    for i in ids:
        if i != hint or arm == "repeat":
            yield i
