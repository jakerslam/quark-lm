"""Raw-fact finite reference. Does not import planning, bindings or library."""

from collections import deque


def solve(w, path=None):
    target = 3 if w.family == "coupled" else 2
    start = (2, 4, 0, 1)

    def steps(s):
        p, x, u, obstacle = s
        if u == 0:
            if w.family != "clearance":
                for v in (2, 3):
                    yield f"pivot/{v}", (v, x, u, obstacle), True
                for v in (4, 5, 6):
                    yield f"weight/{v}", (p, v, u, obstacle), True
            if obstacle and w.family in ("clearance", "coupled"):
                yield "clear", (p, x, u, 0), True
        for i, (a, b, width, height) in enumerate(w.arcs):
            if a != u or w.width > width or w.height > height:
                continue
            if w.family in ("clearance", "coupled") and a == 1 and obstacle:
                continue
            flag = True
            if b == target and w.family != "clearance":
                if w.weight * p != w.effort * (x - p):
                    continue
                flag = w.sensor
            yield f"move/{i}", (p, x, b, obstacle), flag

    if path is not None:
        s = start
        for action in path:
            s, ok = {key: (v, ok) for key, v, ok in steps(s)}[action]
            assert ok is True
        assert s[2] == target and len(path) <= w.deadline
        return len(path)
    queue = deque([(start, 0)])
    seen = {start}
    unknown = False
    while queue:
        s, t = queue.popleft()
        if s[2] == target:
            return "solved", t
        if t >= w.deadline:
            continue
        for _, v, ok in steps(s):
            if ok is None:
                unknown = True
            if ok and v not in seen:
                seen.add(v)
                queue.append((v, t + 1))
    return ("unknown" if unknown else "impossible"), None
