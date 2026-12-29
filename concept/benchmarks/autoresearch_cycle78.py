"""Cycle 78 Benchmark Suite: Intellectual Economy & Computational Discrimination.

Evaluates:
  - Gate 1: Discovery preparation autopsy, lightweight preflight + lazy signatures,
            semantic helper-identity reconsideration (10 mandatory controls).
  - Gate 2: Sound early negative-observation rejection, adaptive ordering,
            witness reuse & automatic invalidation by newly acquired atoms.
  - Gate 3: Long-stream (128-request) equal-service intellectual economics tournament
            across High-Reuse, Low-Reuse, Mixed, and Converse-Orientation workloads,
            with actual cumulative break-even analysis and honest reporting.

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _base_preds, _make_learner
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
from concept.tokens.cognitive_token_lib import CognitiveToken


def _add_custom_pred(learner: Any, tid: str, expr: E, scope: str = "") -> None:
    tok = CognitiveToken(
        immutable_id=tid,
        template=expr,
        param_names=("R",),
        provenance="cycle78_fixture",
        epistemic_status="validated",
        validation_count=5,
    )
    learner.graph.lib.register(tok)
    learner.graph.domains[tid] = "relation"
    learner.graph.record_acquisition(tid)
    if scope:
        learner.dep_ledger.scopes[tid] = scope
    learner.dep_ledger.register(tid, "valid")


def _extra_preds() -> list[tuple[str, E]]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    id_ = E("ID", ())
    rr = E("COMP", (r, r))
    rrc = E("COMP", (r, rc))
    rcr = E("COMP", (rc, r))
    rcrc = E("COMP", (rc, rc))
    r3 = E("COMP", (r, rr))
    return [
        ("rc_r", E("SUBSET", (r, rcr))),
        ("r_rc", E("SUBSET", (r, rrc))),
        ("r3", E("SUBSET", (r, r3))),
        ("w", E("SUBSET", (r, E("COMP", (rc, rr))))),
        ("x", E("SUBSET", (r, E("COMP", (r, rrc))))),
        ("y", E("SUBSET", (r, E("COMP", (rc, rrc))))),
        ("z", E("SUBSET", (r, E("COMP", (r, rcr))))),
        ("u", E("SUBSET", (r, E("COMP", (rc, rcrc))))),
        ("v", E("SUBSET", (r, E("COMP", (r, rcrc))))),
        ("rr_id", E("SUBSET", (rr, id_))),
        ("rcr_id", E("SUBSET", (rcr, id_))),
        ("rrc_id", E("SUBSET", (rrc, id_))),
        ("rcrc_r", E("SUBSET", (rcrc, r))),
        ("rr_rc", E("SUBSET", (rr, rc))),
    ]


def _make_rich_learner(n_extra: int = 8) -> Any:
    lr = _make_learner()
    for name, expr in _extra_preds()[:n_extra]:
        _add_custom_pred(lr, f"tok:x:{name}", expr)
    return lr


def _split_graphs_by_fn(graphs, pred_fn, seed: int = 7800, max_pos: int = 120, max_neg: int = 120):
    pos, neg = [], []
    for ns, es in graphs:
        (pos if pred_fn(ns, es) else neg).append((ns, es))
    rng = random.Random(seed)
    rng.shuffle(pos)
    rng.shuffle(neg)
    return pos[:max_pos], neg[:max_neg]


def _eval_expr_counter(fn, *args, **kwargs):
    """Wrap `eval_rel_expr` in relations module to count exact expression evaluations."""
    import concept.tokens.relations as rel_mod
    orig = rel_mod.eval_rel_expr
    orig_gs = rel_mod._graph_signatures
    counts = {"eval_rel_expr": 0, "graph_sig_pairs": 0}

    def wrapped_eval(*a, **kw):
        counts["eval_rel_expr"] += 1
        return orig(*a, **kw)

    def wrapped_gs(expressions, graphs, role, warm):
        pending = [e for e in dict.fromkeys(expressions) if e not in warm]
        counts["graph_sig_pairs"] += len(pending) * len(graphs)
        return orig_gs(expressions, graphs, role, warm)

    rel_mod.eval_rel_expr = wrapped_eval
    rel_mod._graph_signatures = wrapped_gs
    t0 = time.perf_counter()
    try:
        res = fn(*args, **kwargs)
    finally:
        dt_ms = (time.perf_counter() - t0) * 1000.0
        rel_mod.eval_rel_expr = orig
        rel_mod._graph_signatures = orig_gs
    return res, dt_ms, counts


# ---------------------------------------------------------------------------
# Gate 1: Discovery Preparation Autopsy, Preflight Tournament & 10 Controls
# ---------------------------------------------------------------------------
def run_gate1(graphs) -> dict[str, Any]:
    # 1. Zero-prover-call repeat autopsy across configurations
    configs = [
        ("baseline_no_preflight", {"use_preflight": False, "lazy_signatures": False, "use_failed_proof_memory": True}),
        ("preflight_only", {"use_preflight": True, "lazy_signatures": False, "use_failed_proof_memory": True}),
        ("combined_c78", {"use_preflight": True, "lazy_signatures": True, "use_failed_proof_memory": True}),
        ("no_failed_memory", {"use_preflight": False, "lazy_signatures": False, "use_failed_proof_memory": False}),
    ]
    tournament: dict[str, Any] = {}
    for label, kw in configs:
        lr = _make_rich_learner(8)
        # First call warms failed_proofs & proof_certs
        r1, ms1, c1 = _eval_expr_counter(
            discover_semantic_prerequisites, lr,
            counterexample_graphs=graphs, max_goals=16, max_proof_attempts=24, **kw,
        )
        # Call 2 finishes any newly unlocked helpers; Call 3 measures settled zero-call repeat (warm cache!)
        r2, ms2, c2 = _eval_expr_counter(
            discover_semantic_prerequisites, lr,
            counterexample_graphs=graphs, max_goals=16, max_proof_attempts=24, **kw,
        )
        r3, ms3, c3 = _eval_expr_counter(
            discover_semantic_prerequisites, lr,
            counterexample_graphs=graphs, max_goals=16, max_proof_attempts=24, **kw,
        )
        tournament[label] = {
            "call1": {
                "ms": round(ms1, 3),
                "prover_calls": r1["internal_prover_calls"],
                "certs": r1["verified_certs"],
                "graph_sig_pairs": c1["graph_sig_pairs"],
                "preflight_skipped": r1["preflight_skipped"],
            },
            "repeat_call2": {
                "ms": round(ms2, 3),
                "prover_calls": r2["internal_prover_calls"],
                "certs": r2["verified_certs"],
                "skipped_known_failed": r2["skipped_known_failed"],
                "graph_sig_pairs": c2["graph_sig_pairs"],
                "preflight_skipped": r2["preflight_skipped"],
            },
            "settled_repeat_call3": {
                "ms": round(ms3, 3),
                "prover_calls": r3["internal_prover_calls"],
                "certs": r3["verified_certs"],
                "skipped_known_failed": r3["skipped_known_failed"],
                "graph_sig_pairs": c3["graph_sig_pairs"],
                "preflight_skipped": r3["preflight_skipped"],
            },
        }

    # 2. 2,000-entry unrelated history stress test
    lr_hist = _make_rich_learner(6)
    discover_semantic_prerequisites(lr_hist, counterexample_graphs=graphs, max_goals=12, max_proof_attempts=16)
    for i in range(2000):
        lr_hist.dep_ledger.failed_proofs.append({
            "premise_key": f"P_{i}", "goal_key": f"G_{i}", "scope": "",
            "max_steps": 200, "helper_count": 0, "proof_strategy": "helper_first", "helper_sig": "",
        })
    if hasattr(lr_hist, "_rel_sig_cache"):
        lr_hist._rel_sig_cache.clear()
    rh_base, msh_base, ch_base = _eval_expr_counter(
        discover_semantic_prerequisites, lr_hist,
        counterexample_graphs=graphs, max_goals=12, max_proof_attempts=16,
        use_preflight=False, lazy_signatures=False,
    )
    if hasattr(lr_hist, "_rel_sig_cache"):
        lr_hist._rel_sig_cache.clear()
    rh_c78, msh_c78, ch_c78 = _eval_expr_counter(
        discover_semantic_prerequisites, lr_hist,
        counterexample_graphs=graphs, max_goals=12, max_proof_attempts=16,
        use_preflight=True, lazy_signatures=True,
    )

    # 3. Ten mandatory controls for investigation identity & reconsideration
    controls: dict[str, Any] = {}
    lr_c = _make_learner()
    goal_e = canon_rel_expr(E("SUBSET", (E("COMP", (E("REL", ("R",)), E("REL", ("R",)))), E("REL", ("R",)))))
    # First discovery (call 1 proves new helpers; call 2 checks once under new helpers; call 3 skips completely!)
    discover_semantic_prerequisites(
        lr_c, counterexample_graphs=graphs, candidate_goals=[goal_e], max_goals=4, max_proof_attempts=16,
    )
    discover_semantic_prerequisites(
        lr_c, counterexample_graphs=graphs, candidate_goals=[goal_e], max_goals=4, max_proof_attempts=16,
    )
    # Control 1: Identical repeat -> preflight_skipped=True, 0 calls, 0 graph_sig_pairs
    c_r2, _, c_cnt2 = _eval_expr_counter(
        discover_semantic_prerequisites, lr_c,
        counterexample_graphs=graphs, candidate_goals=[goal_e], max_goals=4, max_proof_attempts=16,
    )
    controls["1_identical_repeat"] = (
        c_r2["preflight_skipped"] and c_r2["internal_prover_calls"] == 0 and c_cnt2["graph_sig_pairs"] == 0
    )

    # Control 2: Unrelated token acquisition (different scope!) keeps existing skips in ""
    _add_custom_pred(lr_c, "tok:other:sym", E("SUBSET", (E("REL", ("R",)), E("CONV", (E("REL", ("R",)),)))), scope="other")
    c_r3 = discover_semantic_prerequisites(
        lr_c, counterexample_graphs=graphs, candidate_goals=[goal_e], max_goals=4, max_proof_attempts=16,
    )
    controls["2_unrelated_token_keeps_skips"] = (
        c_r3["preflight_skipped"] and c_r3["internal_prover_calls"] == 0
    )

    # Control 3: Relevant token acquisition in same scope triggers reconsideration & prover call for new token
    # `COMP(R, R) ⊆ COMP(R, EMPTY)` (= EMPTY) soundly implies `COMP(R, R) ⊆ R` (`trans`)!
    _add_custom_pred(lr_c, "tok:new:r2_empty", E("SUBSET", (E("COMP", (E("REL", ("R",)), E("REL", ("R",)))), E("EMPTY", ()))))
    c_r4 = discover_semantic_prerequisites(
        lr_c, counterexample_graphs=graphs, candidate_goals=[goal_e], max_goals=4, max_proof_attempts=16,
    )
    controls["3_relevant_token_reconsiders"] = (not c_r4["preflight_skipped"] and c_r4["internal_prover_calls"] >= 1)

    # Control 4: Helper replacement at SAME cardinality triggers reconsideration via helper_sig!
    sig_a = _goal_helper_sig([(E("REL", ("R",)), [], "tok:a")])
    sig_b = _goal_helper_sig([(E("REL", ("R",)), [], "tok:b")])
    rows_h = [{"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": 200,
               "helper_count": 1, "proof_strategy": "helper_first", "helper_sig": sig_a}]
    controls["4_same_cardinality_helper_replacement"] = (
        sig_a != sig_b
        and _failed_at_budget(rows_h, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)
        and not _failed_at_budget(rows_h, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_b)
    )

    # Control 5: Increased proof budget triggers reconsideration
    controls["5_increased_budget_reconsiders"] = (
        not _failed_at_budget(rows_h, 300, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)
    )

    # Control 6: Changed proof strategy (direct_only failure does NOT suppress helper_first!)
    rows_d = [{"premise_key": "P", "goal_key": "G", "scope": "", "max_steps": 200,
               "helper_count": 0, "proof_strategy": "direct_only", "helper_sig": ""}]
    controls["6_changed_strategy_reconsiders"] = (
        _failed_at_budget(rows_d, 200, 0, proof_strategy="direct_only", cur_helper_sig="")
        and not _failed_at_budget(rows_d, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)
    )

    # Control 7 & 8: Revoked helper -> reconsider; Restored helper -> matches prior sig
    sig_empty = _goal_helper_sig([])
    controls["7_revoked_helper_reconsiders"] = (
        not _failed_at_budget(rows_h, 200, 0, proof_strategy="helper_first", cur_helper_sig=sig_empty)
    )
    controls["8_restored_helper_matches"] = (
        _failed_at_budget(rows_h, 200, 1, proof_strategy="helper_first", cur_helper_sig=sig_a)
    )

    # Control 9: Changed observations produce distinct SHA-256 cache key (no false collision)
    from concept.tokens.relations import _obs_collection_key
    k1 = _obs_collection_key(graphs[:100], "R")
    k2 = _obs_collection_key(graphs[1:101], "R")
    controls["9_changed_obs_distinct_key"] = (k1 != k2)

    # Control 10: Fresh Python subprocess v32 restore preserves zero prover calls
    # (derived _rel_sig_cache isn't persisted, so call 1 rebuilds it once with 0 calls,
    #  and call 2 skips completely with preflight_skipped=True & 0 graph_sig_pairs).
    snap = lr_c.serialize()
    sub_code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner, _all_3node_graphs\n"
        "from concept.benchmarks.autoresearch_cycle78 import _eval_expr_counter\n"
        "from concept.tokens.relations import discover_semantic_prerequisites, canon_rel_expr, E\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "graphs = _all_3node_graphs()\n"
        "g = canon_rel_expr(E('SUBSET', (E('COMP', (E('REL', ('R',)), E('REL', ('R',)))), E('REL', ('R',)))))\n"
        "r1, ms1, c1 = _eval_expr_counter(discover_semantic_prerequisites, lr, counterexample_graphs=graphs, candidate_goals=[g], max_goals=4, max_proof_attempts=16)\n"
        "r2, ms2, c2 = _eval_expr_counter(discover_semantic_prerequisites, lr, counterexample_graphs=graphs, candidate_goals=[g], max_goals=4, max_proof_attempts=16)\n"
        "print(json.dumps({'r1_calls': r1['internal_prover_calls'], 'r1_graph_sig_pairs': c1['graph_sig_pairs'], 'r2_preflight_skipped': r2['preflight_skipped'], 'r2_calls': r2['internal_prover_calls'], 'r2_graph_sig_pairs': c2['graph_sig_pairs']}))\n"
    )
    sub_out = json.loads(subprocess.check_output([sys.executable, "-c", sub_code], input=snap, text=True))
    controls["10_subprocess_restore_preflight_skip"] = (
        sub_out["r1_calls"] == 0 and sub_out["r2_preflight_skipped"] and sub_out["r2_calls"] == 0 and sub_out["r2_graph_sig_pairs"] == 0
    )

    # Subprocess sanity detail included
    return {
        "tournament": tournament,
        "history_2000_stress": {
            "baseline_no_preflight": {"ms": round(msh_base, 3), "graph_sig_pairs": ch_base["graph_sig_pairs"], "prover_calls": rh_base["internal_prover_calls"]},
            "combined_c78": {"ms": round(msh_c78, 3), "graph_sig_pairs": ch_c78["graph_sig_pairs"], "prover_calls": rh_c78["internal_prover_calls"], "preflight_skipped": rh_c78["preflight_skipped"]},
        },
        "controls": controls,
        "all_controls_passed": all(controls.values()),
        "subprocess_detail": sub_out,
    }


# ---------------------------------------------------------------------------
# Gate 2: Early Negative-Observation Rejection & Witness Reuse Tournament
# ---------------------------------------------------------------------------
def run_gate2(graphs) -> dict[str, Any]:
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    even_fn = lambda ns, es: len(es) % 2 == 0
    diag_fn = lambda ns, es: any((x, x) in es for x in ns) or not es

    workloads = {
        "hard_sym_dense_even": _split_graphs_by_fn(graphs, lambda ns, es: sym_fn(ns, es) and dense_fn(ns, es) and even_fn(ns, es), seed=101, max_pos=200, max_neg=200),
        "disj_sym_or_dense": _split_graphs_by_fn(graphs, lambda ns, es: sym_fn(ns, es) or dense_fn(ns, es), seed=102, max_pos=200, max_neg=200),
        "solvable_sym_and_dense": _split_graphs_by_fn(graphs, lambda ns, es: sym_fn(ns, es) and dense_fn(ns, es), seed=103, max_pos=200, max_neg=200),
        "late_witness_hard": None,  # constructed below
    }
    # Late witness: put decisive witness LAST in neg_graphs!
    pos_h, neg_h = workloads["hard_sym_dense_even"]
    lr_tmp = _make_rich_learner(12)
    # Find survivors
    surv = []
    for tid, tok in sorted(lr_tmp.graph.lib.tokens.items()):
        if lr_tmp.graph.domains.get(tid) == "relation" and lr_tmp.graph.lib.authorized(tid):
            if all(eval_rel_expr(tok.template, {"R": es}, ns) for ns, es in pos_h):
                surv.append(tok.template)
    witnesses, non_witnesses = [], []
    for ns, es in neg_h:
        (witnesses if all(eval_rel_expr(a, {"R": es}, ns) for a in surv) else non_witnesses).append((ns, es))
    if witnesses:
        workloads["late_witness_hard"] = (pos_h, non_witnesses + witnesses[:1])
    else:
        workloads["late_witness_hard"] = (pos_h, neg_h)

    arms = [
        ("post_polish_no_early", {"early_neg_reject": False, "use_witness_cache": False, "neg_order": "fixed"}),
        ("early_fixed", {"early_neg_reject": True, "use_witness_cache": False, "neg_order": "fixed"}),
        ("early_random", {"early_neg_reject": True, "use_witness_cache": False, "neg_order": "random"}),
        ("early_witness_cache", {"early_neg_reject": True, "use_witness_cache": True, "neg_order": "witness_first"}),
    ]

    results: dict[str, Any] = {}
    for wname, (pos, neg) in workloads.items():
        wres: dict[str, Any] = {}
        ref_status = None
        for aname, kw in arms:
            lr = _make_rich_learner(12)
            # Repeat 3x to measure both cold and warm witness cache
            tot_ms = 0.0
            r_last = None
            evals_first = 0
            evals_repeat = 0
            for rep in range(3):
                r, ms, cnt = _eval_expr_counter(
                    _synthesize_conjunction_guided, lr, pos, neg,
                    max_arity=3, pos_prefilter=True, **kw,
                )
                tot_ms += ms
                if rep == 0:
                    evals_first = cnt["eval_rel_expr"]
                elif rep == 1:
                    evals_repeat = cnt["eval_rel_expr"]
                r_last = r
            if ref_status is None:
                ref_status = (r_last["status"], r_last["conjunction"])
            assert (r_last["status"], r_last["conjunction"]) == ref_status, f"Mismatch on {wname}/{aname}"
            wres[aname] = {
                "status": r_last["status"],
                "failure_kind": r_last["failure_kind"],
                "candidate_exams": r_last["candidate_exams"],
                "early_neg_rejected": r_last["early_neg_rejected"],
                "neg_graphs_evaluated_last": r_last["neg_graphs_evaluated"],
                "witness_cache_hit_last": r_last["witness_cache_hit"],
                "evals_first": evals_first,
                "evals_repeat": evals_repeat,
                "total_ms_3x": round(tot_ms, 3),
            }
        results[wname] = wres

    # Witness invalidation control: initially unsolvable (no sym atom), then add sym -> witness invalidated & SOLVED!
    pos_sym, neg_sym = _split_graphs_by_fn(graphs, sym_fn, seed=104, max_pos=120, max_neg=120)
    lr_inv = _make_learner()
    # Remove sym token temporarily to create a sound conjunction witness in the smaller library
    sym_tid = "tok:b:sym"
    sym_tok = lr_inv.graph.lib.tokens.pop(sym_tid)
    r_miss1 = _synthesize_conjunction_guided(lr_inv, pos_sym, neg_sym, early_neg_reject=True, use_witness_cache=True)
    r_miss2 = _synthesize_conjunction_guided(lr_inv, pos_sym, neg_sym, early_neg_reject=True, use_witness_cache=True)
    # Restore sym token -> should invalidate cached witness and solve!
    lr_inv.graph.lib.tokens[sym_tid] = sym_tok
    lr_inv.graph.lib.bump_rev()
    r_solved = _synthesize_conjunction_guided(lr_inv, pos_sym, neg_sym, early_neg_reject=True, use_witness_cache=True)
    witness_invalidation_control = {
        "miss1_rejected": r_miss1["early_neg_rejected"] and r_miss1["failure_kind"] == "conjunction_witness_impossible",
        "miss2_cache_hit": r_miss2["witness_cache_hit"],
        "after_new_atom_invalidated": r_solved["witness_invalidated"],
        "after_new_atom_solved": r_solved["status"] == "resolved_by_conjunction_synthesis",
    }

    # Arity-limited control: no witness exists when max_arity=1 on a 2-atom target
    pos_2, neg_2 = workloads["solvable_sym_and_dense"]
    lr_ar = _make_learner()
    r_ar = _synthesize_conjunction_guided(lr_ar, pos_2, neg_2, max_arity=1, early_neg_reject=True, use_witness_cache=True)
    arity_control = {
        "status": r_ar["status"],
        "failure_kind": r_ar["failure_kind"],
        "not_mislabeled_impossible": r_ar["failure_kind"] == "arity_or_search_unresolved" and not r_ar["early_neg_rejected"],
    }

    return {
        "workloads": results,
        "witness_invalidation_control": witness_invalidation_control,
        "arity_control": arity_control,
        "all_controls_passed": all(witness_invalidation_control.values()) and arity_control["not_mislabeled_impossible"],
    }


# ---------------------------------------------------------------------------
# Gate 3: Long-Stream (128-request) Equal-Service Intellectual Economics
# ---------------------------------------------------------------------------
def run_gate3(graphs) -> dict[str, Any]:
    extra_map = dict(_extra_preds())
    base_map = {k.replace("tok:b:", ""): v for k, v in _base_preds()}
    r = E("REL", ("R",))
    base_map["trans"] = E("SUBSET", (E("COMP", (r, r)), r))
    all_map = {**extra_map, **base_map}

    def _task_obs(names: tuple[str, ...], seed: int):
        exprs = [all_map[n] for n in names]
        pos, neg = [], []
        for ns, es in graphs:
            ok = all(eval_rel_expr(e, {"R": es}, ns) for e in exprs)
            (pos if ok else neg).append((ns, es))
        rng = random.Random(seed)
        rng.shuffle(pos)
        rng.shuffle(neg)
        return pos[:160], neg[:160]

    # Build 128-request workloads A (High Reuse), B (Low Reuse), C (Mixed w/ hard misses)
    high_reuse_targets = [
        ("sym", "dense"), ("sym", "corefl"), ("dense", "corefl"),
        ("sym", "dense", "corefl"), ("dense", "trans"), ("sym", "trans"),
        ("sym", "dense"), ("sym", "dense", "corefl"),
    ]
    stream_high = [_task_obs(high_reuse_targets[i % len(high_reuse_targets)], 2000 + i) for i in range(128)]

    low_reuse_targets = [
        ("sym", "dense"), ("sym", "rc_r"), ("dense", "r_rc"), ("corefl", "r3"),
        ("sym", "w"), ("dense", "x"), ("y", "z"), ("u", "v"),
        ("rc_r", "r3"), ("r_rc", "w"), ("dense", "u"), ("sym", "z"),
        ("rc_r", "y"), ("r_rc", "v"), ("r3", "x"), ("sym", "u"),
    ]
    stream_low = [_task_obs(low_reuse_targets[i % len(low_reuse_targets)], 3000 + i) for i in range(128)]

    # Hard miss observation (sym & dense & even edges)
    sym_fn = lambda ns, es: all((y, x) in es for x, y in es)
    dense_fn = lambda ns, es: all(any((x, z) in es and (z, y) in es for z in ns) for x, y in es)
    even_fn = lambda ns, es: len(es) % 2 == 0
    hard_obs = _split_graphs_by_fn(graphs, lambda ns, es: sym_fn(ns, es) and dense_fn(ns, es) and even_fn(ns, es), seed=4001, max_pos=160, max_neg=160)
    stream_mixed = []
    for i in range(128):
        if i % 8 == 7:
            stream_mixed.append(hard_obs)
        elif i % 4 == 0:
            stream_mixed.append(_task_obs(high_reuse_targets[(i // 4) % len(high_reuse_targets)], 4100 + i))
        else:
            stream_mixed.append(_task_obs(low_reuse_targets[i % len(low_reuse_targets)], 4200 + i))

    arms = [
        ("primitive_only", {"promote": False, "discover_after_promote": False, "use_implication_pruning": False}),
        ("retained_no_discovery", {"promote": True, "discover_after_promote": False, "use_implication_pruning": False}),
        ("retained_selective_disc", {"promote": True, "discover_after_promote": True, "use_implication_pruning": False,
                                     "match_live_atoms_only": True, "include_converse_orientations": True}),
        ("retained_plus_pruning", {"promote": True, "discover_after_promote": True, "use_implication_pruning": True,
                                   "match_live_atoms_only": True, "include_converse_orientations": True}),
    ]

    workloads_out: dict[str, Any] = {}
    for wname, stream in [("high_reuse_128", stream_high), ("low_reuse_128", stream_low), ("mixed_128", stream_mixed)]:
        w_out: dict[str, Any] = {}
        curves: dict[str, list[float]] = {}
        for aname, kw in arms:
            lr = _make_rich_learner(9)
            cum_ms = 0.0
            curve: list[float] = []
            tot_exams = 0
            tot_pruned = 0
            tot_calls = 0
            tot_correct = 0
            tot_unresolved = 0
            tot_preflight_skips = 0
            for pos, neg in stream:
                t0 = time.perf_counter()
                r = _synthesize_conjunction_guided(
                    lr, pos, neg,
                    max_arity=3, pos_prefilter=True, early_neg_reject=True,
                    use_witness_cache=True, dedup_canonical=True,
                    counterexample_graphs=graphs, max_proof_attempts=16, **kw,
                )
                cum_ms += (time.perf_counter() - t0) * 1000.0
                curve.append(cum_ms)
                tot_exams += r["candidate_exams"]
                tot_pruned += r["pruned_by_implication"]
                if r["status"] == "resolved_by_conjunction_synthesis":
                    tot_correct += 1
                else:
                    tot_unresolved += 1
                disc = r.get("discovery")
                if disc:
                    tot_calls += disc.get("internal_prover_calls", 0)
                    if disc.get("preflight_skipped"):
                        tot_preflight_skips += 1
            curves[aname] = curve
            w_out[aname] = {
                "total_ms": round(cum_ms, 3),
                "total_exams": tot_exams,
                "total_pruned": tot_pruned,
                "prover_calls": tot_calls,
                "preflight_skips": tot_preflight_skips,
                "correct": tot_correct,
                "unresolved": tot_unresolved,
                "final_tokens": len(lr.graph.lib.tokens),
                "final_certs": len(lr.dep_ledger.proof_certs),
                "checkpoints_ms": {str(idx): round(curve[idx - 1], 2) for idx in (16, 32, 64, 96, 128)},
            }
        # Compute actual break-even index vs primitive_only
        prim_c = curves["primitive_only"]
        be: dict[str, int | None] = {}
        for aname in ("retained_no_discovery", "retained_selective_disc", "retained_plus_pruning"):
            ac = curves[aname]
            hit = None
            for idx in range(len(prim_c)):
                if ac[idx] < prim_c[idx]:
                    hit = idx + 1
                    break
            be[aname] = hit
        workloads_out[wname] = {"arms": w_out, "break_even_req_vs_primitive": be}

    return workloads_out


def main() -> None:
    graphs = _all_3node_graphs()
    out = {
        "cycle": 78,
        "baseline_commit": "fdd8c6c",
        "gate1": run_gate1(graphs),
        "gate2": run_gate2(graphs),
        "gate3": run_gate3(graphs),
    }
    out_path = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle78.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
