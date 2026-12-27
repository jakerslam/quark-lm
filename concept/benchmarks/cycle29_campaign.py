"""Matched ordinary-use trajectories, marginal forks and diagnostic experiments."""

from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import time
from types import SimpleNamespace

from concept.benchmarks.cycle29_tasks import workloads, stream, fingerprint
from concept.benchmarks.cycle28_novelty import equivalent
from concept.benchmarks.cycle28_families import printable
from concept.benchmarks.cycle28_search import family_solution
from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.bottom_up_synth import validate_and_register_token
from concept.quantitative.engine import eval_math_expr
from concept.quantitative.lazy_search import Budget, search
from concept.tokens.abstraction import FamilyIndex
from concept.tokens.autonomous_reasoner import AutonomousReasoner, SEARCH_LIMIT, PRIMITIVE_LIMIT, digest
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.tokens.recursive_library import scope_math, encode, references


class Cycle28Reasoner:
    """Cycle 28 family retrieval and promotion with the campaign's shared budget."""

    def __init__(self):
        self.lib = CognitiveTokenLibrary()
        self.families = FamilyIndex(self.lib)
        self.sources, self.validation = {}, {}
        self.index = BehaviorIndex(self.lib)
        self.validated = set()
        self.seconds = self.factor_seconds = self.index_seconds = 0.0
        self.metrics = {"constructed": 0, "evaluated": 0, "primitive_execs": 0, "call_execs": 0,
                        "verified": 0, "verification_failures": 0, "downstream_calls": 0}

    def solve(self, demos, names, scope=None):
        b = Budget(candidates=SEARCH_LIMIT, primitives=PRIMITIVE_LIMIT)
        expr = family_solution(self.families, demos, names, b)
        if expr is None:
            ids, info = self.index.retrieve(demos, len(names))
            b.descriptors += info["visited"]
            expr = search(demos, names, self.lib, ids, b, depth=4, bank_limit=24, schedule="flat")
        return expr, b, "cycle28", []

    def experience(self, sid, demos, held, names, promote=True):
        start = time.perf_counter()
        expr, b, _, active = self.solve(demos, names)
        calls = []
        ok = expr is not None and all(eval_math_expr(expr, e, self.lib, _on_op=b.operation,
                                                      _on_call=calls.append, _max_depth=64) == y for e, y in held)
        new = []
        if ok:
            self.validated.add(sid)
            tid = "tok:episode:" + sid
            if promote and tid not in self.lib.tokens:
                body = scope_math(expr)
                from concept.tokens.anti_unify import ExprNode, ParamVar
                if isinstance(body, ParamVar):
                    body = ExprNode("VAR", (body.name,))
                elif not isinstance(body, ExprNode):
                    body = ExprNode("CONST", (body,))
                status = validate_and_register_token(self.lib, tid, body, names, held,
                                                     provenance="ordinary_verified", strict=True,
                                                     on_op=b.operation)
                if status == "promoted_validated":
                    self.sources[tid] = (names, sid)
                    self.validation[tid] = held
                    t = time.perf_counter()
                    self.families.discover(self.sources, self.validation)
                    self.factor_seconds += time.perf_counter() - t
                    t = time.perf_counter()
                    self.index = BehaviorIndex(self.lib)
                    self.index_seconds += time.perf_counter() - t
                    new = [tid]
        for k in ("constructed", "evaluated", "primitive_execs", "call_execs"):
            self.metrics[k] += getattr(b, k)
        self.metrics["verified"] += int(ok)
        self.metrics["verification_failures"] += int(expr is not None and not ok)
        self.metrics["downstream_calls"] += len(set(calls))
        self.seconds += time.perf_counter() - start
        return {"correct": ok, "expression": encode(expr) if expr else None, "calls": calls,
                "promoted": new, "budget": b.snapshot(), "activated": active}

    def factor(self):
        return []

    def snapshot(self):
        payload = {"tokens": [t.to_dict() for t in self.lib.tokens.values()],
                   "families": [f.to_dict() for f in self.families.families.values()]}
        return {"validated": len(self.validated), "sources": len(self.sources), "abstractions": len(self.families.families),
                "seconds": self.seconds, "factoring_seconds": self.factor_seconds, "index_seconds": self.index_seconds,
                "storage_bytes": len(json.dumps(payload, sort_keys=True, default=str).encode()),
                "max_level": max((self.lib.dependency_depth(t) for t in self.lib.tokens), default=0), **self.metrics}


def evaluate(learner, tasks, seed):
    lib = learner.lib if isinstance(learner, Cycle28Reasoner) else learner.graph.lib
    rows = []
    for i, task in enumerate(tasks):
        demos, held = task.samples(seed * 1000 + i)
        start = time.perf_counter()
        expr, budget, _, activated = learner.solve(demos, task.names, scope=task.name)
        calls = []
        ok = expr is not None and all(eval_math_expr(expr, e, lib, _on_op=budget.operation,
                                                     _on_call=calls.append, _max_depth=64) == y for e, y in held)
        from concept.quantitative.selective_synth import count_expanded_ops
        depth = count_expanded_ops(expr, lib) if expr else 0
        def expanded_depth(n, seen=frozenset()):
            from concept.tokens.anti_unify import ExprNode
            if not isinstance(n, ExprNode):
                return 0
            if n.op == "CALL":
                tid = n.args[0]
                if tid in seen or tid not in lib.tokens:
                    return 0
                return 1 + max([expanded_depth(lib.tokens[tid].template, seen | {tid}),
                                *(expanded_depth(a, seen) for a in n.args[1:])])
            return (0 if n.op in ("VAR", "CONST") else 1) + max((expanded_depth(a, seen) for a in n.args), default=0)
        rows.append({"task": task.name, "kind": task.kind, "correct": ok, "expression": encode(expr) if expr else None,
                     "calls": calls, "activated": activated, "budget": budget.snapshot(),
                     "partition_hash": digest([demos, held]),
                     "expanded_operations": depth, "reasoning_depth": expanded_depth(expr),
                     "seconds": time.perf_counter() - start})
    return {"solved": sum(r["correct"] for r in rows), "total": len(rows), "tasks": rows}


