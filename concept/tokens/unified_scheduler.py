"""Unified Cost-Aware Cognitive Agenda Scheduler (Cycle 33).

Replaces rigid sequential stages (which caused Cycle 32's greedy acquired inversion to
starve foundational `ADD` on `h_of_f_g`) with ONE simple, inspectable priority agenda
over foundational primitives, acquired capabilities, dynamic forward compositions, and
derived exact linear inverses.

Pure Python, zero PyTorch, zero Rust, zero Core changes.

Policies:
  - "fixed_interleave":   1:1 alternating primitive vs acquired expansion (zero starvation)
  - "cost_guided":        best-first by `(expanded_cost + call_overhead, depth, seq)`
  - "constraint_guided":  cost_guided + cheap observable constraint filtering before exec
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import heapq
from itertools import count
import time
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.abstraction import Linear, linear_form
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import NUMBER, LOGIC, Term, Work, apply, inverse
from concept.tokens.recursive_library import run_expression


def expanded_op_cost(expr: Any, lib: Any, _seen: frozenset[str] = frozenset()) -> int:
    """Distinguish representational length from actual expanded primitive execution cost."""
    if not isinstance(expr, E):
        return 0
    if expr.op in ("VAR", "CONST", "BOOL"):
        return 0
    if expr.op == "CALL" and lib is not None and expr.args:
        tid = str(expr.args[0])
        arg_c = sum(expanded_op_cost(a, lib, _seen) for a in expr.args[1:])
        if tid not in lib.tokens or tid in _seen:
            return 1 + arg_c
        return 1 + expanded_op_cost(lib.tokens[tid].template, lib, _seen | {tid}) + arg_c
    return 1 + sum(expanded_op_cost(a, lib, _seen) for a in expr.args)


def _derive_linear_inverse(tid: str, lib: Any) -> tuple[Fraction, Fraction] | None:
    if lib is None or tid not in lib.tokens:
        return None
    tok = lib.tokens[tid]
    if len(tok.param_names) != 1 or any(t == "callable" for _, t in tok.template.variables_typed()):
        return None
    pname = tok.param_names[0]
    try:
        form = linear_form(tok.template, {pname: Linear(Fraction(0), (Fraction(1),))}, 1, lib)
        a, b = form.coefficients[0], form.constant
        if a == 0:
            return None
        return (a, b)
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        return None


def _expr_signature(expr: Any) -> str:
    return expr.pretty() if isinstance(expr, E) else repr(expr)


@dataclass
class SchedulerMetrics:
    policy: str
    solved: bool
    candidates_constructed: int
    candidates_evaluated: int
    prim_executions: int
    call_executions: int
    inverse_derivations: int
    inverse_executions: int
    queue_peak: int
    scheduler_overhead_ms: float
    total_ms: float
    acquired_calls_used: list[str]
    acquired_to_acquired: bool
    trace: list[dict[str, Any]] = field(default_factory=list)


class UnifiedScheduler:
    """Single cost-aware priority agenda unifying forward composition & backward inversion."""

    def __init__(
        self,
        lib: Any = None,
        domains: dict[str, str] | None = None,
        *,
        policy: str = "cost_guided",
        index: Any = None,
        recent_reserve: int = 8,
        acquisition_order: list[str] | None = None,
        max_depth: int = 5,
        keep_alternatives: int = 1,
    ) -> None:
        self.lib = lib
        self.domains = domains or {}
        self.policy = policy
        self.index = index
        self.recent_reserve = recent_reserve
        self.acquisition_order = acquisition_order
        self.max_depth = max_depth
        self.keep_alternatives = max(1, keep_alternatives)

    def _eval_expr(self, expr: E, envs: list[dict[str, Any]], domain: str, w: Work) -> tuple[Any, ...] | None:
        if domain == "number":
            vals = []
            for e in envs:
                r = eval_math_expr(expr, e, self.lib, _max_depth=64, _on_op=w.operation)
                if isinstance(r, MathError):
                    return None
                vals.append(r)
            return tuple(vals)
        vals_l = []
        for e in envs:
            tr: list[tuple[str, str]] = []
            try:
                vals_l.append(run_expression(expr, e, self.lib, "logic", trace=tr))
            except Exception:
                return None
            for kind, opname in tr:
                w.operation("CALL" if kind == "CALL" else opname)
        return tuple(vals_l)

    def solve(
        self,
        demos: list[tuple[dict[str, Any], Any]],
        names: tuple[str, ...],
        domain: str = "number",
        work: Work | None = None,
        excluded: frozenset[str] = frozenset(),
    ) -> tuple[E | None, SchedulerMetrics]:
        t_start = time.perf_counter()
        t_sched = 0.0
        w = work or Work()
        envs = [e for e, _ in demos]
        target = tuple(y for _, y in demos)
        ops = NUMBER if domain == "number" else LOGIC

        def blocked(tid: str, seen: frozenset[str] = frozenset()) -> bool:
            if tid in excluded or tid in seen:
                return True
            if self.lib is None or tid not in self.lib.tokens:
                return True
            return any(blocked(d, seen | {tid}) for d in self.lib.tokens[tid].dependencies if d in self.lib.tokens)

        # 1. Selective retrieval (index + stable recency reserve)
        ids: list[str] = []
        if self.lib is not None:
            if self.index and domain == "number":
                for arity in (1, 2, 3):
                    found, info = self.index.retrieve(demos, arity, limit=12)
                    ids.extend(found)
                    w.retrieved += info["visited"]
                if self.recent_reserve > 0:
                    src_order = self.acquisition_order if self.acquisition_order else list(self.lib.tokens)
                    recent = [
                        tid for tid in reversed(src_order)
                        if tid in self.lib.tokens and self.domains.get(tid) == domain and not blocked(tid)
                    ]
                    ids.extend(recent[:self.recent_reserve])
                ids = list(dict.fromkeys(ids))
            else:
                ids = [tid for tid in self.lib.tokens if self.domains.get(tid) == domain and not blocked(tid)]
        w.retrieved_ids = list(ids)

        # Filter callable unary & binary tokens
        unary_toks: list[tuple[str, int]] = []
        binary_toks: list[tuple[str, int]] = []
        inverses: list[tuple[str, Fraction, Fraction, int]] = []
        inv_derivations = 0
        if self.lib is not None:
            for tid in ids:
                if self.domains.get(tid) != domain or blocked(tid):
                    continue
                tok = self.lib.tokens[tid]
                if any(t == "callable" for _, t in tok.template.variables_typed()):
                    continue
                ec = expanded_op_cost(tok.template, self.lib)
                if len(tok.param_names) == 1:
                    unary_toks.append((tid, ec))
                    if domain == "number":
                        inv_derivations += 1
                        lin = _derive_linear_inverse(tid, self.lib)
                        if lin is not None:
                            inverses.append((tid, lin[0], lin[1], ec))
                elif len(tok.param_names) == 2:
                    binary_toks.append((tid, ec))

        # 2. Seed leaves into dynamic forward bank (supports `keep_alternatives` per signature!)
        bank_by_vals: dict[tuple[Any, ...], list[Term]] = {}
        seen_exprs: set[str] = set()
        terms_list: list[Term] = []

        def _insert(term: Term) -> bool:
            es = _expr_signature(term.expr)
            if es in seen_exprs:
                return False
            seen_exprs.add(es)
            bucket = bank_by_vals.setdefault(term.values, [])
            if len(bucket) < self.keep_alternatives:
                bucket.append(term)
                terms_list.append(term)
            else:
                # Replace worst if strictly cheaper
                worst_i = max(range(len(bucket)), key=lambda i: (bucket[i].cost, bucket[i].depth))
                if (term.cost, term.depth) < (bucket[worst_i].cost, bucket[worst_i].depth):
                    bucket[worst_i] = term
                    terms_list.append(term)
            return term.values == target

        leaves: list[Term] = [Term(E("VAR", (n,)), tuple(e[n] for e in envs), 0, 0) for n in names]
        if domain == "number":
            leaves += [Term(E("CONST", (c,)), (Fraction(c),) * len(demos), 0, 0) for c in (1, 2, 3)]
        else:
            leaves += [Term(E("BOOL", (c,)), (c,) * len(demos), 0, 0) for c in (False, True)]

        for lf in leaves:
            w.constructed += 1
            w.evaluated += 1
            if _insert(lf):
                return self._finish(lf.expr, True, w, inv_derivations, 0, 0, t_sched, t_start, [])

        # 3. Unified Priority Agenda (heap of reasoning opportunities!)
        seq = count()
        prim_heap: list[tuple[int, int, int, str, Any]] = []
        acq_heap: list[tuple[int, int, int, str, Any]] = []
        queue_peak = 0
        trace: list[dict[str, Any]] = []

        def _push(kind: str, prio: int, depth_v: int, payload: Any) -> None:
            nonlocal queue_peak
            item = (prio, depth_v, next(seq), kind, payload)
            if kind in ("acquired_call", "acquired_inverse"):
                heapq.heappush(acq_heap, item)
            else:
                heapq.heappush(prim_heap, item)
            sz = len(prim_heap) + len(acq_heap)
            if sz > queue_peak:
                queue_peak = sz

        def _expand_term_opportunities(t: Term) -> None:
            if t.depth >= self.max_depth:
                return
            # Acquire unary calls on this term (DYNAMIC: includes newly created non-leaf terms!)
            for tid, ec in unary_toks[:8]:
                p = ec + t.cost if self.policy != "fixed_interleave" else t.depth + 1
                _push("acquired_call", p, t.depth + 1, (tid, (t,)))
            # Acquire binary calls combining `t` with top existing terms (bounded!)
            for tid, ec in binary_toks[:4]:
                for other in terms_list[:8]:
                    p = ec + t.cost + other.cost if self.policy != "fixed_interleave" else t.depth + other.depth + 1
                    _push("acquired_call", p, 1 + max(t.depth, other.depth), (tid, (t, other)))
                    if other is not t:
                        _push("acquired_call", p, 1 + max(t.depth, other.depth), (tid, (other, t)))
            # Foundational primitive combinations with bounded peers
            for opname in ops:
                if opname == "NOT":
                    if isinstance(t.expr, E) and t.expr.op == "NOT":
                        continue
                    _push("primitive", 1 + t.cost, t.depth + 1, ("NOT", (t,)))
                else:
                    for other in terms_list[:10]:
                        if opname in ("ADD", "MUL", "AND", "OR") and id(other) < id(t):
                            continue
                        p = 1 + t.cost + other.cost if self.policy != "fixed_interleave" else t.depth + other.depth + 1
                        _push("primitive", p, 1 + max(t.depth, other.depth), (opname, (t, other)))

        # Seed initial agenda from leaves + derived linear inverses (queued, NOT greedy!)
        t0_s = time.perf_counter()
        for lf in leaves:
            _expand_term_opportunities(lf)
        # Queue single-step derived linear inverse targets as matchable sub-goals!
        inv_targets: list[tuple[str, tuple[Fraction, ...], int]] = []
        if domain == "number":
            for tid, a, b, ec in inverses:
                sub = tuple((g - b) / a for g in target)
                if sub != target:
                    inv_targets.append((tid, sub, ec))
                    _push("acquired_inverse", ec + 1, 1, (tid, sub))
        t_sched += (time.perf_counter() - t0_s) * 1000.0

        # Track whether any created term matches a queued inverse sub-goal!
        inv_by_sub: dict[tuple[Any, ...], list[str]] = {}
        for tid, sub, _ in inv_targets:
            inv_by_sub.setdefault(sub, []).append(tid)

        step_idx = 0
        inv_execs = 0
        while (prim_heap or acq_heap) and w.evaluated < w.limit and w.spent() < w.primitive_limit:
            t0_s = time.perf_counter()
            if self.policy == "fixed_interleave":
                use_acq = (step_idx % 2 == 1 and bool(acq_heap)) or (not prim_heap)
                item = heapq.heappop(acq_heap if use_acq else prim_heap)
            else:
                if prim_heap and acq_heap:
                    item = heapq.heappop(acq_heap if acq_heap[0][:3] < prim_heap[0][:3] else prim_heap)
                elif acq_heap:
                    item = heapq.heappop(acq_heap)
                else:
                    item = heapq.heappop(prim_heap)
            step_idx += 1
            t_sched += (time.perf_counter() - t0_s) * 1000.0

            prio, d_v, _, kind, payload = item

            if kind == "acquired_inverse":
                tid, sub_goal = payload
                inv_execs += 1
                w.inverse(len(demos))
                # Check if sub_goal is ALREADY in bank!
                bucket = bank_by_vals.get(sub_goal)
                if bucket:
                    arg_t = bucket[0]
                    expr = E("CALL", (tid, arg_t.expr))
                    w.constructed += 1
                    w.evaluated += 1
                    vals = self._eval_expr(expr, envs, domain, w)
                    if vals == target:
                        if len(trace) < 16:
                            trace.append({"step": step_idx, "kind": kind, "tid": tid, "prio": prio, "hit": True})
                        return self._finish(expr, True, w, inv_derivations, inv_execs, queue_peak, t_sched, t_start, trace)
                continue

            if kind == "acquired_call":
                tid, arg_terms = payload
                expr = E("CALL", (tid, *(a.expr for a in arg_terms)))
            else:
                opname, arg_terms = payload
                expr = E(opname, tuple(a.expr for a in arg_terms))

            if _expr_signature(expr) in seen_exprs:
                continue

            # Optional constraint filtering for "constraint_guided"
            if self.policy == "constraint_guided" and kind == "primitive" and domain == "number":
                opname, arg_terms = payload
                if opname == "DIV" and any(v == 0 for v in arg_terms[1].values):
                    continue

            w.constructed += 1
            w.evaluated += 1
            vals = self._eval_expr(expr, envs, domain, w)
            if vals is None:
                continue

            new_t = Term(expr, vals, prio, d_v)
            if vals == target:
                if len(trace) < 16:
                    trace.append({"step": step_idx, "kind": kind, "prio": prio, "expr": expr.pretty(), "hit": True})
                return self._finish(expr, True, w, inv_derivations, inv_execs, queue_peak, t_sched, t_start, trace)

            # Immediate inverse closure: if this newly built term satisfies ANY queued acquired inverse sub-goal!
            if vals in inv_by_sub:
                for itid in inv_by_sub[vals]:
                    w.constructed += 1
                    w.evaluated += 1
                    inv_execs += 1
                    c_expr = E("CALL", (itid, expr))
                    c_vals = self._eval_expr(c_expr, envs, domain, w)
                    if c_vals == target:
                        if len(trace) < 16:
                            trace.append({"step": step_idx, "kind": "acquired_inverse_hit", "tid": itid, "hit": True})
                        return self._finish(c_expr, True, w, inv_derivations, inv_execs, queue_peak, t_sched, t_start, trace)

            t0_s = time.perf_counter()
            if _insert(new_t) is False and len(terms_list) <= 40:
                _expand_term_opportunities(new_t)
            t_sched += (time.perf_counter() - t0_s) * 1000.0

        return self._finish(None, False, w, inv_derivations, inv_execs, queue_peak, t_sched, t_start, trace)

    def _finish(
        self,
        expr: E | None,
        solved: bool,
        w: Work,
        inv_derivations: int,
        inv_execs: int,
        queue_peak: int,
        sched_ms: float,
        t_start: float,
        trace: list[dict[str, Any]],
    ) -> tuple[E | None, SchedulerMetrics]:
        calls: list[str] = []
        a2a = False
        if expr is not None:
            def _walk(n: Any, depth_c: int = 0) -> None:
                nonlocal a2a
                if isinstance(n, E):
                    if n.op == "CALL" and n.args:
                        calls.append(str(n.args[0]))
                        if depth_c > 0:
                            a2a = True
                        for a in n.args[1:]:
                            _walk(a, depth_c + 1)
                    else:
                        for a in n.args:
                            _walk(a, depth_c)
            _walk(expr)
        return expr, SchedulerMetrics(
            policy=self.policy,
            solved=solved,
            candidates_constructed=w.constructed,
            candidates_evaluated=w.evaluated,
            prim_executions=w.primitives,
            call_executions=w.calls,
            inverse_derivations=inv_derivations,
            inverse_executions=inv_execs,
            queue_peak=queue_peak,
            scheduler_overhead_ms=round(sched_ms, 4),
            total_ms=round((time.perf_counter() - t_start) * 1000.0, 4),
            acquired_calls_used=list(dict.fromkeys(calls)),
            acquired_to_acquired=a2a,
            trace=trace,
        )
