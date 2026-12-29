"""Quark Concept Cycle 71 — Closing the Cognitive Loop:
O(1) Cache Invalidation, Automatic Proof Utilization, Corrected Economic Instrumentation,
Experience-Derived Acquisition & Changing-Workload Tournament.

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle71
"""
from __future__ import annotations

from collections import deque
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from time import perf_counter
import tracemalloc

from concept.benchmarks.autoresearch_cycle66 import derive_implication_proof
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.recursive_library import digest
from concept.tokens.relations import (
    DependencyLedger,
    ProofStep,
    build_prereq_index,
    canon_rel_expr,
    eval_rel_expr,
    get_cached_prereq_index,
    query_prereq_index,
    verify_proof,
)


def _word_expr(word: tuple[str, ...]) -> E:
    e = E("REL", (word[0],))
    for ch in word[1:]:
        e = E("COMP", (e, E("REL", (ch,))))
    return e


def _make_word_learner(words: list[tuple[str, ...]]) -> tuple[ConsolidatingLearner, list[str]]:
    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    tids = []
    # Register silently in bulk using raw CognitiveTokenLibrary API (each bumps _rev in O(1))
    for w in words:
        stmt = E("SUBSET", (E("REL", ("X",)), E("INTER", (E("ID", ()), _word_expr(w)))))
        tid = "tok:w:" + digest((stmt.pretty(), "X", *sorted(set(w))))
        tok = CognitiveToken(tid, stmt, ("X", *sorted(set(w))), "c71", epistemic_status="validated", validation_count=2)
        lr.graph.lib.register(tok)
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.items[tid] = "valid"
        tids.append(tid)
    return lr, tids


def _seven_predicates() -> list[tuple[str, E]]:
    r = E("REL", ("R",))
    t = E("TOP", ())
    return [
        ("tok:p:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:p:corefl", E("SUBSET", (r, E("ID", ())))),
        ("tok:p:rect", E("SUBSET", (E("COMP", (E("COMP", (r, t)), r)), r))),
        ("tok:p:left_ideal", E("SUBSET", (E("COMP", (t, r)), r))),
        ("tok:p:right_ideal", E("SUBSET", (E("COMP", (r, t)), r))),
        ("tok:p:sym", E("SUBSET", (E("CONV", (r,)), r))),
        ("tok:p:func", E("SUBSET", (E("COMP", (E("CONV", (r,)), r)), E("ID", ())))),
    ]


def _make_seven_learner(*, attach_proofs: bool = False, scope: str = "") -> ConsolidatingLearner:
    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    for tid, expr in _seven_predicates():
        lr.graph.validate_tree(expr, "relation", {"R"})
        lr.graph.lib.register(CognitiveToken(tid, expr, ("R",), "c71", epistemic_status="validated", validation_count=2))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid, "valid")
        if scope:
            lr.dep_ledger.scopes[tid] = scope
    if attach_proofs:
        r = E("REL", ("R",))
        goal = E("SUBSET", (E("COMP", (r, r)), r))
        for tid, expr in _seven_predicates():
            pf = derive_implication_proof(canon_rel_expr(expr), goal)
            if pf is not None:
                lr.dep_ledger.record_proof_cert(tid, goal, pf, verify_proof, scope=scope)
    return lr


# ---------------------------------------------------------------------------
# Phases I-IV — Cache Autopsy, Mutation Coverage & Production resolve() Scaling
# ---------------------------------------------------------------------------

def run_cache_autopsy_and_scaling() -> dict:
    """Compare direct prebuilt index vs. Cycle 70 O(N) fingerprint vs. Cycle 71 O(1) rev-gated resolve()."""
    labels = ("a", "b", "c", "d")
    rows = []
    all_parity = True
    # 64, 256, 1024, 4096, 16384 (256x growth — exceeds 100x target!)
    for length in (3, 4, 5, 6, 7):
        words = list(product(labels, repeat=length))
        n_tok = len(words)
        lr, _ = _make_word_learner(words)
        target_w = words[len(words) // 2]
        cyc_env: dict[str, set] = {ch: set() for ch in labels}
        for i, ch in enumerate(target_w):
            cyc_env[ch].add((i, (i + 1) % length))
        nodes = set(range(length))
        expected_tid = "tok:w:" + digest(
            (E("SUBSET", (E("REL", ("X",)), E("INTER", (E("ID", ()), _word_expr(target_w))))).pretty(), "X", *sorted(set(target_w)))
        )

        # Warm both caches once (also measure cold build cost & peak memory)
        tracemalloc.start()
        t_cold = perf_counter()
        idx_direct = build_prereq_index(lr.graph)
        cold_build_ms = (perf_counter() - t_cold) * 1000.0
        _, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        _ = lr.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes})  # warm O(1)
        _ = lr.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes, "use_fingerprint_validation": True})  # warm O(N)

        repeats = 5 if n_tok >= 4096 else 10
        # 1. Direct prebuilt index query
        t0 = perf_counter()
        for _ in range(repeats):
            r_dir = query_prereq_index(idx_direct, lr.graph.lib, {(0, 0)}, cyc_env, nodes, ledger=lr.dep_ledger)
        direct_ms = (perf_counter() - t0) * 1000.0 / repeats

        # 2. Cycle 71 O(1) rev-gated ordinary resolve()
        t0 = perf_counter()
        for _ in range(repeats):
            r_rev = lr.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes})
        rev_resolve_ms = (perf_counter() - t0) * 1000.0 / repeats

        # 3. Cycle 70 O(N) fingerprint ordinary resolve() (ablation!)
        fp_repeats = 3 if n_tok >= 16384 else repeats
        t0 = perf_counter()
        for _ in range(fp_repeats):
            r_fp = lr.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes, "use_fingerprint_validation": True})
        fp_resolve_ms = (perf_counter() - t0) * 1000.0 / fp_repeats

        ok = (r_dir["applicable"] == [expected_tid] == r_rev["applicable"] == r_fp["applicable"])
        if not ok:
            all_parity = False
        rows.append({
            "tokens": n_tok,
            "length": length,
            "cold_build_ms": round(cold_build_ms, 3),
            "peak_build_kb": round(peak_mem / 1024.0, 1),
            "direct_ms": round(direct_ms, 4),
            "rev_resolve_ms": round(rev_resolve_ms, 4),
            "fp_resolve_ms": round(fp_resolve_ms, 4),
            "fp_over_rev_ratio": round(fp_resolve_ms / max(rev_resolve_ms, 1e-6), 2),
            "step_evals": r_rev["step_evals"],
            "auth_checks": r_rev["auth_checks"],
            "leaf_checks": r_rev["leaf_checks"],
            "parity_ok": ok,
        })

    # Growth 64 -> 16,384 (256x library growth!)
    growth_rev = rows[-1]["rev_resolve_ms"] / max(rows[0]["rev_resolve_ms"], 1e-6)
    growth_fp = rows[-1]["fp_resolve_ms"] / max(rows[0]["fp_resolve_ms"], 1e-6)
    return {
        "rows": rows,
        "library_growth_x": rows[-1]["tokens"] // rows[0]["tokens"],
        "rev_resolve_growth_x": round(growth_rev, 2),
        "fp_resolve_growth_x": round(growth_fp, 2),
        "all_parity": all_parity,
        "passed_level_a": all_parity and (rows[-1]["rev_resolve_ms"] < rows[-1]["fp_resolve_ms"] * 0.25) and (growth_rev < 10.0),
    }


