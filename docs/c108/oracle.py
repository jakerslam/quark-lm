"""Raw-fact BFS and replay, independent of slot projection and executable pack."""

from collections import deque


def evaluate(w, trace=None, equilibrium=True, clearance=True):
    assemblies = sorted({p.assembly for p in w.components})
    start = (
        tuple(p.positions[0] for p in w.components),
        (0,) * len(assemblies),
        False,
        False,
    )

    def actions(s):
        xs, ps, ready, done = s
        if done:
            return
        for i, part in enumerate(w.components):
            for x in part.positions:
                yield (
                    f"place/{part.identity}/{x}",
                    (xs[:i] + (x,) + xs[i + 1 :], ps, ready, False),
                )
        for j, a in enumerate(assemblies):
            for x in w.pivots:
                yield f"pivot/{a}/{x}", (xs, ps[:j] + (x,) + ps[j + 1 :], ready, False)
        if w.bypass:
            yield "prepare", (xs, ps, True, False)
            if ready:
                yield "bypass", (xs, ps, True, True)
        balance = all(
            sum(
                p.force * (x - ps[j])
                for p, x in zip(w.components, xs)
                if p.assembly == a
            )
            == 0
            for j, a in enumerate(assemblies)
        )
        if (balance or not equilibrium) and (
            not clearance or all(abs(x) < w.clearance for x in xs)
        ):
            yield "pass", (xs, ps, ready, True)

    if trace is not None:
        s = start
        for step in trace:
            s = dict(actions(s))[step]
        assert s[-1] and len(trace) <= w.limit
        return len(trace)
    pending = deque([(start, 0)])
    seen = {start}
    while pending:
        s, t = pending.popleft()
        if s[-1]:
            return "solved", t
        if t >= w.limit:
            continue
        for _, v in actions(s):
            if v not in seen:
                seen.add(v)
                pending.append((v, t + 1))
    return "impossible", None
