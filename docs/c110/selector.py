"""Cycle 110 — Concept Algorithms Applicability Checker & 7-Arm Selection Tournament.

Uses declarative predicates in `algorithms_pack.json` over `model.structural_features`
(ZERO domain-label peeking in Concept arms!). Empirical relational conductivity weights
can ONLY rank among already-verified eligible algorithms — never authorize an ineligible one!
"""
from __future__ import annotations

import math
import time
from collections import defaultdict
from typing import Any

from backends import (
    solve_dp_chain,
    solve_factored_csp,
    solve_highs_milp,
    solve_sequential_search,
    solve_var_elim,
)
from ir import FormulatedModel

SOLVER_ALG_IDS = (
    "alg.dp_chain",
    "alg.variable_elimination",
    "alg.highs_milp",
    "alg.deferred_mrv",
    "alg.state_space_search",
)


def check_applicability(alg: dict[str, Any], sf: dict[str, Any]) -> bool:
    """Evaluate declarative `applicability` predicate strictly against `structural_features`."""
    app = alg["applicability"]
    for k in app.get("all_true", ()):
        if not sf.get(k, False):
            return False
    for k in app.get("all_false", ()):
        if sf.get(k, False):
            return False
    if "min_components" in app and sf.get("n_components", 0) < app["min_components"]:
        return False
    if "max_treewidth" in app and sf.get("est_treewidth", 99) > app["max_treewidth"]:
        return False
    if "max_comp_vars" in app and sf.get("max_comp_vars", 999) > app["max_comp_vars"]:
        return False
    return True


def eligible_solver_ids(model: FormulatedModel, algs: dict[str, dict[str, Any]]) -> list[str]:
    sf = model.structural_features
    return [aid for aid in SOLVER_ALG_IDS if aid in algs and check_applicability(algs[aid], sf)]


def dispatch_solver(
    alg_id: str,
    model: FormulatedModel,
    *,
    init_domains: dict[str, frozenset[int]] | None = None,
    max_nodes: int = 40000,
) -> tuple[str, int | None, Any, Any]:
    if alg_id == "alg.dp_chain":
        return solve_dp_chain(model, init_domains=init_domains)
    if alg_id == "alg.variable_elimination":
        return solve_var_elim(model, init_domains=init_domains)
    if alg_id == "alg.highs_milp":
        return solve_highs_milp(model, init_domains=init_domains)
    if alg_id == "alg.deferred_mrv":
        return solve_factored_csp(model, decompose=True, use_prop=True, init_domains=init_domains, max_nodes=max_nodes)
    if alg_id == "alg.state_space_search":
        return solve_sequential_search(model)
    raise ValueError(f"Unknown solver alg_id: {alg_id}")


def structure_signature(sf: dict[str, Any]) -> str:
    """Coarse domain-free structural signature for relational conductivity learning."""
    if sf.get("has_transitions"):
        return "seq"
    if sf.get("has_bilinear"):
        return "bilinear"
    if sf.get("is_chain"):
        return "chain"
    if sf.get("n_components", 1) >= 2:
        return "separable"
    if sf.get("est_treewidth", 99) <= 2 and sf.get("n_vars", 0) <= 24:
        return "low_tw"
    if sf.get("is_linear_milp_ok") and sf.get("max_comp_vars", 0) >= 12:
        return "dense_lin_lg"
    return "general_lin"


class RelationalConductivity:
    """Sparse empirical usefulness table mapping `(structure_signature, alg_id) -> mean_ms`.

    CRITICAL SAFETY INVARIANT: strictly ranks ALREADY-VERIFIED eligible algorithms!
    """

    def __init__(self) -> None:
        self.samples: dict[tuple[str, str], list[float]] = defaultdict(list)

    def observe(self, sig: str, alg_id: str, cpu_ms: float) -> None:
        self.samples[(sig, alg_id)].append(cpu_ms)

    def rank(self, sig: str, eligible: list[str]) -> str:
        # Filter strictly inside verified `eligible` list (never authorizes ineligible!).
        scored = []
        for aid in eligible:
            xs = self.samples.get((sig, aid))
            if xs:
                scored.append((sum(xs) / len(xs), aid))
            else:
                scored.append((float("inf"), aid))
        scored.sort()
        return scored[0][1]