def run_mutation_coverage_and_sabotage() -> dict:
    """Test every authoritative mutation path + document direct-attribute bypass + sabotage check."""
    nodes3 = {0, 1, 2}
    es_rect = {(0, 1), (0, 2), (1, 1), (1, 2)}
    es_empty: set[tuple[int, int]] = set()

    def _query(lr: ConsolidatingLearner, es: set[tuple[int, int]], scope: str = "") -> set[str]:
        return set(lr.resolve({"target_edges": es, "env": {"R": es}, "nodes": nodes3, "target_var": "R", "scope": scope})["applicable"])

    results: dict[str, dict] = {}
    # 1. Register new token
    lr = _make_seven_learner()
    _ = _query(lr, es_rect)
    new_tid = "tok:p:universal_extra"
    lr.graph.lib.register(CognitiveToken(new_tid, E("SUBSET", (E("REL", ("R",)), E("TOP", ()))), ("R",), "c71", epistemic_status="validated", validation_count=2))
    lr.graph.domains[new_tid] = "relation"
    lr.dep_ledger.register(new_tid, "valid")
    results["register"] = {"ok": new_tid in _query(lr, es_rect), "bypasses_rev": False}

    # 2. Replace token via dict assignment (TrackedDict!)
    lr.graph.lib.tokens[new_tid] = CognitiveToken(new_tid, E("SUBSET", (E("REL", ("R",)), E("EMPTY", ()))), ("R",), "c71", epistemic_status="validated", validation_count=2)
    results["dict_replace"] = {"ok": new_tid not in _query(lr, es_rect) and new_tid in _query(lr, es_empty), "bypasses_rev": False}

    # 3. Remove token via pop() (TrackedDict!)
    lr.graph.lib.tokens.pop(new_tid)
    results["dict_pop"] = {"ok": new_tid not in _query(lr, es_empty), "bypasses_rev": False}

    # 4. Dependency invalidation (invalidate_dependency)
    dep_lr = _make_seven_learner()
    child_tid = "tok:p:child_rect"
    dep_lr.graph.lib.register(CognitiveToken(child_tid, E("SUBSET", (E("REL", ("R",)), E("TOP", ()))), ("R",), "c71", dependencies=("tok:p:rect",), epistemic_status="validated", validation_count=2))
    dep_lr.graph.domains[child_tid] = "relation"
    dep_lr.dep_ledger.register(child_tid, "valid")
    _ = _query(dep_lr, es_rect)
    dep_lr.graph.lib.invalidate_dependency("tok:p:rect")
    results["invalidate_dependency"] = {"ok": child_tid not in _query(dep_lr, es_rect), "bypasses_rev": False}

    # 5. Contradiction & recovery
    cr = _make_seven_learner()
    _ = _query(cr, es_rect)
    cr.dep_ledger.revise_on_contradiction("tok:p:rect")
    c_gone = "tok:p:rect" not in _query(cr, es_rect)
    cr.dep_ledger.revalidate("tok:p:rect")
    c_back = "tok:p:rect" in _query(cr, es_rect)
    results["contradiction_and_recovery"] = {"ok": c_gone and c_back, "bypasses_rev": False}

    # 6. Alternative justification & independent evidence retraction
    aj = _make_seven_learner()
    aj.dep_ledger.register("tok:p:base_a", "valid")
    aj.dep_ledger.register("tok:p:base_b", "valid")
    aj.dep_ledger.record_logical_support(["tok:p:base_a"], "tok:p:rect")
    aj.dep_ledger.record_logical_support(["tok:p:base_b"], "tok:p:rect")
    _ = _query(aj, es_rect)
    aj.dep_ledger.revise_on_contradiction("tok:p:base_a")
    kept_alt = "tok:p:rect" in _query(aj, es_rect)
    aj.dep_ledger.revise_on_contradiction("tok:p:base_b")
    dropped_all = "tok:p:rect" not in _query(aj, es_rect)
    aj.dep_ledger.add_independent_evidence("tok:p:rect", "obs:rect_indep_1")
    recovered_indep = "tok:p:rect" in _query(aj, es_rect)
    results["alt_justification_and_evidence"] = {"ok": kept_alt and dropped_all and recovered_indep, "bypasses_rev": False}

    # 7. Scope modification (TrackedDict!)
    sc = _make_seven_learner()
    _ = _query(sc, es_rect, scope="")
    sc.dep_ledger.scopes["tok:p:rect"] = "domain_b"
    results["scope_change"] = {
        "ok": ("tok:p:rect" not in _query(sc, es_rect, scope="")) and ("tok:p:rect" in _query(sc, es_rect, scope="domain_b")),
        "bypasses_rev": False,
    }

    # 8. Domain removal / change (TrackedDict!)
    dm = _make_seven_learner()
    _ = _query(dm, es_rect)
    dm.graph.domains["tok:p:rect"] = "other"
    results["domain_change"] = {"ok": "tok:p:rect" not in _query(dm, es_rect), "bypasses_rev": False}

    # 9. Proof certificate addition & invalidation
    pc = _make_seven_learner(attach_proofs=False)
    _ = _query(pc, es_rect)
    idx_before = get_cached_prereq_index(pc)
    r = E("REL", ("R",))
    goal = E("SUBSET", (E("COMP", (r, r)), r))
    for tid, expr in _seven_predicates():
        pf = derive_implication_proof(canon_rel_expr(expr), goal)
        if pf is not None:
            pc.dep_ledger.record_proof_cert(tid, goal, pf, verify_proof)
    idx_after = get_cached_prereq_index(pc)
    pc.dep_ledger.proof_certs[0]["steps"][0]["rule"] = "BOGUS"
    pc.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    idx_after_drop = get_cached_prereq_index(pc)
    results["proof_cert_add_and_invalidate"] = {
        "ok": (len(idx_before["semantic_groups"]) == 0)
        and (len(idx_after["semantic_groups"]) == 1)
        and (len(idx_after["semantic_groups"][0]["members"]) == 5)
        and (len(idx_after_drop["semantic_groups"][0]["members"]) == 4),
        "bypasses_rev": False,
    }

    # 10. Serialize & restore (fresh cache!)
    rs = ConsolidatingLearner.restore(_make_seven_learner(attach_proofs=True).serialize())
    results["serialize_and_restore"] = {"ok": "tok:p:rect" in _query(rs, es_rect), "bypasses_rev": False}

    # 11. HONEST DOCUMENTED BYPASS: direct attribute mutation on mutable CognitiveToken dataclass!
    by = _make_seven_learner()
    _ = _query(by, es_rect)
    rev_before = by.graph.lib._rev
    by.graph.lib.tokens["tok:p:rect"].epistemic_status = "refuted"  # direct field write bypasses TrackedDict!
    rev_unchanged = (by.graph.lib._rev == rev_before)
    stale_after_direct_field = ("tok:p:rect" in _query(by, es_rect))
    results["direct_field_epistemic_status_bypass"] = {
        "ok": False,  # intentionally documented bypass!
        "bypasses_rev": True,
        "rev_unchanged": rev_unchanged,
        "stale_cache_observed": stale_after_direct_field,
        "note": "Direct dataclass field writes bypass _rev; authoritative mutations must use DependencyLedger/register/pop.",
    }

    # 12. REQUIRED SABOTAGE: suppress TrackedDict `_on_change` callback -> stale derived index & result MUST be detected!
    sb = _make_seven_learner()
    idx_sb0 = get_cached_prereq_index(sb)
    orig_sc_cb = sb.dep_ledger.scopes._on_change
    sb.dep_ledger.scopes._on_change = lambda: None  # suppress!
    sb.dep_ledger.scopes["tok:p:rect"] = "hidden_scope"
    idx_sb1 = get_cached_prereq_index(sb)
    stale_cache_object = (idx_sb1 is idx_sb0)
    # Also suppress lib TrackedDict callback on template replacement (where leaf check cannot catch stale cached AST!)
    sb2 = _make_seven_learner()
    _ = _query(sb2, es_rect)
    orig_tk_cb = sb2.graph.lib.tokens._on_change
    sb2.graph.lib.tokens._on_change = lambda: None  # suppress!
    sb2.graph.lib.tokens["tok:p:rect"] = CognitiveToken("tok:p:rect", E("SUBSET", (E("REL", ("R",)), E("EMPTY", ()))), ("R",), "c71", epistemic_status="validated", validation_count=2)
    stale_detected = stale_cache_object and ("tok:p:rect" in _query(sb2, es_rect))
    sb.dep_ledger.scopes._on_change = orig_sc_cb
    sb2.graph.lib.tokens._on_change = orig_tk_cb

    auth_ok = all(v["ok"] for k, v in results.items() if not v["bypasses_rev"])
    return {
        "mutations": results,
        "authoritative_paths_passed": auth_ok,
        "sabotage_detected_stale_cache": stale_detected,
        "passed_level_b": auth_ok and stale_detected,
    }


