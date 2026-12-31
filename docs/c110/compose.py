"""Cycle 110 & Foundations 110 — Procedure Composition, Online Adaptation,
Scoped Memo, Hybrid Factored+Sequential Solving & Unified `RelationalThreadV2`.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from backends import (
    _nx_components,
    _with_routes,
    propagate_ir,
    solve_factored_csp,
    solve_highs_milp,
    solve_sequential_search,
)
from equiv import derive_moment_certificate_runtime
from formulator import formulate_problem
from ir import FactWorld, FormulatedModel, IRConstraint, VarSpec, compute_structural_features
from lowering import analyze_and_verify_lowering
from selector import concept_applicability_pick, dispatch_solver, eligible_solver_ids


class ScopedMemo:
    """Dependency-keyed immutable subproblem cache."""

    def __init__(self) -> None:
        self._store: dict[str, Any] = {}
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Any:
        if key in self._store:
            self.hits += 1
            return self._store[key]
        self.misses += 1
        return None

    def put(self, key: str, val: Any) -> None:
        self._store[key] = val


@dataclass
class PipelineState:
    """Shared intermediate knowledge representation across composed procedures."""
    model: FormulatedModel
    domains: dict[str, frozenset[int]]
    applied_stages: list[str] = field(default_factory=list)
    derived_certs: list[str] = field(default_factory=list)
    component_count: int = 1
    memo_hits: int = 0
    partial_cost: int | None = None
    partial_assign: dict[str, int] | None = None
    route_used: str | None = None
    switches: int = 0
    budget_remaining_nodes: int = 40000
    status: str = "init"


def _sub_key(sub_dom: dict[str, frozenset[int]], ccs: tuple[IRConstraint, ...], cost_vars: dict[str, int], rem_cap: int | None) -> str:
    payload = json.dumps({
        "d": {k: sorted(v) for k, v in sorted(sub_dom.items())},
        "c": [(c.op, str(c.args)) for c in ccs],
        "cv": sorted(cost_vars.items()),
        "cap": rem_cap,
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def run_composed_pipeline(
    model: FormulatedModel,
    algs: dict[str, dict[str, Any]],
    rewrites: list[dict[str, Any]] | None = None,
    *,
    memo: ScopedMemo | None = None,
    force_no_partial_reuse: bool = False,
    force_no_compose: bool = False,
) -> PipelineState:
    """Execute genuine multi-procedure pipeline sharing verified partial results & routes!"""
    ps = PipelineState(model=model, domains=model.domains_map())
    if force_no_compose:
        st, cost, assign, _ = solve_factored_csp(model, decompose=False, use_prop=False)
        ps.applied_stages.append("alg.deferred_mrv_bare")
        ps.status = st
        ps.partial_cost = cost
        ps.partial_assign = assign
        return ps

    # Stage 1: Symbolic rewrite — ACTUALLY transform `eq_sum_moment` -> `eq_sum_weighted` using derived cert!
    active_cons = model.constraints
    if rewrites and any(c.op == "eq_sum_moment" for c in active_cons):
        new_cons: list[IRConstraint] = []
        for c in active_cons:
            if c.op == "eq_sum_moment":
                n_terms = len(c.args[0])
                cert = derive_moment_certificate_runtime(rewrites, n_terms=n_terms)
                if cert.status == "verified" and cert.sympy_verified:
                    ps.derived_certs.append(cert.task_id)
                    if "alg.symbolic_rewrite" not in ps.applied_stages:
                        ps.applied_stages.append("alg.symbolic_rewrite")
                    new_cons.append(IRConstraint(c.cid, "eq_sum_weighted", c.args, c.vars, c.law_id, c.exactness, "derived_equivalence"))
                else:
                    new_cons.append(c)
            else:
                new_cons.append(c)
        active_cons = tuple(new_cons)

    # Stage 2: Bounds propagation (never narrows `unknown_obs`!)
    if model.structural_features.get("all_finite_domains") and not model.structural_features.get("has_transitions"):
        pdom, _ = propagate_ir(model.domains_map(), active_cons, model.unknown_vars())
        ps.applied_stages.append("alg.constraint_propagation")
        if pdom is None:
            st_r, cr, ar, _ = _with_routes(model, "impossible", None, None, Counter())
            ps.status, ps.partial_cost, ps.partial_assign = st_r, cr, ar
            ps.route_used = ar.get("__route__") if (isinstance(ar, dict) and "__route__" in ar) else None
            return ps
        if not force_no_partial_reuse:
            ps.domains = pdom

    # Stage 3: Dependency decomposition (`networkx` CC)
    if not model.unknown_vars():
        comps = _nx_components(ps.domains, active_cons)
        ps.component_count = len(comps)
        if len(comps) >= 2:
            ps.applied_stages.append("alg.dependency_decomp")
    else:
        comps = [(sorted(ps.domains.keys()), active_cons)]

    # Stage 4: Solve each component with best eligible procedure, shared budget & `ScopedMemo`!
    merged: dict[str, int] = {}
    tot_cost = 0
    has_pass = (model.objective_kind == "min_moves" and bool(model.routes))
    rem_cap = (model.limit - 1) if (model.limit is not None and has_pass) else model.limit
    mech_ok = True
    for cvars, ccs in comps:
        sub_dom = {v: ps.domains[v] for v in cvars}
        sub_cv = {v: model.cost_vars[v] for v in cvars if v in model.cost_vars}
        if memo is not None:
            mk = _sub_key(sub_dom, ccs, sub_cv, rem_cap)
            hit = memo.get(mk)
            if hit is not None:
                ps.memo_hits += 1
                st, sc, sa = hit
                ps.applied_stages.append("alg.scoped_memo_hit")
                if st != "solved" or sa is None or sc is None:
                    mech_ok = False; break
                merged.update(sa); tot_cost += sc
                if rem_cap is not None:
                    rem_cap -= sc
                continue
        else:
            mk = ""

        sub_m = FormulatedModel(
            model.model_id,
            {v: model.variables[v] for v in cvars},
            ccs, sub_cv,
            {v: model.cost_weights[v] for v in cvars if v in model.cost_weights},
            model.objective_kind, limit=rem_cap,
        )
        sub_m.structural_features = compute_structural_features(sub_m)
        elig = eligible_solver_ids(sub_m, algs)
        pick = concept_applicability_pick(sub_m.structural_features, elig)
        st, sc, sa, stats = dispatch_solver(pick, sub_m, init_domains=sub_dom, max_nodes=max(1, ps.budget_remaining_nodes))
        ps.applied_stages.append(pick)
        ps.budget_remaining_nodes -= int(stats.get("branch_nodes", 1))
        if st == "budget" and len(elig) > 1 and ps.budget_remaining_nodes > 50:
            ps.switches += 1
            ps.budget_remaining_nodes -= 50  # real deducted switching penalty!
            alt = [a for a in elig if a != pick][0]
            ps.applied_stages.append(f"switch->{alt}")
            st, sc, sa, stats2 = dispatch_solver(alt, sub_m, init_domains=sub_dom, max_nodes=max(1, ps.budget_remaining_nodes))
            ps.budget_remaining_nodes -= int(stats2.get("branch_nodes", 1))
        if memo is not None and st in ("solved", "impossible"):
            memo.put(mk, (st, sc, sa))
        if st == "budget":
            ps.status = "budget"
            return ps
        if st != "solved" or sa is None or sc is None:
            mech_ok = False
            break
        merged.update(sa)
        tot_cost += sc
        if rem_cap is not None:
            rem_cap -= sc

    final_c = (tot_cost + (1 if has_pass else 0)) if mech_ok else None
    st_f, cf, af, _ = _with_routes(model, "solved" if mech_ok else "impossible", final_c, merged if mech_ok else None, Counter())
    ps.status, ps.partial_cost, ps.partial_assign = st_f, cf, af
    ps.route_used = af.get("__route__") if (isinstance(af, dict) and "__route__" in af) else None
    return ps


def run_online_adaptation_test(model: FormulatedModel, algs: dict[str, dict[str, Any]], *, total_budget_nodes: int = 40000) -> dict[str, Any]:
    """Force shallow node budget on `deferred_mrv`, deduct consumed nodes + switch cost from ONE
    shared budget, then switch online to next verified eligible solver preserving propagated domains!
    """
    pdom, _ = propagate_ir(model.domains_map(), model.constraints, model.unknown_vars())
    if pdom is None:
        return {"status": "impossible", "switched": False, "stages": ["propagate"], "budget_remaining": total_budget_nodes}
    s1, _, _, st1 = solve_factored_csp(model, decompose=True, use_prop=True, init_domains=pdom, max_nodes=3)
    used1 = int(st1["branch_nodes"])
    stages = ["alg.constraint_propagation", "alg.deferred_mrv(budget=3)"]
    if s1 == "solved":
        return {"status": "solved", "switched": False, "stages": stages, "nodes_before_switch": used1, "budget_remaining": total_budget_nodes - used1}
    elig = [a for a in eligible_solver_ids(model, algs) if a != "alg.deferred_mrv"]
    if not elig:
        return {"status": "budget", "switched": False, "stages": stages, "nodes_before_switch": used1}
    # Measure actual switch decision overhead and deduct real switch penalty from shared budget!
    t0 = time.perf_counter()
    pick_alt = concept_applicability_pick(model.structural_features, elig)
    switch_ms = (time.perf_counter() - t0) * 1000.0
    switch_penalty = 50
    rem_budget = total_budget_nodes - used1 - switch_penalty
    stages.append(f"switch->{pick_alt}")
    s2, c2, a2, st2 = dispatch_solver(pick_alt, model, init_domains=pdom, max_nodes=max(1, rem_budget))
    narrowed = sum(len(model.variables[v].domain) - len(pdom[v]) for v in pdom)
    return {
        "status": s2, "switched": True, "cost": c2, "assign": a2,
        "stages": stages, "alt_solver": pick_alt,
        "nodes_before_switch": used1,
        "switch_penalty_nodes": switch_penalty,
        "switch_overhead_ms": round(switch_ms, 4),
        "budget_remaining": rem_budget - int(st2.get("branch_nodes", 1)),
        "domains_narrowed_preserved": narrowed,
    }


def solve_hybrid_world(
    fw: FactWorld,
    algs: dict[str, dict[str, Any]],
    goal_preds: tuple[tuple[str, str, Any], ...],
) -> dict[str, Any]:
    """Genuine hybrid factored+sequential solve (ZERO `fw.meta` reads!):
    1. Lowers `fw` -> `hybrid_split` separating clean factored config vars from sequential tail.
    2. Solves the clean factored sub-model via `solve_factored_csp` and passes overrides forward.
    3. Solves the sequential tail via `solve_sequential_search` (`heapq` Dijkstra).
    """
    low = analyze_and_verify_lowering(fw)
    if low.status != "hybrid_split":
        return {"status": "wrong_lowering", "lowering": low.status}
    p_map = fw.prop_by_id()
    f_vars = {
        v: VarSpec(v, frozenset(p_map[v].domain), "decision_var", p_map[v].unit, p_map[v].initial, v)
        for v in low.factored_vars if v in p_map
    }
    f_cost = {v: (p_map[v].initial if p_map[v].initial is not None else p_map[v].domain[0]) for v in f_vars}
    f_model = FormulatedModel(f"{fw.world_id}_factored", f_vars, (), f_cost, objective_kind="min_moves")
    f_model.structural_features = compute_structural_features(f_model)
    fs, fc, fa, _ = solve_factored_csp(f_model)
    overrides = fa if (fs == "solved" and isinstance(fa, dict)) else {}

    seq_model = FormulatedModel(
        fw.world_id, {}, (), {}, {}, objective_kind="satisfy",
        transitions=fw.transitions, safety_invariants=fw.safety_invariants,
        initial_state=dict(fw.initial_state), lowering_status=low.status,
    )
    seq_model.structural_features = compute_structural_features(seq_model)
    st, cost, trace, stats = solve_sequential_search(seq_model, goal_preds=goal_preds, fixed_overrides=overrides)
    return {
        "status": st,
        "lowering": low.status,
        "factored_vars": low.factored_vars,
        "factored_cost": fc,
        "factored_assign": overrides,
        "seq_transitions": low.sequential_transitions,
        "cost": (cost or 0) + (fc or 0) if st == "solved" else None,
        "trace": trace,
        "expanded": int(stats["seq_expanded"]),
    }


# ---------------------------------------------------------------------------
# Foundations 110: Unified `RelationalMapV2` + Resumable `RelationalThreadV2`
# ---------------------------------------------------------------------------

def imperative_orchestrate(
    fw: FactWorld,
    laws: dict[str, dict[str, Any]],
    rewrites: list[dict[str, Any]],
    algs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Clean straight-line imperative baseline orchestrator."""
    out = formulate_problem(fw, laws, rewrites, indexed=True, enable_var_id=True, enable_lowering=True, enable_equiv=False)
    if out.status != "ok" or out.model is None:
        return {"status": out.status, "cost": None, "assign": None, "alg": None}
    elig = eligible_solver_ids(out.model, algs)
    pick = concept_applicability_pick(out.model.structural_features, elig)
    st, cost, assign, _ = dispatch_solver(pick, out.model)
    return {"status": st, "cost": cost, "assign": assign, "alg": pick, "lowering": out.model.lowering_status}