def marginal(learner, seed):
    _, _, _, challenges = workloads()
    rows = []
    for i, (first, downstream) in enumerate(challenges):
        fork, control = deepcopy(learner), deepcopy(learner)
        demos, held = first.samples(seed * 100 + i)
        before = set(fork.graph.lib.tokens) if isinstance(fork, AutonomousReasoner) else set(fork.lib.tokens)
        source_was_present = first.name in fork.graph.sources if isinstance(fork, AutonomousReasoner) else (
            "tok:episode:" + first.name in fork.lib.tokens)
        acquired = fork.experience(first.name, demos, held, first.names, promote=True)
        if acquired["correct"] and not source_was_present and (not isinstance(fork, AutonomousReasoner) or fork.learn):
            fork.factor()
        lib = fork.graph.lib if isinstance(fork, AutonomousReasoner) else fork.lib
        control_lib = control.graph.lib if isinstance(control, AutonomousReasoner) else control.lib
        added = set(lib.tokens) - before
        if isinstance(fork, AutonomousReasoner):
            linked = set(references(fork.graph.sources[first.name].body)) if first.name in fork.graph.sources else set()
        else:
            linked = {"tok:episode:" + first.name}
        linked &= added
        dd, dh = downstream.samples(seed * 100 + i + 20)
        results = {}
        for name, state, state_lib in (("fork", fork, lib), ("control", control, control_lib)):
            expr, budget, _, _ = state.solve(dd, downstream.names, scope=downstream.name)
            calls = []
            ok = expr is not None and all(eval_math_expr(expr, e, state_lib, _on_op=budget.operation,
                                                          _on_call=calls.append, _max_depth=64) == y for e, y in dh)
            results[name] = {"correct": ok, "calls": calls, "new_calls": sorted(set(calls) & linked),
                             "expression": encode(expr) if expr else None, "budget": budget.snapshot()}
        rows.append({"challenge": first.name, "acquisition": acquired, "new_tokens": sorted(added),
                     "linked_new_tokens": sorted(linked),
                     "downstream": results,
                     "demonstrated_contribution": bool(results["fork"]["correct"] and results["fork"]["new_calls"]
                         and (not results["control"]["correct"] or results["fork"]["budget"]["evaluated"]
                              < results["control"]["budget"]["evaluated"]))})
    return rows


def run(progress=print):
    warm, pool, frozen, _ = workloads()
    overlap = {t.name: [p.name for p in warm + pool if equivalent(t.expr, p.expr) is not False] for t in frozen}
    modes = ("A_foundational", "B_cycle28", "C_recursive", "D_autonomous", "E_guided")
    seeds = []
    for seed in (2901, 2902, 2903):
        learners = {"A_foundational": AutonomousReasoner(learn=False), "B_cycle28": Cycle28Reasoner(),
                    "C_recursive": AutonomousReasoner(), "D_autonomous": AutonomousReasoner(),
                    "E_guided": AutonomousReasoner(guide=True)}
        learners["E_guided"].rank_enabled = False
        for i, task in enumerate(warm):
            demos, held = task.samples(seed * 1000 + i)
            for mode, learner in learners.items():
                learner.experience(task.name, demos, held, task.names, promote=mode != "A_foundational")
        for learner in learners.values():
            t = time.perf_counter()
            learner.factor()
            learner.seconds += time.perf_counter() - t
        learners["C_recursive"].learn = False
        equal_warm_graphs = len({learners[m].graph.serialized() for m in
                                 ("C_recursive", "D_autonomous", "E_guided")}) == 1
        learners["E_guided"].rank_enabled = True
        warmup = {m: l.snapshot() for m, l in learners.items()}
        checkpoints, episodes = {}, {m: [] for m in modes}
        for i, task in enumerate(stream(seed) + [None]):
            if i in (0, 10, 30, 100):
                progress(f"Cycle 29 seed {seed}, checkpoint {i}")
                checkpoints[str(i)] = {}
                for mode, learner in learners.items():
                    checkpoints[str(i)][mode] = {"state": learner.snapshot(),
                        "frozen": evaluate(learner, frozen, seed),
                        "marginal": marginal(learner, seed + i)}
            if task is None:
                break
            demos, held = task.samples(seed * 2000 + i)
            for mode, learner in learners.items():
                prior = set(learner.lib.tokens if isinstance(learner, Cycle28Reasoner) else learner.graph.lib.tokens)
                result = learner.experience(task.name, demos, held, task.names,
                                            promote=mode in ("B_cycle28", "D_autonomous", "E_guided"))
                result["prior_calls"] = sorted(set(result["calls"]) & prior)
                episodes[mode].append({"task": task.name, "partition_hash": digest([demos, held]), **result})
        seeds.append({"seed": seed, "warmup": warmup, "identical_recursive_warm_graphs": equal_warm_graphs,
                      "checkpoints": checkpoints, "episodes": episodes})
    return printable({"workload_hash": fingerprint(), "frozen_overlap": overlap, "seeds": seeds,
                      "limits": {"candidates": SEARCH_LIMIT, "primitives": PRIMITIVE_LIMIT},
                      "notes": ["Warmup is shared ordinary problem solving and its costs are included in state totals.",
                                "Marginal forks are discarded. Evaluation does not update guidance or the library.",
                                "Source IDs denote problem identities. Only actual executed calls count as reuse."]})
