"""Research-only screening and small stochastic scheduling atop F125."""

from collections import defaultdict
from heapq import heappop, heappush
import json
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f125"))
from loop import Limits, Policy, load, solve
from resource_route import validate_edges


def lower_bound(rows, source, target, width, objective):
    graph = defaultdict(list)
    for _, a, b, seconds, energy, aperture in rows:
        if aperture is None or aperture >= width:
            weight = seconds if objective == "time" else energy
            graph[a].append((b, weight if weight is not None else 0))
    frontier, best = [(0, source)], {source: 0}
    while frontier:
        distance, node = heappop(frontier)
        if distance != best[node]:
            continue
        if node == target:
            return distance
        for neighbor, weight in graph[node]:
            candidate = distance + weight
            if neighbor not in best or candidate < best[neighbor]:
                best[neighbor] = candidate
                heappush(frontier, (candidate, neighbor))
    return None


def qualification(request, mode):
    """Certify only impossible *procedures*, leaving full-graph fallback intact."""
    if mode == "none":
        return request, {}
    if mode not in ("local", "relaxed") or request["family"] != "route":
        raise ValueError("unsupported screening scope")
    p = request["problem"]
    edges = {edge[0]: edge for edge in validate_edges(p["edges"])}
    if any(type(p[k]) is not int or p[k] < 0 for k in ("deadline","budget","width")):
        raise ValueError("the screening experiment needs nonnegative integer bounds")
    if any(type(p[k]) is not str for k in ("source","target")):
        raise ValueError("invalid route endpoints")
    reasons, arms = {}, []
    for arm in request["arms"]:
        if arm.get("enabled", True) is not True:
            arms.append(arm)
            continue
        checkpoint = arm.get("checkpoint", p["source"])
        legs = [(checkpoint, p["target"], [edges[k] for k in arm["ids"]])]
        if "checkpoint" in arm:
            if type(checkpoint) is not str:
                raise ValueError("invalid checkpoint")
            legs.insert(0, (p["source"], checkpoint, [edges[k] for k in arm["prefix_ids"]]))
        def possible_departure(a, b, rows):
            return a == b or any(
                start == a and (width is None or width >= p["width"])
                and (dt is None or dt <= p["deadline"])
                and (de is None or de <= p["budget"])
                for _, start, _, dt, de, width in rows
            )
        reason = None
        if any(not possible_departure(*leg) for leg in legs):
            reason = "no individually affordable departure"
        elif mode == "relaxed":
            for objective, cap in (("time", p["deadline"]), ("energy", p["budget"])):
                costs = [lower_bound(rows, a, b, p["width"], objective) for a, b, rows in legs]
                if None in costs or sum(costs) > cap:
                    reason = "optimistic " + objective + " bound exceeds limit or no path"
                    break
        if reason is not None:
            reasons[arm["key"]] = reason
            arm = dict(arm, enabled=False)
        arms.append(arm)
    return dict(request, arms=arms), reasons


class Preference(Policy):
    """One scoped incumbent plus measured successful work; no cached answers."""

    def __init__(self, kind, seed):
        super().__init__(kind, seed)
        self.attempted = set()
        self.calls = 0
        self.explorations = 0
        self.current = None

    def begin(self):
        self.attempted.clear()
        self.calls = 0
        self.explorations = 0

    def select(self, context, keys):
        self.calls += 1
        entry = self.history.get(context, {})
        favorite = entry.get("winner")
        if favorite in keys:
            unseen = [k for k in keys if k not in entry.get("seen", ())]
            rate = {"last":0., "eps05":.05, "eps20":.20}.get(self.kind)
            if rate is None:
                rate = .40 if unseen else .03
            alternatives = [key for key in keys if key != favorite]
            if alternatives and rate and self.rng.random() < rate:
                self.explorations += 1
                chosen = self.rng.choice(unseen or alternatives)
            else:
                chosen = favorite
        else:
            chosen = keys[0] if self.kind == "last" else self.rng.choice(keys)
        self.current = chosen
        return chosen

    def observe(self, context, key, success, work):
        self.attempted.add(key)
        if not success:
            return
        if context not in self.history and len(self.history) >= 8:
            self.history.pop(next(iter(self.history)))
        entry = self.history.setdefault(context, {"seen": []})
        if key not in entry["seen"]:
            entry["seen"].append(key)
            entry["seen"] = entry["seen"][-64:]
        if ("winner" not in entry or key == entry["winner"]
                or entry["winner"] in self.attempted or work < entry["work"]):
            entry["winner"], entry["work"] = key, work

    @classmethod
    def restore(cls, text):
        base = Policy.restore(text)
        obj = cls(base.kind, 0)
        obj.rng.setstate(base.rng.getstate())
        obj.history = base.history
        return obj


def make_policy(kind, seed):
    return Preference(kind, seed) if kind in ("last","eps05","eps20","novel") else Policy(kind,seed)


def investigate(model, request, policy, mode, limits=Limits(), *, trace=False):
    qualified, rejected = qualification(request, mode)
    if isinstance(policy, Preference):
        policy.begin()
    report = solve(model, qualified, policy, limits, trace=trace)
    report["excluded"] = rejected
    report["explorations"] = getattr(policy, "explorations", 0)
    report["winner"] = policy.history.get(request.get("context"), {}).get("winner")
    return report