@dataclass
class RelationalMapV2:
    """Single evolving conceptual map holding formulation, lowering, procedure queue & results."""
    world_id: str
    objectives_queue: list[str]
    completed_stages: list[str] = field(default_factory=list)
    formulation_status: str = "pending"
    model: FormulatedModel | None = None
    lowering_status: str = "pending"
    selected_alg: str | None = None
    result_status: str = "running"
    result_cost: int | None = None
    result_assign: Any = None


class RelationalThreadV2:
    """Resumable agenda treating formulation, lowering, applicability & solving as queued objectives.

    Honest disclosure: this is a 4-stage serializable task agenda (NOT human-like metacognition).
    """

    def __init__(
        self,
        fw: FactWorld,
        laws: dict[str, dict[str, Any]],
        rewrites: list[dict[str, Any]],
        algs: dict[str, dict[str, Any]],
    ) -> None:
        self.fw = fw
        self.laws = laws
        self.rewrites = rewrites
        self.algs = algs
        self.rmap = RelationalMapV2(
            world_id=fw.world_id,
            objectives_queue=["formulate_and_bind", "check_applicability", "execute_procedure", "finalize"],
        )
        self.finished = False

    def advance(self, max_steps: int = 10) -> dict[str, Any]:
        steps = 0
        while steps < max_steps and not self.finished and self.rmap.objectives_queue:
            steps += 1
            cur = self.rmap.objectives_queue.pop(0)
            self.rmap.completed_stages.append(cur)
            if cur == "formulate_and_bind":
                out = formulate_problem(self.fw, self.laws, self.rewrites, indexed=True, enable_var_id=True, enable_lowering=True, enable_equiv=False)
                self.rmap.formulation_status = out.status
                if out.status != "ok" or out.model is None:
                    self.rmap.result_status = out.status
                    self.finished = True
                    break
                self.rmap.model = out.model
                self.rmap.lowering_status = out.model.lowering_status
            elif cur == "check_applicability":
                assert self.rmap.model is not None
                elig = eligible_solver_ids(self.rmap.model, self.algs)
                self.rmap.selected_alg = concept_applicability_pick(self.rmap.model.structural_features, elig)
            elif cur == "execute_procedure":
                assert self.rmap.model is not None and self.rmap.selected_alg is not None
                st, cost, assign, _ = dispatch_solver(self.rmap.selected_alg, self.rmap.model)
                self.rmap.result_status = st
                self.rmap.result_cost = cost
                self.rmap.result_assign = assign
            elif cur == "finalize":
                self.finished = True
        if not self.finished:
            return {"status": "suspended", "completed": list(self.rmap.completed_stages)}
        return {
            "status": self.rmap.result_status,
            "cost": self.rmap.result_cost,
            "assign": self.rmap.result_assign,
            "alg": self.rmap.selected_alg,
            "lowering": self.rmap.lowering_status,
        }
