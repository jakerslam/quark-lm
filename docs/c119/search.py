"""Experimental event search. Cumulative planner remains authoritative for old requests."""

from heapq import heappop, heappush
from itertools import count
from intervals import first_event, Arithmetic
from controls import earliest
import time


def compact(path):
    events = []
    for name, start, end in path:
        if (
            name == "$idle"
            and events
            and events[-1][0] == name
            and events[-1][2] == start
        ):
            events[-1] = (name, events[-1][1], end)
        else:
            events.append((name, start, end))
    return tuple(events)


def unroll(path):
    return tuple(
        step
        for n, a, b in path
        for step in (
            ((n, k, k + 1) for k in range(a, b)) if n == "$idle" else ((n, a, b),)
        )
    )


def replay(problem, answer, apply, satisfied):
    _, time, path, want = answer
    assert type(time) is int and 0 <= time <= problem["deadline"]
    assert len(want) == len(dict(want)) == len(problem["bounds"])
    state = problem["initial"].copy()
    actions = {a["id"]: a for a in problem["actions"]}
    now = 0
    for name, start, end in path:
        assert (
            type(start) is int
            and type(end) is int
            and now == start <= end <= problem["deadline"]
        )
        if name == "$idle":
            assert start < end
            state = {
                k: v + (end - start) * problem["idle"].get(k, 0)
                for k, v in state.items()
            }
            assert all(
                lo <= state[k] <= hi for k, (lo, hi) in problem["bounds"].items()
            )
            now = end
        else:
            state, now = apply(problem, state, actions[name], start, False)
            assert now == end
    assert now == time and state == dict(want) and satisfied(state, problem["goal"])


def single(p, optional, limit, mode, arith, apply, satisfied, metrics):
    initial = tuple(sorted(p["initial"].items()))
    queue = [(0, 0, initial)]
    serial = count(1)
    parent = {(0, initial): None}
    generated = expanded = derive = peak = 0
    enabled = [
        a
        for a in p["actions"]
        if a.get("enabled", True) is True or a.get("enabled") is None and optional
    ]
    release = min((a.get("earliest", 0) for a in enabled), default=0)
    invariant = all(not p["idle"].get(k, 0) for k, _, _ in p["goal"])

    def finish(result):
        metrics.append(
            dict(
                expanded=expanded, generated=generated, frontier=peak, derive_ns=derive
            )
        )
        return result, expanded

    while queue:
        t, _, vector = heappop(queue)
        state = dict(vector)
        old = (t, vector)
        if satisfied(state, p["goal"]):
            reverse = []
            cursor = old
            while parent[cursor] is not None:
                cursor, event = parent[cursor]
                reverse.append(event)
            return finish(("optimal", t, compact(reversed(reverse)), vector))
        if expanded >= limit:
            return finish(("exhausted",))
        expanded += 1
        if mode in ("direct", "composed", "specialized", "conventional"):
            tick = time.process_time_ns()
            event = (
                earliest(p, state, t, optional)
                if mode == "conventional"
                else first_event(p, state, t, optional, arith)
            )
            derive += time.process_time_ns() - tick
        elif mode == "release" and invariant:
            event = max(0, release - t)
        else:
            event = 0
        if event is None:
            continue

        def add(end, destination, step):
            nonlocal generated
            generated += 1
            key = end, tuple(sorted(destination.items()))
            if key not in parent:
                parent[key] = old, step
                heappush(queue, (end, next(serial), key[1]))

        wait = max(1, event)
        after = {k: v + wait * p["idle"].get(k, 0) for k, v in state.items()}
        if t + wait <= p["deadline"] and all(
            lo <= after[k] <= hi for k, (lo, hi) in p["bounds"].items()
        ):
            add(t + wait, after, ("$idle", t, t + wait))
        if event == 0:
            for a in enabled:
                outcome = apply(p, state, a, t, optional)
                if outcome is not None:
                    destination, end = outcome
                    add(end, destination, (a["id"], t, end))
        peak = max(peak, len(queue))
    return finish(("infeasible",))


def solve(p, mode, arith, apply, satisfied, limit=100000):
    metrics = []
    if None in p["initial"].values():
        return ("unknown",), metrics
    known, count_used = single(p, False, limit, mode, arith, apply, satisfied, metrics)
    if (
        known[0] == "exhausted"
        or known[:2] == ("optimal", 0)
        or not any(a.get("enabled", True) is None for a in p["actions"])
    ):
        return known, metrics
    other, _ = single(
        p, True, limit - count_used, mode, arith, apply, satisfied, metrics
    )
    if known[0] == "optimal":
        if other[0] == "exhausted":
            return ("feasible_exhausted", *known[1:]), metrics
        return (known if other[:2] == known[:2] else ("feasible", *known[1:])), metrics
    return (("unknown",) if other[0] == "optimal" else other), metrics