# ---------------------------------------------------------------------------
# Phases V-IX — Unified Proof Lifecycle, Automatic Semantic Discrimination & Goal Relevance
# ---------------------------------------------------------------------------

def run_proof_lifecycle_and_semantic_discrimination() -> dict:
    """Automatic proof verification on restore + derived semantic guard group + 9 negative controls + goal relevance."""
    lr = _make_seven_learner(attach_proofs=True)
    raw = lr.serialize()
    preds = _seven_predicates()
    nodes3 = {0, 1, 2}
    pairs3 = list(product(range(3), repeat=2))
    r = E("REL", ("R",))
    trans_goal = E("SUBSET", (E("COMP", (r, r)), r))

    # 1. Fresh subprocess: restore ONLY (NO manual verify_proof_certs call!), run ordinary resolve() on all 512 graphs!
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from itertools import product\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.tokens.relations import eval_rel_expr\n"
            f"rest = ConsolidatingLearner.restore(open({tf_path!r}).read())\n"
            "pairs3 = list(product(range(3), repeat=2))\n"
            "nodes3 = {0, 1, 2}\n"
            "exact = 0; excl_total = 0; guard_rej_graphs = 0\n"
            "for mask in range(512):\n"
            "    es = {pairs3[i] for i in range(9) if (mask >> i) & 1}\n"
            "    res = rest.resolve({'target_edges': es, 'env': {'R': es}, 'nodes': nodes3, 'target_var': 'R'})\n"
            "    oracle = sorted(tid for tid, tok in rest.graph.lib.tokens.items() if eval_rel_expr(tok.template, {'R': es}, nodes3))\n"
            "    if res['applicable'] == oracle: exact += 1\n"
            "    excl_total += res['semantic_excluded_count']\n"
            "    if res['guard_rejected_groups']: guard_rej_graphs += 1\n"
            "print(json.dumps({'exact': exact, 'excl_total': excl_total, 'guard_rej_graphs': guard_rej_graphs, 'certs_len': len(rest.dep_ledger.proof_certs)}))\n"
        )
        sub_out = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # 2. Proof removal ablation: SAME 7 tokens, NO retained proof certs!
    lr_no_pf = _make_seven_learner(attach_proofs=False)
    ablation_excl = 0
    ablation_exact = 0
    for mask in range(512):
        es = {pairs3[i] for i in range(9) if (mask >> i) & 1}
        res = lr_no_pf.resolve({"target_edges": es, "env": {"R": es}, "nodes": nodes3, "target_var": "R"})
        oracle = sorted(tid for tid, expr in preds if eval_rel_expr(expr, {"R": es}, nodes3))
        if res["applicable"] == oracle:
            ablation_exact += 1
        ablation_excl += res["semantic_excluded_count"]

    # 3. Goal relevance vs applicability separation (empty graph satisfies ALL 7 predicates!)
    es_empty: set[tuple[int, int]] = set()
    rel_res = lr.resolve({"target_edges": es_empty, "env": {"R": es_empty}, "nodes": nodes3, "target_var": "R", "goal": trans_goal})
    # Sym and func are applicable on empty graph, NOT certified as implying TRANS!
    goal_sep_ok = (
        len(rel_res["applicable"]) == 7
        and sorted(rel_res["relevant"]) == sorted(["tok:p:empty", "tok:p:corefl", "tok:p:rect", "tok:p:left_ideal", "tok:p:right_ideal"])
        and sorted(rel_res["applicable_but_irrelevant"]) == sorted(["tok:p:func", "tok:p:sym"])
    )

    # 4. 9 negative controls on proof certificates!
    neg_controls: dict[str, bool] = {}

    def _fresh_restored() -> ConsolidatingLearner:
        return ConsolidatingLearner.restore(raw)

    # (a) Corrupted rule
    t = _fresh_restored()
    t.dep_ledger.proof_certs[0]["steps"][0]["rule"] = "BOGUS_RULE"
    neg_controls["corrupted_rule"] = len(t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]) == 1

    # (b) Corrupted conclusion
    t = _fresh_restored()
    bad_conc = {"op": "SUBSET", "args": [{"op": "CONV", "args": [{"op": "REL", "args": ["R"]}]}, {"op": "REL", "args": ["R"]}]}
    t.dep_ledger.proof_certs[0]["steps"][-1]["conclusion"] = bad_conc
    neg_controls["corrupted_conclusion"] = len(t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]) == 1

    # (c) Changed premise expression
    t = _fresh_restored()
    t.graph.lib.tokens["tok:p:empty"].template = E("SUBSET", (E("CONV", (r,)), r))
    neg_controls["changed_premise_expr"] = "tok:p:empty" in t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]

    # (d) Incorrect parameter binding
    t = _fresh_restored()
    t.dep_ledger.proof_certs[0]["param_names"] = ["WRONG_VAR"]
    neg_controls["wrong_param_binding"] = len(t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]) == 1

    # (e) Wrong scope
    t = _fresh_restored()
    t.dep_ledger.scopes["tok:p:empty"] = "other_scope"
    neg_controls["wrong_scope"] = "tok:p:empty" in t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]

    # (f) Missing proof dependency
    t = _fresh_restored()
    t.dep_ledger.proof_certs[0]["proof_deps"] = ["tok:missing:dep"]
    neg_controls["missing_proof_dep"] = len(t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]) == 1

    # (g) Unauthorized premise — mathematically valid, NOT authorized for use!
    t = _fresh_restored()
    t.dep_ledger.revise_on_contradiction("tok:p:rect")
    vp = t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    neg_controls["unauthorized_premise_separated"] = (
        "tok:p:rect" in vp["mathematically_valid_unauthorized"]
        and "tok:p:rect" not in vp["valid_premises"]
        and len(t.dep_ledger.proof_certs) == 5  # kept inactive as valid math!
    )

    # (h) Invalid canonical premise field
    t = _fresh_restored()
    t.dep_ledger.proof_certs[0]["canon_premise"] = bad_conc
    neg_controls["invalid_canon_premise"] = len(t.dep_ledger.verify_proof_certs(verify_proof, ProofStep)["dropped"]) == 1

    # (i) Corrupted cert inside serialized v32 JSON rejected automatically by ConsolidatingLearner.restore()!
    corrupted_json = json.loads(raw)
    # In v32 canonical DAG JSON, strings are interned inside the top-level "s" table!
    str_tbl = corrupted_json.get("s")
    if isinstance(str_tbl, list) and "PREMISE" in str_tbl:
        idx_s = str_tbl.index("PREMISE")
        str_tbl[idx_s] = "TAMPERED_AT_REST"
        rest_corrupt = ConsolidatingLearner.restore(json.dumps(corrupted_json))
        neg_controls["restore_auto_drops_tampered"] = len(rest_corrupt.dep_ledger.proof_certs) == 0
    else:
        tampered_str = raw.replace('"PREMISE"', '"TAMPERED_AT_REST"', 1)
        rest_corrupt = ConsolidatingLearner.restore(tampered_str)
        neg_controls["restore_auto_drops_tampered"] = len(rest_corrupt.dep_ledger.proof_certs) < 5

    # 5. Unfamiliar proof group: EMPTY & INTER(ID, EMPTY) / COMP(EMPTY, R) both imply R <= ID!
    lr_unfam = ConsolidatingLearner(incremental=True)
    lr_unfam.dep_ledger = DependencyLedger()
    lr_unfam.dep_ledger.attach_library(lr_unfam.graph.lib)
    u_preds = [
        ("tok:u:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:u:empty_inter", E("SUBSET", (r, E("INTER", (E("ID", ()), E("EMPTY", ())))))),
        ("tok:u:sym_unrelated", E("SUBSET", (E("CONV", (r,)), r))),
    ]
    for tid, ex in u_preds:
        lr_unfam.graph.lib.register(CognitiveToken(tid, ex, ("R",), "c71", epistemic_status="validated", validation_count=2))
        lr_unfam.graph.domains[tid] = "relation"
        lr_unfam.dep_ledger.register(tid, "valid")
    goal_id = E("SUBSET", (r, E("ID", ())))
    for tid, ex in u_preds[:2]:
        pf = derive_implication_proof(canon_rel_expr(ex), goal_id)
        if pf is not None:
            lr_unfam.dep_ledger.record_proof_cert(tid, goal_id, pf, verify_proof)
    idx_u = get_cached_prereq_index(lr_unfam)
    unfam_group_ok = (len(idx_u["semantic_groups"]) == 1) and (len(idx_u["semantic_groups"][0]["members"]) == 2)
    unfam_res = lr_unfam.resolve({"target_edges": {(0, 1)}, "env": {"R": {(0, 1)}}, "nodes": {0, 1}})
    unfam_excl_ok = (unfam_res["semantic_excluded_count"] == 2) and (unfam_res["applicable"] == [])

    return {
        "subprocess_auto_restore": sub_out,
        "proof_removal_ablation": {"exact_512": ablation_exact, "excluded_total": ablation_excl},
        "goal_relevance_separation_ok": goal_sep_ok,
        "negative_controls": neg_controls,
        "all_9_negative_controls_passed": all(neg_controls.values()),
        "unfamiliar_group_ok": unfam_group_ok and unfam_excl_ok,
        "passed_level_c_d": (
            sub_out["exact"] == 512
            and sub_out["certs_len"] == 5
            and sub_out["excl_total"] > 0
            and ablation_exact == 512
            and ablation_excl == 0
            and goal_sep_ok
            and all(neg_controls.values())
            and unfam_group_ok and unfam_excl_ok
        ),
    }


