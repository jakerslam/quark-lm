"""Fit from a dict of word -> integer only. No teacher or domain imports."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from math import lcm

ABC = "012"


def words(n):
    return ["".join(s) for i in range(n + 1) for s in product(ABC, repeat=i)]


PROBES = words(3)
EXTENDED = words(4)


def recent(y):
    # Longest available context, modal change, ties by observation order.
    d = defaultdict(Counter)
    for w, v in y.items():
        if w:
            key = w[-4:]
            d[key][v - y[w[:-1]]] += 1
    return {
        "kind": "recent",
        "start": y[""],
        "table": {k: c.most_common(1)[0][0] for k, c in d.items()},
    }


def score_only(y):
    table = {}
    for w, v in y.items():
        if w:
            key = str(y[w[:-1]]) + "/" + w[-1]
            if table.setdefault(key, v) != v:
                return None
    return {"kind": "score", "start": y[""], "table": table}


def table(y, gains):
    # None means raw outputs, including the empty continuation.
    k = {"": int(gains is not None)}
    abc = gains if gains is not None else (0, 0, 0)
    for v in PROBES[1:]:
        k[v] = k[v[:-1]] * abc[int(v[-1])]
    ids, keys = {}, {}
    for u in EXTENDED:
        base = y[u]
        row = tuple(y[u + v] - a * base for v, a in k.items())
        if len(u) == 4 and row not in ids:
            return None
        keys[u] = ids.setdefault(row, len(ids))
    transitions = [None] * len(ids)
    for u in PROBES:
        tr = [(keys[u + x], y[u + x] - a * y[u]) for a, x in zip(abc, ABC)]
        i = keys[u]
        if transitions[i] is not None and transitions[i] != tr:
            return None
        transitions[i] = tr
    return {"kind": "machine", "gain": abc, "start": y[""], "table": transitions}


def affine(y):
    # Prefer fewer states, then smaller coefficients. No prediction labels beyond y.
    best = None
    for gain in product((-2, -1, 0, 1, 2, 3), repeat=3):
        m = table(y, gain)
        if not m:
            continue
        key = (len(m["table"]), sum(map(abs, gain)), gain)
        if (best is None or key < best[0]) and agrees(m, y):
            best = key, m
    return best[1] if best else None


def basis(a):
    """Independent column indices by exact elimination."""
    a = [list(map(Fraction, row)) for row in a]
    pivots = []
    for j in range(len(a[0])):
        k = len(pivots)
        i = next((i for i in range(k, len(a)) if a[i][j]), None)
        if i is None:
            continue
        a[k], a[i] = a[i], a[k]
        pivots.append(j)
        for row in a[k + 1 :]:
            if row[j]:
                f = row[j] / a[k][j]
                row[j:] = [x - f * y for x, y in zip(row[j:], a[k][j:])]
    return pivots


def solve(a, b):
    """Exact AX=B on an invertible submatrix."""
    rows = [list(map(Fraction, x + y)) for x, y in zip(a, b)]
    for j in range(len(a)):
        i = next(i for i in range(j, len(a)) if rows[i][j])
        rows[i], rows[j] = rows[j], rows[i]
        rows[j] = [v / rows[j][j] for v in rows[j]]
        for i, row in enumerate(rows):
            if i != j and row[j]:
                rows[i] = [x - row[j] * y for x, y in zip(row, rows[j])]
    return [row[len(a) :] for row in rows]


def linear(y):
    # State = f(prefix + each selected suffix). Learn exact linear updates.
    h = [[y[u + v] for v in PROBES] for u in PROBES]
    columns = basis(h)
    if not columns:
        return None
    v = [PROBES[j] for j in columns]
    u = [PROBES[i] for i in basis([[row[j] for row in h] for j in columns])]
    a = [[y[p + s] for s in v] for p in u]
    shifts = [""] + [x + s for x in ABC for s in v]
    matrix = solve(a, [[y[p + s] for s in shifts] for p in u])
    # Sparse exact columns, one integer denominator per output coordinate.
    packed = []
    for col in zip(*matrix):
        den = lcm(*(x.denominator for x in col))
        packed.append((den, [(i, int(x * den)) for i, x in enumerate(col) if x]))
    return {"kind": "linear", "start": [y[s] for s in v], "table": packed, "probes": v}


def dot(vec, col):
    d, terms = col
    x = sum(vec[i] * c for i, c in terms)
    return x // d if x % d == 0 else Fraction(x, d)


def predict(model, w):
    if model is None:
        return None
    kind = model["kind"]
    t = model["table"]
    if kind == "lookup":
        return t.get(w)
    val = model["start"]
    if kind == "score":
        for a in w:
            val = t.get(str(val) + "/" + a)
            if val is None:
                return None
    elif kind == "recent":
        ctx = ""
        for a in w:
            ctx = (ctx + a)[-4:]
            val += t[ctx]
    elif kind == "linear":
        n = len(val)
        for a in w:
            j = 1 + int(a) * n
            val = [dot(val, col) for col in t[j : j + n]]
        val = dot(val, t[0])
    else:
        i = 0
        gain = model["gain"]
        for a in w:
            j = int(a)
            i, d = t[i][j]
            val = val * gain[j] + d
    return val


def agrees(m, y):
    return all(predict(m, w) == v for w, v in y.items())


FITS = {
    "lookup": lambda y: {"kind": "lookup", "table": y},
    "recent": recent,
    "score": score_only,
    "absolute": lambda y: table(y, None),
    "additive": lambda y: table(y, (1, 1, 1)),
    "affine": affine,
    "linear": linear,
}


def fit(name, y):
    m = FITS[name](y)
    if m is None or name not in ("lookup", "recent") and not agrees(m, y):
        return None
    return m
