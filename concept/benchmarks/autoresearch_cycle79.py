"""Cycle 79 Benchmark Suite — Knowledge Scaling Siege I: Selective Intellectual Activation.

Evaluates:
  - Gate 1: Verified hierarchical prerequisite screening & outlier preservation across
            increasing heterogeneous library sizes (N = 100, 1,000, 10,000).
  - Gate 2: Incremental construction-inherited verified certificates vs. global discovery,
            plus fresh Python subprocess v32 restore verification.
  - Gate 3: Shared compound bitmask derivation (B(A & C) = B(A) & B(C)) on Astra's
            width 1, 2, 3 depth fixture and low-reuse stream (exact eval & CPU parity).
  - Gate 4: Genuine 3-generation recursive chain (G3 => G2 => G1 => base) with transitive
            single-check family elimination and causal ablation.

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _base_preds, _make_learner
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.relations import (
    E,
    _record_construction_inherited_certs,
    _synthesize_conjunction_guided,
    canon_rel_expr,
    discover_semantic_prerequisites,
    eval_rel_expr,
    verify_proof,
    ProofStep,
)


def _add_rel(lr: Any, tid: str, expr: E, scope: str = "") -> None:
    tok = CognitiveToken(
        immutable_id=tid, template=expr, param_names=("R",),
        provenance="cycle79_fixture", epistemic_status="validated", validation_count=5,
    )
    lr.graph.lib.register(tok)
    lr.graph.domains[tid] = "relation"
    lr.graph.record_acquisition(tid)
    if scope:
        lr.dep_ledger.scopes[tid] = scope
    lr.dep_ledger.register(tid, "valid")


def _build_family_library(n_family: int, n_outliers: int = 1, n_distractors: int = 10) -> tuple[Any, list[str]]:
    """Build a heterogeneous library with `n_family` distinct expressions sharing `sym` prerequisite,
    plus canonical-EMPTY outliers (Astra's outlier!) and unrelated distractors."""
    lr = _make_learner()
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    sym_e = canon_rel_expr(E("SUBSET", (r, rc)))
    id_ = E("ID", ())

    # Build distinct RHS conjuncts using varied chains of COMP/CONV
    def _chain(idx: int) -> E:
        cur = r
        bits = idx + 1
        while bits > 0:
            step = r if (bits & 1) else rc
            cur = E("COMP", (cur, step))
            bits >>= 1
        return cur

    family_ids: list[str] = []
    for i in range(n_family):
        w = _chain(i % 64)
        if i >= 64:
            # Make distinct ASTs beyond 64 by nesting extra COMP/CONV chains
            w = E("COMP", (w, _chain((i // 64) % 32)))
        conj_rhs = E("INTER", (rc, w))
        full = canon_rel_expr(E("SUBSET", (r, conj_rhs)))
        tid = f"tok:fam:{i}"
        if tid in lr.graph.lib.tokens:
            continue
        _add_rel(lr, tid, full)
        # Attach verified construction-inherited certificate `full => sym_e` (zero global proof search!)
        _record_construction_inherited_certs(lr, tid, full, (sym_e, canon_rel_expr(E("SUBSET", (r, w)))), "")
        family_ids.append(tid)

    # Canonical-EMPTY outlier (Astra's outlier): INTER(EMPTY, CONV(R)) canonicalizes to EMPTY!
    for j in range(n_outliers):
        out_e = canon_rel_expr(E("SUBSET", (r, E("INTER", (E("EMPTY", ()), rc)))))
        _add_rel(lr, f"tok:outlier:{j}", out_e)

    # Unrelated distractors (no `sym` prerequisite)
    for k in range(n_distractors):
        w = _chain(k + 3)
        _add_rel(lr, f"tok:dist:{k}", canon_rel_expr(E("SUBSET", (w, id_))))

    return lr, family_ids


def _count_evals(fn, *args, **kwargs):
    import concept.tokens.relations as rm
    orig = rm.eval_rel_expr
    cnt = [0]

    def wrapped(*a, **kw):
        cnt[0] += 1
        return orig(*a, **kw)

    rm.eval_rel_expr = wrapped
    t0 = time.perf_counter()
    try:
        res = fn(*args, **kwargs)
    finally:
        ms = (time.perf_counter() - t0) * 1000.0
        rm.eval_rel_expr = orig
    return res, ms, cnt[0]


# ---------------------------------------------------------------------------
# Gate 1: Selective Activation Scaling Tournament (N = 100, 1,000, 10,000)
# ---------------------------------------------------------------------------
def run_gate1(graphs) -> dict[str, Any]:
    # Non-symmetric positive observation violates `sym` immediately on pos_graphs[0]!
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    pos_nonsym = [(ns, es) for ns, es in graphs if dense_fn(ns, es) and not all((y, x) in es for x, y in es)][:20]
    neg_nonsym = [(ns, es) for ns, es in graphs if not dense_fn(ns, es)][:40]

    # Put a non-symmetric graph first so prerequisite `sym` is violated on check 1!
    sizes = [100, 1000]
    out: dict[str, Any] = {}
    for n_fam in sizes:
        lr, _ = _build_family_library(n_fam, n_outliers=1, n_distractors=10)
        res_n: dict[str, Any] = {}
        ref = None
        for label, kw in [
            ("exhaustive_pos_filter", {"use_prereq_screening": False, "derive_compound_bits": False}),
            ("prereq_screening_only", {"use_prereq_screening": True, "derive_compound_bits": False}),
            ("prereq_plus_compound", {"use_prereq_screening": True, "derive_compound_bits": True}),
        ]:
            r, ms, evals = _count_evals(
                _synthesize_conjunction_guided, lr, pos_nonsym, neg_nonsym,
                max_arity=2, pos_prefilter=True, early_neg_reject=True,
                use_witness_cache=False, **kw,
            )
            if ref is None:
                ref = (r["status"], r["conjunction"])
            assert (r["status"], r["conjunction"]) == ref, f"Parity mismatch on N={n_fam}/{label}"
            res_n[label] = {
                "ms": round(ms, 3),
                "eval_rel_expr": evals,
                "atoms_available": r["atoms_available"],
                "prereqs_evaluated": r["prereqs_evaluated"],
                "atoms_excluded_by_prereq": r["atoms_excluded_by_prereq"],
                "atoms_evaluated_on_pos": r["atoms_evaluated_on_pos"],
                "atoms_derived_from_components": r["atoms_derived_from_components"],
                "atoms_eliminated_by_component": r["atoms_eliminated_by_component"],
                "candidate_exams": r["candidate_exams"],
                "status": r["status"],
                "outlier_preserved": "tok:outlier:0" in lr.graph.lib.tokens,
            }
        out[f"N_{n_fam}"] = res_n

    # 10,000-token stress check (skipping exhaustive baseline only if slow, measure both!)
    lr10k, _ = _build_family_library(10000, n_outliers=1, n_distractors=10)
    res_10k: dict[str, Any] = {}
    for label, kw in [
        ("exhaustive_pos_filter", {"use_prereq_screening": False, "derive_compound_bits": False}),
        ("prereq_plus_compound", {"use_prereq_screening": True, "derive_compound_bits": True}),
    ]:
        r, ms, evals = _count_evals(
            _synthesize_conjunction_guided, lr10k, pos_nonsym, neg_nonsym,
            max_arity=2, pos_prefilter=True, early_neg_reject=True,
            use_witness_cache=False, **kw,
        )
        res_10k[label] = {
            "ms": round(ms, 3),
            "eval_rel_expr": evals,
            "atoms_available": r["atoms_available"],
            "prereqs_evaluated": r["prereqs_evaluated"],
            "atoms_excluded_by_prereq": r["atoms_excluded_by_prereq"],
            "atoms_evaluated_on_pos": r["atoms_evaluated_on_pos"],
            "atoms_eliminated_by_component": r["atoms_eliminated_by_component"],
            "status": r["status"],
        }
    out["N_10000"] = res_10k
    return out


# ---------------------------------------------------------------------------
# Gate 2: Incremental Construction-Inherited Certs vs. Global Discovery
# ---------------------------------------------------------------------------
def run_gate2(graphs) -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    sym_e = canon_rel_expr(E("SUBSET", (r, rc)))

    # 1. Construction-inherited verification cost for N = 50 family members
    t0 = time.perf_counter()
    lr_inc, fam_ids = _build_family_library(50, n_outliers=1, n_distractors=5)
    ms_inc = (time.perf_counter() - t0) * 1000.0
    inc_certs = len(lr_inc.dep_ledger.proof_certs)

    # Fresh subprocess v32 restore check: every construction-inherited cert must pass verify_proof_certs!
    snap = lr_inc.serialize()
    code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner\n"
        "from concept.tokens.relations import verify_proof, ProofStep\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "res = lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)\n"
        "print(json.dumps({'valid': len(res['valid_premises']), 'dropped': len(res['dropped'])}))\n"
    )
    sub_res = json.loads(subprocess.check_output([sys.executable, "-c", code], input=snap, text=True))

    # 2. Global proof discovery cost on a smaller N=20 family (to keep benchmark fast!)
    lr_glob = _make_learner()
    for i in range(20):
        cur = r
        bits = i + 1
        while bits > 0:
            cur = E("COMP", (cur, r if (bits & 1) else rc))
            bits >>= 1
        _add_rel(lr_glob, f"tok:fam:{i}", canon_rel_expr(E("SUBSET", (r, E("INTER", (rc, cur))))))
    t0 = time.perf_counter()
    gd = discover_semantic_prerequisites(
        lr_glob, counterexample_graphs=graphs, max_goals=16, max_proof_attempts=40,
    )
    ms_glob = (time.perf_counter() - t0) * 1000.0

    # Compare per-cert cost!
    ms_per_cert_inc = ms_inc / max(inc_certs, 1)
    ms_per_cert_glob = ms_glob / max(gd["verified_certs"], 1)
    return {
        "construction_inherited_50": {
            "total_ms": round(ms_inc, 3),
            "certs_verified": inc_certs,
            "ms_per_cert": round(ms_per_cert_inc, 4),
            "subprocess_restore": sub_res,
        },
        "global_discovery_20": {
            "total_ms": round(ms_glob, 3),
            "certs_verified": gd["verified_certs"],
            "prover_calls": gd["internal_prover_calls"],
            "ms_per_cert": round(ms_per_cert_glob, 4),
        },
        "per_cert_speedup": round(ms_per_cert_glob / max(ms_per_cert_inc, 1e-6), 1),
    }


# ---------------------------------------------------------------------------
# Gate 3: Shared Compound Derivation on Astra's Width 1, 2, 3 Fixture
# ---------------------------------------------------------------------------
def run_gate3(graphs) -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    rr = E("COMP", (r, r))
    rrc = E("COMP", (r, rc))
    r3 = E("SUBSET", (r, E("COMP", (r, rr))))
    w = E("SUBSET", (r, E("COMP", (rc, rr))))
    x = E("SUBSET", (r, E("COMP", (r, rrc))))
    base_preds = [("r3", r3), ("w", w), ("x", x)]

    def _make_stream(width: int, n_reqs: int = 24):
        chosen = [e for _, e in base_preds[:width]]
        pos = [(ns, es) for ns, es in graphs if all(eval_rel_expr(e, {"R": es}, ns) for e in chosen)]
        neg = [(ns, es) for ns, es in graphs if not all(eval_rel_expr(e, {"R": es}, ns) for e in chosen)]
        stream = []
        for i in range(n_reqs):
            p_copy, n_copy = list(pos), list(neg)
            rng = random.Random(7900 + i)
            rng.shuffle(p_copy)
            rng.shuffle(n_copy)
            stream.append((p_copy, n_copy))
        return stream

    out: dict[str, Any] = {}
    for width in (1, 2, 3):
        stream = _make_stream(width, 24)
        wres: dict[str, Any] = {}
        for label, kw in [
            ("primitive_only", {"promote": False, "derive_compound_bits": False, "use_prereq_screening": False, "inherit_construction_certs": False}),
            ("retention_c78", {"promote": True, "derive_compound_bits": False, "use_prereq_screening": False, "inherit_construction_certs": False}),
            ("retention_c79_shared", {"promote": True, "derive_compound_bits": True, "use_prereq_screening": True, "inherit_construction_certs": True}),
        ]:
            lr = _make_learner()
            for nm, ex in base_preds:
                _add_rel(lr, f"tok:d:{nm}", ex)
            tot_ms = 0.0
            tot_evals = 0
            tot_exams = 0
            tot_derived = 0
            for pos, neg in stream:
                res, ms, evals = _count_evals(
                    _synthesize_conjunction_guided, lr, pos, neg,
                    max_arity=3, pos_prefilter=True, early_neg_reject=True,
                    use_witness_cache=False, dedup_canonical=True, **kw,
                )
                tot_ms += ms
                tot_evals += evals
                tot_exams += res["candidate_exams"]
                tot_derived += res["atoms_derived_from_components"]
            wres[label] = {
                "total_ms": round(tot_ms, 2),
                "total_evals": tot_evals,
                "total_exams": tot_exams,
                "total_derived": tot_derived,
                "final_tokens": len(lr.graph.lib.tokens),
                "final_certs": len(lr.dep_ledger.proof_certs),
            }
        out[f"width_{width}"] = wres
    return out


# ---------------------------------------------------------------------------
# Gate 4: Genuine 3-Generation Recursive Chain (G3 => G2 => G1 => base)
# ---------------------------------------------------------------------------
def run_gate4(graphs) -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    id_ = E("ID", ())
    rr = E("COMP", (r, r))
    sym_e = canon_rel_expr(E("SUBSET", (r, rc)))
    dense_e = canon_rel_expr(E("SUBSET", (r, rr)))
    corefl_e = canon_rel_expr(E("SUBSET", (r, id_)))
    r3_e = canon_rel_expr(E("SUBSET", (r, E("COMP", (r, rr)))))

    def _split(exprs):
        pos = [(ns, es) for ns, es in graphs if all(eval_rel_expr(e, {"R": es}, ns) for e in exprs)]
        neg = [(ns, es) for ns, es in graphs if not all(eval_rel_expr(e, {"R": es}, ns) for e in exprs)]
        return pos[:160], neg[:160]

    lr = _make_learner()
    # Gen 1: sym & dense -> promoted with construction-inherited certs (G1 => sym, G1 => dense)
    p1, n1 = _split([sym_e, dense_e])
    r1 = _synthesize_conjunction_guided(lr, p1, n1, max_arity=2, promote=True, inherit_construction_certs=True)
    # Gen 2: sym & dense & r3 -> promoted, chains transitively onto G1 certs!
    p2, n2 = _split([sym_e, dense_e, r3_e])
    r2 = _synthesize_conjunction_guided(lr, p2, n2, max_arity=3, promote=True, inherit_construction_certs=True)
    # Gen 3: sym & dense & r3 & corefl -> promoted via existing G2 + corefl (only 2-atom conj!), chains transitively!
    p3, n3 = _split([sym_e, dense_e, r3_e, corefl_e])
    r3 = _synthesize_conjunction_guided(lr, p3, n3, max_arity=3, promote=True, inherit_construction_certs=True)

    # Now query a non-symmetric observation -> should prune the entire G1/G2/G3 family via `sym`!
    pos_ns = [(ns, es) for ns, es in graphs if not all((y, x) in es for x, y in es)][:20]
    neg_ns = [(ns, es) for ns, es in graphs if all((y, x) in es for x, y in es)][:20]
    rq = _synthesize_conjunction_guided(lr, pos_ns, neg_ns, max_arity=2, use_prereq_screening=True, derive_compound_bits=True)
    rq_no_pr = _synthesize_conjunction_guided(lr, pos_ns, neg_ns, max_arity=2, use_prereq_screening=False, derive_compound_bits=False)

    # Verify fresh subprocess restore retains all certificates cleanly
    snap = lr.serialize()
    code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner\n"
        "from concept.tokens.relations import verify_proof, ProofStep\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "res = lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)\n"
        "print(json.dumps({'valid': len(res['valid_premises']), 'dropped': len(res['dropped'])}))\n"
    )
    sub_res = json.loads(subprocess.check_output([sys.executable, "-c", code], input=snap, text=True))

    return {
        "gen1": {"status": r1["status"], "conj": r1["conjunction"], "construction_certs": r1["construction_certs_added"], "composed_certs": r1["composed_certs_added"]},
        "gen2": {"status": r2["status"], "conj": r2["conjunction"], "construction_certs": r2["construction_certs_added"], "composed_certs": r2["composed_certs_added"]},
        "gen3": {"status": r3["status"], "conj": r3["conjunction"], "construction_certs": r3["construction_certs_added"], "composed_certs": r3["composed_certs_added"]},
        "total_certs_after_gen3": len(lr.dep_ledger.proof_certs),
        "family_prune_query": {
            "with_c79": {"prereqs_evaluated": rq["prereqs_evaluated"], "excluded_by_prereq": rq["atoms_excluded_by_prereq"], "eliminated_by_comp": rq["atoms_eliminated_by_component"], "evaluated_on_pos": rq["atoms_evaluated_on_pos"]},
            "without_c79": {"prereqs_evaluated": rq_no_pr["prereqs_evaluated"], "excluded_by_prereq": rq_no_pr["atoms_excluded_by_prereq"], "eliminated_by_comp": rq_no_pr["atoms_eliminated_by_component"], "evaluated_on_pos": rq_no_pr["atoms_evaluated_on_pos"]},
        },
        "subprocess_restore": sub_res,
    }


def main() -> None:
    graphs = _all_3node_graphs()
    out = {
        "cycle": 79,
        "baseline_commit": "985d000",
        "gate1_scaling": run_gate1(graphs),
        "gate2_incremental_vs_global": run_gate2(graphs),
        "gate3_shared_compound": run_gate3(graphs),
        "gate4_recursive_depth": run_gate4(graphs),
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle79.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
