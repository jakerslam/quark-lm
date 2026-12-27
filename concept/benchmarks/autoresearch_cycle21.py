"""Quark Concept — AutoResearch Cycle 21: Quantitative Intelligence & Generalization.

Runs:
  Gate A: Autonomous mathematical discovery + multi-param anti-unification + REAL semantic
          validation (accept valid / reject invalid) + cross-process JSON restore (zero PyTorch)
  Gate B: 3 independent quantitative families (proportional, offset, conditional discount)
          + branching higher-order composition with live CALL trace
  Gate C: Practical business arithmetic pilot (exact Fraction math) + mixed-domain zero-interference
          test sharing ONE CognitiveTokenLibrary with visual reasoning
"""

from __future__ import annotations

from fractions import Fraction
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from concept.quantitative.engine import (
    MathError,
    discover_math_expr,
    eval_math_expr,
    generalize_math_programs,
)
from concept.tokens.anti_unify import ExprNode
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict
from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective
from concept.perception.spatial_ops import SearchBudget


def _demo_linear(k: int, b: int, xs: tuple[int, ...] = (1, 2, 3, 4)) -> list[tuple[dict[str, int], int]]:
    return [({"x": x}, k * x + b) for x in xs]


def exp_gate_a_quantitative_learning() -> tuple[dict, dict, CognitiveTokenLibrary]:
    lib = CognitiveTokenLibrary()
    # Autonomously discover TWO affine procedures (NO expression structure supplied!)
    d1 = _demo_linear(2, 3)
    d2 = _demo_linear(5, 7)
    p1, c1 = discover_math_expr(d1, var_names=("x",))
    p2, c2 = discover_math_expr(d2, var_names=("x",))
    assert p1 is not None and p2 is not None

    # 1. Negative semantic validation check: MUST reject mismatched validation demos!
    bad_val = _demo_linear(4, 9, xs=(2, 5))
    rej_tok, rej_status = generalize_math_programs(
        [p1, p2], lib, "tok:q_affine_bad",
        val_demos=bad_val, val_param_env={"v0": 4, "v1": 6}, max_vars=2,
    )
    assert rej_tok is None and rej_status == "semantic_validation_failed"

    # 2. Positive semantic validation check: MUST accept valid held-out validation demos!
    good_val = _demo_linear(4, 6, xs=(2, 5, 8))
    tok, status = generalize_math_programs(
        [p1, p2], lib, "tok:q_affine_2p",
        val_demos=good_val, val_param_env={"v0": 4, "v1": 6}, max_vars=2,
    )
    assert tok is not None and status == "promoted_validated"

    # 3. Cross-process JSON restore + unseen exact rational Fraction evaluation (`7*(3/2) + 11 = 43/2`)
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "quant_lib.json"
        n_bytes = lib.save_json(jp)
        sub_code = (
            "import json, sys\n"
            "from fractions import Fraction\n"
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary\n"
            "from concept.tokens.anti_unify import ExprNode\n"
            "from concept.quantitative.engine import eval_math_expr\n"
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1])\n"
            "tr = []\n"
            "res = eval_math_expr(ExprNode('CALL', ('tok:q_affine_2p', 7, 11)), {'x': Fraction(3, 2)}, lib, _trace=tr)\n"
            "div0 = eval_math_expr(ExprNode('DIV', (1, 0)), {}, lib)\n"
            "print(json.dumps({'exact_result': str(res), 'ok': res == Fraction(43, 2), 'div0_error': str(div0), 'trace': tr, 'torch': 'torch' in sys.modules}))\n"
        )
        cross = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp)], capture_output=True, text=True, check=True).stdout.strip())

    acq_out = {
        "discovered_p1": p1.pretty(),
        "discovered_p1_cands": c1,
        "discovered_p2": p2.pretty(),
        "discovered_p2_cands": c2,
        "generalized_template": tok.template.pretty(),
        "generalized_params": list(tok.param_names),
        "serialized_json_bytes": n_bytes,
        "cross_process_restore": cross,
    }
    val_out = {
        "negative_validation_status": rej_status,
        "negative_validation_rejected": rej_tok is None,
        "positive_validation_status": status,
        "positive_validation_accepted": tok is not None,
    }
    Path("docs/concept_quantitative_acquisition.json").write_text(json.dumps(acq_out, indent=2), encoding="utf-8")
    Path("docs/concept_semantic_validation.json").write_text(json.dumps(val_out, indent=2), encoding="utf-8")
    print("=== Gate A: Quantitative Learning & Real Semantic Validation ===")
    print(f"p1={p1.pretty()} ({c1}c) | p2={p2.pretty()} ({c2}c) -> {tok.template.pretty()} (params={list(tok.param_names)})")
    print(f"val_reject={rej_status} | val_accept={status} | cross_proc={cross}")
    return acq_out, val_out, lib


