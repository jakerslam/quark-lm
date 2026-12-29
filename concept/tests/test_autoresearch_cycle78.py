"""Unit tests for Cycle 78: Discovery Preflight, Helper Identity & Early Negative Rejection."""
from __future__ import annotations

import json
import subprocess
import sys

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.relations import (
    DependencyLedger,
    E,
    _failed_at_budget,
    _goal_helper_sig,
    _synthesize_conjunction_guided,
    canon_rel_expr,
    discover_semantic_prerequisites,
    eval_rel_expr,
)


def _add_rel(lr, tid: str, expr: E, scope: str = "") -> None:
    tok = CognitiveToken(
        immutable_id=tid, template=expr, param_names=("R",),
        provenance="test_c78", epistemic_status="validated", validation_count=5,
    )
    lr.graph.lib.register(tok)
    lr.graph.domains[tid] = "relation"
    lr.graph.record_acquisition(tid)
    if scope:
        lr.dep_ledger.scopes[tid] = scope
    lr.dep_ledger.register(tid, "valid")


def test_preflight_skips_graph_evaluations_on_repeat_and_restore():
    graphs = _all_3node_graphs()
    lr = _make_learner()
    goal = canon_rel_expr(E("SUBSET", (E("COMP", (E("REL", ("R",)), E("REL", ("R",)))), E("REL", ("R",)))))
    # Call 1 proves new helpers; Call 2 legitimately reconsiders pairs that gained new helpers.
    discover_semantic_prerequisites(lr, counterexample_graphs=graphs, candidate_goals=[goal], max_goals=4, max_proof_attempts=16)
    discover_semantic_prerequisites(lr, counterexample_graphs=graphs, candidate_goals=[goal], max_goals=4, max_proof_attempts=16)

    import concept.tokens.relations as rel_mod
    orig_gs = rel_mod._graph_signatures
    gs_calls = 0

    def counting_gs(*a, **kw):
        nonlocal gs_calls
        gs_calls += 1
        return orig_gs(*a, **kw)

    rel_mod._graph_signatures = counting_gs
    try:
        rep = discover_semantic_prerequisites(
            lr, counterexample_graphs=graphs, candidate_goals=[goal], max_goals=4, max_proof_attempts=16,
        )
    finally:
        rel_mod._graph_signatures = orig_gs

    assert rep["preflight_skipped"] is True
    assert rep["internal_prover_calls"] == 0
    assert gs_calls == 0

    # Fresh subprocess restore preserves zero prover calls; derived _rel_sig_cache is not persisted,
    # so call 1 rebuilds it once (gs=1, calls=0) and call 2 skips entirely (skipped=True, gs=0, calls=0).
    snap = lr.serialize()
    code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner, _all_3node_graphs\n"
        "from concept.tokens.relations import discover_semantic_prerequisites, canon_rel_expr, E\n"
        "import concept.tokens.relations as rm\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "g = canon_rel_expr(E('SUBSET', (E('COMP', (E('REL', ('R',)), E('REL', ('R',)))), E('REL', ('R',)))))\n"
        "graphs = _all_3node_graphs()\n"
        "c = [0]; orig = rm._graph_signatures\n"
        "rm._graph_signatures = lambda *a, **k: (c.__setitem__(0, c[0]+1) or orig(*a, **k))\n"
        "r1 = discover_semantic_prerequisites(lr, counterexample_graphs=graphs, candidate_goals=[g], max_goals=4, max_proof_attempts=16)\n"
        "c1 = c[0]; c[0] = 0\n"
        "r2 = discover_semantic_prerequisites(lr, counterexample_graphs=graphs, candidate_goals=[g], max_goals=4, max_proof_attempts=16)\n"
        "print(json.dumps({'r1_calls': r1['internal_prover_calls'], 'r1_gs': c1, 'r2_skipped': r2['preflight_skipped'], 'r2_calls': r2['internal_prover_calls'], 'r2_gs': c[0]}))\n"
    )
    out = json.loads(subprocess.check_output([sys.executable, "-c", code], input=snap, text=True))
    assert out == {"r1_calls": 0, "r1_gs": 1, "r2_skipped": True, "r2_calls": 0, "r2_gs": 0}


