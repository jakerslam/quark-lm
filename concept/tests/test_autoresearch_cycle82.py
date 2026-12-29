"""Unit tests for Cycle 82: Generic REL-LHS Goal Grammar, Autonomous Distinction & Integrity."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle82 import _autonomous_select_and_verify, _setup_acquired_15
from concept.tokens.relations import (
    E,
    _enumerate_candidate_goals,
    _synthesize_conjunction_guided,
    canon_rel_expr,
    eval_rel_expr,
)


def test_enumerate_candidate_goals_includes_rel_lhs_without_hardcoding():
    r = E("REL", ("R",))
    q = canon_rel_expr(E("SUBSET", (r, E("COMP", (E("CONV", (r,)), E("TOP", ()))))))
    gs_default = _enumerate_candidate_goals("R", max_size=4)
    gs_ext = _enumerate_candidate_goals("R", max_size=4, include_rel_lhs=True)
    assert q not in gs_default
    assert q in gs_ext


def test_condition_c_acquires_verified_distinction_without_q_in_library():
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    q = canon_rel_expr(E("SUBSET", (r, E("COMP", (E("CONV", (r,)), E("TOP", ()))))))
    lr, d, train, _ = _setup_acquired_15(graphs)
    assert all(canon_rel_expr(t.template) != q for t in lr.graph.lib.tokens.values())

    existing = {canon_rel_expr(t.template) for t in lr.graph.lib.tokens.values() if lr.graph.domains.get(t.immutable_id) == "relation"}
    novel = [c for c in _enumerate_candidate_goals("R", max_size=4, include_rel_lhs=True) if c not in existing]
    res = _autonomous_select_and_verify(
        lr, novel, train, policy="info_gain", max_candidates=6, max_prover_calls=60, promote_winner=True,
    )
    assert res["new_certs"] >= 2
    assert len(res["discovered"]) >= 1
    assert len(res["promoted_org_tokens"]) >= 1


def test_multi_scope_org_cache_isolation():
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    sym = canon_rel_expr(E("SUBSET", (r, E("CONV", (r,)))))
    lr = _make_learner()
    _add_rel(lr, "tok:other:sym", sym, scope="other")
    pos = [g for g in graphs if eval_rel_expr(sym, {"R": g[1]}, g[0])][:10]
    neg = [g for g in graphs if not eval_rel_expr(sym, {"R": g[1]}, g[0])][:10]
    r1 = _synthesize_conjunction_guided(lr, pos, neg, scope="", use_org_cache=True)
    r2 = _synthesize_conjunction_guided(lr, pos, neg, scope="other", use_org_cache=True)
    assert r1["atoms_available"] != r2["atoms_available"]
    assert ("", "R") in lr._rel_org_cache and ("other", "R") in lr._rel_org_cache
