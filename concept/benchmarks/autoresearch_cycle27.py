"""Quark Concept — AutoResearch Cycle 27: Selective Cognitive Activation & Learning Productivity.

Pure Python, zero PyTorch, zero Core expansion.
Executes all Cycle 27 Packages A, B, C, D and writes reproducible JSON artifacts to `docs/`.
"""

from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random
import statistics
import tempfile
import time
from typing import Any

from concept.benchmarks.autoresearch_cycle26 import run_gate_c_cumulative_tournament as run_c26_tournament
from concept.quantitative.bottom_up_synth import extract_actual_dependencies, validate_and_register_token
from concept.quantitative.engine import MathError, eval_math_expr
from concept.quantitative.selective_synth import (
    ContextualStrategyStore,
    build_descriptor_index,
    build_problem_descriptor,
    consolidate_library,
    eval_math_instrumented,
    synthesize_selective,
)
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.world.knowledge_engine import (
    ExactQty,
    MultiDomainKnowledgeEngine,
    PrincipleInput,
    PrincipleSpec,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"
ENGINE_PATH = REPO_ROOT / "concept" / "world" / "knowledge_engine.py"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(name: str, payload: dict[str, Any]) -> Path:
    p = DOCS_DIR / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return p


def _make_demos(fn, var_names: tuple[str, ...], rng: random.Random, n: int = 4):
    return [(env, fn(env)) for env in ({v: rng.randint(2, 9) for v in var_names} for _ in range(n))]


def _to_scoped(n: Any) -> Any:
    if isinstance(n, ExprNode):
        if n.op == "VAR":
            return ParamVar(str(n.args[0]), "number")
        return ExprNode(n.op, tuple(_to_scoped(a) for a in n.args))
    return n


# ---------------------------------------------------------------------------
# A7. Capability Consolidation Experiment
# ---------------------------------------------------------------------------

def run_consolidation_exp() -> dict[str, Any]:
    lib = CognitiveTokenLibrary()
    # Structural & alpha & commutative duplicates sharing same role
    lib.register(CognitiveToken("tok:add_a", ExprNode("ADD", (ParamVar("x", "number"), ParamVar("y", "number"))), ("x", "y"), provenance="math_stream", dependencies=("prim:math.add",)))
    lib.register(CognitiveToken("tok:add_b", ExprNode("ADD", (ParamVar("b", "number"), ParamVar("a", "number"))), ("a", "b"), provenance="math_stream", dependencies=("prim:math.add",)))
    lib.register(CognitiveToken("tok:mul2_a", ExprNode("MUL", (ParamVar("x", "number"), 2)), ("x",), provenance="math_stream", dependencies=("prim:math.mul",)))
    lib.register(CognitiveToken("tok:mul2_b", ExprNode("MUL", (2, ParamVar("z", "number"))), ("z",), provenance="math_stream", dependencies=("prim:math.mul",)))
    # Same arithmetic body, DIFFERENT grounded semantic role -> MUST be preserved!
    lib.register(CognitiveToken("tok:power_law", ExprNode("MUL", (ParamVar("v", "number"), ParamVar("i", "number"))), ("v", "i"), provenance="grounded_electricity", dependencies=("prim:math.mul",)))
    lib.register(CognitiveToken("tok:area_law", ExprNode("MUL", (ParamVar("w", "number"), ParamVar("h", "number"))), ("w", "h"), provenance="grounded_geometry", dependencies=("prim:math.mul",)))
    # Caller referencing duplicate tok:add_b -> MUST be rewritten cleanly to canonical tok:add_a!
    lib.register(CognitiveToken("tok:caller", ExprNode("CALL", ("tok:add_b", ParamVar("x", "number"), ParamVar("y", "number"))), ("x", "y"), provenance="math_stream", dependencies=("tok:add_b",)))

    canon, rep = consolidate_library(lib, preserve_distinct_roles=True)
    # Verify caller still executes cleanly after consolidation!
    val = eval_math_expr(ExprNode("CALL", ("tok:caller", Fraction(5), Fraction(7))), {}, canon)
    return {
        "original_count": rep.original_count,
        "canonical_count": rep.canonical_count,
        "removed_duplicates": rep.removed_duplicates,
        "preserved_semantic_roles": rep.preserved_semantic_roles,
        "caller_rewritten_deps": list(canon.tokens["tok:caller"].dependencies),
        "caller_exec_ok": val == Fraction(12),
        "integrity_issues": rep.integrity_issues,
        "passed": len(rep.removed_duplicates) == 2 and len(rep.preserved_semantic_roles) == 1 and val == Fraction(12) and not rep.integrity_issues,
    }


# ---------------------------------------------------------------------------
# A9. Mandatory Selective Activation Tournament (5 Modes, Identical Library)
# ---------------------------------------------------------------------------

def _build_activation_library() -> CognitiveTokenLibrary:
    lib = CognitiveTokenLibrary()
    # Relevant unary & binary capabilities
    lib.register(CognitiveToken("tok:dbl", ExprNode("MUL", (ParamVar("x", "number"), 2)), ("x",), provenance="math", dependencies=("prim:math.mul",)))
    lib.register(CognitiveToken("tok:plus2", ExprNode("ADD", (ParamVar("x", "number"), 2)), ("x",), provenance="math", dependencies=("prim:math.add",)))
    lib.register(CognitiveToken("tok:sq", ExprNode("MUL", (ParamVar("x", "number"), ParamVar("x", "number"))), ("x",), provenance="math", dependencies=("prim:math.mul",)))
    lib.register(CognitiveToken("tok:ratio", ExprNode("DIV", (ParamVar("a", "number"), ParamVar("b", "number"))), ("a", "b"), provenance="physics", dependencies=("prim:math.div",)))
    # Redundant duplicate of dbl (alpha + commutative!)
    lib.register(CognitiveToken("tok:dbl_dup", ExprNode("MUL", (2, ParamVar("z", "number"))), ("z",), provenance="math", dependencies=("prim:math.mul",)))
    # Irrelevant / distracting unary ops (20 distractors!)
    for i in range(20):
        k = i + 3
        lib.register(CognitiveToken(f"tok:dist_add_{i}", ExprNode("ADD", (ParamVar("x", "number"), k)), ("x",), provenance="distractor", dependencies=("prim:math.add",)))
    return lib


def run_selective_activation_tournament() -> dict[str, Any]:
    lib = _build_activation_library()
    descs, desc_ms = build_descriptor_index(lib)
    rng = random.Random(2710)
    tasks = [
        ("mul2_xp2", ("x",), lambda e: 2 * (e["x"] + 2)),
        ("sq_xp2", ("x",), lambda e: (e["x"] + 2) * (e["x"] + 2)),
        ("dbl_plus_1", ("x",), lambda e: 2 * e["x"] + 1),
        ("ratio_xy", ("x", "y"), lambda e: Fraction(e["x"], e["y"])),
        ("ratio_2x_y", ("x", "y"), lambda e: Fraction(2 * e["x"], e["y"])),
        ("2x_plus_y", ("x", "y"), lambda e: 2 * e["x"] + e["y"]),
        ("xp2_mul_y", ("x", "y"), lambda e: (e["x"] + 2) * e["y"]),
        ("diff_xy", ("x", "y"), lambda e: e["x"] - e["y"]),
    ]
    task_data = [(nm, vn, _make_demos(fn, vn, rng, 4), _make_demos(fn, vn, rng, 3)) for nm, vn, fn in tasks]
    modes = ("primitive_only", "unrestricted", "signature_filtered", "behavior_ranked", "adaptive_selective")
    budget = 250

    summary: dict[str, Any] = {}
    for mode in modes:
        solved = 0
        cands = prims = calls = rcalls = 0
        rank_ms = tot_ms = 0.0
        active_tot = 0
        used_tok_cnt = 0
        for nm, vn, demos, vdemos in task_data:
            r = synthesize_selective(
                demos, var_names=vn, token_lib=lib, descriptors=descs,
                mode=mode, max_depth=2, max_candidates=budget,
            )
            cands += r.candidates_evaluated
            prims += r.prim_executions
            calls += r.call_executions
            rcalls += r.recursive_call_executions
            rank_ms += r.rank_time_ms
            tot_ms += r.total_time_ms
            active_tot += len(r.active_tokens)
            if r.expr is not None:
                ok = all(eval_math_expr(r.expr, ve, lib) == Fraction(vy) for ve, vy in vdemos)
                if ok:
                    solved += 1
                    if r.used_tokens:
                        used_tok_cnt += 1
        summary[mode] = {
            "solved": solved,
            "total": len(task_data),
            "solve_rate": round(solved / len(task_data), 4),
            "candidates": cands,
            "prim_executions": prims,
            "call_executions": calls,
            "recursive_call_executions": rcalls,
            "mean_active_tokens": round(active_tot / len(task_data), 2),
            "solved_using_tokens": used_tok_cnt,
            "rank_time_ms": round(rank_ms, 4),
            "total_time_ms": round(tot_ms, 4),
        }

    return {
        "gate": "A_selective_activation_tournament",
        "library_size": len(lib.tokens),
        "descriptor_build_ms": round(desc_ms, 4),
        "budget_max_candidates": budget,
        "modes": summary,
        "selective_beats_unrestricted_cands": summary["adaptive_selective"]["candidates"] < summary["unrestricted"]["candidates"],
        "selective_beats_or_ties_unrestricted_acc": summary["adaptive_selective"]["solve_rate"] >= summary["unrestricted"]["solve_rate"],
    }


# ---------------------------------------------------------------------------
# B6. Cognitive Strategy Learning Experiment (Separate Store!)
# ---------------------------------------------------------------------------

def run_strategy_learning_exp() -> dict[str, Any]:
    lib = _build_activation_library()
    descs, _ = build_descriptor_index(lib)
    strategy = ContextualStrategyStore()
    rng = random.Random(2720)

    # Training experiences (distinct from evaluation set!)
    train_tasks = [
        (("x",), lambda e: 2 * (e["x"] + 1)),
        (("x",), lambda e: 2 * e["x"]),
        (("x",), lambda e: (e["x"] + 2) * 2),
        (("x",), lambda e: e["x"] * e["x"]),
        (("x", "y"), lambda e: Fraction(e["x"], e["y"])),
        (("x", "y"), lambda e: Fraction(e["x"] + 2, e["y"])),
    ]
    for _ in range(3):
        for vn, fn in train_tasks:
            demos = _make_demos(fn, vn, rng, 4)
            r = synthesize_selective(demos, var_names=vn, token_lib=lib, descriptors=descs, mode="adaptive_selective", max_depth=2, max_candidates=250)
            strategy.record_outcome(r.problem_descriptor.context_tag, r.active_tokens[:6], r.used_tokens, r.expr is not None, r.expr)

    # Verify independent JSON persistence of strategy store!
    with tempfile.TemporaryDirectory() as td:
        sp = Path(td) / "strategy.json"
        s_bytes = strategy.save_json(sp)
        strategy_reloaded = ContextualStrategyStore.load_json(sp)

    # Evaluate EXACT SAME frozen library under fixed / deterministic / learned guidance
    eval_tasks = [
        ("ev_2x_plus_2", ("x",), lambda e: 2 * e["x"] + 2),
        ("ev_sq_x", ("x",), lambda e: e["x"] * e["x"] + 2),
        ("ev_ratio_2x", ("x", "y"), lambda e: Fraction(2 * e["x"], e["y"])),
        ("ev_ratio_xp1", ("x", "y"), lambda e: Fraction(e["x"] + 1, e["y"])),
        ("ev_xp2_y", ("x", "y"), lambda e: (e["x"] + 2) * e["y"]),
        ("ev_2x_sub_y", ("x", "y"), lambda e: 2 * e["x"] - e["y"]),
    ]
    eval_data = [(nm, vn, _make_demos(fn, vn, rng, 4), _make_demos(fn, vn, rng, 3)) for nm, vn, fn in eval_tasks]
    results: dict[str, Any] = {}
    for label, mode, strat in (
        ("fixed_signature", "signature_filtered", None),
        ("deterministic_behavior", "adaptive_selective", None),
        ("learned_contextual", "learned_guided", strategy_reloaded),
    ):
        solved = 0
        cands = prims = 0
        for nm, vn, demos, vdemos in eval_data:
            r = synthesize_selective(demos, var_names=vn, token_lib=lib, descriptors=descs, strategy=strat, mode=mode, max_depth=2, max_candidates=250)
            cands += r.candidates_evaluated
            prims += r.prim_executions
            if r.expr is not None and all(eval_math_expr(r.expr, ve, lib) == Fraction(vy) for ve, vy in vdemos):
                solved += 1
        results[label] = {
            "solved": solved,
            "total": len(eval_data),
            "solve_rate": round(solved / len(eval_data), 4),
            "candidates": cands,
            "prim_executions": prims,
        }

    learned_beats_fixed = (results["learned_contextual"]["solve_rate"] > results["fixed_signature"]["solve_rate"]) or (
        results["learned_contextual"]["solve_rate"] == results["fixed_signature"]["solve_rate"]
        and results["learned_contextual"]["candidates"] < results["fixed_signature"]["candidates"]
    )
    learned_beats_det = (results["learned_contextual"]["solve_rate"] > results["deterministic_behavior"]["solve_rate"]) or (
        results["learned_contextual"]["solve_rate"] == results["deterministic_behavior"]["solve_rate"]
        and results["learned_contextual"]["candidates"] < results["deterministic_behavior"]["candidates"]
    )
    return {
        "gate": "B_cognitive_strategy_learning",
        "episodes_recorded": strategy_reloaded.episodes_recorded,
        "strategy_json_bytes": s_bytes,
        "top_intermediates": strategy_reloaded.top_intermediates(6),
        "comparison": results,
        "learned_beats_fixed": learned_beats_fixed,
        "learned_beats_deterministic": learned_beats_det,
    }


# ---------------------------------------------------------------------------
# C2–C8. Cumulative Acquisition Tournament V2 (5 Conditions × 3 Seeds × 0/10/30)
# ---------------------------------------------------------------------------

def run_cumulative_tournament_v2() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    seeds = [2701, 2702, 2703]
    checkpoints = [0, 10, 30]
    budgets = {"low": 100, "medium": 250, "high": 600}

    # Independent acquisition curriculum (diverse unary + binary + compositions)
    acq_pool = [
        ("dbl", ("x",), lambda e: 2 * e["x"], 1),
        ("inc1", ("x",), lambda e: e["x"] + 1, 1),
        ("inc2", ("x",), lambda e: e["x"] + 2, 1),
        ("dec1", ("x",), lambda e: e["x"] - 1, 1),
        ("sq", ("x",), lambda e: e["x"] * e["x"], 1),
        ("ratio", ("x", "y"), lambda e: Fraction(e["x"], e["y"]), 1),
        ("prod", ("x", "y"), lambda e: e["x"] * e["y"], 1),
        ("diff", ("x", "y"), lambda e: e["x"] - e["y"], 1),
        ("dbl_p1", ("x",), lambda e: 2 * e["x"] + 1, 2),
        ("dbl_p2", ("x",), lambda e: 2 * e["x"] + 2, 2),
        ("xp1_sq", ("x",), lambda e: (e["x"] + 1) * (e["x"] + 1), 2),
        ("xp2_sq", ("x",), lambda e: (e["x"] + 2) * (e["x"] + 2), 2),
        ("dbl_xm1", ("x",), lambda e: 2 * (e["x"] - 1), 2),
        ("2x_div_y", ("x", "y"), lambda e: Fraction(2 * e["x"], e["y"]), 2),
        ("xp2_mul_y", ("x", "y"), lambda e: (e["x"] + 2) * e["y"], 2),
    ]

    # Independent frozen evaluation suite (distinct compositional structures)
    frozen_suite = [
        ("novel_comp", "nc_dbl_xp2", ("x",), lambda e: 2 * (e["x"] + 2)),
        ("novel_comp", "nc_ratio_2x_y", ("x", "y"), lambda e: Fraction(2 * e["x"], e["y"])),
        ("novel_comp", "nc_sq_xp1", ("x",), lambda e: (e["x"] + 1) * (e["x"] + 1)),
        ("novel_struct", "ns_2x_plus_y", ("x", "y"), lambda e: 2 * e["x"] + e["y"]),
        ("novel_struct", "ns_xp2_mul_y", ("x", "y"), lambda e: (e["x"] + 2) * e["y"]),
        ("novel_struct", "ns_x_mul_2y", ("x", "y"), lambda e: e["x"] * (2 * e["y"])),
        ("grounded", "gr_flux", ("k", "dT"), lambda e: e["k"] * e["dT"]),
        ("grounded", "gr_density_diff", ("m", "v"), lambda e: Fraction(e["m"], e["v"])),
    ]
    # Marginal acquisition challenge (forked state: discover new relationship, then reuse it!)
    marginal_challenge = ("mc_dbl_inc2", ("x",), lambda e: 2 * (e["x"] + 2), 2)

    conditions = ("A_fresh", "B_isolated", "C_unrestricted", "D_selective", "E_selective_learned")
    per_seed = []

    for seed in seeds:
        rng = random.Random(seed)
        stream = list(acq_pool[:6])
        rest = list(acq_pool)
        rng.shuffle(rest)
        stream.extend(rest[:12])
        rest2 = list(acq_pool)
        rng.shuffle(rest2)
        stream.extend(rest2[:12])
        stream_data = [(nm, vn, _make_demos(fn, vn, rng, 4), _make_demos(fn, vn, rng, 3), dp) for nm, vn, fn, dp in stream]
        frozen_data = [(cat, nm, vn, _make_demos(fn, vn, rng, 4), _make_demos(fn, vn, rng, 3)) for cat, nm, vn, fn in frozen_suite]
        mc_demos = _make_demos(marginal_challenge[2], marginal_challenge[1], rng, 4)
        mc_vdemos = _make_demos(marginal_challenge[2], marginal_challenge[1], rng, 3)

        libs = {c: CognitiveTokenLibrary() for c in conditions}
        strats = {"E_selective_learned": ContextualStrategyStore()}
        acq_ok = {c: 0 for c in conditions}
        acq_prims = {c: 0 for c in conditions}
        acq_time = {c: 0.0 for c in conditions}

        ck_rows: dict[str, Any] = {}
        ep_idx = 0
        for ckpt in checkpoints:
            while ep_idx < ckpt:
                nm, vn, demos, vdemos, depth = stream_data[ep_idx]
                for c in conditions:
                    tlib = None if c in ("A_fresh", "B_isolated") else libs[c]
                    mode = (
                        "primitive_only" if c in ("A_fresh", "B_isolated")
                        else "unrestricted" if c == "C_unrestricted"
                        else "adaptive_selective" if c == "D_selective"
                        else "learned_guided"
                    )
                    strat = strats.get(c)
                    r = synthesize_selective(
                        demos, var_names=vn, token_lib=tlib, strategy=strat,
                        mode=mode, max_depth=depth, max_candidates=250,
                    )
                    acq_prims[c] += r.prim_executions
                    acq_time[c] += r.total_time_ms / 1000.0
                    ok_val = False
                    if r.expr is not None:
                        target_lib = libs[c] if c != "A_fresh" else CognitiveTokenLibrary()
                        st = validate_and_register_token(target_lib, f"tok:e{ep_idx}_{nm}", _to_scoped(r.expr), vn, vdemos, provenance="acq_stream")
                        if st == "promoted_validated":
                            ok_val = True
                            acq_ok[c] += 1
                    if strat is not None:
                        strat.record_outcome(r.problem_descriptor.context_tag, r.active_tokens[:6], r.used_tokens, ok_val, r.expr)
                ep_idx += 1

            # Evaluate at medium budget (250) + marginal acquisition challenge
            c_res = {}
            for c in conditions:
                tlib = None if c == "A_fresh" else libs[c]
                mode = (
                    "primitive_only" if c == "A_fresh"
                    else "unrestricted" if c == "C_unrestricted"
                    else "adaptive_selective" if c in ("B_isolated", "D_selective")
                    else "learned_guided"
                )
                strat = strats.get(c)
                descs, _ = build_descriptor_index(tlib) if tlib is not None else ({}, 0.0)
                solved = cands = prims = calls = rcalls = tok_used = 0
                for cat, fnm, vn, demos, vdemos in frozen_data:
                    r = synthesize_selective(demos, var_names=vn, token_lib=tlib, descriptors=descs, strategy=strat, mode=mode, max_depth=2, max_candidates=250)
                    cands += r.candidates_evaluated
                    prims += r.prim_executions
                    calls += r.call_executions
                    rcalls += r.recursive_call_executions
                    if r.expr is not None and all(eval_math_expr(r.expr, ve, tlib) == Fraction(vy) for ve, vy in vdemos):
                        solved += 1
                        if r.used_tokens:
                            tok_used += 1
                # Marginal acquisition challenge (forked read-only probe)
                mc_r = synthesize_selective(mc_demos, var_names=marginal_challenge[1], token_lib=tlib, descriptors=descs, strategy=strat, mode=mode, max_depth=2, max_candidates=250)
                mc_ok = mc_r.expr is not None and all(eval_math_expr(mc_r.expr, ve, tlib) == Fraction(vy) for ve, vy in mc_vdemos)
                c_res[c] = {
                    "validated_acquisitions": acq_ok[c],
                    "acq_time_sec": round(acq_time[c], 4),
                    "acq_prim_execs": acq_prims[c],
                    "acq_per_sec": round(acq_ok[c] / max(acq_time[c], 1e-6), 2),
                    "frozen_solved": solved,
                    "frozen_total": len(frozen_data),
                    "frozen_accuracy": round(solved / len(frozen_data), 4),
                    "frozen_candidates": cands,
                    "frozen_prim_execs": prims,
                    "frozen_call_execs": calls,
                    "frozen_recursive_calls": rcalls,
                    "frozen_solved_using_tokens": tok_used,
                    "marginal_acq_solved": mc_ok,
                    "marginal_acq_cands": mc_r.candidates_evaluated,
                }
            ck_rows[str(ckpt)] = c_res

        # Multi-budget sweep at checkpoint 30 (low/med/high)
        budget_sweep: dict[str, Any] = {}
        for blabel, bval in budgets.items():
            budget_sweep[blabel] = {}
            for c in ("A_fresh", "C_unrestricted", "D_selective"):
                tlib = None if c == "A_fresh" else libs[c]
                mode = "primitive_only" if c == "A_fresh" else ("unrestricted" if c == "C_unrestricted" else "adaptive_selective")
                descs, _ = build_descriptor_index(tlib) if tlib is not None else ({}, 0.0)
                sv = cd = 0
                for _, _, vn, demos, vdemos in frozen_data:
                    r = synthesize_selective(demos, var_names=vn, token_lib=tlib, descriptors=descs, mode=mode, max_depth=2, max_candidates=bval)
                    cd += r.candidates_evaluated
                    if r.expr is not None and all(eval_math_expr(r.expr, ve, tlib) == Fraction(vy) for ve, vy in vdemos):
                        sv += 1
                budget_sweep[blabel][c] = {"solved": sv, "accuracy": round(sv / len(frozen_data), 4), "candidates": cd}

        per_seed.append({"seed": seed, "checkpoints": ck_rows, "budget_sweep_at_30": budget_sweep})

    # Mean summary across 3 seeds
    summary_means: dict[str, Any] = {}
    for ckpt in checkpoints:
        sk = str(ckpt)
        summary_means[sk] = {}
        for c in conditions:
            summary_means[sk][c] = {
                "mean_validated_acq": round(statistics.mean(r["checkpoints"][sk][c]["validated_acquisitions"] for r in per_seed), 2),
                "mean_frozen_acc": round(statistics.mean(r["checkpoints"][sk][c]["frozen_accuracy"] for r in per_seed), 4),
                "mean_frozen_cands": round(statistics.mean(r["checkpoints"][sk][c]["frozen_candidates"] for r in per_seed), 1),
                "mean_frozen_prim_execs": round(statistics.mean(r["checkpoints"][sk][c]["frozen_prim_execs"] for r in per_seed), 1),
                "mean_frozen_call_execs": round(statistics.mean(r["checkpoints"][sk][c]["frozen_call_execs"] for r in per_seed), 1),
                "mean_frozen_used_tokens": round(statistics.mean(r["checkpoints"][sk][c]["frozen_solved_using_tokens"] for r in per_seed), 2),
                "mean_acq_per_sec": round(statistics.mean(r["checkpoints"][sk][c]["acq_per_sec"] for r in per_seed), 1),
                "marginal_acq_rate": round(statistics.mean(1.0 if r["checkpoints"][sk][c]["marginal_acq_solved"] else 0.0 for r in per_seed), 4),
                "mean_marginal_acq_cands": round(statistics.mean(r["checkpoints"][sk][c]["marginal_acq_cands"] for r in per_seed), 1),
            }

    d30 = summary_means["30"]["D_selective"]
    c30 = summary_means["30"]["C_unrestricted"]
    a30 = summary_means["30"]["A_fresh"]
    sel_beats_unres = (d30["mean_frozen_acc"] > c30["mean_frozen_acc"]) or (
        d30["mean_frozen_acc"] == c30["mean_frozen_acc"] and d30["mean_frozen_cands"] < c30["mean_frozen_cands"]
    )
    sel_beats_fresh = (d30["mean_frozen_acc"] > a30["mean_frozen_acc"]) or (
        d30["mean_frozen_acc"] == a30["mean_frozen_acc"] and d30["mean_frozen_cands"] < a30["mean_frozen_cands"]
    )

    tourn_v2 = {
        "gate": "C_cumulative_learning_tournament_v2",
        "seeds": seeds,
        "checkpoints": checkpoints,
        "budgets": budgets,
        "per_seed": per_seed,
        "summary_means": summary_means,
        "d_selective_beats_c_unrestricted": sel_beats_unres,
        "d_selective_beats_a_fresh": sel_beats_fresh,
    }
    marginal_v7 = {
        "version": "v7",
        "checkpoint_30": summary_means["30"],
        "d_vs_c_delta_cands": round(d30["mean_frozen_cands"] - c30["mean_frozen_cands"], 1),
        "d_vs_a_delta_cands": round(d30["mean_frozen_cands"] - a30["mean_frozen_cands"], 1),
        "d_vs_c_delta_acc": round(d30["mean_frozen_acc"] - c30["mean_frozen_acc"], 4),
        "d_vs_a_delta_acc": round(d30["mean_frozen_acc"] - a30["mean_frozen_acc"], 4),
        "d_beats_c": sel_beats_unres,
        "d_beats_a": sel_beats_fresh,
    }

    # C7. Complexity Frontier V2 (L1–L5)
    lib_f = _build_activation_library()
    descs_f, _ = build_descriptor_index(lib_f)
    rng_f = random.Random(2799)
    levels = [
        ("L1_foundational", ("x",), lambda e: 2 * e["x"], 1),
        ("L2_two_op", ("x",), lambda e: 2 * e["x"] + 2, 2),
        ("L3_multivar", ("x", "y"), lambda e: 2 * e["x"] + e["y"], 2),
        ("L4_acquired_comp", ("x", "y"), lambda e: Fraction(2 * e["x"], e["y"]), 2),
        ("L5_deep_comp", ("x",), lambda e: 2 * ((e["x"] + 2) * (e["x"] + 2)), 3),
    ]
    frontier_rows = []
    for lname, vn, fn, md in levels:
        demos = _make_demos(fn, vn, rng_f, 4)
        vdemos = _make_demos(fn, vn, rng_f, 3)
        rf = synthesize_selective(demos, var_names=vn, mode="primitive_only", max_depth=md, max_candidates=250)
        rs = synthesize_selective(demos, var_names=vn, token_lib=lib_f, descriptors=descs_f, mode="adaptive_selective", max_depth=md, max_candidates=250)
        f_ok = rf.expr is not None and all(eval_math_expr(rf.expr, ve, None) == Fraction(vy) for ve, vy in vdemos)
        s_ok = rs.expr is not None and all(eval_math_expr(rs.expr, ve, lib_f) == Fraction(vy) for ve, vy in vdemos)
        frontier_rows.append({
            "level": lname,
            "fresh_solved": f_ok, "fresh_cands": rf.candidates_evaluated,
            "selective_solved": s_ok, "selective_cands": rs.candidates_evaluated,
            "selective_used_tokens": rs.used_tokens,
        })
    frontier = {"benchmark": "complexity_frontier_v2", "budget": 250, "levels": frontier_rows}
    return tourn_v2, marginal_v7, frontier


# ---------------------------------------------------------------------------
# D4. Relevant-Looking Interference V2 (Equal/Lower Cost Distractors!)
# ---------------------------------------------------------------------------

def run_relevant_interference_v2() -> dict[str, Any]:
    eng = MultiDomainKnowledgeEngine()
    eng.add_entity("SYS_1", {
        "voltage": ExactQty(Fraction(12), "V"),
        "current": ExactQty(Fraction(5), "A"),
        "mode": ExactQty("active", "cat"),
    })
    # True principle (cost=5, HIGHER than distractors!)
    eng.register_principle(PrincipleSpec(
        "pr:power_true", "elec", "power", "W",
        (PrincipleInput("voltage", "V"), PrincipleInput("current", "A"), PrincipleInput("mode", "cat")),
        conditions=(("mode", "==active"),),
        expr=ExprNode("MUL", (ExprNode("VAR", ("voltage",)), ExprNode("VAR", ("current",)))),
        cost=5,
    ))
    # Competing distractors with EQUAL or LOWER costs (cost 1..5), plausible inapplicable conditions
    for i in range(25):
        eng.register_principle(PrincipleSpec(
            f"pr:power_dist_inapp_{i}", "elec_alt", "power", "W",
            (PrincipleInput("voltage", "V"), PrincipleInput("current", "A"), PrincipleInput("mode", "cat")),
            conditions=(("mode", "==standby"),),
            expr=ExprNode("CONST", (999 + i,)),
            cost=1 + (i % 5),
        ))
    t0 = time.perf_counter()
    qr = eng.query("SYS_1", "power")
    ms = (time.perf_counter() - t0) * 1000.0

    # Disagreement audit across cost tiers (cost != truth!)
    eng.register_principle(PrincipleSpec(
        "pr:power_conflict_cheap", "elec_bad", "power", "W",
        (PrincipleInput("voltage", "V"), PrincipleInput("current", "A")),
        expr=ExprNode("ADD", (ExprNode("VAR", ("voltage",)), ExprNode("VAR", ("current",)))),
        cost=0,
    ))
    strict = eng.query_strict_contradictions("SYS_1", "power")
    return {
        "benchmark": "relevant_interference_v2",
        "true_principle_cost": 5,
        "distractor_count": 25,
        "distractor_costs": "1..5 (equal or lower than true principle)",
        "normal_query_status": qr.status,
        "normal_query_value": str(qr.value.value) if qr.value else None,
        "normal_query_examined": qr.principles_examined,
        "normal_query_ms": round(ms, 4),
        "strict_contradiction_detected": strict["contradicted"],
        "strict_distinct_values": strict["distinct_values"],
        "strict_applicable_count": strict["applicable_count"],
        "strict_rejected_count": strict["rejected_count"],
        "passed": qr.status == "derived" and qr.value is not None and qr.value.value == Fraction(60) and strict["contradicted"],
    }


# ---------------------------------------------------------------------------
# Section 5. Acquired Intelligence Scaling (0, 10, 30, 100 capabilities)
# ---------------------------------------------------------------------------

def run_acquired_intelligence_scaling() -> dict[str, Any]:
    rng = random.Random(2755)
    demos = _make_demos(lambda e: 2 * (e["x"] + 2), ("x",), rng, 4)
    vdemos = _make_demos(lambda e: 2 * (e["x"] + 2), ("x",), rng, 3)
    rows = []
    for n_extra in (0, 10, 30, 100):
        lib = CognitiveTokenLibrary()
        if n_extra > 0:
            lib.register(CognitiveToken("tok:dbl", ExprNode("MUL", (ParamVar("x", "number"), 2)), ("x",), provenance="math", dependencies=("prim:math.mul",)))
            lib.register(CognitiveToken("tok:plus2", ExprNode("ADD", (ParamVar("x", "number"), 2)), ("x",), provenance="math", dependencies=("prim:math.add",)))
            for i in range(max(0, n_extra - 2)):
                lib.register(CognitiveToken(f"tok:syn_{i}", ExprNode("ADD", (ParamVar("x", "number"), i + 3)), ("x",), provenance="synthetic_distractor", dependencies=("prim:math.add",)))
        descs, dms = build_descriptor_index(lib)
        ru = synthesize_selective(demos, var_names=("x",), token_lib=lib, descriptors=descs, mode="unrestricted", max_depth=2, max_candidates=250)
        rs = synthesize_selective(demos, var_names=("x",), token_lib=lib, descriptors=descs, mode="adaptive_selective", max_depth=2, max_candidates=250)
        with tempfile.TemporaryDirectory() as td:
            jbytes = lib.save_json(Path(td) / "lib.json")
        rows.append({
            "library_size": len(lib.tokens),
            "descriptor_build_ms": round(dms, 4),
            "serialized_bytes": jbytes,
            "unrestricted_solved": ru.expr is not None,
            "unrestricted_cands": ru.candidates_evaluated,
            "unrestricted_time_ms": ru.total_time_ms,
            "selective_solved": rs.expr is not None,
            "selective_cands": rs.candidates_evaluated,
            "selective_time_ms": rs.total_time_ms,
            "selective_rank_ms": rs.rank_time_ms,
        })
    return {"benchmark": "acquired_intelligence_scaling", "rows": rows}


# ---------------------------------------------------------------------------
# D1–D5. Grounded Intelligence Expansion (Thermal/Material Package + Multi-Entity)
# ---------------------------------------------------------------------------

def run_grounded_expansion() -> dict[str, Any]:
    hash_before = _sha256(ENGINE_PATH)
    eng = MultiDomainKnowledgeEngine()

    # 1. Independently acquire heat-conduction law: heat_rate = conductance * delta_t
    sp_hr, st_hr, nc_hr = eng.teach_relationship(
        [({"conductance": 4, "delta_t": 10}, 40), ({"conductance": 3, "delta_t": 20}, 60)],
        [({"conductance": 5, "delta_t": 30}, 150)],
        domain="thermal_materials",
        var_names=("conductance", "delta_t"),
        input_units=("W/K", "K"),
        output_name="heat_rate",
        output_unit="W",
        token_id="tok:heat_rate",
        principle_id="pr:heat_rate",
        conditions=(("is_conductive", "==true"), ("delta_t", ">0")),
        use_library=True,
    )
    # Add qualitative guard input `is_conductive` directly to the acquired PrincipleSpec!
    if sp_hr is not None:
        sp_hr.inputs = sp_hr.inputs + (PrincipleInput("is_conductive", "bool"),)

    # 2. Save declarative thermal/material package & reload into a fresh engine!
    eng.add_entity("COPPER_BAR", {
        "conductance": ExactQty(Fraction(5), "W/K"),
        "delta_t": ExactQty(Fraction(30), "K"),
        "is_conductive": ExactQty(True, "bool"),
        "intact": ExactQty(True, "bool"),
    })
    eng.add_entity("FOAM_PAD", {
        "conductance": ExactQty(Fraction(1, 2), "W/K"),
        "delta_t": ExactQty(Fraction(30), "K"),
        "is_conductive": ExactQty(False, "bool"),
        "intact": ExactQty(True, "bool"),
    })
    eng.add_entity("UNKNOWN_SEAL", {
        "conductance": ExactQty(Fraction(2), "W/K"),
        "delta_t": ExactQty(Fraction(10), "K"),
        "is_conductive": ExactQty(True, "bool"),
        "intact": ExactQty(False, "bool", status="unknown"),
    })
    eng.add_entity("THERMAL_ASM_OK", {})
    eng.add_relation("THERMAL_ASM_OK", "has_part", "COPPER_BAR")
    eng.add_relation("THERMAL_ASM_OK", "has_part", "FOAM_PAD")

    eng.add_entity("THERMAL_ASM_UNK", {})
    eng.add_relation("THERMAL_ASM_UNK", "has_part", "COPPER_BAR")
    eng.add_relation("THERMAL_ASM_UNK", "has_part", "UNKNOWN_SEAL")

    with tempfile.TemporaryDirectory() as td:
        pkg_path = Path(td) / "thermal_materials.json"
        pkg_bytes = eng.save_package(pkg_path)
        reloaded = MultiDomainKnowledgeEngine.load_package(pkg_path)
        r_cu = reloaded.query("COPPER_BAR", "heat_rate")
        r_foam = reloaded.query("FOAM_PAD", "heat_rate")
        # Multi-entity reasoning: count, sum, all_eq (complete vs incomplete!), any_eq
        agg_count = reloaded.query_related_agg("THERMAL_ASM_OK", "has_part", "intact", "count")
        agg_sum = reloaded.query_related_agg("THERMAL_ASM_OK", "has_part", "conductance", "sum", unit="W/K")
        agg_all_ok = reloaded.query_related_agg("THERMAL_ASM_OK", "has_part", "intact", "all_eq", expected=True)
        agg_all_unk = reloaded.query_related_agg("THERMAL_ASM_UNK", "has_part", "intact", "all_eq", expected=True)
        agg_any_cond = reloaded.query_related_agg("THERMAL_ASM_OK", "has_part", "is_conductive", "any_eq", expected=True)

    hash_after = _sha256(ENGINE_PATH)
    checks = {
        "engine_hash_unchanged": hash_before == hash_after,
        "heat_law_acquired": st_hr == "promoted_validated",
        "copper_derived_exact_150W_via_call": r_cu.status == "derived" and r_cu.value is not None and r_cu.value.value == Fraction(150) and "tok:heat_rate" in r_cu.tokens_called,
        "foam_blocked_by_qual_condition": r_foam.status == "inapplicable",
        "multi_entity_count_2": agg_count["value"] == 2,
        "multi_entity_sum_exact": agg_sum["value"] == "11/2",
        "multi_entity_all_intact_true": agg_all_ok["status"] == "derived" and agg_all_ok["value"] is True,
        "multi_entity_unknown_distinct_from_false": agg_all_unk["status"] == "unknown" and agg_all_unk["value"] is None,
        "multi_entity_any_conductive_true": agg_any_cond["status"] == "derived" and agg_any_cond["value"] is True,
    }
    return {
        "gate": "D_grounded_intelligence_expansion",
        "package_domain": "thermal_materials",
        "package_bytes": pkg_bytes,
        "engine_sha256_unchanged": hash_before == hash_after,
        "checks": checks,
        "passed": all(checks.values()),
        "samples": {
            "copper_heat_rate": {"status": r_cu.status, "value": str(r_cu.value.value) if r_cu.value else None, "tokens_called": r_cu.tokens_called},
            "foam_heat_rate": {"status": r_foam.status, "reason": r_foam.failed_condition},
            "multi_entity": {"count": agg_count, "sum": agg_sum, "all_ok": agg_all_ok, "all_unk": agg_all_unk, "any_cond": agg_any_cond},
        },
    }


def main() -> None:
    print("Running Cycle 26 reproduction (C1)...")
    c26_tourn, _ = run_c26_tournament()
    _write_json("concept_cycle26_reproduction.json", c26_tourn)

    print("Running Capability Consolidation (A7)...")
    consol = run_consolidation_exp()
    _write_json("concept_cognitive_consolidation.json", consol)

    print("Running Selective Activation Tournament (A9)...")
    act_tourn = run_selective_activation_tournament()
    _write_json("concept_selective_activation_tournament.json", act_tourn)

    print("Running Cognitive Strategy Learning (B6)...")
    strat_exp = run_strategy_learning_exp()
    _write_json("concept_cognitive_strategy_learning.json", strat_exp)

    print("Running Cumulative Learning Tournament V2 (C2-C8)...")
    tourn_v2, marg_v7, frontier_v2 = run_cumulative_tournament_v2()
    _write_json("concept_cumulative_learning_tournament_v2.json", tourn_v2)
    _write_json("concept_marginal_learning_productivity_v7.json", marg_v7)
    _write_json("concept_complexity_frontier_v2.json", frontier_v2)

    print("Running Relevant-Looking Interference V2 (D4)...")
    interf_v2 = run_relevant_interference_v2()
    _write_json("concept_relevant_interference_v2.json", interf_v2)

    print("Running Acquired Intelligence Scaling (Sec 5)...")
    scaling = run_acquired_intelligence_scaling()
    _write_json("concept_acquired_intelligence_scaling.json", scaling)

    print("Running Grounded Intelligence Expansion (D1-D5)...")
    grounded = run_grounded_expansion()
    _write_json("concept_grounded_intelligence_expansion.json", grounded)

    master = {
        "cycle": 27,
        "title": "Selective Cognitive Activation & Learning Productivity",
        "c26_reproduced_c_acq": c26_tourn["summary_means"]["30"]["C_assisted"]["mean_validated_acquisitions"],
        "gate_a_selective_activation": {
            "passed": act_tourn["selective_beats_unrestricted_cands"] and act_tourn["selective_beats_or_ties_unrestricted_acc"],
            "unrestricted": act_tourn["modes"]["unrestricted"],
            "adaptive_selective": act_tourn["modes"]["adaptive_selective"],
        },
        "gate_b_strategy_learning": {
            "learned_beats_fixed": strat_exp["learned_beats_fixed"],
            "learned_beats_deterministic": strat_exp["learned_beats_deterministic"],
        },
        "gate_c_cumulative_v2": {
            "d_selective_beats_c_unrestricted": tourn_v2["d_selective_beats_c_unrestricted"],
            "d_selective_beats_a_fresh": tourn_v2["d_selective_beats_a_fresh"],
            "summary_30": tourn_v2["summary_means"]["30"],
        },
        "gate_d_grounded_expansion": {"passed": grounded["passed"], "interference_v2_passed": interf_v2["passed"]},
        "consolidation_passed": consol["passed"],
    }
    _write_json("concept_autoresearch_cycle27.json", master)

    print("\n=== Cycle 27 Summary ===")
    print(f"Consolidation (A7):    passed={consol['passed']} ({consol['original_count']}->{consol['canonical_count']}, roles_kept={len(consol['preserved_semantic_roles'])})")
    print(f"Activation (A9):       unrest={act_tourn['modes']['unrestricted']['candidates']} cands ({act_tourn['modes']['unrestricted']['solve_rate']:.2f}) | sel={act_tourn['modes']['adaptive_selective']['candidates']} cands ({act_tourn['modes']['adaptive_selective']['solve_rate']:.2f}) | prim={act_tourn['modes']['primitive_only']['candidates']} cands ({act_tourn['modes']['primitive_only']['solve_rate']:.2f})")
    print(f"Strategy (B6):         beats_fixed={strat_exp['learned_beats_fixed']} | beats_det={strat_exp['learned_beats_deterministic']} | {strat_exp['comparison']}")
    print("Cumulative V2 @ 30:")
    for c, st in tourn_v2["summary_means"]["30"].items():
        print(f"  {c:20s}: acc={st['mean_frozen_acc']:.4f} | cands={st['mean_frozen_cands']:.1f} | prims={st['mean_frozen_prim_execs']:.1f} | acq={st['mean_validated_acq']:.2f} | mc={st['marginal_acq_rate']:.2f}")
    print(f"Interference V2 (D4):  passed={interf_v2['passed']} | contradicted={interf_v2['strict_contradiction_detected']}")
    print(f"Grounded (D1-D5):      passed={grounded['passed']}")


if __name__ == "__main__":
    main()
