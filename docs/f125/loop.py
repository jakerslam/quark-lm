"""Bounded experiment over canonical definitions. Preference is scheduling only."""

from collections import Counter
from dataclasses import dataclass
import json
from math import log, sqrt
from pathlib import Path
from random import Random
import sys

RUNTIME = Path(__file__).resolve().parents[1] / "synthetic" / "cumulative"
sys.path.insert(0, str(RUNTIME))
from model import encode, load
from resource_route import validate_edges
from state_search import compile_problem


@dataclass(frozen=True)
class Limits:
    attempts: int = 8
    calls: int = 12
    expansions: int = 250


class Exhausted(Exception):
    pass


class Policy:
    """Sparse context→arm records of observed trials, hits and cost."""
    def __init__(self, kind, seed):
        self.kind = kind
        self.history = {}
        self.rng = Random(seed)

    def select(self, context, keys):
        if self.kind == "fixed":
            return keys[0]
        if self.kind in ("uniform", "restart", "uniform_cold"):
            return self.rng.choice(keys)
        table = self.history.get(context, {})
        if self.kind == "last":
            preferred = table.get("last")
            return preferred if preferred in keys else keys[0]
        if self.kind != "ucb" and self.rng.random() < 0.12:
            return self.rng.choice(keys)
        total = sum(table.get(key, (0, 0, 0))[0] for key in keys)
        key_order = self.rng.sample(keys, len(keys))
        def score(key):
            n, hits, cost = table.get(key, (0, 0, 0))
            rate = (hits + 1) / (n + 2)
            if self.kind == "ucb":
                return rate + sqrt(2 * log(total + 2) / (n + 1))
            if self.kind == "cost":
                return rate / ((cost + 8) / (n + 1))
            return rate
        return max(key_order, key=score)

    def observe(self, context, key, success, work):
        if self.kind in ("fixed", "uniform", "restart", "uniform_cold"):
            return
        if self.kind == "last" and not success:
            return
        if context not in self.history and len(self.history) >= 16:
            self.history.pop(next(iter(self.history)))
        table = self.history.setdefault(context, {})
        if self.kind == "last":
            table["last"] = key
        else:
            n, h, c = table.get(key, (0, 0, 0))
            table[key] = (n + 1, h + int(success), c + work)

    def portable(self):
        return json.dumps([self.kind, self.history, self.rng.getstate()], separators=(",", ":"))

    @classmethod
    def restore(cls, text):
        kind, history, state = json.loads(text)
        policy = cls(kind, 0)
        policy.history = history
        policy.rng.setstate((state[0], tuple(state[1]), state[2]))
        return policy


def verify_route(problem, result):
    _, elapsed, joules, walk = result
    by_id = {row[0]: row for row in problem["edges"]}
    position, time, use = problem["source"], 0, 0
    for key in walk:
        _, source, dest, seconds, energy, aperture = by_id[key]
        if source != position or seconds is None or energy is None:
            return False
        if (aperture is None and problem["width"] > 0
                or aperture is not None and aperture < problem["width"]):
            return False
        position, time, use = dest, time + seconds, use + energy
    return (position == problem["target"] and (elapsed, joules) == (time, use)
            and time <= problem["deadline"] and use <= problem["budget"])


def verify_plan(problem, result):
    _, elapsed, walk, final = result
    state = dict(problem["initial"])
    if None in state.values():
        return False
    actions = {action["id"]: action for action in problem["actions"]}
    idle = any(problem.get("idle", {}).values())
    timed = idle or any({"earliest", "latest_start", "latest_finish"} & a.keys()
                        for a in actions.values())
    if idle:
        actions["$idle"] = dict(duration=1, guards=[],
                                effects=[(key, "add", rate) for key, rate in problem["idle"].items()])
    def holds(guards):
        for name, op, value in guards:
            current = state[name]
            if not {"eq": current == value, "ge": current >= value, "le": current <= value}[op]:
                return False
        return True
    time = 0
    for step in walk:
        if timed and not isinstance(step, str):
            name, start, end = step
        else:
            name, start = step, time
            end = start + actions[name]["duration"]
        action = actions[name]
        if (action.get("enabled", True) is not True or not holds(action["guards"])
                or start != (time if idle else max(time, action.get("earliest", 0)))
                or start < action.get("earliest", 0) or end != start + action["duration"]
                or start > action.get("latest_start", problem["deadline"])
                or end > action.get("latest_finish", problem["deadline"])
                or end > problem["deadline"]):
            return False
        for key, op, value in action["effects"]:
            state[key] = value if op == "set" else state[key] + value
            lo, hi = problem["bounds"][key]
            if not lo <= state[key] <= hi:
                return False
        time = end
    return time == elapsed and dict(final) == state and holds(problem["goal"])


def has_witness(result):
    return result[0] in ("optimal", "feasible", "feasible_exhausted")


