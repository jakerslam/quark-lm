"""Finite guarded transitions with scoped free or state-changing waits."""

from collections import defaultdict
from heapq import heappop, heappush
from itertools import count

OPS = {"eq": lambda x, y: x == y, "ge": lambda x, y: x >= y, "le": lambda x, y: x <= y}


def integer(value):
    return type(value) is int


def compile_problem(problem):
    required = {"bounds", "initial", "goal", "deadline", "actions"}
    if not required <= problem.keys() <= required | {"idle"}:
        raise ValueError("unsupported or missing state-problem fields")
    bounds = problem["bounds"]
    if any(type(k) is not str for k in bounds):
        raise ValueError("state slots require string names")
    keys = sorted(bounds)
    slots = {k: i for i, k in enumerate(keys)}
    for lo, hi in bounds.values():
        if not integer(lo) or not integer(hi) or lo > hi:
            raise ValueError("invalid finite state bounds")
    if set(problem["initial"]) != set(keys):
        raise ValueError("initial state must define every slot")
    initial = tuple(problem["initial"][k] for k in keys)
    for k, value in zip(keys, initial):
        lo, hi = bounds[k]
        if value is not None and (not integer(value) or not lo <= value <= hi):
            raise ValueError(f"initial value outside bounds: {k}")

    def guards(rows):
        result = []
        for name, op, value in rows:
            if name not in slots or op not in OPS or not integer(value):
                raise ValueError("invalid guard")
            result.append((slots[name], op, value))
        return tuple(result)

    actions = {}
    timed = False
    windows = {"earliest", "latest_start", "latest_finish"}
    for action in problem["actions"]:
        fields = {"id", "duration", "guards", "effects"}
        if not fields <= action.keys() <= fields | {"enabled"} | windows:
            raise ValueError("unsupported or missing action fields")
        name = action["id"]
        dt = action["duration"]
        enabled = action.get("enabled", True)
        if type(name) is not str or name in actions or not integer(dt) or dt < 0:
            raise ValueError("duplicate identity or invalid duration")
        if enabled is not None and type(enabled) is not bool:
            raise ValueError("availability must be true, false or unknown")
        effects = {}
        for key, op, x in action["effects"]:
            if (
                key not in slots
                or slots[key] in effects
                or op not in ("set", "add")
                or not integer(x)
            ):
                raise ValueError("invalid simultaneous effect")
            effects[slots[key]] = op, x
        supplied = windows & action.keys()
        if any(not integer(action[k]) or action[k] < 0 for k in supplied):
            raise ValueError("time restrictions must be nonnegative integers")
        timed |= bool(supplied)
        actions[name] = (
            dt,
            enabled,
            guards(action["guards"]),
            effects,
            action.get("earliest", 0),
            action.get("latest_start"),
            action.get("latest_finish"),
        )
    rates = problem.get("idle", {})
    if not isinstance(rates, dict) or any(
        k not in slots or not integer(v) for k, v in rates.items()
    ):
        raise ValueError("idle must map known slots to signed integer deltas")
    effects = {slots[k]: ("add", v) for k, v in rates.items() if v}
    active_idle = bool(effects)
    if active_idle:
        if "$idle" in actions:
            raise ValueError("reserved wait action identity")
        actions["$idle"] = (1, True, (), effects, 0, None, None)
        timed = True
    cap = problem["deadline"]
    if not integer(cap) or cap < 0:
        raise ValueError("deadline must be a nonnegative integer")
    return (
        keys,
        tuple(bounds[k] for k in keys),
        initial,
        guards(problem["goal"]),
        actions,
        cap,
        timed,
        active_idle,
    )


def holds(state, conditions):
    return all(OPS[op](state[i], x) for i, op, x in conditions)


def search(compiled, optimistic, limit, metrics=None, *, histories=False):
    keys, bounds, initial, goal, actions, deadline, timed, active_idle = compiled
    postings = defaultdict(list)
    residual = []
    for name, (_, enabled, conditions, _, _, _, _) in actions.items():
        if not (enabled is True or enabled is None and optimistic):
            continue
        anchor = next(((i, x) for i, op, x in conditions if op == "eq"), None)
        if anchor is None:
            residual.append(name)
        else:
            postings[anchor].append(name)
    serial = count()
    heap = [(0, next(serial), initial, ())]
    best = {(0, initial) if active_idle else initial: 0}
    previous = {}
    expanded = generated = 0
    peak = 1

    def finish(result):
        if metrics is not None:
            metrics.append(
                dict(
                    expanded=expanded,
                    generated=generated,
                    discovered=len(best),
                    frontier=peak,
                )
            )
        return result, expanded

    while heap:
        time, _, state, path = heappop(heap)
        identity = (time, state) if active_idle else state
        if time != best[identity]:
            continue
        if holds(state, goal):
            if not histories:
                reverse = []
                cursor = identity
                while cursor in previous:
                    cursor, name = previous[cursor]
                    reverse.append(name)
                path = tuple(reversed(reverse))
            return finish(("optimal", time, path, tuple(zip(keys, state))))
        if expanded >= limit:
            return finish(("exhausted",))
        expanded += 1
        candidates = residual + [
            name for i, x in enumerate(state) for name in postings.get((i, x), ())
        ]
        for name in candidates:
            duration, _, conditions, effects, earliest, latest_start, latest_finish = (
                actions[name]
            )
            if active_idle and time < earliest:
                continue
            start = max(time, earliest) if timed and not active_idle else time
            stamp = start + duration
            if timed and (
                (latest_start is not None and start > latest_start)
                or (latest_finish is not None and stamp > latest_finish)
            ):
                continue
            if stamp > deadline or not holds(state, conditions):
                continue
            update = list(state)
            for i, (op, x) in effects.items():
                update[i] = x if op == "set" else state[i] + x
            if any(not lo <= x <= hi for x, (lo, hi) in zip(update, bounds)):
                continue
            generated += 1
            new = tuple(update)
            successor = (stamp, new) if active_idle else new
            if stamp >= best.get(successor, deadline + 1):
                continue
            best[successor] = stamp
            entry = (name, start, stamp) if timed else name
            if not histories:
                previous[successor] = identity, entry
            tail = (*path, entry) if histories else ()
            heappush(heap, (stamp, next(serial), new, tail))
        peak = max(peak, len(heap))
    return finish(("infeasible",))


def plan(problem, limit, metrics=None, *, histories=False):
    if not integer(limit) or limit < 0:
        raise ValueError("invalid expansion limit")
    compiled = compile_problem(problem)
    if None in compiled[2]:
        return ("unknown",)
    known, count_used = search(compiled, False, limit, metrics, histories=histories)
    if known[0] == "exhausted":
        return known
    if not any(a[1] is None for a in compiled[4].values()):
        return known
    # Optional static actions: adding them can only add transitions. A known
    # zero-time witness already reaches the global nonnegative lower bound.
    if known[:2] == ("optimal", 0):
        return known
    optimistic, _ = search(
        compiled, True, limit - count_used, metrics, histories=histories
    )
    if known[0] == "optimal":
        if optimistic[0] == "exhausted":
            return ("feasible_exhausted", *known[1:])
        return known if optimistic[:2] == known[:2] else ("feasible", *known[1:])
    if optimistic[0] == "optimal":
        return ("unknown",)
    return optimistic
