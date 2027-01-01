"""Independent explicit-time verification. Waiting is an actual search transition."""

from collections import deque


def satisfied(state, guards):
    for k, op, x in guards:
        if op == "eq" and state[k] != x:
            return False
        if op == "le" and state[k] > x:
            return False
        if op == "ge" and state[k] < x:
            return False
    return True


def apply(p, state, a, t, optional):
    if a.get("enabled", True) is False or (
        a.get("enabled", True) is None and not optional
    ):
        return None
    end = t + a["duration"]
    if (
        t < a.get("earliest", 0)
        or t > a.get("latest_start", p["deadline"])
        or end > min(p["deadline"], a.get("latest_finish", p["deadline"]))
    ):
        return None
    if not satisfied(state, a["guards"]):
        return None
    dest = dict(state)
    for k, op, x in a["effects"]:
        dest[k] = x if op == "set" else state[k] + x
    if not all(lo <= dest[k] <= hi for k, (lo, hi) in p["bounds"].items()):
        return None
    return dest, end


def idle_tick(p, state):
    after = {k: x + p.get("idle", {}).get(k, 0) for k, x in state.items()}
    return (
        after
        if all(lo <= after[k] <= hi for k, (lo, hi) in p["bounds"].items())
        else None
    )


def exact(p, optional=False, wait=True, counters=None):
    initial = tuple(sorted(p["initial"].items()))
    layers = [{} for _ in range(p["deadline"] + 1)]
    layers[0][initial] = ()
    expansions = generated = peak = 0
    for t, layer in enumerate(layers):
        queue = deque(layer)
        while queue:
            peak = max(peak, len(queue))
            vector = queue.popleft()
            state = dict(vector)
            path = layer[vector]
            if satisfied(state, p["goal"]):
                if counters is not None:
                    counters.update(
                        expansions=expansions, generated=generated, frontier=peak
                    )
                return t, path, state
            expansions += 1
            if wait and t < p["deadline"]:
                idle = idle_tick(p, state)
                if idle is not None:
                    generated += 1
                    idle_vector = tuple(sorted(idle.items()))
                    step = (
                        (("$idle", t, t + 1),)
                        if any(p.get("idle", {}).values())
                        else ()
                    )
                    layers[t + 1].setdefault(idle_vector, path + step)
            for a in p["actions"]:
                candidate = apply(p, state, a, t, optional)
                if candidate is None:
                    continue
                dest, end = candidate
                nxt = tuple(sorted(dest.items()))
                generated += 1
                if nxt not in layers[end]:
                    layers[end][nxt] = (*path, (a["id"], t, end))
                    if end == t:
                        queue.append(nxt)
    if counters is not None:
        counters.update(expansions=expansions, generated=generated, frontier=peak)
    return None


def verdict(p):
    if None in p["initial"].values():
        return "unknown", None
    low, high = exact(p), exact(p, True)
    if low is not None:
        return ("optimal" if low[0] == high[0] else "feasible"), low[0]
    return ("infeasible" if high is None else "unknown"), None


def replay(p, r):
    _, time, path, expected = r
    now = 0
    state = dict(p["initial"])
    actions = {a["id"]: a for a in p["actions"]}
    for name, start, end in path:
        assert now <= start
        if any(p.get("idle", {}).values()):
            assert now == start
        if name == "$idle" and any(p.get("idle", {}).values()):
            assert end == start + 1 and end <= p["deadline"]
            state = idle_tick(p, state)
            assert state is not None
            now = end
        else:
            state, now = apply(p, state, actions[name], start, False)
            assert now == end
    assert now == time and dict(expected) == state and satisfied(state, p["goal"])
