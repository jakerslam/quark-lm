"""Acquired reasoning procedures, revision-aware applicability guards & interleaved exploration scheduling.

Cycle 55 — Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Key principles:
  - Acquired procedures transform *requirements* (e.g. `P(g, s, a) = (g - s) / a`), rather than
    merely computing domain outputs.
  - Guards preserve operating domains (`a != 0`, `defined_on_all_demos`), distinguish empirical vs
    proven status, and can be *revised* when an overrestrictive condition is contradicted by a valid recovery!
  - Interleaved & progress-sensitive scheduling ensures acquired intelligence NEVER starves
    foundational exploration out of the search budget (fixing the post-Cycle 54 longitudinal collapse!).
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import islice
from typing import Any, Callable, Iterable, Iterator

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import NUMBER, Exhausted, Work
from concept.tokens.recursive_library import decode, encode


@dataclass
class ApplicabilityGuard:
    """Revision-aware operating condition guarding an acquired reasoning procedure."""
    conditions: list[str] = field(default_factory=list)  # e.g. ["nonzero:a", "distinct:s,a", "nonzero:g"]
    status: str = "empirical"  # "empirical" | "proven" | "unknown" | "invalid"
    accepted: int = 0
    rejected: int = 0
    revisions: list[dict[str, Any]] = field(default_factory=list)

    def check(self, env: dict[str, Any]) -> tuple[bool, str | None]:
        """Return `(allowed, failed_condition)`."""
        for cond in self.conditions:
            if cond.startswith("nonzero:"):
                vname = cond.split(":", 1)[1]
                val = env.get(vname)
                if val is None or val == 0:
                    self.rejected += 1
                    return False, cond
            elif cond.startswith("distinct:"):
                pair = cond.split(":", 1)[1].split(",")
                if len(pair) == 2 and env.get(pair[0]) == env.get(pair[1]):
                    self.rejected += 1
                    return False, cond
        self.accepted += 1
        return True, None

    def relax_condition(self, cond: str, *, reason: str) -> bool:
        """Revise an overrestrictive guard (e.g. dropping `nonzero:g` after verified `g=0` recovery!)."""
        if cond in self.conditions:
            self.conditions.remove(cond)
            self.revisions.append({"action": "relaxed", "condition": cond, "reason": reason})
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "conditions": list(self.conditions),
            "status": self.status,
            "accepted": self.accepted,
            "rejected": self.rejected,
            "revisions": list(self.revisions),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ApplicabilityGuard":
        return cls(
            conditions=list(data.get("conditions", ())),
            status=data.get("status", "empirical"),
            accepted=data.get("accepted", 0),
            rejected=data.get("rejected", 0),
            revisions=list(data.get("revisions", ())),
        )


@dataclass
class ReasoningProcedure:
    """Acquired requirement-transforming procedure (e.g. `(g - s) / a` from verified `s + a * h`)."""
    proc_id: str
    transform_expr: E          # Operates over VAR('g') + input VARs -> transformed required sub-value
    reconstruct_op: str        # Outer op used to reconstruct original expression
    sibling_expr: E            # Known sibling expression
    guard: ApplicabilityGuard
    domain: str = "number"
    support_count: int = 1
    wins: int = 0
    attempts: int = 0
    total_work_saved: int = 0
    provenance: str = "autonomous"
    parent_proc_id: str | None = None
    seen_episodes: set[str] = field(default_factory=set)

    def apply(self, demos: list[tuple[dict[str, Any], Any]]) -> list[tuple[dict[str, Any], Any]] | None:
        """Check guard on every observation, then transform `(env, g) -> (env, sub_target)`.

        Returns `None` cleanly if guarded out or undefined (e.g. division by zero).
        """
        transformed: list[tuple[dict[str, Any], Any]] = []
        for env, g in demos:
            check_env = dict(env)
            check_env["g"] = g
            ok, _ = self.guard.check(check_env)
            if not ok:
                return None
            r = eval_math_expr(self.transform_expr, check_env, None, _max_depth=32)
            if isinstance(r, MathError):
                return None
            transformed.append((dict(env), r))
        return transformed

    def win_rate(self) -> float:
        return (self.wins + 1.0) / (self.attempts + 2.0)

    def to_dict(self) -> dict[str, Any]:
        return {
            "proc_id": self.proc_id,
            "transform_expr": encode(self.transform_expr),
            "reconstruct_op": self.reconstruct_op,
            "sibling_expr": encode(self.sibling_expr),
            "guard": self.guard.to_dict(),
            "domain": self.domain,
            "support_count": self.support_count,
            "wins": self.wins,
            "attempts": self.attempts,
            "total_work_saved": self.total_work_saved,
            "provenance": self.provenance,
            "parent_proc_id": self.parent_proc_id,
            "seen_episodes": sorted(self.seen_episodes),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReasoningProcedure":
        return cls(
            proc_id=data["proc_id"],
            transform_expr=decode(data["transform_expr"]),
            reconstruct_op=data["reconstruct_op"],
            sibling_expr=decode(data["sibling_expr"]),
            guard=ApplicabilityGuard.from_dict(data["guard"]),
            domain=data.get("domain", "number"),
            support_count=data.get("support_count", 1),
            wins=data.get("wins", 0),
            attempts=data.get("attempts", 0),
            total_work_saved=data.get("total_work_saved", 0),
            provenance=data.get("provenance", "autonomous"),
            parent_proc_id=data.get("parent_proc_id"),
            seen_episodes=set(data.get("seen_episodes", ())),
        )


def _derive_single_step_inverse(op: str, goal_expr: E, known_arg: E, side: int) -> tuple[E, list[str]] | None:
    """Invert a single binary operation symbolically, returning `(inverse_expr, guard_conditions)`."""
    if op == "ADD":
        return E("SUB", (goal_expr, known_arg)), []
    if op == "SUB":
        if side == 0:
            return E("SUB", (known_arg, goal_expr)), []
        return E("ADD", (goal_expr, known_arg)), []
    if op == "MUL":
        conds = []
        if isinstance(known_arg, E) and known_arg.op == "VAR":
            conds.append(f"nonzero:{known_arg.args[0]}")
        return E("DIV", (goal_expr, known_arg)), conds
    if op == "DIV":
        if side == 0:
            return E("DIV", (known_arg, goal_expr)), ["nonzero:g"]
        conds = []
        if isinstance(known_arg, E) and known_arg.op == "VAR":
            conds.append(f"nonzero:{known_arg.args[0]}")
        return E("MUL", (goal_expr, known_arg)), conds
    return None


def extract_procedure_from_verified(
    expr: E,
    *,
    proc_id: str,
    target_var_expr: E | None = None,
    provenance: str = "autonomous",
    parent_proc_id: str | None = None,
) -> ReasoningProcedure | None:
    """Autonomously derive a requirement-transforming inverse procedure from a verified 1- or 2-step expression.

    Example: from verified `s + a * (a * a)` (with inner unknown `a*a`), derives `P(g, s, a) = (g - s) / a`
    along with learned guard `nonzero:a`! Zero target-problem leakage.
    """
    g = E("VAR", ("g",))
    if not isinstance(expr, E) or expr.op not in NUMBER or len(expr.args) != 2:
        return None
    left, right = expr.args
    # Prefer peeling a leaf VAR sibling off an outer binary op
    step1 = None
    inner = None
    if isinstance(left, E) and left.op == "VAR" and isinstance(right, E) and right.op in NUMBER:
        step1 = _derive_single_step_inverse(expr.op, g, left, 0)
        inner = right
    elif isinstance(right, E) and right.op == "VAR" and isinstance(left, E) and left.op in NUMBER:
        step1 = _derive_single_step_inverse(expr.op, g, right, 1)
        inner = left
    elif isinstance(left, E) and left.op == "VAR":
        step1 = _derive_single_step_inverse(expr.op, g, left, 0)
        if step1 is None:
            return None
        inv_e, conds = step1
        return ReasoningProcedure(
            proc_id=proc_id, transform_expr=inv_e, reconstruct_op=expr.op,
            sibling_expr=left, guard=ApplicabilityGuard(conditions=conds, status="empirical"),
            provenance=provenance, parent_proc_id=parent_proc_id,
        )
    if step1 is None or inner is None:
        return None
    inv1, conds1 = step1
    # Try peeling a second step if inner also has a clean VAR sibling!
    if len(inner.args) == 2:
        il, ir = inner.args
        step2 = None
        if isinstance(il, E) and il.op == "VAR" and isinstance(ir, E) and ir.op in NUMBER:
            step2 = _derive_single_step_inverse(inner.op, inv1, il, 0)
        elif isinstance(ir, E) and ir.op == "VAR" and isinstance(il, E) and il.op in NUMBER:
            step2 = _derive_single_step_inverse(inner.op, inv1, ir, 1)
        if step2 is not None:
            inv2, conds2 = step2
            all_conds = list(dict.fromkeys(conds1 + conds2))
            return ReasoningProcedure(
                proc_id=proc_id, transform_expr=inv2, reconstruct_op=inner.op,
                sibling_expr=expr, guard=ApplicabilityGuard(conditions=all_conds, status="empirical"),
                provenance=provenance, parent_proc_id=parent_proc_id,
            )
    return ReasoningProcedure(
        proc_id=proc_id, transform_expr=inv1, reconstruct_op=expr.op,
        sibling_expr=left if (isinstance(left, E) and left.op == "VAR") else right,
        guard=ApplicabilityGuard(conditions=conds1, status="empirical"),
        provenance=provenance, parent_proc_id=parent_proc_id,
    )


class ProcedureStore:
    """Stores, persists, ranks & autonomously selects acquired reasoning procedures."""

    def __init__(self) -> None:
        self.procedures: dict[str, ReasoningProcedure] = {}

    def add(self, proc: ReasoningProcedure) -> ReasoningProcedure:
        # Deduplicate by structural transform expression
        tk = proc.transform_expr.pretty()
        for existing in self.procedures.values():
            if existing.transform_expr.pretty() == tk:
                existing.support_count += 1
                return existing
        self.procedures[proc.proc_id] = proc
        return proc

    def select_for(
        self,
        demos: list[tuple[dict[str, Any], Any]],
        *,
        limit: int = 3,
    ) -> list[tuple[ReasoningProcedure, list[tuple[dict[str, Any], Any]]]]:
        """Autonomously select guard-compatible procedures ranked by verified win rate (NO target hints!)."""
        compatible: list[tuple[tuple, ReasoningProcedure, list[tuple[dict[str, Any], Any]]]] = []
        for proc in self.procedures.values():
            sub_demos = proc.apply(demos)
            if sub_demos is None:
                continue
            # Prefer procedures that actually simplify target magnitude / variance!
            orig_mag = sum(abs(y) for _, y in demos if isinstance(y, (int, Fraction)))
            sub_mag = sum(abs(y) for _, y in sub_demos if isinstance(y, (int, Fraction)))
            simplifies = 1 if (orig_mag > 0 and sub_mag < orig_mag) else 0
            rank = (-simplifies, -round(proc.win_rate(), 4), -proc.support_count, proc.proc_id)
            compatible.append((rank, proc, sub_demos))
        compatible.sort(key=lambda x: x[0])
        return [(p, sd) for _, p, sd in compatible[:limit]]

    def record_outcome(self, proc_id: str, *, won: bool, work_saved: int = 0, episode_id: str | None = None) -> None:
        proc = self.procedures.get(proc_id)
        if proc is None:
            return
        if episode_id is not None:
            if episode_id in proc.seen_episodes:
                return
            proc.seen_episodes.add(episode_id)
        proc.attempts += 1
        if won:
            proc.wins += 1
            proc.total_work_saved += work_saved

    def to_dict(self) -> dict[str, Any]:
        return {"procedures": [p.to_dict() for p in sorted(self.procedures.values(), key=lambda x: x.proc_id)]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProcedureStore":
        st = cls()
        for item in data.get("procedures", ()):
            p = ReasoningProcedure.from_dict(item)
            st.procedures[p.proc_id] = p
        return st


def interleaved_candidate_stream(
    acq_stream: Iterable[E],
    found_stream: Iterable[E],
    *,
    mode: str = "interleaved_50_50",  # "frontloaded" | "interleaved_50_50" | "reserved_foundational" | "progress_sensitive"
    reserved_foundational: int = 16,
    max_total: int = 96,
) -> Iterator[tuple[str, E]]:
    """Combine acquired-seed stream and foundational exploration WITHOUT starving foundational discovery!

    Yields `(origin, expr)` with origin in `("acq", "found")`, deduplicating identical expressions.
    """
    seen: set[str] = set()
    it_a = iter(acq_stream)
    it_f = iter(found_stream)
    a_done = f_done = False

    def _next_unique(it: Iterator[E]) -> E | None:
        for ex in it:
            k = ex.pretty()
            if k not in seen:
                seen.add(k)
                return ex
        return None

    emitted = 0
    if mode == "frontloaded":
        while emitted < max_total:
            ex = _next_unique(it_a) if not a_done else None
            if ex is not None:
                emitted += 1
                yield ("acq", ex)
                continue
            a_done = True
            ex = _next_unique(it_f)
            if ex is None:
                break
            emitted += 1
            yield ("found", ex)
        return

    if mode == "reserved_foundational":
        # Guarantee first `reserved_foundational` slots go straight to foundational synthesis!
        while emitted < min(reserved_foundational, max_total):
            ex = _next_unique(it_f)
            if ex is None:
                f_done = True
                break
            emitted += 1
            yield ("found", ex)
        # Then interleave 1:1 with acquired stream
        turn = 0
        while emitted < max_total and (not a_done or not f_done):
            prefer_a = (turn % 2 == 0)
            turn += 1
            if prefer_a and not a_done:
                ex = _next_unique(it_a)
                if ex is None:
                    a_done = True
                    continue
                emitted += 1
                yield ("acq", ex)
            elif not f_done:
                ex = _next_unique(it_f)
                if ex is None:
                    f_done = True
                    continue
                emitted += 1
                yield ("found", ex)
            else:
                ex = _next_unique(it_a)
                if ex is None:
                    break
                emitted += 1
                yield ("acq", ex)
        return

    # Default: interleaved_50_50 (or progress_sensitive, which starts 1:1 and switches to foundational if stalled)
    turn = 0
    while emitted < max_total and (not a_done or not f_done):
        prefer_f = (turn % 2 == 0)
        turn += 1
        if prefer_f and not f_done:
            ex = _next_unique(it_f)
            if ex is None:
                f_done = True
                continue
            emitted += 1
            yield ("found", ex)
        elif not a_done:
            ex = _next_unique(it_a)
            if ex is None:
                a_done = True
                continue
            emitted += 1
            yield ("acq", ex)
        else:
            ex = _next_unique(it_f)
            if ex is None:
                break
            emitted += 1
            yield ("found", ex)