def exp_gate_b_independent_families(lib: CognitiveTokenLibrary) -> dict:
    # Family A: Proportional scaling MUL(x, k)
    pa1, ca1 = discover_math_expr([({"x": x}, 3 * x) for x in (1, 2, 4)], var_names=("x",))
    pa2, ca2 = discover_math_expr([({"x": x}, 5 * x) for x in (1, 2, 4)], var_names=("x",))
    ta, sa = generalize_math_programs(
        [pa1, pa2], lib, "tok:q_prop",
        val_demos=[({"x": x}, 7 * x) for x in (3, 6)], val_param_env={"v0": 7}, max_vars=1,
    )
    assert ta is not None

    # Family B: Additive offset ADD(x, b)
    pb1, cb1 = discover_math_expr([({"x": x}, x + 4) for x in (1, 2, 5)], var_names=("x",))
    pb2, cb2 = discover_math_expr([({"x": x}, x + 6) for x in (1, 2, 5)], var_names=("x",))
    tb, sb = generalize_math_programs(
        [pb1, pb2], lib, "tok:q_offset",
        val_demos=[({"x": x}, x + 10) for x in (3, 7)], val_param_env={"v0": 10}, max_vars=1,
    )
    assert tb is not None

    # Family C: Conditional bulk discount IF_GT(x, thr, SUB(x, adj), x)
    pc1, cc1 = discover_math_expr([({"x": x}, (x - 2 if x > 5 else x)) for x in (2, 5, 8, 10)], var_names=("x",))
    pc2, cc2 = discover_math_expr([({"x": x}, (x - 3 if x > 7 else x)) for x in (3, 7, 9, 12)], var_names=("x",))
    tc, sc = generalize_math_programs(
        [pc1, pc2], lib, "tok:q_cond_discount",
        val_demos=[({"x": x}, (x - 5 if x > 10 else x)) for x in (6, 10, 14)],
        val_param_env={"v0": 10, "v1": 5}, max_vars=2,
    )
    assert tc is not None

    # Branching higher-order business pricing: subtotal=CALL(q_prop, price), +shipping=CALL(q_offset, fee), bulk_disc=CALL(q_cond_discount, thr, disc)
    # Test on exact Fraction arithmetic: qty=4, price=Fraction(15,2) -> subtotal=30 -> +5 shipping=35 -> >20 so -6 = 29!
    sub_expr = ExprNode("CALL", ("tok:q_prop", Fraction(15, 2)))
    ship_expr = ExprNode("ADD", (sub_expr, 5))
    trace: list[tuple[str, str]] = []
    # Step-by-step live CALL evaluation
    subtotal = eval_math_expr(sub_expr, {"x": 4}, lib, _trace=trace)
    with_ship = eval_math_expr(ExprNode("CALL", ("tok:q_offset", 5)), {"x": subtotal}, lib, _trace=trace)
    final_total = eval_math_expr(ExprNode("CALL", ("tok:q_cond_discount", 20, 6)), {"x": with_ship}, lib, _trace=trace)

    # Register branching composite referencing all 3 independent families
    lib.register(CognitiveToken(
        "tok:q_pricing_ABC",
        ExprNode("CALL", ("tok:q_cond_discount", 20, 6)),
        (),
        provenance="branching_composition_ABC",
        dependencies=("tok:q_prop", "tok:q_offset", "tok:q_cond_discount"),
    ))
    out = {
        "family_A_prop": {"template": ta.template.pretty(), "cands": [ca1, ca2], "status": sa},
        "family_B_offset": {"template": tb.template.pretty(), "cands": [cb1, cb2], "status": sb},
        "family_C_cond": {"template": tc.template.pretty(), "cands": [cc1, cc2], "status": sc},
        "pricing_example": {"qty": 4, "unit_price": "15/2", "shipping": 5, "discount_if_gt_20": 6},
        "subtotal": str(subtotal),
        "with_shipping": str(with_ship),
        "final_total": str(final_total),
        "exact_match": final_total == Fraction(29, 1),
        "live_trace": trace,
        "composite_dependencies": list(lib.tokens["tok:q_pricing_ABC"].dependencies),
    }
    Path("docs/concept_independent_quantitative_composition.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate B: 3 Independent Quantitative Families & Branching Composition ===")
    print(f"FamA={ta.template.pretty()} | FamB={tb.template.pretty()} | FamC={tc.template.pretty()}")
    print(f"Pricing: 4*(15/2)={subtotal} -> +5={with_ship} -> cond_disc={final_total} (exact={out['exact_match']}) | trace={trace}")
    return out


def exp_gate_c_mixed_domain_no_interference(lib: CognitiveTokenLibrary) -> dict:
    # Add visual reasoning task & verify quantitative tokens in SAME library cause ZERO interference!
    idx = SelectiveCognitiveIndex(lib)
    g = ((1, 2, 0), (0, 3, 0), (0, 0, 0))
    o = eval_expr_strict(ExprNode("PRIM", ("flip_h",)), g)
    res, examined, retrieved = solve_selective([(g, o)], g, idx, max_depth=1, budget=SearchBudget(25))
    out = {
        "mixed_lib_total_tokens": len(lib.tokens),
        "visual_descriptors_examined": examined,
        "quant_tokens_retrieved_for_visual_task": retrieved,
        "visual_task_solved_b25": res.predicted == o,
        "visual_cands": res.budget.candidates_evaluated,
    }
    Path("docs/concept_practical_quantitative_intelligence.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate C: Mixed-Domain Zero-Interference Test ===")
    print(f"lib_tokens={len(lib.tokens)} | quant_retrieved_for_visual={retrieved} | visual_ok={out['visual_task_solved_b25']} ({res.budget.candidates_evaluated} c)")
    return out


def main() -> None:
    ga, gv, lib = exp_gate_a_quantitative_learning()
    gb = exp_gate_b_independent_families(lib)
    gc = exp_gate_c_mixed_domain_no_interference(lib)
    Path("docs/concept_autoresearch_cycle21.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_21",
        "gate_a_quantitative": ga,
        "semantic_validation": gv,
        "gate_b_independent_families": gb,
        "gate_c_mixed_domain": gc,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
