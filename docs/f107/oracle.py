"""Independent minute-layer search over physical states and raw world facts."""


def solve(w, family, path=None):
    start = (-1, 0, 0, 0)

    def done(x):
        return x[3] == 1 if family == "balance" else x[1] == w.end

    def actions(s, clock):
        i, u, r, ready = s
        if i < 0:
            for j, (a, b, n, c, t) in enumerate(w.objects):
                if t == 1 and n <= 6:
                    yield f"choose/{j}", (j, u, r, ready), 1
        if i >= 0 and u == 0 and not ready and w.inspection:
            n = w.objects[i][2]
            for j, (f, length) in enumerate(w.weights):
                if f * length == 2 * n:
                    yield f"balance/{i}/{j}", (i, u, r, 1), 2
        yield f"turn/{r}", (i, u, 1 - r, ready), 1
        if family == "balance" or i < 0:
            return
        a, b, n, mu, _ = w.objects[i]
        if r:
            a, b = b, a
        for j, (source, v, x, y, force, dt, opened, closed) in enumerate(w.tracks):
            if (
                source == u
                and a <= x
                and b <= y
                and n * mu <= force
                and (not w.interlock or v != w.end or ready)
                and max(opened, clock) + dt <= closed
            ):
                yield (
                    f"move/{j}/{i}/{r}",
                    (i, v, r, ready),
                    max(opened, clock) + dt - clock,
                )

    if path is not None:
        s = start
        elapsed = 0
        for name in path:
            s, dt = {key: (x, dt) for key, x, dt in actions(s, elapsed)}[name]
            elapsed += dt
            assert elapsed <= w.deadline
        assert done(s)
        return elapsed
    layers = [set() for _ in range(w.deadline + 1)]
    layers[0].add(start)
    uncertain = False
    for t, states in enumerate(layers):
        for s in states:
            if done(s):
                return "solved", t
            i, u, _, ready = s
            if (
                w.inspection is None
                and i >= 0
                and u == 0
                and not ready
                and t + 2 <= w.deadline
            ):
                uncertain |= any(f * arm == 2 * w.objects[i][2] for f, arm in w.weights)
            for _, v, dt in actions(s, t):
                if t + dt <= w.deadline:
                    layers[t + dt].add(v)
    return ("unknown" if uncertain else "impossible"), None
