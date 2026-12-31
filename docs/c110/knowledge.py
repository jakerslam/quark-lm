"""Cycle 110 — Portable Knowledge Packs (`laws`, `rewrites`, `algorithms`, `domains`).

Writes validated JSON packs in `docs/c110/` without touching any Cycle 109 or prior packs.
Reuses `docs/synthetic/library.py` schema conventions and finite-evidence checks.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "synthetic",):
    s = str(p)
    if s not in sys.path:
        sys.path.insert(0, s)

LAWS_PACK_PATH = HERE / "laws_pack.json"
REWRITE_PACK_PATH = HERE / "rewrite_pack.json"
ALGS_PACK_PATH = HERE / "algorithms_pack.json"
DOMAINS_PACK_PATH = HERE / "domains_pack.json"


def build_laws_pack() -> list[dict[str, Any]]:
    """Declarative domain laws using abstract relation paths, units, and kinds (zero symbol names!)."""
    return [
        {
            "id": "law.weighted_balance.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "generalized static equilibrium sum_i w_i*(x_i - o) = 0",
            "scope_kind": "container",
            "op": "eq_sum_moment",
            "roles": {
                "origin": {
                    "arity": "scalar",
                    "unit": "m",
                    "allowed_kinds": ["mutable_state", "fixed_fact"],
                    "edge_from_scope": "has_origin",
                    "on_member": False,
                },
                "weights": {
                    "arity": "vector",
                    "unit": "N",
                    "allowed_kinds": ["fixed_fact", "unknown_obs"],
                    "edge_to_scope": "member_of",
                    "on_member": True,
                },
                "positions": {
                    "arity": "vector",
                    "unit": "m",
                    "allowed_kinds": ["mutable_state", "fixed_fact"],
                    "edge_to_scope": "member_of",
                    "on_member": True,
                },
            },
            "exactness": "exact",
            "dependencies": ["mechanics.signed_moment", "collection.pair_sum"],
            "evidence": [{"w": [2, 2], "x": [-1, 1], "o": 0, "sat": True}, {"w": [2, 1], "x": [-1, 1], "o": 0, "sat": False}],
        },
        {
            "id": "law.symmetric_clearance.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "symmetric magnitude bound |x - c| <= r",
            "scope_kind": "element",
            "op": "abs_le",
            "roles": {
                "coord": {"arity": "scalar", "unit": "m", "allowed_kinds": ["mutable_state"], "on_member": False, "on_scope": True},
                "bound": {"arity": "scalar", "unit": "m_bound", "allowed_kinds": ["fixed_fact"], "on_member": False, "on_scope": True},
            },
            "exactness": "exact",
            "dependencies": ["math.abs_int", "collection.within_bound"],
            "evidence": [{"x": -2, "r": 2, "sat": True}, {"x": 3, "r": 2, "sat": False}],
        },
        {
            "id": "law.origin_distinct.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "pairwise exclusion between origin resources",
            "scope_kind": "pair_container",
            "op": "neq_var",
            "roles": {
                "a": {"arity": "scalar", "unit": "m", "allowed_kinds": ["mutable_state", "fixed_fact"], "edge_from_scope": "has_origin"},
                "b": {"arity": "scalar", "unit": "m", "allowed_kinds": ["mutable_state", "fixed_fact"], "edge_from_scope": "has_origin"},
            },
            "trigger_edge": "exclusive_with",
            "exactness": "exact",
            "dependencies": [],
            "evidence": [{"a": 0, "b": 1, "sat": True}, {"a": 1, "b": 1, "sat": False}],
        },
        {
            "id": "law.origin_equal.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "shared rigid coupling between origins",
            "scope_kind": "pair_container",
            "op": "eq_var",
            "roles": {
                "a": {"arity": "scalar", "unit": "m", "allowed_kinds": ["mutable_state", "fixed_fact"], "edge_from_scope": "has_origin"},
                "b": {"arity": "scalar", "unit": "m", "allowed_kinds": ["mutable_state", "fixed_fact"], "edge_from_scope": "has_origin"},
            },
            "trigger_edge": "coupled_with",
            "exactness": "exact",
            "dependencies": [],
            "evidence": [{"a": 1, "b": 1, "sat": True}, {"a": 0, "b": 1, "sat": False}],
        },
        {
            "id": "law.linear_budget.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "additive resource / schedule / power budget sum_i w_i*v_i <= B",
            "scope_kind": "container",
            "op": "le_linear_sum",
            "roles": {
                "weights": {"arity": "vector", "unit": "rate", "allowed_kinds": ["fixed_fact"], "edge_to_scope": "member_of", "on_member": True},
                "amounts": {"arity": "vector", "unit": "qty", "allowed_kinds": ["mutable_state", "fixed_fact"], "edge_to_scope": "member_of", "on_member": True},
                "cap": {"arity": "scalar", "unit": "cap", "allowed_kinds": ["fixed_fact"], "on_scope": True},
            },
            "exactness": "exact",
            "dependencies": ["collection.pair_sum"],
            "evidence": [{"w": [1, 2], "a": [1, 1], "cap": 3, "sat": True}, {"w": [1, 2], "a": [2, 2], "cap": 3, "sat": False}],
        },
        {
            "id": "law.linear_conservation.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "generic node conservation (Kirchhoff KCL / flow balance): sum(in) == sum(out)",
            "scope_kind": "container",
            "op": "kcl_balance",
            "roles": {
                "inflows": {"arity": "vector", "unit": "A", "allowed_kinds": ["mutable_state", "fixed_fact", "unknown_obs"], "edge_to_scope": "flows_into", "on_member": True},
                "outflows": {"arity": "vector", "unit": "A", "allowed_kinds": ["mutable_state", "fixed_fact", "unknown_obs"], "edge_to_scope": "flows_out_of", "on_member": True},
            },
            "exactness": "exact",
            "dependencies": ["collection.pair_sum"],
            "evidence": [{"in": [3, 2], "out": [5], "sat": True}, {"in": [3, 1], "out": [5], "sat": False}],
        },
        {
            "id": "law.ohm_bilinear.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "Ohm law V = I * R (linear when R fixed, bilinear when both I and R vary!)",
            "scope_kind": "element",
            "op": "bilinear_eq",
            "roles": {
                "voltage": {"arity": "scalar", "unit": "V", "allowed_kinds": ["mutable_state", "fixed_fact", "derived"], "on_scope": True},
                "current": {"arity": "scalar", "unit": "A", "allowed_kinds": ["mutable_state", "fixed_fact", "unknown_obs"], "on_scope": True},
                "resistance": {"arity": "scalar", "unit": "ohm", "allowed_kinds": ["mutable_state", "fixed_fact", "unknown_obs"], "on_scope": True},
            },
            "exactness": "exact",
            "dependencies": [],
            "evidence": [{"V": 6, "I": 2, "R": 3, "sat": True}, {"V": 5, "I": 2, "R": 3, "sat": False}],
        },
        {
            "id": "law.kvl_sum.v1",
            "version": 1,
            "provenance_class": "supplied_domain_law",
            "origin": "Kirchhoff voltage loop sum(V_drop) == V_source",
            "scope_kind": "container",
            "op": "eq_linear_sum",
            "roles": {
                "drops": {"arity": "vector", "unit": "V", "allowed_kinds": ["mutable_state", "fixed_fact", "derived"], "edge_to_scope": "in_loop", "on_member": True},
                "source": {"arity": "scalar", "unit": "V_src", "allowed_kinds": ["fixed_fact", "mutable_state"], "on_scope": True},
            },
            "exactness": "exact",
            "dependencies": ["collection.pair_sum"],
            "evidence": [{"drops": [2, 4], "src": 6, "sat": True}, {"drops": [2, 3], "src": 6, "sat": False}],
        },
    ]


def build_rewrite_pack() -> list[dict[str, Any]]:
    """Elementary mathematical transformation rules (NO pre-authored moment_equiv_cert.v1!)."""
    return [
        {"id": "rw.distribute_mul_sub", "provenance_class": "supplied_rewrite_rule", "pattern": "a*(b - c)", "replacement": "a*b - a*c", "guard": "commutative_ring", "direction": "bidir"},
        {"id": "rw.distribute_sum_mul_sub", "provenance_class": "supplied_rewrite_rule", "pattern": "sum(F_i*(x_i - p))", "replacement": "sum(F_i*x_i) - sum(F_i*p)", "guard": "finite_sum_ring", "direction": "bidir"},
        {"id": "rw.factor_const_from_sum", "provenance_class": "supplied_rewrite_rule", "pattern": "sum(F_i*p)", "replacement": "p*sum(F_i)", "guard": "independent_of_index", "direction": "bidir"},
        {"id": "rw.factor_common_mul", "provenance_class": "supplied_rewrite_rule", "pattern": "a*(b + c) + a*d", "replacement": "a*(b + c + d)", "guard": "commutative_ring", "direction": "bidir"},
        {"id": "rw.sub_zero_move_rhs", "provenance_class": "supplied_rewrite_rule", "pattern": "A - B == 0", "replacement": "A == B", "guard": "additive_group", "direction": "bidir"},
        {"id": "rw.group_additive_terms", "provenance_class": "supplied_rewrite_rule", "pattern": "a + b - c - d", "replacement": "(a + b) - (c + d)", "guard": "additive_group", "direction": "bidir"},
        {"id": "rw.add_sub_cancel", "provenance_class": "supplied_rewrite_rule", "pattern": "(x + y) - y", "replacement": "x", "guard": "additive_group", "direction": "fwd"},
        {"id": "rw.substitute_eq", "provenance_class": "supplied_rewrite_rule", "pattern": "P = I*V, V = I*R", "replacement": "P = I*I*R", "guard": "exact_equality_scope", "direction": "fwd"},
        # Guarded rules that MUST reject unsound generalizations!
        {"id": "rw.cancel_mul_factor", "provenance_class": "supplied_rewrite_rule", "pattern": "a*x == a*y -> x == y", "replacement": "x == y", "guard": "nonzero_factor", "direction": "fwd"},
        {"id": "rw.cancel_square", "provenance_class": "supplied_rewrite_rule", "pattern": "x**2 == y**2 -> x == y", "replacement": "x == y", "guard": "same_sign_domain", "direction": "fwd"},
        {"id": "rw.int_div_roundtrip", "provenance_class": "supplied_rewrite_rule", "pattern": "(x // k) * k -> x", "replacement": "x", "guard": "divisible_by_k", "direction": "fwd"},
    ]


def build_algorithms_pack() -> list[dict[str, Any]]:
    """Concept Algorithms portable manifest — 12 computational knowledge records."""
    return [
        {
            "id": "alg.indexed_binding",
            "version": 1,
            "backend": "binder.py",
            "implementation_kind": "python_reference",
            "license": "repo-internal",
            "inputs": ["FactWorld", "LawSpec", "ObjectiveSpec"],
            "outputs": ["RoleBinding", "VarSpec[]"],
            "applicability": {"all_true": ["has_fact_graph"]},
            "guarantees": ["typed_unit_direction_sound"],
            "limitations": ["finite_relations_only"],
            "complexity_prior": "O(|V_local| + |E_local|)",
            "dependencies": [],
            "compositional_steps": ["retrieve_local_subgraph", "filter_by_unit_and_kind", "unify_directed_edges", "check_uniqueness"],
        },
        {
            "id": "alg.symbolic_rewrite",
            "version": 1,
            "backend": "sympy+equiv.py",
            "implementation_kind": "native_library",
            "license": "BSD-3 (sympy 1.14.0)",
            "inputs": ["ExprAST", "RewritePack", "DomainGuards"],
            "outputs": ["EquivCertificate", "RewrittenExpr"],
            "applicability": {"all_true": ["all_finite_domains"]},
            "guarantees": ["sympy_cross_verified", "guard_checked"],
            "limitations": ["bounded_rewrite_depth"],
            "complexity_prior": "O(b^d)",
            "dependencies": [],
            "compositional_steps": ["match_rewrite_rule", "verify_guard", "apply_rewrite", "sympy_verify_equiv"],
        },
        {
            "id": "alg.constraint_propagation",
            "version": 1,
            "backend": "backends.py::propagate_ir",
            "implementation_kind": "reused_repo_module",
            "license": "repo-internal (C109 derivative)",
            "inputs": ["FormulatedModel"],
            "outputs": ["ReducedDomains", "ContradictionOrActive"],
            "applicability": {"all_true": ["all_finite_domains"], "all_false": ["has_transitions"]},
            "guarantees": ["sound_interval_narrowing"],
            "limitations": ["incomplete_without_search"],
            "complexity_prior": "O(pass * |C| * |D|)",
            "dependencies": [],
            "compositional_steps": ["queue_constraints", "narrow_intervals", "prune_empty"],
        },
        {
            "id": "alg.dependency_decomp",
            "version": 1,
            "backend": "networkx.connected_components",
            "implementation_kind": "native_library",
            "license": "BSD-3 (networkx 3.6.1)",
            "inputs": ["FormulatedModel"],
            "outputs": ["ComponentPartition[]"],
            "applicability": {"all_true": ["all_finite_domains"], "all_false": ["has_transitions"], "min_components": 2},
            "guarantees": ["exact_separable_partition"],
            "limitations": ["no_gain_if_single_component"],
            "complexity_prior": "O(|V| + |E|)",
            "dependencies": [],
            "compositional_steps": ["build_primal_graph", "connected_components", "summarize_additive_budget"],
        },
        {
            "id": "alg.dp_chain",
            "version": 1,
            "backend": "backends.py::solve_dp_chain",
            "implementation_kind": "python_reference",
            "license": "repo-internal",
            "inputs": ["FormulatedModel"],
            "outputs": ["ExactOptimalWitness"],
            "applicability": {
                "all_true": ["all_finite_domains", "is_chain", "nonneg_costs"],
                "all_false": ["has_transitions", "has_unknowns", "has_routes"],
            },
            "guarantees": ["exact_global_optimum_polytime"],
            "limitations": ["chain_pathwidth_1_only"],
            "complexity_prior": "O(N * |D|^2)",
            "dependencies": ["alg.constraint_propagation"],
            "compositional_steps": ["order_chain_vars", "forward_min_cost_dp", "backtrack_argmin"],
        },
        {
            "id": "alg.variable_elimination",
            "version": 1,
            "backend": "networkx+backends.py::solve_var_elim",
            "implementation_kind": "native_library",
            "license": "BSD-3 (networkx min-fill) + repo-internal",
            "inputs": ["FormulatedModel"],
            "outputs": ["ExactOptimalWitness"],
            "applicability": {
                "all_true": ["all_finite_domains", "nonneg_costs"],
                "all_false": ["has_transitions", "has_unknowns", "has_routes"],
                "max_treewidth": 3,
                "max_comp_vars": 32,
            },
            "guarantees": ["exact_global_optimum"],
            "limitations": ["exponential_in_treewidth"],
            "complexity_prior": "O(N * |D|^(tw+1))",
            "dependencies": ["alg.dependency_decomp"],
            "compositional_steps": ["min_fill_order", "build_factors", "bucket_eliminate_min", "backtrack"],
        },
        {
            "id": "alg.highs_milp",
            "version": 1,
            "backend": "scipy.optimize.milp (HiGHS)",
            "implementation_kind": "native_library",
            "license": "BSD-3 (scipy 1.17.1) / MIT (HiGHS)",
            "inputs": ["FormulatedModel"],
            "outputs": ["ExactOptimalWitness"],
            "applicability": {
                "all_true": ["all_finite_domains", "is_linear_milp_ok", "nonneg_costs"],
                "all_false": ["has_transitions", "has_unknowns"],
            },
            "guarantees": ["exact_global_milp_optimum"],
            "limitations": ["linear_integer_only", "rejects_bilinear"],
            "complexity_prior": "native C++ branch-and-cut",
            "dependencies": [],
            "compositional_steps": ["encode_indicators", "build_sparse_matrix", "invoke_highs", "decode_witness"],
        },
        {
            "id": "alg.deferred_mrv",
            "version": 1,
            "backend": "backends.py::solve_factored_csp",
            "implementation_kind": "reused_repo_module",
            "license": "repo-internal (C109 derivative)",
            "inputs": ["FormulatedModel"],
            "outputs": ["ExactOptimalWitness"],
            "applicability": {"all_true": ["all_finite_domains"], "all_false": ["has_transitions"]},
            "guarantees": ["exact_within_node_budget", "supports_bilinear_and_unknowns"],
            "limitations": ["exponential_worst_case_dense"],
            "complexity_prior": "O(branch^N)",
            "dependencies": ["alg.constraint_propagation", "alg.dependency_decomp"],
            "compositional_steps": ["propagate", "select_mrv_var", "branch_and_bound", "verify_leaf"],
        },
        {
            "id": "alg.state_space_search",
            "version": 1,
            "backend": "backends.py::solve_sequential_search (heapq Dijkstra)",
            "implementation_kind": "python_reference",
            "license": "repo-internal (inspired by docs/f105/planner.py semantics)",
            "inputs": ["FormulatedModel (with TransitionDef)"],
            "outputs": ["ActionTrace"],
            "applicability": {"all_true": ["has_transitions", "nonneg_costs"]},
            "guarantees": ["exact_shortest_valid_action_trace"],
            "limitations": ["state_space_blowup_large_N"],
            "complexity_prior": "O(|S| log |S|)",
            "dependencies": [],
            "compositional_steps": ["dijkstra_agenda", "apply_transitions", "replay_safety"],
        },
        {
            "id": "alg.goal_regression",
            "version": 1,
            "backend": "docs/c108/regression.py::Investigation",
            "implementation_kind": "reused_repo_module",
            "license": "repo-internal (pinned C108)",
            "inputs": ["TransitionGoal"],
            "outputs": ["ActionTrace"],
            "applicability": {"all_true": ["has_transitions", "nonneg_costs"]},
            "guarantees": ["exact_unit_cost_regression"],
            "limitations": ["requires_finite_grounded_rules"],
            "complexity_prior": "backward agenda",
            "dependencies": [],
        },
        {
            "id": "alg.scoped_memo",
            "version": 1,
            "backend": "compose.py::ScopedMemo",
            "implementation_kind": "python_reference",
            "license": "repo-internal",
            "inputs": ["ImmutableSubproblemKey"],
            "outputs": ["CachedSubResult"],
            "applicability": {"all_true": ["all_finite_domains"]},
            "guarantees": ["exact_keyed_hit"],
            "limitations": ["stale_if_deps_omitted"],
            "complexity_prior": "O(1) hit",
            "dependencies": [],
        },
        {
            "id": "alg.dep_invalidation",
            "version": 1,
            "backend": "compose.py::DepCache",
            "implementation_kind": "python_reference",
            "license": "repo-internal",
            "inputs": ["DependencyHash", "CacheTable"],
            "outputs": ["ValidSubset", "InvalidatedKeys"],
            "applicability": {"all_true": ["all_finite_domains"]},
            "guarantees": ["zero_stale_reuse"],
            "limitations": ["conservative_on_shared_globals"],
            "complexity_prior": "O(|affected_components|)",
            "dependencies": ["alg.scoped_memo"],
        },
    ]


def build_domains_pack() -> dict[str, Any]:
    """Declarative domain metadata for held-out DC Electrical Circuits (zero host engine code!)."""
    return {
        "domain_id": "dc_circuits.v1",
        "provenance_class": "supplied_domain_law",
        "description": "Discrete DC resistive circuits: KCL node balance, KVL loop sum, Ohm V=I*R, power budget, unknown fault current.",
        "units": {"V": "volt", "V_src": "source_volt", "A": "ampere", "ohm": "resistance", "W": "watt"},
        "reused_laws": ["law.linear_conservation.v1", "law.ohm_bilinear.v1", "law.kvl_sum.v1", "law.linear_budget.v1"],
        "reused_algorithms": [
            "alg.indexed_binding",
            "alg.symbolic_rewrite",
            "alg.constraint_propagation",
            "alg.dependency_decomp",
            "alg.highs_milp",
            "alg.variable_elimination",
            "alg.deferred_mrv",
        ],
        "engine_edits_required": 0,
    }


def write_and_verify_packs() -> None:
    LAWS_PACK_PATH.write_text(json.dumps(build_laws_pack(), indent=2) + "\n")
    REWRITE_PACK_PATH.write_text(json.dumps(build_rewrite_pack(), indent=2) + "\n")
    ALGS_PACK_PATH.write_text(json.dumps(build_algorithms_pack(), indent=2) + "\n")
    DOMAINS_PACK_PATH.write_text(json.dumps(build_domains_pack(), indent=2) + "\n")

    laws = json.loads(LAWS_PACK_PATH.read_text())
    algs = json.loads(ALGS_PACK_PATH.read_text())
    rewrites = json.loads(REWRITE_PACK_PATH.read_text())
    dom = json.loads(DOMAINS_PACK_PATH.read_text())
    assert len(laws) == 8 and len(rewrites) == 11 and len(algs) == 12
    alg_ids = {a["id"] for a in algs}
    law_ids = {l["id"] for l in laws}
    for a in algs:
        assert set(a["dependencies"]) <= alg_ids
    assert set(dom["reused_laws"]) <= law_ids
    assert set(dom["reused_algorithms"]) <= alg_ids
    # Finite evidence checks on all laws
    for l in laws:
        for ev in l["evidence"]:
            lid = l["id"]
            if lid == "law.weighted_balance.v1":
                assert (sum(w * (x - ev["o"]) for w, x in zip(ev["w"], ev["x"])) == 0) == ev["sat"]
            elif lid == "law.symmetric_clearance.v1":
                assert (abs(ev["x"]) <= ev["r"]) == ev["sat"]
            elif lid == "law.origin_distinct.v1":
                assert (ev["a"] != ev["b"]) == ev["sat"]
            elif lid == "law.origin_equal.v1":
                assert (ev["a"] == ev["b"]) == ev["sat"]
            elif lid == "law.linear_budget.v1":
                assert (sum(w * a for w, a in zip(ev["w"], ev["a"])) <= ev["cap"]) == ev["sat"]
            elif lid == "law.linear_conservation.v1":
                assert (sum(ev["in"]) == sum(ev["out"])) == ev["sat"]
            elif lid == "law.ohm_bilinear.v1":
                assert (ev["V"] == ev["I"] * ev["R"]) == ev["sat"]
            elif lid == "law.kvl_sum.v1":
                assert (sum(ev["drops"]) == ev["src"]) == ev["sat"]


def load_packs() -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    laws = {r["id"]: r for r in json.loads(LAWS_PACK_PATH.read_text())}
    rewrites = json.loads(REWRITE_PACK_PATH.read_text())
    algs = {a["id"]: a for a in json.loads(ALGS_PACK_PATH.read_text())}
    dom = json.loads(DOMAINS_PACK_PATH.read_text())
    return laws, rewrites, algs, dom


if __name__ == "__main__":
    write_and_verify_packs()
    print("Wrote and verified Cycle 110 portable knowledge packs.")
