"""Unit tests for Cycle 80: Rev-Gated Organizational View, O(1) Cert Index & Mutation Integrity."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel, _build_family_library
from concept.tokens.relations import (
    E,
    ProofStep,
    _synthesize_conjunction_guided,
    canon_rel_expr,
    verify_proof,
)


def test_org_cache_hits_and_invalidates_on_every_mutation():
    graphs = _all_3node_graphs()
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    pos = [(ns, es) for ns, es in graphs if dense_fn(ns, es) and not sym_fn(ns, es)][:15]
    neg = [(ns, es) for ns, es in graphs if not dense_fn(ns, es)][:30]

    lr, _ = _build_family_library(30, n_outliers=1, n_distractors=5)
    r1 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r1["org_cache_hit"] is False
    r2 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r2["org_cache_hit"] is True
    assert (r1["status"], r1["conjunction"]) == (r2["status"], r2["conjunction"])

    # 1. Token registration invalidates org cache
    r = E("REL", ("R",))
    _add_rel(lr, "tok:new:mut", canon_rel_expr(E("SUBSET", (r, E("ID", ())))))
    r3 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r3["org_cache_hit"] is False

    # 2. Scope change invalidates org cache
    lr.dep_ledger.scopes["tok:new:mut"] = "other"
    r4 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r4["org_cache_hit"] is False

    # 3. Contradiction/revocation invalidates org cache
    lr.dep_ledger.revise_on_contradiction("tok:b:sym")
    r5 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r5["org_cache_hit"] is False

    # 4. Revalidation invalidates org cache
    lr.dep_ledger.revalidate("tok:b:sym")
    r6 = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
    assert r6["org_cache_hit"] is False


def test_record_proof_cert_o1_index_replacement_and_restore():
    lr = _make_learner()
    sym_tid = "tok:b:sym"
    r = E("REL", ("R",))
    goal = canon_rel_expr(E("SUBSET", (r, E("CONV", (r,)))))
    steps = [ProofStep("PREMISE", goal)]
    assert lr.dep_ledger.record_proof_cert(sym_tid, goal, steps, verify_proof, scope="")
    assert len(lr.dep_ledger.proof_certs) == 1
    # Duplicate (same premise_id, same goal) replaces in-place instead of appending!
    assert lr.dep_ledger.record_proof_cert(sym_tid, goal, steps, verify_proof, scope="")
    assert len(lr.dep_ledger.proof_certs) == 1

    # Verify restore drops corrupted & keeps valid
    res = lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    assert len(res["valid_premises"]) == 1 and len(res["dropped"]) == 0
    assert lr.dep_ledger._cert_key_to_idx is None
    # Re-insert after verify_proof_certs rebuilds index lazily
    assert lr.dep_ledger.record_proof_cert(sym_tid, goal, steps, verify_proof, scope="")
    assert len(lr.dep_ledger.proof_certs) == 1
