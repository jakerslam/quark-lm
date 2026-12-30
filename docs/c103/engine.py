"""One executable authority. Derived finite views are disposable."""

from pathlib import Path
import sys, time, pickle, random, itertools as it
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c100"))
from experiment import Graph
from substrate import PRIMS

clock = time.process_time_ns


def execute(p, maps, x):
    for i in p:
        x = maps[i][x]
    return x


def fixture(seed, n=10, d=4):
    r = random.Random(seed)
    raw = []
    while len(raw) < n:
        p = r.choices(range(8), k=3)
        f = bytes(execute_scalar(p, x) for x in range(16))
        if f not in raw:
            raw.append(f)
    tasks = []
    for j in range(6):
        k = r.randint(1, d) if j == 0 else d
        while True:
            p = r.choices(range(n), k=k)
            f = bytes(execute(p, raw, x) for x in range(16))
            if f not in tasks:
                break
        tasks.append(f)
        if j in (1, 4):
            g = bytearray(f)
            a, b = r.sample(range(16), 2)
            g[a] = g[b]
            tasks.append(bytes(g))
    return raw, tasks


def execute_scalar(p, x):
    for a in p:
        x = PRIMS[a](x)
    return x


def acquire(raw, flat=False):
    graph = Graph()
    pending = set(raw)
    program = {}
    for k in range(1, 4):
        for p in it.product(range(8), repeat=k):
            f = bytes(execute_scalar(p, x) for x in range(16))
            if f in pending:
                program[f] = p if flat else graph.encode(p)
                pending.remove(f)
                if not pending:
                    break
        if not pending:
            break
    assert not pending
    roots = [program[f] for f in raw]
    maps = [
        bytes(execute_scalar(p, x) if flat else graph.execute(p, x) for x in range(16))
        for p in roots
    ]
    assert maps == raw
    return (None if flat else graph, roots), maps


def oracle(target):
    used = set()

    def read(x):
        assert x not in used
        used.add(x)
        return target[x]

    return read


def decode(i, k, n):
    p = []
    for j in range(k):
        i, v = divmod(i, n)
        p.append(v)
    return tuple(reversed(p))


class Masks:
    def __init__(self, m, d):
        self.m = m
        self.n = len(m)
        self.d = d
        self.D = len(m[0])
        self.memo = {}
        self.work = 0
        self.width = [self.n**k for k in range(d + 1)]
        self.initial = (
            ()
            if isinstance(self, Join)
            else tuple((1 << w) - 1 for w in self.width[1:])
        )
        self.hist = {}
        self.parents = []

    def mask(self, k, x, y):
        key = k, x, y
        if key not in self.memo:
            startwork = self.work
            if k == 1:
                v = sum((f[x] == y) << i for i, f in enumerate(self.m))
            else:
                v = 0
                for f in reversed(self.m):
                    v = (v << self.width[k - 1]) | self.mask(k - 1, f[x], y)
            self.work += self.n
            self.memo[key] = v
            if k == self.d:
                self.parents.append((x, y, self.work - startwork - self.n))
        return self.memo[key]

    def counts(self, k, x):
        if not k:
            return Counter([x])
        if (k, x) not in self.hist:
            c = Counter()
            for f in self.m:
                c.update(self.counts(k - 1, f[x]))
            self.hist[k, x] = c
        return self.hist[k, x]

    def ordering(self):
        scores = []
        for x in range(self.D):
            c = Counter()
            for k in range(1, self.d + 1):
                c.update(self.counts(k, x))
            scores.append((sum(v * v for v in c.values()), x))
        return [x for _, x in sorted(scores)]

    def active(self, state, remaining):
        def score(x):
            return sum(
                sum(
                    (a & self.mask(k, x, y)).bit_count() for k, a in enumerate(state, 1)
                )
                ** 2
                for y in range(self.D)
            )

        return min(remaining, key=lambda x: (score(x), x))

    def restrict(self, state, x, y):
        return tuple(a & self.mask(k, x, y) if a else 0 for k, a in enumerate(state, 1))

    def witness(self, state):
        for k, a in enumerate(state, 1):
            if a:
                return decode((a & -a).bit_length() - 1, k, self.n)


