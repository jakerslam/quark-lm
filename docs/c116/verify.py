"""Independent eager finite graph and action replay."""

from itertools import product
from collections import defaultdict
from heapq import heappush, heappop


def permitted(state, checks):
    for k, compare, v in checks:
        actual = state[k]
        if compare == "eq" and actual != v:
            return False
        if compare == "ge" and actual < v:
            return False
        if compare == "le" and actual > v:
            return False
    return True


def apply(p, state, action):
    if not permitted(state, action["guards"]):
        return None
    result = dict(state)
    for key, operator, value in action["effects"]:
        result[key] = value if operator == "set" else state[key] + value
    return (
        result
        if all(lo <= result[k] <= hi for k, (lo, hi) in p["bounds"].items())
        else None
    )


def graph(p, upper):
    keys = sorted(p["bounds"])
    encoding = lambda data: tuple(data[k] for k in keys)
    adjacency = defaultdict(list)
    goals = set()
    for vector in product(
        *(range(p["bounds"][k][0], p["bounds"][k][1] + 1) for k in keys)
    ):
        state = dict(zip(keys, vector))
        if permitted(state, p["goal"]):
            goals.add(vector)
        for a in p["actions"]:
            enabled = a.get("enabled", True)
            if enabled is False or enabled is None and not upper:
                continue
            dst = apply(p, state, a)
            if dst is not None:
                adjacency[vector].append((a["duration"], encoding(dst), a["id"]))
    return encoding(p["initial"]), adjacency, goals


def eager(p, upper=False):
    initial, edges, goals = graph(p, upper)
    queue = [(0, initial, ())]
    known = {initial: 0}
    while queue:
        t, state, witness = heappop(queue)
        if t != known[state]:
            continue
        if state in goals:
            return (t, witness)
        for d, next_state, name in edges[state]:
            nt = t + d
            if nt > p["deadline"] or nt >= known.get(next_state, p["deadline"] + 1):
                continue
            known[next_state] = nt
            heappush(queue, (nt, next_state, (*witness, name)))
    return None


def verdict(p):
    if None in p["initial"].values():
        return "unknown", None
    lower = eager(p)
    upper = eager(p, True)
    if lower is not None:
        return ("optimal" if lower[0] == upper[0] else "feasible"), lower[0]
    return ("infeasible" if upper is None else "unknown"), None


def replay(p, answer):
    _, time, path, expected = answer
    elapsed = 0
    state = dict(p["initial"])
    actions = {a["id"]: a for a in p["actions"]}
    for name in path:
        a = actions[name]
        assert a.get("enabled", True) is True
        state = apply(p, state, a)
        assert state is not None
        elapsed += a["duration"]
        assert elapsed <= p["deadline"]
    assert permitted(state, p["goal"]) and elapsed == time and state == dict(expected)
    return time