def test_helper_identity_and_strategy_reconsideration():
    sig_a = _goal_helper_sig([(E("REL", ("R",)), [], "tok:a")])
    sig_b = _goal_helper_sig([(E("REL", ("R",)), [], "tok:b")])
    assert sig_a != sig_b

    rows = [{"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": 200,
             "helper_count": 1, "proof_strategy": "helper_first", "helper_sig": sig_a}]
    assert _failed_at_budget(rows, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)
    # Same cardinality, different helper -> MUST reconsider!
    assert not _failed_at_budget(rows, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_b)
    # Revoked helper -> MUST reconsider!
    assert not _failed_at_budget(rows, 200, 0, proof_strategy="helper_first", cur_helper_sig="")
    # Increased budget -> MUST reconsider!
    assert not _failed_at_budget(rows, 250, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)

    # direct_only failure must NOT suppress helper_first
    rows_d = [{"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": 200,
               "helper_count": 0, "proof_strategy": "direct_only", "helper_sig": ""}]
    assert _failed_at_budget(rows_d, 200, 0, proof_strategy="direct_only", cur_helper_sig="")
    assert not _failed_at_budget(rows_d, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)


def test_failed_proofs_sanitization_drops_corrupt_entries():
    dl = DependencyLedger.from_dict({
        "failed_proofs": [
            {"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": 100,
             "helper_count": 1, "proof_strategy": "helper_first", "helper_sig": "abc"},
            {"premise_key": 123, "goal_key": "G", "scope": "", "max_steps": 100},
            {"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": "bad"},
            "garbage",
        ]
    })
    assert len(dl.failed_proofs) == 1
    assert dl.failed_proofs[0]["helper_sig"] == "abc"
    assert dl.failed_proofs[0]["proof_strategy"] == "helper_first"


def test_early_negative_rejection_witness_cache_and_invalidation():
    graphs = _all_3node_graphs()
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    pos = [(ns, es) for ns, es in graphs if sym_fn(ns, es)][:100]
    neg = [(ns, es) for ns, es in graphs if not sym_fn(ns, es)][:100]

    lr = _make_learner()
    sym_tok = lr.graph.lib.tokens.pop("tok:b:sym")
    r1 = _synthesize_conjunction_guided(lr, pos, neg, early_neg_reject=True, use_witness_cache=True)
    assert r1["status"] == "unresolved"
    assert r1["early_neg_rejected"] is True
    assert r1["failure_kind"] == "conjunction_witness_impossible"
    assert r1["candidate_exams"] == 0

    r2 = _synthesize_conjunction_guided(lr, pos, neg, early_neg_reject=True, use_witness_cache=True)
    assert r2["witness_cache_hit"] is True
    assert r2["neg_graphs_evaluated"] == 1

    # Restore sym token -> witness MUST invalidate and synthesis MUST succeed!
    lr.graph.lib.tokens["tok:b:sym"] = sym_tok
    lr.graph.lib.bump_rev()
    r3 = _synthesize_conjunction_guided(lr, pos, neg, early_neg_reject=True, use_witness_cache=True)
    assert r3["witness_invalidated"] is True
    assert r3["status"] == "resolved_by_conjunction_synthesis"


def test_arity_limited_failure_not_mislabeled_impossible():
    graphs = _all_3node_graphs()
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    pos = [(ns, es) for ns, es in graphs if sym_fn(ns, es) and dense_fn(ns, es)]
    neg = [(ns, es) for ns, es in graphs if not (sym_fn(ns, es) and dense_fn(ns, es))][:120]

    lr = _make_learner()
    rep = _synthesize_conjunction_guided(lr, pos, neg, max_arity=1, early_neg_reject=True, use_witness_cache=True)
    assert rep["status"] == "unresolved"
    assert rep["early_neg_rejected"] is False
    assert rep["failure_kind"] == "arity_or_search_unresolved"