class Enumerated(Masks):
    def __init__(self, m, d):
        super().__init__(m, d)
        self.catalog = []
        for k in range(1, d + 1):
            rows = [
                bytes(execute(p, m, x) for x in range(self.D))
                for p in it.product(range(len(m)), repeat=k)
            ]
            self.catalog.append(rows)
            for x in range(self.D):
                bins = [bytearray((len(rows) + 7) // 8) for _ in range(self.D)]
                for i, r in enumerate(rows):
                    bins[r[x]][i // 8] |= 1 << (i % 8)
                for y, b in enumerate(bins):
                    self.memo[k, x, y] = int.from_bytes(b, "little")


class Join(Masks):
    """Exact preimage join on permutation libraries only."""

    def __init__(self, m, d):
        super().__init__(m, d)
        self.initial = ()
        self.half = {0: [bytes(range(self.D))]}
        self.inv = {}
        for k in range(1, (d + 1) // 2 + 1):
            rows = [bytes(f[v] for v in h) for h in self.half[k - 1] for f in m]
            self.half[k] = rows
            self.inv[k] = [bytes(h.index(x) for x in range(self.D)) for h in rows]

    def match(self, obs):
        total = 0
        w = None
        for k in range(1, self.d + 1):
            j = k // 2
            idx = {}
            for b, h in enumerate(self.inv[k - j]):
                sig = tuple(h[y] for x, y in obs)
                if sig in idx:
                    idx[sig][0] += 1
                else:
                    idx[sig] = [1, b]
            for a, h in enumerate(self.half[j]):
                hit = idx.get(tuple(h[x] for x, y in obs))
                if hit:
                    total += hit[0]
                    if w is None:
                        w = (a, j, hit[1], k - j)
        return total, w

    def witness(self, w):
        a, j, b, k = w
        return decode(a, j, self.n) + decode(b, k, self.n)


def query(view, read, order, mode):
    state = view.initial
    left = list(order)
    obs = []
    tr = []
    single = None
    w = None
    sel = prop = 0
    depth = view.d
    count = sum(view.width[1:])
    while left and count:
        t = clock()
        if mode in ("active", "enum") and count > 1:
            x = view.active(state, left)
        else:
            x = left[0]
        left.remove(x)
        sel += clock() - t
        y = read(x)
        obs.append((x, y))
        t = clock()
        if w is not None:
            count = int(execute(w, view.m, x) == y)
        elif mode == "join":
            count, state = view.match(obs)
        else:
            state = view.restrict(state, x, y)
            count = sum(a.bit_count() for a in state)
        if count == 1 and single is None:
            single = len(obs)
            w = view.witness(state)
        tr.append((x, y, count))
        prop += clock() - t
    if count and w is None:
        w = view.witness(state)
    if count:
        assert len(obs) == view.D and all(execute(w, view.m, x) == y for x, y in obs)
    return tr, w if count else None, single, sel, prop


def run(raw, tasks, d, mode):
    start = clock()
    authority, m = acquire(raw, mode == "flat")
    acq = clock() - start
    if mode == "bulk":
        return full_join(authority, m, tasks, d, start, acq)
    view = {"enum": Enumerated, "join": Join}.get(mode, Masks)(m, d)
    order = list(range(view.D)) if mode == "fixed" else view.ordering()
    setup = clock() - start - acq
    logs = []
    history = []
    for j, f in enumerate(tasks):
        t = clock()
        if mode == "cold":
            view.memo.clear()
        if mode == "sham":
            # Same cardinality, unreachable scope.
            view.memo = (
                {
                    (-i - 1, 0, 0): v
                    for i, v in enumerate(v for k, v in view.memo.items() if k[0] > 0)
                }
                if j
                else {}
            )
        if mode == "delete":
            view.memo = {k: v for k, v in view.memo.items() if k[0] == d}
        if mode == "unrelated":
            view.memo.pop((-1, 0, 0), None)
        view.parents = []
        before = view.work
        result = query(view, oracle(f), order, mode)
        history.append(result[0])
        logs.append(
            (clock() - t, view.work - before, len(view.memo), *result, view.parents)
        )
    t = clock()
    size = len(pickle.dumps((authority, view, history)))
    save = clock() - t
    return dict(
        acq=acq, setup=setup, save=save, cpu=clock() - start, size=size, logs=logs
    )


def full_join(authority, m, tasks, d, start, acq):
    # All coordinates at once. Inverse prefixes and indexed suffixes, no dense syntax set.
    t = clock()
    D = len(m[0])
    n = len(m)
    levels = [{bytes(range(D)): (1, 0)}]
    tables = [v + bytes(256 - D) for v in m]
    for k in range(1, (d + 1) // 2 + 1):
        level = {}
        for h, (num, i) in levels[-1].items():
            for j, f in enumerate(tables):
                v = h.translate(f)
                old, first = level.get(v, (0, i * n + j))
                level[v] = old + num, first
        levels.append(level)
    inverses = [
        [(bytes(h.index(x) for x in range(D)), num, i) for h, (num, i) in level.items()]
        for level in levels[: d // 2 + 1]
    ]
    setup = clock() - t
    logs = []
    history = []
    for target in tasks:
        t = clock()
        read = oracle(target)
        goal = bytes(map(read, range(D)))
        history.append(goal)
        count = 0
        hit = None
        padded = goal + bytes(256 - D)
        for k in range(1, d + 1) if len(set(goal)) == D else ():
            a = k // 2
            b = k - a
            for inv, num, i in inverses[a]:
                entry = levels[b].get(inv.translate(padded))
                if entry:
                    count += num * entry[0]
                    if hit is None:
                        hit = decode(i, a, n) + decode(entry[1], b, n)
        if hit:
            assert all(execute(hit, m, x) == goal[x] for x in range(D))
        ns = clock() - t
        logs.append(
            (
                ns,
                0,
                0,
                [(x, y, count if x == D - 1 else None) for x, y in enumerate(goal)],
                hit,
                None,
                0,
                ns,
                [],
            )
        )
    t = clock()
    size = len(pickle.dumps((authority, m, levels, inverses, history)))
    save = clock() - t
    return dict(
        acq=acq, setup=setup, save=save, cpu=clock() - start, size=size, logs=logs
    )