# ---------------------------------------------------------------------------
# Phases X-XXII — Corrected Economics, Equivalence Control, Experience-Derived
# Acquisition, Changing-Workload Tournament & Genuine Cross-Family Transfer
# ---------------------------------------------------------------------------

def _eval_family_marginal(
    es: set[tuple[int, int]],
    nodes: set[int],
    *,
    use_guard: bool,
    family: str = "trans_5",
    family_mult: int = 1,
) -> dict:
    """TRUE isolated marginal instrumentation — NEVER confuses empty match with guard rejection!"""
    n_e = len(es)
    # Uncovered predicates (always evaluated): sym & func
    uncov_ops = max(n_e, 1) * 2
    mask = 0
    if all((y, x) in es for x, y in es):
        mask |= (1 << 5)
    srcs_set: set[int] = set()
    func_ok = True
    for x, _ in es:
        if x in srcs_set:
            func_ok = False
            break
        srcs_set.add(x)
    if func_ok:
        mask |= (1 << 6)

    def _eval_covered() -> tuple[int, int]:
        m = 0
        c_ops = 0
        if family == "trans_5":
            c_ops += 1
            if not es:
                return 0b11111, c_ops * family_mult
            c_ops += n_e
            if all(x == y for x, y in es):
                m |= (1 << 1)
            c_ops += n_e
            ss = {x for x, _ in es}
            ds = {y for _, y in es}
            if len(ss) * len(ds) == n_e:
                m |= (1 << 2)
            c_ops += max(len(nodes), 1)
            if len(ss) == len(nodes) and len(ss) * len(ds) == n_e:
                m |= (1 << 3)
            c_ops += max(len(nodes), 1)
            if len(ds) == len(nodes) and len(ss) * len(ds) == n_e:
                m |= (1 << 4)
            return m, c_ops * family_mult
        # Unfamiliar Family B: different structure (coreflexive guard covering 4 stricter diagonal/empty properties)
        c_ops += 2 + max(n_e, 1) * 2
        if not es:
            return 0b01111, c_ops * family_mult
        if all(x == y for x, y in es):
            m |= (1 << 1)
            if len(es) == len(nodes):
                m |= (1 << 2)
        return m, c_ops * family_mult

    g_ops = 0
    rejected = False
    if use_guard:
        if family == "trans_5":
            by_first: dict[int, list[int]] = {}
            for x, y in es:
                by_first.setdefault(x, []).append(y)
            is_trans = True
            g_ops = max(n_e, 1)
            for x, y in es:
                for z in by_first.get(y, ()):
                    g_ops += 1
                    if (x, z) not in es:
                        is_trans = False
                        break
                if not is_trans:
                    break
            rejected = not is_trans
        else:
            # Coreflexive guard: check self-loops only (different cost & rejection profile!)
            is_corefl = True
            g_ops = 0
            for x, y in es:
                g_ops += 1
                if x != y:
                    is_corefl = False
                    break
            g_ops = max(g_ops, 1)
            rejected = not is_corefl

        if rejected:
            return {
                "mask": mask,
                "rejected_by_guard": True,
                "g_marginal": g_ops,
                "cov_ops": 0,
                "uncov_ops": uncov_ops,
                "total_ops": uncov_ops + g_ops,
            }

    cm, cov_ops = _eval_covered()
    return {
        "mask": mask | cm,
        "rejected_by_guard": False,
        "g_marginal": g_ops,
        "cov_ops": cov_ops,
        "uncov_ops": uncov_ops,
        "total_ops": uncov_ops + g_ops + cov_ops,
    }


