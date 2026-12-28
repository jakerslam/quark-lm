"""Unified Bidirectional Cognitive Agenda Scheduler (Cycle 34).

Resolves Cycle 33 Audit Findings A–G inside ONE general reasoning substrate:
  - Finding A: Active recursive backward objectives (`goal_table` continuations +
               meet-in-the-middle closure across arbitrary depth chains!)
  - Finding B: Cost- & signature-ordered argument selection (no static insertion slices!)
  - Finding C: Explicit admission outcomes ("admitted" | "replaced" | "duplicate" | "rejected")
               — rejected/duplicate terms never expand further opportunities!
  - Finding D: Real algebraic & domain constraint filtering in `constraint_guided`
               (div-by-zero, identity ops, self-sub zero, etc.)
  - Finding E: Deterministic structural ordering (zero Python `id()` comparisons!)
  - Finding F: Separate `intrinsic_cost` from scheduling priority
  - Finding G: Accurate AST nesting & execution-based `acquired_to_acquired` reporting

Pure Python, zero PyTorch, zero Rust, zero Core changes.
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
from concept.tokens.constructive_reasoner import NUMBER, LOGIC, Term, Work, inverse
from concept.tokens.recursive_library import run_expression


def expanded_op_cost(
    expr: Any,
    lib: Any,
    _seen: frozenset[str] = frozenset(),
    _memo: dict[Any, int] | None = None,
) -> int:
    """Actual expanded primitive execution cost (distinct from AST node count)."""
    if not isinstance(expr, E):
        return 0
    if expr.op in ("VAR", "CONST", "BOOL"):
        return 0
    key = (expr, _seen) if _memo is not None else None
    if _memo is not None and key in _memo:
        return _memo[key]
    if expr.op == "CALL" and lib is not None and expr.args:
        tid = str(expr.args[0])
        arg_c = sum(expanded_op_cost(a, lib, _seen, _memo) for a in expr.args[1:])
        if tid not in lib.tokens or tid in _seen:
            val = 1 + arg_c
        else:
            val = 1 + expanded_op_cost(lib.tokens[tid].template, lib, _seen | {tid}, _memo) + arg_c
    else:
        val = 1 + sum(expanded_op_cost(a, lib, _seen, _memo) for a in expr.args)
    if _memo is not None:
        _memo[key] = val
    return val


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


def _call_stats(expr: E | None) -> tuple[list[str], int, bool]:
    """Return (unique_call_ids, max_call_nesting, is_acquired_to_acquired)."""
    if expr is None:
        return [], 0, False
    ids: list[str] = []
    max_nest = 0

    def _walk(n: Any, nest: int = 0) -> None:
        nonlocal max_nest
        if isinstance(n, E):
            if n.op == "CALL" and n.args:
                ids.append(str(n.args[0]))
                cur = nest + 1
                if cur > max_nest:
                    max_nest = cur
                for a in n.args[1:]:
                    _walk(a, cur)
            else:
                for a in n.args:
                    _walk(a, nest)

    _walk(expr, 0)
    return list(dict.fromkeys(ids)), max_nest, (max_nest >= 2)


@dataclass
class SchedulerMetrics:
    policy: str
    solved: bool
    candidates_constructed: int
    candidates_evaluated: int
    duplicates_rejected: int
    constraints_pruned: int
    prim_executions: int
    call_executions: int
    inverse_derivations: int
    inverse_executions: int
    goals_expanded: int
    meet_in_middle_hits: int
    queue_peak: int
    scheduler_overhead_ms: float
    total_ms: float
    acquired_calls_used: list[str]
    max_call_nesting: int
    acquired_to_acquired: bool
    trace: list[dict[str, Any]] = field(default_factory=list)
    activation_stats: dict[str, Any] = field(default_factory=dict)


class UnifiedScheduler:
    """Single deterministic bidirectional agenda unifying forward & backward reasoning."""

    def __init__(
        self,
        lib: Any = None,
        domains: dict[str, str] | None = None,
        *,
        policy: str = "bidirectional",
        index: Any = None,
        recent_reserve: int = 8,
        acquisition_order: list[str] | None = None,
        max_depth: int = 5,
        max_bwd_depth: int = 2,
        keep_alternatives: int = 1,
        residual_join: bool = False,
        op_stats: dict[str, list[int]] | None = None,
        diversity_activation: bool = False,
        memoize_calls: bool = False,
        eval_max_depth: int = 64,
        goal_directed_complement: bool = False,
        retrieval_rounds: int = 1,
        use_higher_order: bool = False,
        property_index: Any = None,
        posting_index: Any = None,
        direct_probe: bool = False,
        req_driven_retrieval: bool = False,
        dedupe_inverse: bool = False,
        allow_coord_fallback: bool = False,
        org_store: Any = None,
    ) -> None:
        self.lib = lib
        self.domains = domains or {}
        self.residual_join = residual_join
        self.policy = policy
        self.index = index
        self.recent_reserve = recent_reserve
        self.acquisition_order = acquisition_order
        self.max_depth = max_depth
        self.max_bwd_depth = max_bwd_depth
        self.keep_alternatives = max(1, keep_alternatives)
        # Optional statistical guidance table: op_or_tok -> [successes, failures]
        self.op_stats: dict[str, list[int]] = op_stats if op_stats is not None else {}
        self.diversity_activation = diversity_activation
        self.memoize_calls = memoize_calls
        self.eval_max_depth = eval_max_depth
        self.goal_directed_complement = goal_directed_complement
        self.retrieval_rounds = max(1, retrieval_rounds)
        self.use_higher_order = use_higher_order
        self.property_index = property_index
        self.posting_index = posting_index
        self.direct_probe = direct_probe
        self.req_driven_retrieval = req_driven_retrieval
        self.dedupe_inverse = dedupe_inverse
        self.allow_coord_fallback = allow_coord_fallback
        self.org_store = org_store
        self._memo: dict[Any, Any] | None = None
        self._cost_memo: dict[Any, int] | None = None

    def _stat_bonus(self, key: str) -> int:
        if self.policy not in ("statistical_guided", "hybrid_guided"):
            return 0
        ok, fail = self.op_stats.get(key, [0, 0])
        total = ok + fail
        if total == 0:
            return 0
        # Cycle 38 fix: explicit [successes, failures] semantics — strictly bounded in (0, 1)!
        rate = (ok + 1.0) / (total + 2.0)
        return -2 if rate >= 0.7 else (-1 if rate >= 0.5 else 1)

    def _select_diverse_unary(self, unary_toks: list[tuple[str, int]], limit: int = 12) -> list[tuple[str, int]]:
        """Round-robin unary capabilities across derived structural families `(is_linear, op_root)`."""
        if not self.diversity_activation or len(unary_toks) <= limit or self.lib is None:
            return sorted(unary_toks, key=lambda x: (x[1], x[0]))[:limit]
        families: dict[tuple[bool, str], list[tuple[str, int]]] = {}
        for tid, ec in sorted(unary_toks, key=lambda x: (x[1], x[0])):
            tok = self.lib.tokens[tid]
            op_r = tok.template.op if isinstance(tok.template, E) else "CONST"
            is_lin = _derive_linear_inverse(tid, self.lib) is not None
            families.setdefault((is_lin, op_r), []).append((tid, ec))
        ordered_fams = [families[k] for k in sorted(families)]
        out: list[tuple[str, int]] = []
        r = 0
        while len(out) < limit:
            progressed = False
            for fam in ordered_fams:
                if r < len(fam):
                    progressed = True
                    out.append(fam[r])
                    if len(out) >= limit:
                        break
            if not progressed:
                break
            r += 1
        return out

    def _eval_expr(self, expr: E, envs: list[dict[str, Any]], domain: str, w: Work) -> tuple[Any, ...] | None:
        if domain == "number":
            vals = []
            for e in envs:
                r = eval_math_expr(expr, e, self.lib, _max_depth=self.eval_max_depth, _on_op=w.operation, _memo=self._memo)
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

    def _violates_constraint(self, opname: str, arg_terms: tuple[Term, ...], domain: str) -> bool:
        if self.policy not in ("constraint_guided", "bidirectional", "hybrid_guided"):
            return False
        if domain != "number":
            return False
        if opname == "DIV":
            if any(v == 0 for v in arg_terms[1].values):
                return True
            if all(v == 1 for v in arg_terms[1].values):
                return True
        if opname == "MUL":
            if all(v == 1 for v in arg_terms[0].values) or all(v == 1 for v in arg_terms[1].values):
                return True
        if opname == "ADD":
            if all(v == 0 for v in arg_terms[0].values) or all(v == 0 for v in arg_terms[1].values):
                return True
        if opname == "SUB":
            if all(v == 0 for v in arg_terms[1].values):
                return True
            if _expr_signature(arg_terms[0].expr) == _expr_signature(arg_terms[1].expr):
                return True
        return False

    def solve(
        self,
        demos: list[tuple[dict[str, Any], Any]],
        names: tuple[str, ...],
        domain: str = "number",
        work: Work | None = None,
        excluded: frozenset[str] = frozenset(),
        deactivated: frozenset[str] = frozenset(),
        resumable_activation: bool = False,
        expand_after_evals: int = 80,
        expand_after_ops: int = 20000,
    ) -> tuple[E | None, SchedulerMetrics]:
        t_start = time.perf_counter()
        t_sched = 0.0
        # Fresh private memo dictionary per solve() over frozen library (never shared across mutations!)
        self._memo = {} if self.memoize_calls else None
        self._cost_memo = {} if self.memoize_calls else None
        w = work or Work()
        envs = [e for e, _ in demos]
        target = tuple(y for _, y in demos)
        ops = NUMBER if domain == "number" else LOGIC
        use_bwd = self.policy in ("bidirectional", "hybrid_guided")

        def blocked(tid: str, seen: frozenset[str] = frozenset()) -> bool:
            if tid in excluded or tid in seen:
                return True
            if self.lib is None or tid not in self.lib.tokens:
                return True
            return any(blocked(d, seen | {tid}) for d in self.lib.tokens[tid].dependencies if d in self.lib.tokens)

        # Cycle 51: Separate hard `excluded` (transitive) from `deactivated`
        # (non-transitive: token remains executable as a dependency of active tokens,
        # excluded only from exploratory candidate generation).
        active_deactivated: set[str] = set(deactivated)
        def search_eligible(tid: str) -> bool:
            return tid not in active_deactivated and not blocked(tid)

        total_domain_tokens = 0
        if self.lib is not None:
            total_domain_tokens = sum(
                1 for tid in self.lib.tokens
                if self.domains.get(tid) == domain and not blocked(tid)
            )

        # 1. Selective retrieval (index + stable acquisition_order reserve)
        ids: list[str] = []
        if self.lib is not None:
            if self.index and domain == "number":
                for arity in (1, 2, 3):
                    try:
                        found, info = self.index.retrieve(demos, arity, limit=12, diversify=self.diversity_activation)
                    except TypeError:
                        found, info = self.index.retrieve(demos, arity, limit=12)
                    ids.extend(found)
                    w.retrieved += info["visited"]
                if self.recent_reserve > 0:
                    src_order = self.acquisition_order if self.acquisition_order else list(self.lib.tokens)
                    recent = [
                        tid for tid in reversed(src_order)
                        if tid in self.lib.tokens and self.domains.get(tid) == domain and search_eligible(tid)
                    ]
                    ids.extend(recent[:self.recent_reserve])
                ids = list(dict.fromkeys(ids))
            else:
                ids = [tid for tid in sorted(self.lib.tokens) if self.domains.get(tid) == domain and search_eligible(tid)]
        ids = [tid for tid in ids if search_eligible(tid)]
        w.retrieved_ids = list(ids)

        unary_toks: list[tuple[str, int]] = []
        binary_toks: list[tuple[str, int]] = []
        inverses: list[tuple[str, Fraction, Fraction, int]] = []
        inv_derivations = 0
        registered_search_ids: set[str] = set()

        def _register_tokens(tids: list[str]) -> list[tuple[str, int]]:
            nonlocal inv_derivations
            new_unary: list[tuple[str, int]] = []
            if self.lib is None:
                return new_unary
            for tid in tids:
                if tid in registered_search_ids or self.domains.get(tid) != domain or not search_eligible(tid):
                    continue
                registered_search_ids.add(tid)
                tok = self.lib.tokens[tid]
                if any(t == "callable" for _, t in tok.template.variables_typed()):
                    continue
                ec = expanded_op_cost(tok.template, self.lib, _memo=self._cost_memo)
                if len(tok.param_names) == 1:
                    unary_toks.append((tid, ec))
                    new_unary.append((tid, ec))
                    if domain == "number":
                        inv_derivations += 1
                        lin = _derive_linear_inverse(tid, self.lib)
                        if lin is not None:
                            inverses.append((tid, lin[0], lin[1], ec))
                elif len(tok.param_names) == 2:
                    binary_toks.append((tid, ec))
            return new_unary

        _register_tokens(ids)
        activation_stats: dict[str, Any] = {
            "total_available": total_domain_tokens,
            "initially_active": len(registered_search_ids),
            "initially_deactivated": sum(
                1 for tid in active_deactivated
                if self.lib is not None and tid in self.lib.tokens
                and self.domains.get(tid) == domain and not blocked(tid)
            ),
            "expansions": 0,
            "later_activated": 0,
            "preserved_bank_terms": 0,
            "preserved_seen_exprs": 0,
            "evaluated_top_level": 0,
            "skipped_seen_after_expand": 0,
            "frontier_delta_queued": 0,
            "frontier_delta_skipped_depth": 0,
            "ho_reopened": 0,
            "resumable": resumable_activation,
        }
        # Cycle 51.1: Shared per-query requirement store (immutable library revision)
        req_store = None
        if self.posting_index is not None or self.req_driven_retrieval or self.dedupe_inverse or self.org_store is not None:
            from concept.tokens.requirements import RequirementStore
            req_rev = getattr(self.posting_index, "version", 0)
            req_store = RequirementStore(revision=req_rev)
            activation_stats["requirements"] = {}

        def _sync_req_stats() -> None:
            if req_store is not None:
                activation_stats["requirements"] = req_store.summary()

        # 2. Dynamic forward bank with EXPLICIT admission outcomes (Finding C!)
        bank_by_vals: dict[tuple[Any, ...], list[Term]] = {}
        seen_exprs: set[str] = set()
        terms_list: list[Term] = []
        dup_rejected = 0
        constraints_pruned = 0

        def _insert(term: Term) -> str:
            nonlocal dup_rejected
            es = _expr_signature(term.expr)
            if es in seen_exprs:
                dup_rejected += 1
                return "duplicate"
            seen_exprs.add(es)
            if term.values == target:
                return "solution"
            bucket = bank_by_vals.setdefault(term.values, [])
            if len(bucket) < self.keep_alternatives:
                bucket.append(term)
                terms_list.append(term)
                return "admitted"
            worst_i = max(range(len(bucket)), key=lambda i: (bucket[i].cost, bucket[i].depth, _expr_signature(bucket[i].expr)))
            if (term.cost, term.depth) < (bucket[worst_i].cost, bucket[worst_i].depth):
                bucket[worst_i] = term
                terms_list.append(term)
                return "replaced"
            dup_rejected += 1
            return "rejected"

        # 3. Shared backward goal table for true meet-in-the-middle (Finding A!)
        # Maps sub_goal_vals -> list of (token_id, parent_goal_vals) continuations
        goal_parents: dict[tuple[Any, ...], list[tuple[str, tuple[Any, ...]]]] = {}
        goal_seen: set[tuple[Any, ...]] = {target}
        goals_expanded = 0
        mim_hits = 0

        def _reconstruct_from_meet(sub_vals: tuple[Any, ...], sub_expr: E) -> E | None:
            """Walk backward continuation chain from met `sub_vals` all the way to `target`!"""
            cur_vals = sub_vals
            cur_expr = sub_expr
            seen_g: set[tuple[Any, ...]] = {sub_vals}
            for _ in range(self.max_bwd_depth + 2):
                if cur_vals == target:
                    return cur_expr
                parents = goal_parents.get(cur_vals)
                if not parents:
                    return None
                tid, pvals = parents[0]
                if pvals in seen_g:
                    return None
                seen_g.add(pvals)
                cur_expr = E("CALL", (tid, cur_expr))
                cur_vals = pvals
            return cur_expr if cur_vals == target else None

        leaves: list[Term] = [Term(E("VAR", (n,)), tuple(e[n] for e in envs), 0, 0) for n in names]
        if domain == "number":
            leaves += [Term(E("CONST", (c,)), (Fraction(c),) * len(demos), 0, 0) for c in (1, 2, 3)]
        else:
            leaves += [Term(E("BOOL", (c,)), (c,) * len(demos), 0, 0) for c in (False, True)]

        seq = count()
        prim_heap: list[tuple[int, int, int, str, Any]] = []
        acq_heap: list[tuple[int, int, int, str, Any]] = []
        queue_peak = 0
        trace: list[dict[str, Any]] = []

        def _push(kind: str, prio: int, depth_v: int, payload: Any) -> None:
            nonlocal queue_peak
            item = (prio, depth_v, next(seq), kind, payload)
            if kind in ("acquired_call", "backward_goal"):
                heapq.heappush(acq_heap, item)
            else:
                heapq.heappush(prim_heap, item)
            sz = len(prim_heap) + len(acq_heap)
            if sz > queue_peak:
                queue_peak = sz

        for lf in leaves:
            w.constructed += 1
            w.evaluated += 1
            if _insert(lf) == "solution":
                _sync_req_stats()
                return self._finish(lf.expr, True, w, dup_rejected, constraints_pruned, inv_derivations, 0, goals_expanded, mim_hits, queue_peak, t_sched, t_start, [], activation_stats)

        # Cycle 53: Explicitly check behavioral posting index applicability (never confuse mismatch with negative match!)
        posting_usable = False
        if self.posting_index is not None and domain == "number" and names:
            coords_q = tuple(e[names[0]] for e in envs)
            if hasattr(self.posting_index, "applicability"):
                app = self.posting_index.applicability(coords_q, domain=domain, arity=1)
                activation_stats["index_applicability"] = app
                posting_usable = bool(app["compatible"] or self.allow_coord_fallback)
            else:
                posting_usable = True

        # Cycle 51.1/53: Cheap whole-target direct posting probe before search/expansion
        if self.direct_probe and posting_usable and self.posting_index is not None and req_store is not None and domain == "number" and names:
            direct_terms, _ = req_store.resolve(
                target, domain=domain, arity=1, envs=envs, var_name=names[0],
                lib=self.lib, domains=self.domains, posting_index=self.posting_index,
                work=w, eval_fn=self._eval_expr,
                cost_fn=lambda ex: expanded_op_cost(ex, self.lib, _memo=self._cost_memo),
                excluded=excluded, hard_blocked_fn=blocked,
                branch_context="direct_probe", allow_coord_fallback=self.allow_coord_fallback,
            )
            if direct_terms:
                trace.append({"kind": "direct_posting_probe", "expr": direct_terms[0].expr.pretty(), "hit": True})
                _sync_req_stats()
                return self._finish(direct_terms[0].expr, True, w, dup_rejected, constraints_pruned, inv_derivations, 0, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

        # Cycle 51.1/53: Optional passive organizational strategy replay under the SAME shared Work budget
        if self.org_store is not None and posting_usable and self.posting_index is not None and req_store is not None and domain == "number" and names:
            org_expr, org_strat = self.org_store.try_replay(
                domain=domain, arity=1, context_tag="unfit_or_general",
                demos=demos, var_name=names[0], lib=self.lib, domains=self.domains,
                posting_index=self.posting_index, req_store=req_store, work=w,
                eval_fn=self._eval_expr,
                cost_fn=lambda ex: expanded_op_cost(ex, self.lib, _memo=self._cost_memo),
                excluded=excluded, hard_blocked_fn=blocked,
                allow_coord_fallback=self.allow_coord_fallback,
            )
            if org_expr is not None:
                trace.append({"kind": "org_strategy_replay", "strategy": org_strat.strategy_id if org_strat else None, "expr": org_expr.pretty(), "hit": True})
                if org_strat is not None:
                    activation_stats["pending_org_observation"] = {
                        "kind": "org_strategy_replay",
                        "strategy_id": org_strat.strategy_id,
                    }
                _sync_req_stats()
                return self._finish(org_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, 0, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

        def _select_peers(limit: int) -> list[Term]:
            """Finding B: cost- & deterministic-signature-ranked peer selection (not raw insertion slice!)."""
            return sorted(terms_list, key=lambda t: (t.depth, t.cost, _expr_signature(t.expr)))[:limit]

        def _expand_term_opportunities(t: Term) -> None:
            if t.depth >= self.max_depth:
                return
            t_sig = _expr_signature(t.expr)
            # Unary acquired calls (direct CALL over a leaf gets shallow priority so high-value
            # acquired abstractions like C(x) aren't starved behind every raw primitive!)
            for tid, ec in self._select_diverse_unary(unary_toks, 12):
                if t.depth == 0:
                    p = 1
                else:
                    p = ec + t.cost if self.policy != "fixed_interleave" else t.depth + 1
                p += self._stat_bonus(tid)
                _push("acquired_call", p, t.depth + 1, (tid, (t,)))
            # Binary acquired calls with deterministic cost-ranked peers
            peers = _select_peers(6)
            for tid, ec in sorted(binary_toks, key=lambda x: (x[1], x[0]))[:6]:
                for other in peers:
                    if t.depth == 0 and other.depth == 0:
                        p = 1
                    else:
                        p = ec + t.cost + other.cost if self.policy != "fixed_interleave" else t.depth + other.depth + 1
                    _push("acquired_call", p, 1 + max(t.depth, other.depth), (tid, (t, other)))
                    if _expr_signature(other.expr) != t_sig:
                        _push("acquired_call", p, 1 + max(t.depth, other.depth), (tid, (other, t)))
            # Foundational primitives with deterministic structural commutativity (Finding E!)
            p_peers = _select_peers(8)
            for opname in ops:
                if opname == "NOT":
                    if isinstance(t.expr, E) and t.expr.op == "NOT":
                        continue
                    _push("primitive", 1 + t.cost, t.depth + 1, ("NOT", (t,)))
                else:
                    for other in p_peers:
                        if opname in ("ADD", "MUL", "AND", "OR") and _expr_signature(other.expr) < t_sig:
                            continue
                        is_shallow_call = (
                            (isinstance(t.expr, E) and t.expr.op == "CALL" and t.depth <= 1)
                            or (isinstance(other.expr, E) and other.expr.op == "CALL" and other.depth <= 1)
                        )
                        if self.policy == "fixed_interleave" or is_shallow_call:
                            p = t.depth + other.depth + 1
                        else:
                            p = 1 + t.cost + other.cost
                        p += self._stat_bonus(opname)
                        _push("primitive", p, 1 + max(t.depth, other.depth), (opname, (t, other)))

        t0_s = time.perf_counter()
        for lf in leaves:
            _expand_term_opportunities(lf)

        # Seed active backward goal expansion from `target` (Finding A!)
        if domain == "number" and inverses:
            _push("backward_goal", 1, 0, (target, 0))
        t_sched += (time.perf_counter() - t0_s) * 1000.0

        # Cycle 40: Unified progressive goal-directed complement wave helper sharing
        # the SAME bank_by_vals, goal_parents, Work, _memo, and trace.
        complement_ran = False
        complement_trigger = min(64, max(16, w.limit // 6))

        def _try_complement_wave() -> E | None:
            nonlocal complement_ran, inv_execs
            if complement_ran or not self.goal_directed_complement or self.lib is None or not demos:
                return None
            complement_ran = True
            # Cycle 41: Try O(1)-per-candidate exact polynomial complement lookup first!
            if self.property_index is not None and domain == "number" and names:
                for vname in names:
                    match, pstats = self.property_index.find_poly_pair(
                        demos, vname, excluded=excluded, blocked_fn=lambda tid: not search_eligible(tid),
                    )
                    w.retrieved += pstats["index_entries_examined"]
                    inv_execs += pstats["complement_lookups"]
                    if match is not None:
                        jop, ltid, rtid = match
                        cand = E(jop, (E("CALL", (ltid, E("VAR", (vname,)))), E("CALL", (rtid, E("VAR", (vname,))))))
                        w.constructed += 1
                        w.evaluated += 1
                        if self._eval_expr(cand, envs, domain, w) == target:
                            trace.append({
                                "kind": "property_index_complement_join",
                                "op": jop,
                                "left": ltid,
                                "right": rtid,
                                "index_entries_examined": pstats["index_entries_examined"],
                                "complement_lookups": pstats["complement_lookups"],
                                "epistemic_basis": "proven_symbolic_verified",
                                "hit": True,
                            })
                            return cand
            all_eligible: list[str] = []
            if self.index and domain == "number":
                max_limit = max(len(self.lib.tokens), 12)
                for r_idx in range(self.retrieval_rounds):
                    lim = 12 if r_idx == 0 else max_limit
                    try:
                        found, info = self.index.retrieve(demos, 1, limit=lim, diversify=self.diversity_activation)
                    except TypeError:
                        found, info = self.index.retrieve(demos, 1, limit=lim)
                    w.retrieved += info["visited"]
                    for tid in found:
                        if tid not in all_eligible:
                            all_eligible.append(tid)
            if not all_eligible or self.retrieval_rounds > 1:
                for tid in sorted(self.lib.tokens):
                    if tid not in all_eligible:
                        all_eligible.append(tid)

            join_ops = NUMBER if domain == "number" else ("AND", "OR")
            for tid in all_eligible:
                if w.evaluated >= w.limit or w.spent() >= w.primitive_limit:
                    break
                if self.domains.get(tid) != domain or not search_eligible(tid):
                    continue
                tok = self.lib.tokens.get(tid)
                if tok is None or len(tok.param_names) != 1 or tok.epistemic_status != "validated":
                    continue
                if any(t != domain for _, t in tok.template.variables_typed()):
                    continue
                if tid not in w.retrieved_ids:
                    w.retrieved_ids.append(tid)
                for vname in names:
                    if w.evaluated >= w.limit or w.spent() >= w.primitive_limit:
                        break
                    branch = E("CALL", (tid, E("VAR", (vname,))))
                    if _expr_signature(branch) in seen_exprs:
                        continue
                    w.constructed += 1
                    w.evaluated += 1
                    vals = self._eval_expr(branch, envs, domain, w)
                    if vals is None:
                        continue
                    ec = expanded_op_cost(tok.template, self.lib, _memo=self._cost_memo)
                    branch_term = Term(branch, vals, ec, 1)
                    outcome = _insert(branch_term)
                    if outcome == "solution":
                        trace.append({"kind": "goal_complement_direct", "tid": tid, "hit": True})
                        return branch
                    g_list: list[tuple[Any, ...]] = [target]
                    for gv in goal_parents:
                        if gv != target and len(g_list) < 4:
                            g_list.append(gv)
                    for g_vals in g_list:
                        for jop in join_ops:
                            sym = jop in ("ADD", "MUL", "AND", "OR")
                            for side in ((0,) if sym else (0, 1)):
                                if w.evaluated >= w.limit or w.spent() + len(demos) > w.primitive_limit:
                                    break
                                w.inverse(len(demos))
                                inv_execs += 1
                                wanted = inverse(jop, g_vals, vals, side, domain)
                                if not wanted:
                                    continue
                                for wvec in wanted:
                                    matches = bank_by_vals.get(wvec)
                                    if not matches:
                                        continue
                                    for other in matches:
                                        args = (other, branch_term) if side else (branch_term, other)
                                        if self._violates_constraint(jop, args, domain):
                                            continue
                                        cand = E(jop, (other.expr, branch) if side else (branch, other.expr))
                                        w.constructed += 1
                                        w.evaluated += 1
                                        if self._eval_expr(cand, envs, domain, w) != g_vals:
                                            continue
                                        if g_vals == target:
                                            trace.append({
                                                "kind": "goal_complement_join",
                                                "op": jop,
                                                "anchor": branch.pretty(),
                                                "match": other.expr.pretty(),
                                                "hit": True,
                                            })
                                            return cand
                                        full = _reconstruct_from_meet(g_vals, cand)
                                        if full is not None:
                                            w.charge()
                                            if self._eval_expr(full, envs, domain, w) == target:
                                                trace.append({
                                                    "kind": "goal_complement_intermediate",
                                                    "op": jop,
                                                    "full": full.pretty(),
                                                    "hit": True,
                                                })
                                                return full
            return None

        ho_ran = False
        ho_trigger = min(48, max(12, w.limit // 8))

        def _try_ho_wave() -> E | None:
            nonlocal ho_ran
            if ho_ran or not self.use_higher_order or self.lib is None or domain != "number":
                return None
            if w.evaluated >= w.limit or w.spent() >= w.primitive_limit:
                return None
            ho_ran = True
            from concept.tokens.higher_order import bind_higher_order_autonomously
            ho_expr, ho_trace = bind_higher_order_autonomously(
                self.lib, self.domains, demos, names, w,
                excluded=excluded, deactivated=frozenset(active_deactivated),
                memo=self._memo, eval_max_depth=self.eval_max_depth,
                property_index=self.property_index,
            )
            if ho_expr is not None:
                if ho_trace:
                    trace.append({"kind": "higher_order_bound", **ho_trace, "hit": True})
                return ho_expr
            return None

        def _expand_deactivated_in_place() -> bool:
            """Cycle 51/51.1: Resumable requirement-driven expansion with proper delta frontier.

            Preserves `bank_by_vals`, `seen_exprs`, `goal_parents`, `terms_list`,
            `prim_heap`, `acq_heap`, `_memo`, and remaining `Work` budget — NO restart!
            Enforces `max_depth` on ALL queued deltas and regenerates both unary and binary
            acquired opportunities over retained compatible terms.
            """
            nonlocal ho_ran
            if not resumable_activation or not active_deactivated or self.lib is None:
                return False
            pending_tids = sorted(
                tid for tid in active_deactivated
                if tid in self.lib.tokens and self.domains.get(tid) == domain and not blocked(tid)
            )
            active_deactivated.clear()
            if not pending_tids:
                return False
            # Determine if any newly activated token is HO template or unary callable binding
            may_affect_ho = False
            for tid in pending_tids:
                tok = self.lib.tokens.get(tid)
                if tok is None:
                    continue
                if len(tok.param_names) == 1 or any(t == "callable" for _, t in tok.template.variables_typed()):
                    may_affect_ho = True
                    break
            prev_bin_set = {tid for tid, _ in binary_toks}
            new_unary = _register_tokens(pending_tids)
            new_binary = [(tid, ec) for tid, ec in binary_toks if tid not in prev_bin_set]
            for tid in pending_tids:
                if tid not in ids:
                    ids.append(tid)
                if tid not in w.retrieved_ids:
                    w.retrieved_ids.append(tid)
            if req_store is not None:
                woken = req_store.wake_for_tokens(pending_tids, self.lib, self.domains)
                activation_stats["woken_requirements"] = activation_stats.get("woken_requirements", 0) + len(woken)
            activation_stats["expansions"] += 1
            activation_stats["later_activated"] += len(new_unary) + len(new_binary)
            activation_stats["preserved_bank_terms"] = len(terms_list)
            activation_stats["preserved_seen_exprs"] = len(seen_exprs)
            # Delta frontier regeneration obeying max_depth for both unary & binary!
            queued = 0
            skipped_depth = 0
            all_known = list(leaves) + [t for t in terms_list if t.depth > 0]
            for tid, ec in new_unary:
                for t in all_known:
                    if t.depth >= self.max_depth:
                        skipped_depth += 1
                        continue
                    p = 1 if t.depth == 0 else (ec + t.cost if self.policy != "fixed_interleave" else t.depth + 1)
                    p += self._stat_bonus(tid)
                    _push("acquired_call", p, t.depth + 1, (tid, (t,)))
                    queued += 1
            peers = _select_peers(6)
            for tid, ec in sorted(new_binary, key=lambda x: (x[1], x[0]))[:6]:
                for a in peers:
                    if a.depth >= self.max_depth:
                        skipped_depth += 1
                        continue
                    for b in peers:
                        if b.depth >= self.max_depth:
                            skipped_depth += 1
                            continue
                        p = 1 if (a.depth == 0 and b.depth == 0) else (
                            ec + a.cost + b.cost if self.policy != "fixed_interleave" else a.depth + b.depth + 1
                        )
                        _push("acquired_call", p, 1 + max(a.depth, b.depth), (tid, (a, b)))
                        queued += 1
            activation_stats["frontier_delta_queued"] += queued
            activation_stats["frontier_delta_skipped_depth"] += skipped_depth
            if may_affect_ho and self.use_higher_order:
                ho_ran = False
                activation_stats["ho_reopened"] += 1
            if domain == "number" and inverses:
                _push("backward_goal", 1, 0, (target, 0))
            return True

        step_idx = 0
        inv_execs = 0
        expanded_once = False
        while w.evaluated < w.limit and w.spent() < w.primitive_limit:
            if resumable_activation and not expanded_once and active_deactivated:
                if (not prim_heap and not acq_heap) or w.evaluated >= expand_after_evals or w.spent() >= expand_after_ops:
                    if _expand_deactivated_in_place():
                        expanded_once = True
                        complement_ran = False
            if not prim_heap and not acq_heap:
                break
            if self.use_higher_order and not ho_ran and w.evaluated >= ho_trigger:
                h_expr = _try_ho_wave()
                if h_expr is not None:
                    _sync_req_stats()
                    return self._finish(h_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)
            if self.goal_directed_complement and not complement_ran and w.evaluated >= complement_trigger:
                c_expr = _try_complement_wave()
                if c_expr is not None:
                    _sync_req_stats()
                    return self._finish(c_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits + 1, queue_peak, t_sched, t_start, trace, activation_stats)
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

            if kind == "backward_goal":
                gvals, gdepth = payload
                goals_expanded += 1
                if gdepth >= self.max_bwd_depth:
                    continue
                for tid, a, b, ec in inverses:
                    inv_execs += 1
                    w.inverse(len(demos))
                    sub = tuple((g - b) / a for g in gvals)
                    if sub == gvals:
                        continue
                    goal_parents.setdefault(sub, []).append((tid, gvals))
                    # Check meet-in-the-middle against existing forward bank!
                    bucket = bank_by_vals.get(sub)
                    if bucket:
                        cand_expr = _reconstruct_from_meet(sub, bucket[0].expr)
                        if cand_expr is not None:
                            w.constructed += 1
                            w.evaluated += 1
                            c_vals = self._eval_expr(cand_expr, envs, domain, w)
                            if c_vals == target:
                                mim_hits += 1
                                if len(trace) < 16:
                                    trace.append({"step": step_idx, "kind": "meet_in_middle_bwd", "tid": tid, "hit": True})
                                _sync_req_stats()
                                return self._finish(cand_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)
                    if use_bwd and sub not in goal_seen:
                        goal_seen.add(sub)
                        _push("backward_goal", prio + ec, gdepth + 1, (sub, gdepth + 1))
                continue

            if kind == "acquired_call":
                tid, arg_terms = payload
                expr = E("CALL", (tid, *(a.expr for a in arg_terms)))
                intrinsic_cost = expanded_op_cost(expr, self.lib, _memo=self._cost_memo)
            else:
                opname, arg_terms = payload
                if self._violates_constraint(opname, arg_terms, domain):
                    constraints_pruned += 1
                    continue
                expr = E(opname, tuple(a.expr for a in arg_terms))
                intrinsic_cost = 1 + sum(a.cost for a in arg_terms)

            if _expr_signature(expr) in seen_exprs:
                dup_rejected += 1
                if expanded_once:
                    activation_stats["skipped_seen_after_expand"] += 1
                continue

            w.constructed += 1
            w.evaluated += 1
            activation_stats["evaluated_top_level"] += 1
            vals = self._eval_expr(expr, envs, domain, w)
            if vals is None:
                continue

            # Finding F: store INTRINSIC cost on Term, NOT queue priority!
            new_t = Term(expr, vals, intrinsic_cost, d_v)
            outcome = _insert(new_t)
            if outcome == "solution":
                if len(trace) < 16:
                    trace.append({"step": step_idx, "kind": kind, "prio": prio, "expr": expr.pretty(), "hit": True})
                _sync_req_stats()
                return self._finish(expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

            # Check immediate meet-in-the-middle against ANY active backward goal!
            if vals in goal_parents:
                cand_expr = _reconstruct_from_meet(vals, expr)
                if cand_expr is not None:
                    w.constructed += 1
                    w.evaluated += 1
                    c_vals = self._eval_expr(cand_expr, envs, domain, w)
                    if c_vals == target:
                        mim_hits += 1
                        if len(trace) < 16:
                            trace.append({"step": step_idx, "kind": "meet_in_middle_fwd", "expr": cand_expr.pretty(), "hit": True})
                        _sync_req_stats()
                        return self._finish(cand_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

            # Generalized residual join (Cycle 36) + Cycle 51.1 requirement-driven dormant retrieval
            if (self.residual_join and demos and outcome == "admitted" and d_v < self.max_depth):
                join_goals: list[tuple[Any, ...]] = [target]
                if goal_parents:
                    for gv in goal_parents:
                        if gv != target and len(join_goals) < 4:
                            join_goals.append(gv)
                j_ops = NUMBER if domain == "number" else ("AND", "OR")
                for g_vals in join_goals:
                    for op in j_ops:
                        sym = op in ("ADD", "MUL", "AND", "OR")
                        for side in ((0,) if sym else (0, 1)):
                            if w.evaluated >= w.limit or w.spent() + len(demos) > w.primitive_limit:
                                break
                            if self.dedupe_inverse and req_store is not None:
                                if not req_store.record_inverse_query(op, g_vals, vals, side, bank_version=len(terms_list)):
                                    continue
                            w.inverse(len(demos))
                            inv_execs += 1
                            wanted_list = inverse(op, g_vals, vals, side, domain)
                            if not wanted_list:
                                continue
                            for wanted_vec in wanted_list:
                                matches = bank_by_vals.get(wanted_vec)
                                req_retrieved = False
                                if not matches and posting_usable and self.req_driven_retrieval and self.posting_index is not None and req_store is not None and domain == "number" and names:
                                    req_found, req_obj = req_store.resolve(
                                        wanted_vec, domain=domain, arity=1, envs=envs, var_name=names[0],
                                        lib=self.lib, domains=self.domains, posting_index=self.posting_index,
                                        work=w, eval_fn=self._eval_expr,
                                        cost_fn=lambda ex: expanded_op_cost(ex, self.lib, _memo=self._cost_memo),
                                        excluded=excluded, hard_blocked_fn=blocked,
                                        source_op=op, anchor_expr=expr, side=side,
                                        branch_context=f"residual:{op}:{side}",
                                        allow_coord_fallback=self.allow_coord_fallback,
                                    )
                                    if req_found:
                                        matches = req_found
                                        req_retrieved = True
                                        # Locally activate retrieved candidate(s) without expanding entire library!
                                        for rf in req_found:
                                            if isinstance(rf.expr, E) and rf.expr.op == "CALL" and rf.expr.args:
                                                rtid = str(rf.expr.args[0])
                                                if rtid in active_deactivated:
                                                    active_deactivated.discard(rtid)
                                                    if rtid not in w.retrieved_ids:
                                                        w.retrieved_ids.append(rtid)
                                                    activation_stats["later_activated"] += 1
                                    elif req_obj.status == "waiting":
                                        req_store.register_waiting(req_obj, [{"op": op, "side": side, "anchor": _expr_signature(expr)}])
                                if not matches or (not req_retrieved and matches[0].depth >= self.max_depth):
                                    continue
                                other = matches[0]
                                args = (other, new_t) if side else (new_t, other)
                                if self._violates_constraint(op, args, domain):
                                    continue
                                candidate = E(op, tuple(t.expr for t in args))
                                if w.evaluated >= w.limit or w.spent() + len(demos) > w.primitive_limit:
                                    break
                                w.charge()
                                if self._eval_expr(candidate, envs, domain, w) != g_vals:
                                    continue
                                if g_vals == target:
                                    trace.append(dict(kind="residual_join_req" if req_retrieved else "residual_join",
                                                      step=step_idx, op=op, side=side,
                                                      anchor=expr.pretty(), required=list(map(str, wanted_vec)),
                                                      match=other.expr.pretty(), hit=True))
                                    if req_retrieved and self.org_store is not None:
                                        from concept.tokens.recursive_library import encode
                                        activation_stats["pending_org_observation"] = {
                                            "kind": "residual_join_req",
                                            "domain": domain,
                                            "arity": 1,
                                            "context_tag": "unfit_or_general",
                                            "anchor": encode(expr),
                                            "op": op,
                                            "side": side,
                                        }
                                    _sync_req_stats()
                                    return self._finish(candidate, True, w, dup_rejected, constraints_pruned,
                                                        inv_derivations, inv_execs, goals_expanded,
                                                        mim_hits + 1, queue_peak, t_sched, t_start, trace, activation_stats)
                                full_expr = _reconstruct_from_meet(g_vals, candidate)
                                if full_expr is not None:
                                    if w.evaluated >= w.limit or w.spent() + len(demos) > w.primitive_limit:
                                        break
                                    w.charge()
                                    if self._eval_expr(full_expr, envs, domain, w) == target:
                                        trace.append(dict(kind="residual_join_intermediate", step=step_idx, op=op,
                                                          anchor=expr.pretty(), goal_match=full_expr.pretty(), hit=True))
                                        _sync_req_stats()
                                        return self._finish(full_expr, True, w, dup_rejected, constraints_pruned,
                                                            inv_derivations, inv_execs, goals_expanded,
                                                            mim_hits + 1, queue_peak, t_sched, t_start, trace, activation_stats)
                                break

            # Finding C: ONLY expand genuinely admitted/replaced terms!
            if outcome in ("admitted", "replaced") and len(terms_list) <= 44:
                t0_s = time.perf_counter()
                _expand_term_opportunities(new_t)
                t_sched += (time.perf_counter() - t0_s) * 1000.0

        # If agenda exited early before trigger, run the unified complement wave now
        if self.goal_directed_complement and not complement_ran and w.evaluated < w.limit and w.spent() < w.primitive_limit:
            c_expr = _try_complement_wave()
            if c_expr is not None:
                _sync_req_stats()
                return self._finish(c_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits + 1, queue_peak, t_sched, t_start, trace, activation_stats)

        # Cycle 40/41: If agenda exited early before trigger, run HO wave once
        h_expr = _try_ho_wave()
        if h_expr is not None:
            _sync_req_stats()
            return self._finish(h_expr, True, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

        _sync_req_stats()
        return self._finish(None, False, w, dup_rejected, constraints_pruned, inv_derivations, inv_execs, goals_expanded, mim_hits, queue_peak, t_sched, t_start, trace, activation_stats)

    def _finish(
        self,
        expr: E | None,
        solved: bool,
        w: Work,
        dup_rejected: int,
        constraints_pruned: int,
        inv_derivations: int,
        inv_execs: int,
        goals_expanded: int,
        mim_hits: int,
        queue_peak: int,
        sched_ms: float,
        t_start: float,
        trace: list[dict[str, Any]],
        activation_stats: dict[str, Any] | None = None,
    ) -> tuple[E | None, SchedulerMetrics]:
        calls, max_nest, a2a = _call_stats(expr)
        return expr, SchedulerMetrics(
            policy=self.policy,
            solved=solved,
            candidates_constructed=w.constructed,
            candidates_evaluated=w.evaluated,
            duplicates_rejected=dup_rejected,
            constraints_pruned=constraints_pruned,
            prim_executions=w.primitives,
            call_executions=w.calls,
            inverse_derivations=inv_derivations,
            inverse_executions=inv_execs,
            goals_expanded=goals_expanded,
            meet_in_middle_hits=mim_hits,
            queue_peak=queue_peak,
            scheduler_overhead_ms=round(sched_ms, 4),
            total_ms=round((time.perf_counter() - t_start) * 1000.0, 4),
            acquired_calls_used=calls,
            max_call_nesting=max_nest,
            acquired_to_acquired=a2a,
            trace=trace,
            activation_stats=activation_stats or {},
        )
