"""Unit tests for Cycle 79: Selective Activation, Construction Certs & Shared Compound Bits."""
from __future__ import annotations

import json
import subprocess
import sys

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _build_family_library
from concept.tokens.relations import (
    E,
    ProofStep,
    _construction_inter_proof,
    _synthesize_conjunction_guided,
    canon_rel_expr,
    eval_rel_expr,
    verify_proof,
)


def test_construction_inter_proof_verifies_independently():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    rr = E("COMP", (r, r))
    id_ = E("ID", ())
    conj = canon_rel_expr(E("SUBSET", (r, E("INTER", (rc, E("INTER", (rr, id_)))))))
    for leaf_rhs in (rc, rr, id_):
        leaf = canon_rel_expr(E("SUBSET", (r, leaf_rhs)))
        steps = _construction_inter_proof(conj, leaf)
        assert steps is not None
        ok, reason = verify_proof(conj, leaf, steps)
        assert ok is True, reason


def test_selective_prerequisite_screening_and_outlier_preservation():
    graphs = _all_3node_graphs()
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    pos = [(ns, es) for ns, es in graphs if dense_fn(ns, es) and not all((y, x) in es for x, y in es)][:15]
    neg = [(ns, es) for ns, es in graphs if not dense_fn(ns, es)][:30]

    lr, fam_ids = _build_family_library(40, n_outliers=1, n_distractors=5)
    r_on = _synthesize_conjunction_guided(
        lr, pos, neg, max_arity=2, use_prereq_screening=True, derive_compound_bits=True,
    )
    r_off = _synthesize_conjunction_guided(
        lr, pos, neg, max_arity=2, use_prereq_screening=False, derive_compound_bits=False,
    )
    assert (r_on["status"], r_on["conjunction"]) == (r_off["status"], r_off["conjunction"])
    assert r_on["prereqs_evaluated"] >= 1
    assert r_on["atoms_excluded_by_prereq"] >= 20
    assert r_on["atoms_evaluated_on_pos"] < r_off["atoms_evaluated_on_pos"]
    assert "tok:outlier:0" in lr.graph.lib.tokens


def test_shared_compound_derivation_eliminates_extra_evals():
    graphs = _all_3node_graphs()
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    pos = [(ns, es) for ns, es in graphs if sym_fn(ns, es) and dense_fn(ns, es)][:60]
    neg = [(ns, es) for ns, es in graphs if not (sym_fn(ns, es) and dense_fn(ns, es))][:60]

    lr = _make_learner()
    # Promote sym & dense compound
    r1 = _synthesize_conjunction_guided(
        lr, pos, neg, max_arity=2, promote=True, inherit_construction_certs=True,
        derive_compound_bits=True, use_prereq_screening=True,
    )
    assert r1["promotion_status"] == "promoted"
    assert r1["construction_certs_added"] >= 2

    # Repeat: compound bits MUST be derived from primitive components with ZERO extra evals!
    r2 = _synthesize_conjunction_guided(
        lr, pos, neg, max_arity=2, promote=True, derive_compound_bits=True, use_prereq_screening=True,
    )
    assert r2["atoms_derived_from_components"] >= 1
    assert r2["status"] == "resolved_by_conjunction_synthesis"

    # Fresh subprocess restore verifies construction-inherited certs!
    snap = lr.serialize()
    code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner\n"
        "from concept.tokens.relations import verify_proof, ProofStep\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "res = lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)\n"
        "print(json.dumps({'valid': len(res['valid_premises']), 'dropped': len(res['dropped'])}))\n"
    )
    out = json.loads(subprocess.check_output([sys.executable, "-c", code], input=snap, text=True))
    assert out["valid"] >= 2 and out["dropped"] == 0