def _make_varied_graph(rng: Random, n: int, regime: str) -> tuple[set[int], set[tuple[int, int]]]:
    nodes = set(range(n))
    if regime == "sparse_cheap_guard":
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.20}
    if regime == "dense_exp_guard":
        # High density where 2-hop guard scan is expensive; mixed transitivity
        if rng.random() < 0.7:
            xs = {i for i in nodes if rng.random() < 0.75}
            ys = {j for j in nodes if rng.random() < 0.75}
            return nodes, {(x, y) for x in xs for y in ys}
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.45}
    if regime == "rich_100":
        xs = {i for i in nodes if rng.random() < 0.7}
        ys = {j for j in nodes if rng.random() < 0.7}
        return nodes, {(x, y) for x in xs for y in ys}
    if regime == "big_family_sparse":
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.22}
    if regime == "mixed_50":
        if rng.random() < 0.5:
            xs = {i for i in nodes if rng.random() < 0.6}
            ys = {j for j in nodes if rng.random() < 0.6}
            return nodes, {(x, y) for x in xs for y in ys}
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.25}
    # Family B: coreflexive-ish vs non-coreflexive
    if regime == "fam_b_sparse":
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.25}
    # fam_b_rich
    if rng.random() < 0.8:
        return nodes, {(i, i) for i in nodes if rng.random() < 0.7}
    return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.25}


def _synthesize_from_episodes(obs: list[tuple[dict[str, F], F]]) -> tuple[E | None, bool, int]:
    """Generic bottom-up synthesis over observed variables (NO target formula supplied!).

    Returns `(expr_or_none, exact_fit_all, exams)`.
    """
    if not obs:
        return None, False, 0
    vnames = sorted(obs[0][0].keys())
    atoms = [E("VAR", (v,)) for v in vnames]
    cands: list[E] = list(atoms)
    # Depth-1 & depth-2 generic ASTs over {ADD, SUB, MUL}
    d1 = []
    for i, a in enumerate(atoms):
        for j, b in enumerate(atoms):
            if i == j:
                continue
            d1.append(E("SUB", (a, b)))
            d1.append(E("MUL", (a, b)))
            d1.append(E("ADD", (a, b)))
    cands.extend(d1)
    for t in d1:
        if t.op != "MUL":
            continue
        for c in atoms:
            if c in t.args:
                continue
            cands.append(E("SUB", (t, c)))
            cands.append(E("ADD", (t, c)))
    exams = 0
    for e in cands:
        exams += 1
        try:
            if all(eval_math_expr(e, env, None) == y for env, y in obs):
                return e, True, exams
        except Exception:
            continue
    return None, False, exams


