import itertools as it, random, pickle, time, json, gzip, sys
from collections import Counter

clock = time.process_time_ns


# Two two-bit registers. Each action is a permutation.
def step(i, x):
    a, b = divmod(x, 4)
    return [
        x ^ 1,
        (x + 3) % 16,
        b * 4 + a,
        (a ^ b) * 4 + b,
        a * 4 + (b + a) % 4,
        x ^ 8 if b & 1 else x,
        (x * 2) % 16 + x // 8,
        (x * 5 + 1) % 16,
    ][i]


def reference(p):
    y = list(range(16))
    for i in p:

        def f(x):
            if i == 0:
                return x + 1 if x % 2 == 0 else x - 1
            if i == 1:
                return (x + 3) & 15
            if i == 2:
                return (x % 4) * 4 + (x >> 2)
            if i == 3:
                return x ^ ((x & 3) << 2)
            if i == 4:
                return (x & 12) | ((x + (x >> 2)) & 3)
            if i == 5:
                return x ^ ((x & 1) << 3)
            if i == 6:
                return ((x << 1) & 15) | (x >> 3)
            return (5 * x + 1) & 15

        y = list(map(f, y))
    return tuple(y)


def world(seed, n=128, length=8, kind="stable", horizon=192):
    r = random.Random(seed)
    bank = []
    seen = set()
    while len(bank) < n:
        p = tuple(r.choices(range(8), k=length))
        if n <= 512:
            sig = reference(p)
            if sig in seen and kind != "copies":
                continue
            seen.add(sig)
        bank.append(p)
    if kind == "novel":
        for i in range(n // 2):
            bank[i + n // 2] = bank[i][:-2] + tuple(r.choices(range(8), k=2))
    if kind == "copies":
        for i in range(n // 2):
            bank[n // 2 + i] = bank[i] + (0, 0)
    fields = r.sample(range(10), 2)
    labels = r.sample(range(1024), horizon)
    targets = r.sample(range(n), 4)
    if kind == "novel":
        targets = r.sample(range(n // 2), 4)
    episodes = []
    for t, label in enumerate(labels):
        x = tuple((label >> j) & 1 for j in range(10))
        if kind == "novel" and t == 128:
            targets = [v + n // 2 for v in targets]
        if kind == "shift" and t in (64, 128):
            targets = r.sample(range(n), 4)
        k = 2 * x[fields[0]] + x[fields[1]]
        idx = r.randrange(n) if kind == "random" else targets[k]
        episodes.append((x, reference(bank[idx])))
    return bank, episodes, fields


def key(x, g):
    return tuple(x[i] for i in g)


def induce(history):
    for d in range(4):
        for g in it.combinations(range(10), d):
            tab = {}
            for x, i in history:
                z = key(x, g)
                if tab.setdefault(z, i) != i:
                    break
            else:
                return g, tab
    return tuple(range(10)), dict(history)


def solve(bank, stream, mode, seed, limit=None):
    t0 = clock()
    rng = random.Random(seed)
    hist = []
    tab = {}
    g = ()
    macros = {}
    freq = Counter()
    scores = Counter()
    c = Counter()
    rows = []
    provenance = []
    winners = {}
    atoms = [tuple(step(i, x) for x in range(16)) for i in range(8)]
    c["setup"] = clock() - t0
    for t, (x, goal) in enumerate(stream):
        start = clock()
        train = t < 128
        if mode == "reset" and t >= 128:
            tab.clear()
            winners.clear()
        if mode == "flush" and t == 128:
            macros.clear()
        if mode == "drop" and t == 128:
            tab.clear()
        if mode == "raw" and t == 128:
            g, tab = induce(hist)
        if mode == "irrelevant" and t == 128:
            macros[(-1,)] = tuple(range(16))
            del macros[(-1,)]
        if mode == "decoy" and t == 128:
            tab = {z: (v + 1) % len(bank) for z, v in tab.items()}
        hint = tab.get(key(x, g))
        if mode == "context":
            hint = tab.get(x)
        if mode == "sparse":
            hint = next(iter(winners), None)
        if mode == "uniform":
            hint = None
        if mode == "stochastic":
            hint = rng.randrange(len(bank)) if rng.random() < 0.2 else hint
        if mode == "soft":
            hint = max(
                range(len(bank)),
                key=lambda i: rng.expovariate(1) / (1 + scores[i]) * (-1),
            )
            c["scored"] += len(bank)
        if mode == "beam":
            hint = None
        first = [] if hint is None else [hint]
        if mode not in ("uniform", "context", "soft"):
            first.extend(i for i in winners if i != hint)
        if mode == "beam":
            first = first[:2]

        pref = set(first)
        order = it.chain(first, (i for i in range(len(bank)) if i not in pref))
        attempts = []
        calls = 0
        good = False
        peak = 0
        shared = {}
        for i in it.islice(order, limit or len(bank)):
            p = bank[i]
            attempts.append(i)
            y = tuple(range(16))
            j = 0
            if mode == "cse":
                for k in range(len(p), 0, -1):
                    if p[:k] in shared:
                        y = shared[p[:k]]
                        j = k
                        break
            while j < len(p):
                a = None
                if macros:
                    for width in range(len(p) - j, 1, -1):
                        a = macros.get(p[j : j + width])
                        if a is not None:
                            j += width
                            c["reuse"] += 1
                            break
                if a is None:
                    a = atoms[p[j]]
                    j += 1
                y = tuple(a[v] for v in y)
                calls += 1
                if mode == "cse":
                    shared[p[:j]] = y
            if y == goal:
                good = True
                break
        end = clock()
        c["run"] += end - start
        c["attempts"] += len(attempts)
        c["calls"] += calls
        c["solved"] += good
        if not train:
            c["transfer"] += good
            c["warm"] += len(attempts)
            c["wcalls"] += calls
            c["first"] += good and len(attempts) == 1
        if good and train:
            hist.append((x, i))
            winners = {i: None, **winners}
            scores[i] += 1
            if mode == "context":
                tab[x] = i
            elif mode not in ("sparse", "uniform", "soft", "beam"):
                if hint is not None and hint != i:
                    g, tab = induce(hist)
                    c["splits"] += 1
                else:
                    tab[key(x, g)] = i
            if mode in (
                "pressure",
                "flush",
                "drop",
                "raw",
                "irrelevant",
                "decoy",
                "frequency",
                "randomspan",
                "goal",
                "library",
                "parts",
                "similar",
                "reset",
            ):
                spans = [
                    p[j:k] for j in range(len(p)) for k in range(j + 2, len(p) + 1)
                ]
                if mode == "randomspan":
                    spans = [rng.choice(spans)]
                if mode == "goal":
                    spans = [q for q in spans if p[-len(q) :] == q]
                if mode == "parts":
                    spans = [q for q in spans if q != p]
                if mode == "similar":
                    spans = [q for q in spans if len(set(q)) < len(q)]
                if mode == "library":
                    spans = [p]
                freq.update(spans)
                c["proposals"] += len(spans)

                def value(q):
                    return (
                        freq[q]
                        if mode == "frequency"
                        else (len(q) - 1) * freq[q] - 2 * len(q)
                    )

                opts = [q for q in spans if q not in macros and value(q) > 0]
                if opts and p not in macros:
                    q = max(opts, key=value)
                    z = tuple(range(16))
                    for b in q:
                        z = tuple(atoms[b][v] for v in z)
                    assert z == reference(q)
                    c["cert"] += 2 * len(q)
                    macros[q] = z
                    provenance.append((t, i, q, freq[q]))
        c["learn"] += clock() - end
        rows.append((attempts, good, calls, g, clock() - start, c["cert"]))
        c["working"] = max(c["working"], len(shared) + len(attempts) + len(first))
    u = clock()
    c["bytes"] = len(pickle.dumps((macros, tab, g, freq, hist, winners, scores)))
    c["save"] = clock() - u
    c["edges"] = len(tab)
    c["compiled"] = len(macros)
    c["cpu"] = sum(c[f] for f in ("setup", "run", "learn", "save")) / 1e6
    c["price"] = c["cpu"] + 0.01 * c["attempts"] + 0.001 * (c["calls"] + c["cert"])
    return dict(c), rows, provenance, g, list(tab.items())