def concept_applicability_pick(sf: dict[str, Any], eligible: list[str]) -> str:
    """Domain-free analytical complexity prior over verified eligible procedures."""
    if "alg.state_space_search" in eligible:
        return "alg.state_space_search"
    if "alg.dp_chain" in eligible:
        return "alg.dp_chain"
    if sf.get("n_components", 1) >= 2 and sf.get("max_comp_vars", 0) <= 6 and "alg.deferred_mrv" in eligible:
        return "alg.deferred_mrv"
    if sf.get("est_treewidth", 99) <= 2 and sf.get("max_comp_vars", 0) <= 20 and "alg.variable_elimination" in eligible:
        # At larger `N`, check domain size vs MILP
        if sf.get("max_dom", 3) <= 3:
            return "alg.variable_elimination"
    if "alg.highs_milp" in eligible and sf.get("max_comp_vars", 0) >= 10:
        return "alg.highs_milp"
    if "alg.deferred_mrv" in eligible:
        return "alg.deferred_mrv"
    return eligible[0]


def researcher_domain_dispatch(model: FormulatedModel, eligible: list[str]) -> str:
    """Simple human heuristic: dispatch solely on problem size / linear flag."""
    if "alg.state_space_search" in eligible:
        return "alg.state_space_search"
    if model.structural_features.get("is_linear_milp_ok") and "alg.highs_milp" in eligible:
        return "alg.highs_milp"
    return eligible[0] if eligible else "alg.deferred_mrv"


def train_selectors(
    train_models: list[FormulatedModel],
    algs: dict[str, dict[str, Any]],
) -> tuple[RelationalConductivity, dict[tuple[bool, bool, bool, int], str], str]:
    """Train `concept_conductivity`, `conv_feature_selector`, and `best_fixed_general` strictly on disjoint train split!"""
    import gc
    import statistics

    cond = RelationalConductivity()
    feat_times: dict[tuple[bool, bool, bool, int], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    general_totals: dict[str, list[float]] = defaultdict(list)

    for m in train_models:
        elig = eligible_solver_ids(m, algs)
        sig = structure_signature(m.structural_features)
        sf = m.structural_features
        fkey = (bool(sf.get("is_chain")), bool(sf.get("is_linear_milp_ok")), sf.get("est_treewidth", 99) <= 2, 1 if sf.get("max_comp_vars", 0) >= 12 else 0)
        for aid in elig:
            ts: list[float] = []
            stat = ""
            for _ in range(3):
                gc.collect()
                t0 = time.perf_counter()
                stat, _, _, _ = dispatch_solver(aid, m)
                ts.append((time.perf_counter() - t0) * 1000.0)
            dt = float(statistics.median(ts))
            if stat == "solved":
                cond.observe(sig, aid, dt)
                feat_times[fkey][aid].append(dt)
                general_totals[aid].append(dt)

    conv_table: dict[tuple[bool, bool, bool, int], str] = {}
    for fk, adict in feat_times.items():
        conv_table[fk] = min(adict, key=lambda a: sum(adict[a]) / len(adict[a]))
    # Pick `fixed_best_general` as fastest solver eligible across ALL train models (`alg.deferred_mrv` vs others)
    n_train = len(train_models)
    full_cov = [a for a, xs in general_totals.items() if len(xs) == n_train]
    best_fixed = min(full_cov, key=lambda a: sum(general_totals[a])) if full_cov else "alg.deferred_mrv"
    return cond, conv_table, best_fixed


def conv_feature_pick(sf: dict[str, Any], conv_table: dict[tuple[bool, bool, bool, int], str], eligible: list[str]) -> str:
    fkey = (bool(sf.get("is_chain")), bool(sf.get("is_linear_milp_ok")), sf.get("est_treewidth", 99) <= 2, 1 if sf.get("max_comp_vars", 0) >= 12 else 0)
    pick = conv_table.get(fkey)
    if pick in eligible:
        return pick  # type: ignore[return-value]
    return eligible[0]
