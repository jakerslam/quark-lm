"""Unit tests for Cycle 81: Production Incremental Org, Propagation & Dynamic Prereq Selection."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle81 import _path, _views_equal
from concept.tokens.relations import (
    E,
    ProofStep,
    _record_construction_inherited_certs,
    _synthesize_conjunction_guided,
    _try_incremental_org_cert_propagate,
    _try_incremental_org_leaf_add,
    canon_rel_expr,
    eval_rel_expr,
    verify_proof,
)


def test_incremental_leaf_add_matches_full_rebuild():
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    x1 = canon_rel_expr(E("SUBSET", (r, _path("+-"))))
    x2 = canon_rel_expr(E("SUBSET", (r, _path("-+"))))
    lr = _make_learner()
    _add_rel(lr, "tok:p:1", x1)
    _add_rel(lr, "tok:p:2", x2)
    pos_q = [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0])][:15]
    neg_q = [g for g in graphs if not eval_rel_expr(d, {"R": g[1]}, g[0])][:15]
    _synthesize_conjunction_guided(lr, pos_q, neg_q, max_arity=2, use_org_cache=True)

    # Promote compound d & x1 via ordinary synthesis -> updates org cache incrementally!
    pos_1 = [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x1, {"R": g[1]}, g[0])]
    neg_1 = [g for g in graphs if not (eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x1, {"R": g[1]}, g[0]))]
    ans = _synthesize_conjunction_guided(lr, pos_1, neg_1, max_arity=2, promote=True, inherit_construction_certs=True, use_org_cache=True)
    assert ans["promotion_status"] == "promoted"

    r_hit = _synthesize_conjunction_guided(lr, pos_q, neg_q, max_arity=2, use_org_cache=True)
    assert r_hit["org_cache_hit"] is True
    inc_v = lr._rel_org_cache[("", "R")][1]

    lr._rel_org_cache = {}
    _synthesize_conjunction_guided(lr, pos_q, neg_q, max_arity=2, use_org_cache=True)
    ref_v = lr._rel_org_cache[("", "R")][1]
    assert _views_equal(inc_v, ref_v)


def test_dynamic_prereq_selection_matches_static_parity():
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    sym = canon_rel_expr(E("SUBSET", (r, rc)))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    lr = _make_learner()
    for i, w in enumerate(("+-", "-+", "--", "++-", "+--")):
        cw = canon_rel_expr(E("SUBSET", (r, _path(w))))
        full = canon_rel_expr(E("SUBSET", (r, E("INTER", (rc, _path(w))))))
        _add_rel(lr, f"tok:f:{i}", full)
        _record_construction_inherited_certs(lr, f"tok:f:{i}", full, (sym, cw), "")

    pos = [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0]) and not eval_rel_expr(sym, {"R": g[1]}, g[0])][:15]
    neg = [g for g in graphs if not eval_rel_expr(d, {"R": g[1]}, g[0])][:15]
    rs = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, prereq_selection="static", use_org_cache=True)
    rd = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, prereq_selection="dynamic", use_org_cache=True)
    assert (rs["status"], rs["conjunction"]) == (rd["status"], rd["conjunction"])
    assert rd["atoms_excluded_by_prereq"] == rs["atoms_excluded_by_prereq"]


def test_incremental_overflow_falls_back_conservatively():
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    x1 = canon_rel_expr(E("SUBSET", (r, _path("+-"))))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    lr = _make_learner()
    _add_rel(lr, "tok:p:1", x1)
    pos_q = [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0])][:10]
    neg_q = [g for g in graphs if not eval_rel_expr(d, {"R": g[1]}, g[0])][:10]
    _synthesize_conjunction_guided(lr, pos_q, neg_q, max_arity=2, use_org_cache=True)
    prev_rev = lr._rel_org_cache[("", "R")][0]
    lr.dep_ledger._org_overflow = True
    assert _try_incremental_org_leaf_add(lr, "tok:p:1", "", "R", prev_rev) is False
