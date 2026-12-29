"""Frozen generator. Search receives graphs and Boolean labels only."""

from random import Random
from ..astra62.autonomy import draw, join

SEEDS = range(64171, 64176)
# Signed slot numbers belong to the independent oracle, never to the solver.
WORDS = [
    (1, -1),
    (-1, 1),
    (1, 1, 1),
    (1, 1, 1, 1, 1),
    (1, 1, -1, 1),
    (1, -1, -1),
    (1, 2),
    (-2, 1),
    (2, 2, 1),
    (1, 1, 2, 2),
    (1, -2, 2, -1, 1),
    (2, -1, 2),
    (1, 2, -1, 2),
    (1, 1, 2, -2, -1),
]


def make(seed):
    rng = Random(seed)
    out = []
    for i, word in enumerate(WORDS):
        names = [f"u{rng.getrandbits(44)}" for _ in range(max(map(abs, word)))]
        parts = []
        for n, quota in ((6, 6), (8, 4), (12, 8)):
            rows = []
            seen = set()
            counts = [0, 0]
            for _ in range(20000):
                pr = rng.choice(
                    (0.12, 0.2, 0.32) if n < 12 else (0.06, 0.1, 0.17, 0.27)
                )
                env = {name: draw(rng, n, pr)[1] for name in names}
                sig = tuple(frozenset(e) for e in env.values())
                if sig in seen:
                    continue
                seen.add(sig)
                path = None
                for j in word:
                    edges = env[names[abs(j) - 1]]
                    if j < 0:
                        edges = {(b, a) for a, b in edges}
                    path = join(path, edges) if path is not None else edges
                label = (
                    join(path, path) <= path
                    if i % 3 != 2
                    else all((v, u) in path for u, v in path)
                )
                if counts[label] < quota:
                    rows.append((set(map(str, range(n))), env, label))
                    counts[label] += 1
                if min(counts) == quota:
                    break
            assert min(counts) == quota, (seed, i, n)
            rng.shuffle(rows)
            parts.append(rows)
        out.append((i, parts))
    from copy import deepcopy

    bad = deepcopy(out[0][1])
    ns, env, b = bad[0][0]
    bad[0].append((ns, env, not b))
    out.append(("conflict", bad))
    rng.shuffle(out)
    return out
