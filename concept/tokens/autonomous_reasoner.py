"""Bounded ordinary reasoning and evidence-based learning over the Concept library."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import time

from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.engine import eval_math_expr, MathError
from concept.quantitative.lazy_search import Budget, search, goal_directed_search
from concept.tokens.cognitive_inspector import CognitiveInspector
from concept.tokens.recursive_library import RecursiveLibrary, encode, decode, scope_math

SEARCH_LIMIT = 1200
PRIMITIVE_LIMIT = 100000


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def context(demos, names):
    """A coarse observable context for soft ranking, never a truth condition."""
    if len(names) != 1 or len(demos) < 3:
        return f"arity:{len(names)}"
    rows = sorted((env[names[0]], y) for env, y in demos)
    slopes = {(b - a) / (v - u) for (u, a), (v, b) in zip(rows, rows[1:]) if v != u}
    return "unary:" + ("linear" if len(slopes) == 1 else "nonlinear" if slopes else "ambiguous")


def observation_status(demos):
    if not demos:
        return "insufficient_observations"
    seen = {}
    for env, value in demos:
        k = tuple(sorted(env.items()))
        if k in seen and seen[k] != value:
            return "inconsistent_observations"
        seen[k] = value
    return "consistent"


class AutonomousReasoner:
    def __init__(self, learn=True, guide=False):
        self.graph = RecursiveLibrary()
        self.learn = learn
        self.guide = guide
        self.rank_enabled = True
        self.usage = Counter()
        self.failures = []
        self.rejected = {}
        self.index = BehaviorIndex(self.graph.lib)
        self.index_version = 0
        self.metrics = Counter()
        self.seconds = 0.0
        self.factor_seconds = 0.0
        self.index_seconds = 0.0
        self.validated = set()
        self.pending = 0

    def refresh(self):
        start = time.perf_counter()
        self.index = BehaviorIndex(self.graph.lib)
        self.index_version += 1
        self.index_seconds += time.perf_counter() - start

    def solve(self, demos, names, scope=None, exclude=frozenset()):
        budget = Budget(candidates=SEARCH_LIMIT, primitives=PRIMITIVE_LIMIT)
        status = observation_status(demos)
        if status != "consistent":
            return None, budget, status, []
        ids = []
        for arity in (1, 2):
            found, work = self.index.retrieve(demos, arity, limit=12)
            ids.extend(found)
            budget.descriptors += work["visited"]
        ids = list(dict.fromkeys(t for t in ids if self.graph.domains.get(t) == "number"))
        def blocked(tid, seen=frozenset()):
            if tid in exclude or tid in seen:
                return True
            return any(blocked(d, seen | {tid}) for d in self.graph.lib.tokens[tid].dependencies
                       if d in self.graph.lib.tokens)
        if exclude:
            ids = [tid for tid in ids if not blocked(tid)]
        ctx = context(demos, names)
        if self.guide and self.rank_enabled:
            ids.sort(key=lambda t: -self.usage[ctx, t])
        rejected = frozenset(self.rejected.get((scope, digest(demos)), ())) if self.guide and self.rank_enabled and scope else frozenset()
        expression = goal_directed_search(demos, names, self.graph.lib, ids, budget, rejected=rejected)
        if expression is None:
            expression = search(demos, names, self.graph.lib, ids, budget, depth=4, bank_limit=24,
                                schedule="flat", rejected=rejected)
        return expression, budget, ctx, ids

    def experience(self, sid, demos, held, names, promote=True):
        # Reject missing evidence before awarding validation credit or updating guidance.
        held = list(held) if held is not None else []
        if not held:
            raise ValueError("missing_evidence")
        start = time.perf_counter()
        expr, budget, ctx, activated = self.solve(demos, names, scope=sid)
        calls = []
        valid = expr is not None and all(
            eval_math_expr(expr, env, self.graph.lib, _on_op=budget.operation, _on_call=calls.append,
                           _max_depth=64) == y for env, y in held)
        new = []
        if valid:
            self.validated.add(sid)
            if self.guide:
                for tid in set(calls):
                    self.usage[ctx, tid] += 1
            if self.learn and promote and sid not in self.graph.sources:
                body = scope_math(expr)
                self.graph.add_source(sid, body, "number", "ordinary_verified:" + sid, held)
                self.pending += 1
                if self.pending >= 6:
                    new = self.factor()
        else:
            status = observation_status(demos)
            reason = status if status != "consistent" else (
                "candidate_budget" if budget.constructed >= budget.candidates else "no_verified_path")
            if expr is not None and self.guide:
                self.rejected.setdefault((sid, digest(demos)), set()).add(expr)
            self.failures.append({"scope": sid, "observations": digest(demos), "context": ctx, "reason": reason,
                                  "activated": activated, "verification_failed": expr is not None})
        self.metrics.update({"constructed": budget.constructed, "evaluated": budget.evaluated,
                             "primitive_execs": budget.primitive_execs, "call_execs": budget.call_execs,
                             "inverse_execs": budget.inverse_execs,
                             "verification_failures": int(expr is not None and not valid),
                             "verified": int(valid), "downstream_calls": len(set(calls))})
        self.seconds += time.perf_counter() - start
        return {"correct": valid, "expression": encode(expr) if expr else None, "calls": calls,
                "promoted": new, "budget": budget.snapshot(), "activated": activated}

    def factor(self):
        result = self.graph.factor(max_new=2)
        self.factor_seconds += result["seconds"]
        self.pending = 0
        if result["promoted"]:
            self.refresh()
        return [p["token"] for p in result["promoted"]]

    def snapshot(self):
        unfactored = {sid: {"body": encode(self.graph.expand(s.original)), "domain": s.domain, "provenance": s.provenance,
                            "evidence": s.evidence, "validation": encode(s.validation)}
                      for sid, s in self.graph.sources.items()}
        baseline_bytes = len(json.dumps(unfactored, sort_keys=True, separators=(",", ":")).encode())
        return {"validated": len(self.validated), "sources": len(self.graph.sources),
                "abstractions": len(self.graph.lib.tokens), "seconds": self.seconds,
                "factoring_seconds": self.factor_seconds, "index_seconds": self.index_seconds,
                "storage_bytes": len(self.save().encode()),
                "graph_storage_bytes": len(self.graph.serialized().encode()),
                "plain_storage_bytes": len(self.graph.serialized(False).encode()),
                "unfactored_source_bytes": baseline_bytes,
                "max_level": max((self.graph.lib.dependency_depth(t) for t in self.graph.lib.tokens), default=0),
                "failures": len(self.failures), **self.metrics}

    def save(self, path=None):
        payload = {"schema": 1, "graph": json.loads(self.graph.serialized()), "learn": self.learn,
                   "guide": self.guide, "rank_enabled": self.rank_enabled,
                   "usage": [[c, t, n] for (c, t), n in self.usage.items()],
                   "rejected": [[sid, obs, [encode(e) for e in sorted(exprs, key=repr)]]
                                for (sid, obs), exprs in self.rejected.items()],
                   "failures": self.failures, "validated": sorted(self.validated), "pending": self.pending,
                   "metrics": dict(self.metrics), "seconds": self.seconds,
                   "factor_seconds": self.factor_seconds, "index_seconds": self.index_seconds}
        text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        if path is not None:
            Path(path).write_text(text)
        return text

    @classmethod
    def load(cls, path):
        return cls.from_json(Path(path).read_text())

    @classmethod
    def from_json(cls, text):
        raw = json.loads(text)
        if raw["schema"] != 1:
            raise ValueError("unsupported_learner_schema")
        learner = cls(learn=raw["learn"], guide=raw["guide"])
        learner.rank_enabled = raw.get("rank_enabled", True)
        learner.graph = RecursiveLibrary.restore(json.dumps(raw["graph"]))
        learner.index = BehaviorIndex(learner.graph.lib)
        for context_name, tid, count in raw["usage"]:
            if tid not in learner.graph.lib.tokens or count < 0:
                raise ValueError("invalid_usage")
            learner.usage[context_name, tid] = count
        learner.rejected = {(sid, obs): {decode(e) for e in exprs} for sid, obs, exprs in raw["rejected"]}
        learner.failures = raw["failures"]
        learner.validated = set(raw["validated"])
        learner.pending = raw["pending"]
        learner.metrics = Counter(raw["metrics"])
        learner.seconds = raw["seconds"]
        learner.factor_seconds = raw["factor_seconds"]
        learner.index_seconds = raw["index_seconds"]
        return learner

    def inspector(self):
        return CognitiveInspector(self.graph)
