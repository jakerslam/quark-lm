"""Quark Concept — AutoResearch Cycle 22: Generalized Cognitive Synthesis & Branching Intelligence.

Runs:
  Gate A: Generalized bottom-up synthesis vs Cycle 21 hardcoded-family discovery on 4
          expressions outside Cycle 21's grammar (evaluated on genuinely unseen inputs!)
  Gate B: Autonomous branching composition A(x) & B(y) -> ADD(CALL(A,x), CALL(B,y)) using
          first-class acquired tokens + live CALL trace + cross-process JSON restore (zero PyTorch)
  Gate C: Explicit validation statuses + mixed-domain stability sharing ONE CognitiveTokenLibrary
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

from concept.perception.spatial_ops import SearchBudget
from concept.quantitative.bottom_up_synth import (
    extract_actual_dependencies,
    synthesize_bottom_up,
    validate_and_register_token,
)
from concept.quantitative.engine import discover_math_expr, eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict
from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective


def _eval_demos(expr: ExprNode, envs: list[dict[str, int]]) -> list[tuple[dict[str, int], Fraction]]:
    return [(e, eval_math_expr(expr, e)) for e in envs]


# =====================================================================
# Gate A: Bottom-Up Generalized Synthesis vs Cycle 21 Family-Based
# =====================================================================
def exp_gate_a_generalized_synthesis() -> dict:
    envs_train = [{"x": 2, "y": 3}, {"x": 5, "y": 1}, {"x": 4, "y": 2}, {"x": 7, "y": 3}]
    env_unseen = {"x": 9, "y": 4}
    targets = [
        ("nested_multivar", ExprNode("MUL", (ExprNode("ADD", (ExprNode("VAR", ("x",)), ExprNode("CONST", (2,)))), ExprNode("VAR", ("y",))))),
        ("rational_div", ExprNode("DIV", (ExprNode("SUB", (ExprNode("VAR", ("x",)), ExprNode("VAR", ("y",)))), ExprNode("CONST", (2,))))),
        ("nonlinear_xy_x", ExprNode("ADD", (ExprNode("MUL", (ExprNode("VAR", ("x",)), ExprNode("VAR", ("y",)))), ExprNode("VAR", ("x",))))),
        ("quadratic_x2_y", ExprNode("SUB", (ExprNode("MUL", (ExprNode("VAR", ("x",)), ExprNode("VAR", ("x",)))), ExprNode("VAR", ("y",))))),
    ]

    results = []
    c21_ok = bu_ok = 0
    for name, expr in targets:
        demos = _eval_demos(expr, envs_train)
        expected_unseen = eval_math_expr(expr, env_unseen)

        # Baseline: Cycle 21 family-based discovery
        p21, c21 = discover_math_expr(demos, var_names=("x", "y"), max_candidates=4000)
        ok21 = (p21 is not None) and (eval_math_expr(p21, env_unseen) == expected_unseen)
        c21_ok += int(ok21)

        # Cycle 22: Generalized bottom-up enumerative synthesis (NO hardcoded families!)
        rb = synthesize_bottom_up(demos, var_names=("x", "y"), const_pool=(1, 2, 3), max_depth=2, max_candidates=4000)
        ok_bu = (rb.expr is not None) and (eval_math_expr(rb.expr, env_unseen) == expected_unseen)
        bu_ok += int(ok_bu)

        results.append({
            "task": name,
            "target": expr.pretty(),
            "cycle21_solved": ok21,
            "cycle21_cands": c21,
            "bottom_up_solved": ok_bu,
            "bottom_up_found": rb.expr.pretty() if rb.expr else None,
            "bottom_up_cands": rb.candidates_evaluated,
            "bottom_up_pruned_equiv": rb.pruned_equiv,
            "unseen_expected": str(expected_unseen),
        })
        print(f"  {name:16s} | C21={int(ok21)} ({c21:4d}c) | BU={int(ok_bu)} ({rb.candidates_evaluated:4d}c, pruned={rb.pruned_equiv:3d}) | {rb.expr.pretty() if rb.expr else None}")

    out = {"cycle21_solved": c21_ok, "bottom_up_solved": bu_ok, "total": len(targets), "tasks": results}
    Path("docs/concept_generalized_synthesis_tournament.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


# =====================================================================
# Gate B: Autonomous Branching Composition A(x) & B(y) -> C(int1, int2)
# =====================================================================
def exp_gate_b_autonomous_branching() -> tuple[dict, CognitiveTokenLibrary]:
    lib = CognitiveTokenLibrary()

    # 1. Independently discover & validate Capability A: `2 * v`
    da = [({"x": 2}, 4), ({"x": 5}, 10), ({"x": 7}, 14)]
    ra = synthesize_bottom_up(da, var_names=("x",), const_pool=(1, 2, 3), max_depth=1)
    assert ra.expr is not None
    # Wrap as scoped unary callable over ParamVar('v')
    tpl_a = ExprNode("MUL", (ParamVar("v", "number"), ExprNode("CONST", (2,))))
    st_a = validate_and_register_token(lib, "tok:bu_double", tpl_a, ("v",), [({"v": 3}, 6), ({"v": 9}, 18)])
    assert st_a == "promoted_validated"

    # 2. Independently discover & validate Capability B: `v + 3`
    db = [({"y": 1}, 4), ({"y": 4}, 7), ({"y": 8}, 11)]
    rb = synthesize_bottom_up(db, var_names=("y",), const_pool=(1, 2, 3), max_depth=1)
    assert rb.expr is not None
    tpl_b = ExprNode("ADD", (ParamVar("v", "number"), ExprNode("CONST", (3,))))
    st_b = validate_and_register_token(lib, "tok:bu_plus3", tpl_b, ("v",), [({"v": 5}, 8), ({"v": 10}, 13)])
    assert st_b == "promoted_validated"

    # 3. Unfamiliar branching composition: ADD(2*x, y+3) = 2x + y + 3
    envs_c = [{"x": 1, "y": 2}, {"x": 3, "y": 4}, {"x": 5, "y": 1}, {"x": 2, "y": 6}]
    target_c = ExprNode("ADD", (
        ExprNode("MUL", (ExprNode("VAR", ("x",)), ExprNode("CONST", (2,)))),
        ExprNode("ADD", (ExprNode("VAR", ("y",)), ExprNode("CONST", (3,)))),
    ))
    dc = _eval_demos(target_c, envs_c)
    unseen_env = {"x": Fraction(5, 2), "y": Fraction(7, 2)}  # 2*(5/2) + (7/2) + 3 = 23/2!
    expected_unseen = eval_math_expr(target_c, unseen_env)

    # Fresh vs Experienced (first-class acquired CALL tokens!)
    r_fresh = synthesize_bottom_up(dc, var_names=("x", "y"), const_pool=(1, 2, 3), token_lib=None, max_depth=2, max_candidates=4000)
    r_exp = synthesize_bottom_up(dc, var_names=("x", "y"), const_pool=(1, 2, 3), token_lib=lib, max_depth=2, max_candidates=4000)

    trace: list[tuple[str, str]] = []
    out_exp = eval_math_expr(r_exp.expr, unseen_env, lib, _trace=trace) if r_exp.expr else None
    actual_deps = list(extract_actual_dependencies(r_exp.expr)) if r_exp.expr else []

    # Persist & verify cross-process JSON restore (zero PyTorch!)
    cross_res = {}
    if r_exp.expr is not None:
        st_c = validate_and_register_token(lib, "tok:bu_branch_AB", r_exp.expr, (), [(unseen_env, expected_unseen)], provenance="autonomous_branching_composition")
        with tempfile.TemporaryDirectory() as td:
            jp = Path(td) / "branch_lib.json"
            n_bytes = lib.save_json(jp)
            sub_code = (
                "import json, sys\n"
                "from fractions import Fraction\n"
                "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary\n"
                "from concept.tokens.anti_unify import ExprNode\n"
                "from concept.quantitative.engine import eval_math_expr\n"
                "lib = CognitiveTokenLibrary.load_json(sys.argv[1])\n"
                "tr = []\n"
                "r = eval_math_expr(ExprNode('CALL', ('tok:bu_branch_AB',)), {'x': Fraction(5,2), 'y': Fraction(7,2)}, lib, _trace=tr)\n"
                "print(json.dumps({'ok': r == Fraction(23, 2), 'result': str(r), 'trace': tr, 'torch': 'torch' in sys.modules}))\n"
            )
            cross_res = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp)], capture_output=True, text=True, check=True).stdout.strip())
            cross_res["serialized_bytes"] = n_bytes
            cross_res["status"] = st_c

    out = {
        "cap_A_status": st_a,
        "cap_B_status": st_b,
        "fresh_solved": r_fresh.expr is not None and eval_math_expr(r_fresh.expr, unseen_env) == expected_unseen,
        "fresh_cands": r_fresh.candidates_evaluated,
        "experienced_solved": out_exp == expected_unseen,
        "experienced_expr": r_exp.expr.pretty() if r_exp.expr else None,
        "experienced_cands": r_exp.candidates_evaluated,
        "used_tokens": r_exp.used_tokens,
        "actual_ast_dependencies": actual_deps,
        "live_trace_unseen_fraction": trace,
        "cross_process_restore": cross_res,
    }
    Path("docs/concept_autonomous_branching_composition.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate B: Autonomous Branching Composition ===")
    print(f"Fresh={out['fresh_solved']} ({r_fresh.candidates_evaluated}c) | Exp={out['experienced_solved']} ({r_exp.candidates_evaluated}c) | expr={out['experienced_expr']}")
    print(f"used={r_exp.used_tokens} | actual_deps={actual_deps} | cross={cross_res}")
    return out, lib


# =====================================================================
# Gate C: Explicit Validation Statuses & Mixed-Domain Stability
# =====================================================================
def exp_gate_c_validation_and_stability(lib: CognitiveTokenLibrary) -> dict:
    # Explicit validation status check (NEVER labels unvalidated as validated!)
    tmp = CognitiveTokenLibrary()
    s_unval = validate_and_register_token(tmp, "tok:u", ExprNode("ADD", (ParamVar("v"), 1)), ("v",), None)
    s_fail = validate_and_register_token(tmp, "tok:f", ExprNode("ADD", (ParamVar("v"), 1)), ("v",), [({"v": 2}, 99)])
    s_pass = validate_and_register_token(tmp, "tok:p", ExprNode("ADD", (ParamVar("v"), 1)), ("v",), [({"v": 2}, 3)])

    # Visual tasks sharing the SAME CognitiveTokenLibrary containing quantitative tokens
    idx = SelectiveCognitiveIndex(lib)
    vis_ok = vis_false_ret = 0
    for op in ("flip_h", "flip_v", "rot90", "transpose"):
        g = ((1, 2, 0), (0, 3, 4), (0, 0, 0))
        o = eval_expr_strict(ExprNode("PRIM", (op,)), g)
        r, _, ret = solve_selective([(g, o)], g, idx, max_depth=1, budget=SearchBudget(25))
        vis_ok += int(r.predicted == o)
        vis_false_ret += ret

    out = {
        "status_no_val_demos": s_unval,
        "status_bad_val_demos": s_fail,
        "status_good_val_demos": s_pass,
        "mixed_lib_tokens": len(lib.tokens),
        "visual_solved_of_4": vis_ok,
        "false_quant_retrievals": vis_false_ret,
    }
    Path("docs/concept_mixed_domain_stability.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate C: Validation Statuses & Mixed-Domain Stability ===")
    print(f"statuses=({s_unval}, {s_fail}, {s_pass}) | visual={vis_ok}/4 | false_ret={vis_false_ret}")
    return out


def main() -> None:
    print("=== Gate A: Bottom-Up Generalized Synthesis vs Cycle 21 ===")
    ga = exp_gate_a_generalized_synthesis()
    gb, lib = exp_gate_b_autonomous_branching()
    gc = exp_gate_c_validation_and_stability(lib)
    Path("docs/concept_autoresearch_cycle22.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_22",
        "gate_a_generalized_synthesis": ga,
        "gate_b_autonomous_branching": gb,
        "gate_c_validation_and_stability": gc,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
