"""Diagnostic: arbitrary holes, resumable intersections, and scope changes."""

from trial import *

r = random.Random(14)
checked = stale = 0
for rep in range(64):
    D = 6
    m = [bytes(r.choices(range(D), k=D)) for _ in range(4)]
    v = Masks(m, 5)
    slots = [None, 2, None, 0, None]
    mask = sum(
        1 << i
        for i, p in enumerate(it.product(range(4), repeat=5))
        if all(a is None or a == b for a, b in zip(slots, p))
    )
    p = [r.randrange(4) if a == None else a for a in slots]
    for x in range(D):
        y = execute(p, m, x)
        state = pickle.loads(pickle.dumps((mask, x, y)))
        mask = state[0] & v.mask(5, x, y)
        actual = {decode(i, 5, 4) for i in range(4**5) if mask >> i & 1}
        ref = {
            w
            for w in it.product(range(4), [2], range(4), [0], range(4))
            if all(execute(w, m, j) == execute(p, m, j) for j in range(x + 1))
        }
        assert actual == ref
        checked += 1
    new = m[::-1]
    fresh = Masks(new, 5)
    goal = execute(p, new, 0)
    i = sum(b * 4 ** (4 - j) for j, b in enumerate(p))
    assert fresh.mask(5, 0, goal) >> i & 1
    stale += not (v.mask(5, 0, goal) >> i & 1)
print(
    checked,
    "exact partial sets;",
    stale,
    "of 64 stale-scope false exclusions if invalidation bypassed",
)