def solve(model, request, policy, limits=Limits(), contract="witness", *, trace=False):
    family, problem = request["family"], request["problem"]
    arms = request["arms"]
    if family not in ("route", "plan") or contract not in ("witness", "exact"):
        raise ValueError("unsupported task or contract")
    if any(type(n) is not int or n < 0 for n in (limits.attempts, limits.calls, limits.expansions)):
        raise ValueError("expected nonnegative integer budgets")
    if family == "route":
        rows = validate_edges(problem["edges"])
        if (type(problem["budget"]) is not int or problem["budget"] < 0
                or type(problem["deadline"]) is not int or type(problem["width"]) is not int
                or problem["width"] < 0 or type(problem["source"]) is not str
                or type(problem["target"]) is not str):
            raise ValueError("invalid route constraints")
        items = {row[0]: row for row in rows}
        verify = verify_route
    else:
        compile_problem(problem)
        items = {row["id"]: row for row in problem["actions"]}
        verify = verify_plan
    stats = Counter()
    details = [] if trace else None
    saved = {}
    enabled = {}
    seen = set()
    for arm in arms if contract == "witness" and policy.kind != "direct" else ():
        stats["examined"] += 1
        key, flag = arm["key"], arm.get("enabled", True)
        if type(key) is not str or not key or key in seen or key == "last":
            raise ValueError("invalid arm identity")
        seen.add(key)
        if flag is not None and type(flag) is not bool:
            raise ValueError("invalid applicability")
        if flag is not True:
            stats["unresolved_arms" if flag is None else "blocked_arms"] += 1
            continue
        if any(k not in items for k in [*arm["ids"], *arm.get("prefix_ids", ())]):
            raise ValueError("unbound procedure input")
        enabled[key] = arm

    def invoke(ids, **overrides):
        if stats["calls"] >= limits.calls:
            raise Exhausted
        selected = [items[i] for i in ids]
        scope = problem | overrides
        stats["calls"] += 1
        stats["input_rows"] += len(selected)
        if family == "route":
            return model.call("algorithms.resource_route", selected, scope["source"],
                              scope["target"], scope["budget"], scope["deadline"], scope["width"])
        return model.call("algorithms.guarded_plan", scope | {"actions": selected},
                          limits.expansions)

    def perform(arm):
        if family != "route" or "checkpoint" not in arm:
            return invoke(arm["ids"])
        checkpoint = arm["checkpoint"]
        key = (checkpoint, tuple(arm["prefix_ids"]))
        if key not in saved:
            prefix = invoke(arm["prefix_ids"], target=checkpoint)
            if not has_witness(prefix):
                return prefix
            source = problem | {"target": checkpoint}
            stats["verified"] += 1
            if not verify_route(source, prefix):
                raise AssertionError("invalid intermediate witness")
            if policy.kind != "uniform_cold":
                saved[key] = prefix
        else:
            prefix = saved[key]
            stats["memo_hits"] += 1
        suffix = invoke(arm["ids"], source=checkpoint, budget=problem["budget"]-prefix[2],
                        deadline=problem["deadline"]-prefix[1])
        if has_witness(suffix):
            return ("feasible", prefix[1]+suffix[1], prefix[2]+suffix[2],
                    (*prefix[3], *suffix[3]))
        return suffix

    def finish(status, witness=None):
        if witness is not None:
            stats["verified"] += 1
            stats["witness_steps"] += len(witness[-1] if family=="route" else witness[2])
            if not verify(problem, witness):
                raise AssertionError("invalid definitive witness")
        if status == "verified":
            witness = ("feasible", *witness[1:])
        return dict(status=status, witness=encode(witness), stats=dict(stats), trace=details)

    try:
        if contract == "exact" or policy.kind == "direct":
            answer = invoke(items)
            return finish(("verified" if contract == "witness" else answer[0]) if has_witness(answer)
                          else answer[0], answer if has_witness(answer) else None)
        remaining = list(enabled)
        context = "global" if policy.kind == "global" else request.get("context", "global")
        if type(context) is not str or not context:
            raise ValueError("invalid preference context")
        while remaining and stats["attempts"] < limits.attempts:
            key = policy.select(context, remaining)
            if policy.kind != "restart":
                remaining.remove(key)
            stats["attempts"] += 1
            cost_before = stats["calls"] + stats["input_rows"]
            result = perform(enabled[key])
            success = has_witness(result)
            if details is not None:
                details.append([key, result[0], stats["calls"], stats["memo_hits"]])
            if success:
                report = finish("verified", result)
                policy.observe(context, key, True, stats["calls"] + stats["input_rows"] -
                               cost_before + stats["witness_steps"])
                return report
            if result[0] not in ("unknown", "exhausted"):
                policy.observe(context, key, False, stats["calls"] + stats["input_rows"] - cost_before)
        if remaining:
            return finish("exhausted")
        # Decomposition can miss an unenumerated procedure, so certify with the
        # complete canonical method before making a definitive negative claim.
        answer = invoke(items)
        if has_witness(answer):
            return finish("verified", answer)
        return finish(answer[0])
    except Exhausted:
        return finish("exhausted")