def run_economics_equivalence_and_tournament() -> dict:
    """Run Phases X-XXV: corrected marginals, equivalence control, experience-derived synth, tournament & transfer."""
    # 1. PHASE XII — Matched mathematical equivalence control (IDENTICAL state, obs, RNG, Fraction math!)
    rng_eq = Random(71001)
    eq_stream = [_make_varied_graph(rng_eq, 10, "mixed_50") for _ in range(400)]
    draw_bits = [Random(71002).random() for _ in range(400)]
    st_ewma = {"p": F(1, 2), "g": F(10), "s": F(25)}
    st_acq = {"p": F(1, 2), "g": F(10), "s": F(25)}
    expr_psg = E("SUB", (E("MUL", (E("VAR", ("p",)), E("VAR", ("s",)))), E("VAR", ("g",))))
    alpha_f = F(3, 25)  # 0.12 exact!
    mismatches = 0
    for (ns, es), u in zip(eq_stream, draw_bits):
        d_ewma = (u < 0.05) or (st_ewma["p"] * st_ewma["s"] > st_ewma["g"])
        d_acq = (u < 0.05) or (eval_math_expr(expr_psg, st_acq, None) > 0)
        if d_ewma != d_acq:
            mismatches += 1
        out_g = _eval_family_marginal(es, ns, use_guard=True)
        out_d = _eval_family_marginal(es, ns, use_guard=False)
        if d_ewma:
            rej_f = F(1) if out_g["rejected_by_guard"] else F(0)
            st_ewma["p"] = (1 - alpha_f) * st_ewma["p"] + alpha_f * rej_f
            st_ewma["g"] = (1 - alpha_f) * st_ewma["g"] + alpha_f * F(out_g["g_marginal"])
            st_acq["p"] = (1 - alpha_f) * st_acq["p"] + alpha_f * rej_f
            st_acq["g"] = (1 - alpha_f) * st_acq["g"] + alpha_f * F(out_g["g_marginal"])
        else:
            st_ewma["s"] = (1 - alpha_f) * st_ewma["s"] + alpha_f * F(out_d["cov_ops"])
            st_acq["s"] = (1 - alpha_f) * st_acq["s"] + alpha_f * F(out_d["cov_ops"])

    # 2. PHASE XIII-XIV — Experience-derived synthesis from ACTUAL executed reasoning episodes!
    rng_exp = Random(71010)
    real_obs_noisy: list[tuple[dict[str, F], F]] = []
    det_obs: list[tuple[dict[str, F], F]] = []
    for _ in range(12):
        ns, es = _make_varied_graph(rng_exp, 10, "mixed_50")
        og = _eval_family_marginal(es, ns, use_guard=True)
        od = _eval_family_marginal(es, ns, use_guard=False)
        p_rej = F(1) if og["rejected_by_guard"] else F(0)
        g_m = F(og["g_marginal"])
        s_m = F(od["cov_ops"])
        # Actual single-episode net saving: s_m - g_m if rejected else -g_m  (== p_rej * s_m - g_m!)
        real_obs_noisy.append(({"p": p_rej, "g": g_m, "s": s_m}, (s_m - g_m) if og["rejected_by_guard"] else -g_m))
        # Deterministic total-vs-components law: saving = total_no - total_yes == -g_m if not rejected
        det_obs.append(({"p": F(1) if og["rejected_by_guard"] else F(0), "g": g_m, "s": s_m}, F(od["total_ops"] - og["total_ops"])))

    t_syn = perf_counter()
    expr_real, real_ok, real_exams = _synthesize_from_episodes(real_obs_noisy)
    synth_ms = (perf_counter() - t_syn) * 1000.0
    expr_det, det_ok, det_exams = _synthesize_from_episodes(det_obs)

    # Also test noisy wall-clock/density-dependent observations (honest negative on exact-fit synthesis!)
    noisy_obs = [({"d": F(len(es)), "f": F(5)}, F(len(es) * 2 + (3 if i % 2 == 0 else -1))) for i, (ns, es) in enumerate(eq_stream[:8])]
    expr_noisy, noisy_ok, _ = _synthesize_from_episodes(noisy_obs)

    # 3. PHASE XVIII-XIX — Full Changing-Workload Tournament (varying BOTH rejection rate AND cost structure!)
    schedule = (
        ("sparse_cheap_guard", 1, "trans_5", 150),
        ("dense_exp_guard", 1, "trans_5", 150),
        ("big_family_sparse", 3, "trans_5", 150),
        ("rich_100", 1, "trans_5", 150),
        ("mixed_50", 2, "trans_5", 150),
        ("sparse_cheap_guard", 1, "trans_5", 150),
    )
    arms = (
        "never_guard",
        "always_guard",
        "fixed_threshold",
        "running_avg",
        "ewma_adaptive",
        "sliding_window",
        "direct_marginal_est",
        "context_conditioned",
        "acquired_cost_expr",
        "offline_oracle",
    )
    totals: dict[str, dict] = {a: {"ops": 0, "regret": 0, "guard_used": 0, "parity_ok": True, "decision_ops": 0} for a in arms}
    total_tasks = 0
    decision_time_ms: dict[str, float] = {a: 0.0 for a in arms}
    c_mask_bug_count = 0  # count how often Cycle 70's `(mask & 0b11111) == 0` lied about guard rejection!

    for seed in (711, 712, 713):
        rng = Random(seed)
        stream = []
        for reg, fmult, fam, cnt in schedule:
            for _ in range(cnt):
                ns, es = _make_varied_graph(rng, 10, reg)
                stream.append((reg, fmult, fam, ns, es))
        total_tasks += len(stream)

        # Precompute evaluation ground truth (NEVER leaked to learners!)
        eval_rows = []
        for reg, fmult, fam, ns, es in stream:
            og = _eval_family_marginal(es, ns, use_guard=True, family=fam, family_mult=fmult)
            od = _eval_family_marginal(es, ns, use_guard=False, family=fam, family_mult=fmult)
            assert og["mask"] == od["mask"], "guard parity failure!"
            if (not og["rejected_by_guard"]) and ((og["mask"] & 0b11111) == 0):
                c_mask_bug_count += 1
            eval_rows.append((reg, fmult, len(es), og, od))

        # Paired exploration draws across ALL adaptive arms for low-variance fair comparison!
        paired_u = [Random(8800 + seed).random() for _ in range(len(eval_rows))]
        alpha = 0.12
        eps = 0.05
        ft_p = 0.5
        ra = {"gn": 0, "gsum": 0.0, "rejs": 0.0, "dn": 0, "dsum": 0.0}
        ew = {"p": 0.5, "g": 15.0, "s": 25.0}
        sw_g: deque[tuple[float, float]] = deque(maxlen=40)
        sw_s: deque[float] = deque(maxlen=40)
        dm = {"p": 0.5, "g": 15.0, "s": 25.0}
        ctx: dict[int, dict[str, float]] = {}  # keyed by observable family_mult ONLY (NOT hidden regime label!)
        aq = {"p": 0.5, "g": 15.0, "s": 25.0}

        for (reg, fmult, ne, og, od), u in zip(eval_rows, paired_u):
            best = min(og["total_ops"], od["total_ops"])
            totals["offline_oracle"]["ops"] += best
            if og["total_ops"] < od["total_ops"]:
                totals["offline_oracle"]["guard_used"] += 1

            # never_guard
            totals["never_guard"]["ops"] += od["total_ops"]
            totals["never_guard"]["regret"] += (od["total_ops"] - best)

            # always_guard
            totals["always_guard"]["ops"] += og["total_ops"]
            totals["always_guard"]["regret"] += (og["total_ops"] - best)
            totals["always_guard"]["guard_used"] += 1

            # fixed_threshold (uses ACTUAL rejected_by_guard!)
            t0 = perf_counter()
            use_ft = (u < eps) or (ft_p > 0.65)
            decision_time_ms["fixed_threshold"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_ft else od["total_ops"]
            totals["fixed_threshold"]["ops"] += c
            totals["fixed_threshold"]["regret"] += (c - best)
            totals["fixed_threshold"]["decision_ops"] += 1
            if use_ft:
                totals["fixed_threshold"]["guard_used"] += 1
                ft_p = (1 - alpha) * ft_p + alpha * (1.0 if og["rejected_by_guard"] else 0.0)

            # running_avg (TRUE marginals)
            t0 = perf_counter()
            ag = (ra["gsum"] / ra["gn"]) if ra["gn"] else 15.0
            as_ = (ra["dsum"] / ra["dn"]) if ra["dn"] else 25.0
            ap = (ra["rejs"] / ra["gn"]) if ra["gn"] else 0.5
            use_ra = (u < eps) or (ap * as_ > ag)
            decision_time_ms["running_avg"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_ra else od["total_ops"]
            totals["running_avg"]["ops"] += c
            totals["running_avg"]["regret"] += (c - best)
            totals["running_avg"]["decision_ops"] += 1
            if use_ra:
                totals["running_avg"]["guard_used"] += 1
                ra["gn"] += 1
                ra["gsum"] += og["g_marginal"]
                ra["rejs"] += (1.0 if og["rejected_by_guard"] else 0.0)
            else:
                ra["dn"] += 1
                ra["dsum"] += od["cov_ops"]

            # ewma_adaptive (TRUE marginals)
            t0 = perf_counter()
            use_ew = (u < eps) or (ew["p"] * ew["s"] > ew["g"])
            decision_time_ms["ewma_adaptive"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_ew else od["total_ops"]
            totals["ewma_adaptive"]["ops"] += c
            totals["ewma_adaptive"]["regret"] += (c - best)
            totals["ewma_adaptive"]["decision_ops"] += 1
            if use_ew:
                totals["ewma_adaptive"]["guard_used"] += 1
                ew["p"] = (1 - alpha) * ew["p"] + alpha * (1.0 if og["rejected_by_guard"] else 0.0)
                ew["g"] = (1 - alpha) * ew["g"] + alpha * og["g_marginal"]
            else:
                ew["s"] = (1 - alpha) * ew["s"] + alpha * od["cov_ops"]

            # sliding_window
            t0 = perf_counter()
            wp = (sum(r for r, _ in sw_g) / len(sw_g)) if sw_g else 0.5
            wg = (sum(g for _, g in sw_g) / len(sw_g)) if sw_g else 15.0
            ws = (sum(sw_s) / len(sw_s)) if sw_s else 25.0
            use_sw = (u < eps) or (wp * ws > wg)
            decision_time_ms["sliding_window"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_sw else od["total_ops"]
            totals["sliding_window"]["ops"] += c
            totals["sliding_window"]["regret"] += (c - best)
            totals["sliding_window"]["decision_ops"] += 1
            if use_sw:
                totals["sliding_window"]["guard_used"] += 1
                sw_g.append((1.0 if og["rejected_by_guard"] else 0.0, float(og["g_marginal"])))
            else:
                sw_s.append(float(od["cov_ops"]))

            # direct_marginal_est (uses paired-scaled direct marginal estimate w/ identical alpha)
            t0 = perf_counter()
            use_dm = (u < eps) or (dm["p"] * dm["s"] - dm["g"] > 0.0)
            decision_time_ms["direct_marginal_est"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_dm else od["total_ops"]
            totals["direct_marginal_est"]["ops"] += c
            totals["direct_marginal_est"]["regret"] += (c - best)
            totals["direct_marginal_est"]["decision_ops"] += 1
            if use_dm:
                totals["direct_marginal_est"]["guard_used"] += 1
                dm["p"] = (1 - alpha) * dm["p"] + alpha * (1.0 if og["rejected_by_guard"] else 0.0)
                dm["g"] = (1 - alpha) * dm["g"] + alpha * og["g_marginal"]
            else:
                dm["s"] = (1 - alpha) * dm["s"] + alpha * od["cov_ops"]

            # context_conditioned (conditioned on observable family size `fmult`, NO hidden regime!)
            t0 = perf_counter()
            cs = ctx.setdefault(fmult, {"p": 0.5, "g": 15.0, "s": 25.0})
            use_ctx = (u < eps) or (cs["p"] * cs["s"] > cs["g"])
            decision_time_ms["context_conditioned"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_ctx else od["total_ops"]
            totals["context_conditioned"]["ops"] += c
            totals["context_conditioned"]["regret"] += (c - best)
            totals["context_conditioned"]["decision_ops"] += 1
            if use_ctx:
                totals["context_conditioned"]["guard_used"] += 1
                cs["p"] = (1 - alpha) * cs["p"] + alpha * (1.0 if og["rejected_by_guard"] else 0.0)
                cs["g"] = (1 - alpha) * cs["g"] + alpha * og["g_marginal"]
            else:
                cs["s"] = (1 - alpha) * cs["s"] + alpha * od["cov_ops"]

            # acquired_cost_expr (executes the experience-synthesized AST!)
            t0 = perf_counter()
            if expr_real is not None:
                pred = eval_math_expr(
                    expr_real,
                    {"p": F(round(aq["p"] * 1000), 1000), "g": F(round(aq["g"] * 100), 100), "s": F(round(aq["s"] * 100), 100)},
                    None,
                )
                want = isinstance(pred, F) and pred > 0
            else:
                want = False
            use_aq = (u < eps) or want
            decision_time_ms["acquired_cost_expr"] += (perf_counter() - t0) * 1000.0
            c = og["total_ops"] if use_aq else od["total_ops"]
            totals["acquired_cost_expr"]["ops"] += c
            totals["acquired_cost_expr"]["regret"] += (c - best)
            totals["acquired_cost_expr"]["decision_ops"] += 1
            if use_aq:
                totals["acquired_cost_expr"]["guard_used"] += 1
                aq["p"] = (1 - alpha) * aq["p"] + alpha * (1.0 if og["rejected_by_guard"] else 0.0)
                aq["g"] = (1 - alpha) * aq["g"] + alpha * og["g_marginal"]
            else:
                aq["s"] = (1 - alpha) * aq["s"] + alpha * od["cov_ops"]

    # 4. PHASE XX — Genuine Cross-Family Transfer (unfamiliar Family B: coreflexive guard, different cost & rejection!)
    rng_tr = Random(71999)
    fam_b_stream = (
        [_make_varied_graph(rng_tr, 10, "fam_b_sparse") for _ in range(150)]
        + [_make_varied_graph(rng_tr, 10, "fam_b_rich") for _ in range(150)]
    )
    cold_ops = 0
    retained_ops = 0
    oracle_b = 0
    st_cold = {"p": 0.5, "g": 15.0, "s": 25.0}
    st_ret = {"p": 0.5, "g": 15.0, "s": 25.0}  # retains acquired expr_real decision rule!
    for i, (ns, es) in enumerate(fam_b_stream):
        og = _eval_family_marginal(es, ns, use_guard=True, family="fam_b", family_mult=1)
        od = _eval_family_marginal(es, ns, use_guard=False, family="fam_b", family_mult=1)
        oracle_b += min(og["total_ops"], od["total_ops"])
        u = Random(9900 + i).random()
        # cold never_guard vs retained acquired_expr
        cold_ops += od["total_ops"]
        use_r = (u < 0.05) or (
            expr_real is not None and eval_math_expr(
                expr_real,
                {"p": F(round(st_ret["p"] * 1000), 1000), "g": F(round(st_ret["g"] * 100), 100), "s": F(round(st_ret["s"] * 100), 100)},
                None,
            ) > 0
        )
        retained_ops += og["total_ops"] if use_r else od["total_ops"]
        if use_r:
            st_ret["p"] = 0.88 * st_ret["p"] + 0.12 * (1.0 if og["rejected_by_guard"] else 0.0)
            st_ret["g"] = 0.88 * st_ret["g"] + 0.12 * og["g_marginal"]
        else:
            st_ret["s"] = 0.88 * st_ret["s"] + 0.12 * od["cov_ops"]
    # Also run cold-start EWMA (identical estimator without retained economic knowledge -> same ops!)
    st_cold_ew = {"p": 0.5, "g": 15.0, "s": 25.0}
    cold_ew_ops = 0
    for i, (ns, es) in enumerate(fam_b_stream):
        og = _eval_family_marginal(es, ns, use_guard=True, family="fam_b", family_mult=1)
        od = _eval_family_marginal(es, ns, use_guard=False, family="fam_b", family_mult=1)
        u = Random(9900 + i).random()
        use_c = (u < 0.05) or (st_cold_ew["p"] * st_cold_ew["s"] > st_cold_ew["g"])
        cold_ew_ops += og["total_ops"] if use_c else od["total_ops"]
        if use_c:
            st_cold_ew["p"] = 0.88 * st_cold_ew["p"] + 0.12 * (1.0 if og["rejected_by_guard"] else 0.0)
            st_cold_ew["g"] = 0.88 * st_cold_ew["g"] + 0.12 * og["g_marginal"]
        else:
            st_cold_ew["s"] = 0.88 * st_cold_ew["s"] + 0.12 * od["cov_ops"]

    return {
        "equivalence_control": {
            "tasks": 400,
            "decision_mismatches": mismatches,
            "exact_equivalence_proven": mismatches == 0,
        },
        "cycle70_mask_misattribution_count": c_mask_bug_count,
        "experience_derived_synthesis": {
            "real_episodes_expr": expr_real.pretty() if expr_real else None,
            "real_episodes_exact_fit": real_ok,
            "real_episodes_exams": real_exams,
            "synth_ms": round(synth_ms, 3),
            "det_total_diff_expr": expr_det.pretty() if expr_det else None,
            "det_exact_fit": det_ok,
            "noisy_obs_exact_fit": noisy_ok,
        },
        "tournament": {
            "total_tasks": total_tasks,
            "arms": totals,
            "decision_time_ms": {k: round(v, 3) for k, v in decision_time_ms.items()},
        },
        "cross_family_transfer": {
            "tasks": len(fam_b_stream),
            "oracle_ops": oracle_b,
            "never_guard_ops": cold_ops,
            "cold_ewma_ops": cold_ew_ops,
            "acquired_expr_ops": retained_ops,
            "acquired_beats_never_guard": retained_ops < cold_ops,
            "acquired_diff_vs_cold_ewma": retained_ops - cold_ew_ops,
        },
    }


def main() -> None:
    cache = run_cache_autopsy_and_scaling()
    mut = run_mutation_coverage_and_sabotage()
    pf = run_proof_lifecycle_and_semantic_discrimination()
    econ = run_economics_equivalence_and_tournament()

    report = {
        "cycle": 71,
        "baseline": "73642ba (Cycle 70) + origin/astra/prerequisites69 (5372d97, read-only)",
        "cache_scaling": cache,
        "mutation_coverage": mut,
        "proof_lifecycle": pf,
        "economics": econ,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle71.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. CACHE AUTOPSY & PRODUCTION resolve() SCALING (64 -> 16,384) ===")
    print(f"  passed_level_a={cache['passed_level_a']} | growth={cache['library_growth_x']}x | rev_growth={cache['rev_resolve_growth_x']}x | fp_growth={cache['fp_resolve_growth_x']}x")
    for r in cache["rows"]:
        print(f"  N={r['tokens']:5d} | direct={r['direct_ms']:.4f}ms | rev_resolve={r['rev_resolve_ms']:.4f}ms | fp_resolve={r['fp_resolve_ms']:.4f}ms ({r['fp_over_rev_ratio']:.1f}x slower) | steps={r['step_evals']}")
    print("=== 2. MUTATION COVERAGE & SABOTAGE ===")
    print(f"  passed_level_b={mut['passed_level_b']} | auth_ok={mut['authoritative_paths_passed']} | sabotage_caught={mut['sabotage_detected_stale_cache']}")
    print("=== 3. UNIFIED PROOF LIFECYCLE & SEMANTIC DISCRIMINATION ===")
    print(f"  passed_level_c_d={pf['passed_level_c_d']} | sub_auto={pf['subprocess_auto_restore']} | neg_9={pf['all_9_negative_controls_passed']} | goal_sep={pf['goal_relevance_separation_ok']} | unfam={pf['unfamiliar_group_ok']}")
    print("=== 4. ECONOMICS: EQUIVALENCE, EXPERIENCE SYNTH, TOURNAMENT & TRANSFER ===")
    print(f"  equiv_mismatches={econ['equivalence_control']['decision_mismatches']} | c70_mask_lies={econ['cycle70_mask_misattribution_count']}")
    print(f"  synth_real={econ['experience_derived_synthesis']['real_episodes_expr']} (noisy_exact={econ['experience_derived_synthesis']['noisy_obs_exact_fit']})")
    for a, d in econ["tournament"]["arms"].items():
        print(f"  {a:20s} | ops={d['ops']:6d} | regret={d['regret']:6d} | guard={d['guard_used']:4d} | dec_ms={econ['tournament']['decision_time_ms'][a]:.2f}")
    print(f"  transfer_fam_b={econ['cross_family_transfer']}")


if __name__ == "__main__":
    main()
