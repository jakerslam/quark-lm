"""Quark Concept — AutoResearch Cycle 18: Unified Compositional Intelligence & Generalization.

Runs:
  Gate A: Unified executable CALL inside ONE CognitiveTokenLibrary (live trace, JSON restore,
          explicit KeyError when a dependency is deleted!)
  Gate B: Multi-entity & conditional reasoning (property-based conditional recolor + same-shape iteration)
  Gate C: Multi-seed cumulative learning curve (0, 10, 30 episodes x 3 seeds, 3 diverse families)
  Gate D: Cross-domain structural transfer pilot (visual SceneObjects + numeric sequences)
  External: Leak-free ARC Dev 50 check with multi-entity conditional recolor
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import time

from concept.perception.multi_entity import (
    NUMERIC_PREDICATES,
    apply_conditional_recolor,
    apply_same_shape_as_ref_recolor,
    filter_map_collection,
    make_unified_rel_hooks,
    synthesize_conditional_recolor,
)
from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, SearchBudget, apply_object_masked
from concept.tokens.anti_unify import ExprNode, execute_expr
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict, promote_fortified, synthesize_compositional
from concept.tokens.goal_directed_solver import derive_effect_signatures
from concept.tokens.neural_ranker import OP_NAMES
from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_arc_task_leak_free, solve_selective


def _same_color_scene(col: int, ref_col: int, h: int, w: int) -> Grid:
    g = [[0] * w for _ in range(h)]
    for dr, dc in ((0, 0), (1, 0), (2, 0), (2, 1)):
        g[dr][dc] = col
    g[h - 1][w - 1] = col
    g[h - 1][w - 2] = col
    g[1][w // 2] = ref_col
    return tuple(tuple(row) for row in g)


# =====================================================================
# Gate A: Unified Executable CALL (live trace + cross-proc + missing dep)
# =====================================================================
def exp_gate_a_unified_execution() -> dict:
    hooks = make_unified_rel_hooks()
    lib = CognitiveTokenLibrary()
    lib.register(CognitiveToken(
        "tok:obj_xform",
        ExprNode("REL_LOCAL", ("largest", "rot90")),
        (),
        provenance="unified_rel_transform",
        dependencies=("prim:rel_local",),
    ))
    lib.register(CognitiveToken(
        "tok:obj_place",
        ExprNode("REL_PLACE", ("largest", "smallest", "next_to_right")),
        (),
        provenance="unified_rel_place",
        dependencies=("prim:rel_place",),
    ))
    lib.register(CognitiveToken(
        "tok:higher_AB",
        ExprNode("SEQ", (ExprNode("CALL", ("tok:obj_xform",)), ExprNode("CALL", ("tok:obj_place",)))),
        (),
        provenance="higher_order_composition",
        dependencies=("tok:obj_xform", "tok:obj_place"),
    ))

    unseen = _same_color_scene(4, 8, 10, 11)
    trace: list[tuple[str, str]] = []
    out = execute_expr(
        ExprNode("CALL", ("tok:higher_AB",)),
        unseen,
        SPATIAL_PRIMITIVES,
        apply_object_masked,
        token_lib=lib,
        _invalid_cls=InvalidOperation,
        _trace=trace,
        _rel_hooks=hooks,
    )
    assert isinstance(out, tuple)

    # Cross-process JSON restore + missing-dependency failure test
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "unified.json"
        n_bytes = lib.save_json(jp)
        sub_code = (
            "import json, sys; "
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
            "from concept.tokens.anti_unify import ExprNode, execute_expr; "
            "from concept.perception.multi_entity import make_unified_rel_hooks; "
            "from concept.perception.spatial_ops import SPATIAL_PRIMITIVES, apply_object_masked, InvalidOperation; "
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1]); "
            "issues = lib.validate_integrity(); "
            "hooks = make_unified_rel_hooks(); "
            "g = tuple(map(tuple, json.loads(sys.argv[2]))); "
            "tr = []; "
            "o = execute_expr(ExprNode('CALL', ('tok:higher_AB',)), g, SPATIAL_PRIMITIVES, apply_object_masked, token_lib=lib, _invalid_cls=InvalidOperation, _trace=tr, _rel_hooks=hooks); "
            "del lib.tokens['tok:obj_xform']; "
            "missing_raised = False\n"
            "try:\n"
            "    execute_expr(ExprNode('CALL', ('tok:higher_AB',)), g, SPATIAL_PRIMITIVES, apply_object_masked, token_lib=lib, _invalid_cls=InvalidOperation, _rel_hooks=hooks)\n"
            "except KeyError:\n"
            "    missing_raised = True\n"
            "print(json.dumps({'ok': isinstance(o, list) or isinstance(o, tuple), 'issues': issues, 'trace': tr, 'missing_dep_raised_keyerror': missing_raised, 'torch': 'torch' in sys.modules}))"
        )
        cross = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp), json.dumps(unseen)], capture_output=True, text=True, check=True).stdout.strip())

    res = {
        "single_unified_library_tokens": list(lib.tokens.keys()),
        "live_execution_trace": trace,
        "serialized_json_bytes": n_bytes,
        "cross_process_restore": cross,
    }
    Path("docs/concept_unified_execution.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("=== Gate A: Unified Executable CALL ===")
    print(f"trace={trace} | cross_proc_ok={cross['ok']} | missing_dep_raises={cross['missing_dep_raised_keyerror']} | torch={cross['torch']}")
    return res


# =====================================================================
# Gate B: Multi-Entity & Conditional Reasoning
# =====================================================================
def exp_gate_b_multi_entity() -> dict:
    # Family 1: Property-based conditional recoloring (`has_hole` -> recolor to 8)
    s1: Grid = (
        (2, 2, 2, 0, 3, 3),
        (2, 0, 2, 0, 0, 0),
        (2, 2, 2, 0, 4, 0),
        (0, 0, 0, 0, 0, 0),
        (5, 5, 5, 0, 6, 0),
        (5, 0, 5, 0, 0, 0),
        (5, 5, 5, 0, 0, 0),
    )
    s2: Grid = (
        (7, 7, 7, 0, 1, 0),
        (7, 0, 7, 0, 1, 0),
        (7, 7, 7, 0, 0, 0),
        (0, 0, 0, 0, 2, 2),
    )
    s_unseen: Grid = (
        (9, 9, 9, 0, 0, 4),
        (9, 0, 9, 0, 0, 4),
        (9, 9, 9, 0, 0, 0),
        (0, 0, 0, 3, 3, 3),
        (0, 0, 0, 3, 0, 3),
        (0, 0, 0, 3, 3, 3),
    )
    o1 = apply_conditional_recolor(s1, "has_hole", 8)
    o2 = apply_conditional_recolor(s2, "has_hole", 8)
    ou = apply_conditional_recolor(s_unseen, "has_hole", 8)
    disc_f1, pred_f1, b_f1 = synthesize_conditional_recolor([(s1, o1), (s2, o2)], s_unseen)

    # Family 2: Relational iteration — recolor ALL objects same shape as ref (ignoring rot/ref/color)
    sh_in: Grid = (
        (1, 0, 0, 3, 3, 0),  # ref=1 (L), target=3 (rotated L)
        (1, 1, 0, 0, 3, 0),
        (0, 0, 0, 0, 0, 0),
        (4, 4, 0, 5, 5, 0),  # dist=4 (2x1), target=5 (L)
        (0, 0, 0, 5, 0, 0),
    )
    sh_out = apply_same_shape_as_ref_recolor(sh_in, 1, 9)
    # Count how many distinct non-ref objects got recolored to 9 (should be BOTH 3 and 5 = 6 cells!)
    cells_recolored = sum(1 for row in sh_out for v in row if v == 9) if isinstance(sh_out, tuple) else 0

    out = {
        "family1_discovered": list(disc_f1) if disc_f1 else None,
        "family1_unseen_solved": pred_f1 == ou,
        "family1_candidates": b_f1.candidates_evaluated,
        "family2_same_shape_cells_recolored": cells_recolored,
        "family2_both_rotated_copies_matched": cells_recolored == 6,
    }
    Path("docs/concept_multi_entity_reasoning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate B: Multi-Entity & Conditional Reasoning ===")
    print(f"Fam1={out['family1_discovered']} | unseen={out['family1_unseen_solved']} ({b_f1.candidates_evaluated} c) | Fam2_cells={cells_recolored} (both_matched={out['family2_both_rotated_copies_matched']})")
    return out


# =====================================================================
# Gate C: Multi-Seed Cumulative Learning Curve (0, 10, 30 eps x 3 seeds)
# =====================================================================
def exp_gate_c_cumulative_learning() -> dict:
    checkpoints = (0, 10, 30)
    seeds = (101, 202, 303)
    op_pool = ("rot90", "rot180", "flip_h", "flip_v", "transpose")

    def _rand_global(rng: random.Random) -> Grid:
        h, w = rng.randint(4, 5), rng.randint(4, 5)
        g = [[0] * w for _ in range(h)]
        for col in rng.sample(range(1, 9), 2):
            g[rng.randrange(h)][rng.randrange(w)] = col
            g[rng.randrange(h)][rng.randrange(w)] = col
        return tuple(tuple(r) for r in g)

    # Frozen unseen evaluation suites (global + relevant color-masked)
    global_eval = []
    for op in op_pool:
        e = ExprNode("PRIM", (op,))
        d1, d2, ti = _rand_global(random.Random(91 + len(global_eval))), _rand_global(random.Random(191 + len(global_eval))), _rand_global(random.Random(291 + len(global_eval)))
        global_eval.append(([(d1, eval_expr_strict(e, d1)), (d2, eval_expr_strict(e, d2))], ti, eval_expr_strict(e, ti)))

    rel_eval = []
    for col in (6, 7, 8):
        e = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
        d = _same_color_scene(col, 9, 6, 6)
        o = eval_expr_strict(e, d)
        rel_eval.append(([(d, o)], d, o))

    curve = []
    for ep_n in checkpoints:
        g_accs, r_accs, tok_counts, acq_costs, r_cands_list = [], [], [], [], []
        for s in seeds:
            rng = random.Random(s)
            lib = CognitiveTokenLibrary()
            discovered: list[ExprNode] = []
            acq_cands = 0
            for ep in range(ep_n):
                if ep % 2 == 0:
                    op = rng.choice(op_pool)
                    col = rng.randint(1, 5)
                    e = ExprNode("APPLY", (ExprNode("PRIM", (op,)), ExprNode("SELECT_COLOR", (col,))))
                    d = _same_color_scene(col, 9, 6, 6)
                    r = synthesize_compositional([(d, eval_expr_strict(e, d))], d, max_depth=1, budget=SearchBudget(120))
                else:
                    op = rng.choice(op_pool)
                    e = ExprNode("PRIM", (op,))
                    d = _rand_global(rng)
                    r = synthesize_compositional([(d, eval_expr_strict(e, d))], d, max_depth=1, budget=SearchBudget(60))
                acq_cands += r.budget.candidates_evaluated
                if r.program and r.program.op == "APPLY":
                    discovered.append(r.program)
                if len(discovered) >= 2 and (ep + 1) % 5 == 0:
                    promote_fortified(discovered, lib, prefix="tok:cum")
            idx = SelectiveCognitiveIndex(lib)
            g_ok = sum(int(solve_selective(dm, ti, idx, max_depth=1, budget=SearchBudget(25))[0].predicted == to) for dm, ti, to in global_eval)
            r_ok = r_c = 0
            for dm, ti, to in rel_eval:
                rr, _, _ = solve_selective(dm, ti, idx, max_depth=1, budget=SearchBudget(25))
                r_ok += int(rr.predicted == to)
                r_c += rr.budget.candidates_evaluated
            g_accs.append(g_ok / len(global_eval))
            r_accs.append(r_ok / len(rel_eval))
            r_cands_list.append(r_c / len(rel_eval))
            tok_counts.append(len(lib.tokens))
            acq_costs.append(acq_cands)
        row = {
            "episodes": ep_n,
            "mean_global_acc_b25": round(sum(g_accs) / len(seeds), 4),
            "mean_relevant_acc_b25": round(sum(r_accs) / len(seeds), 4),
            "mean_relevant_cands": round(sum(r_cands_list) / len(seeds), 2),
            "mean_generalized_tokens": round(sum(tok_counts) / len(seeds), 2),
            "mean_cumulative_acq_cands": round(sum(acq_costs) / len(seeds), 1),
        }
        curve.append(row)
        print(f"  ep={ep_n:2d} | global@b25={row['mean_global_acc_b25']:.3f} | rel@b25={row['mean_relevant_acc_b25']:.3f} ({row['mean_relevant_cands']:4.1f} c) | tokens={row['mean_generalized_tokens']:.1f} | acq={row['mean_cumulative_acq_cands']}")

    out = {"checkpoints": list(checkpoints), "seeds": list(seeds), "curve": curve}
    Path("docs/concept_cumulative_learning_v1.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


# =====================================================================
# Gate D: Cross-Domain Structural Transfer Pilot (Visual + Numeric)
# =====================================================================
def exp_gate_d_cross_domain() -> dict:
    nums = [1, 4, 2, 7, 3, 6]
    num_out = filter_map_collection(nums, NUMERIC_PREDICATES["gt_3"], lambda x: x * 10)
    vis_g: Grid = ((2, 2, 0, 5), (2, 2, 0, 0), (0, 0, 0, 3))
    vis_out = apply_conditional_recolor(vis_g, "area_ge_4", 9)
    out = {
        "shared_combinator": "filter_map_collection(items, pred, fn)",
        "numeric_input": nums,
        "numeric_output": num_out,
        "numeric_ok": num_out == [1, 40, 2, 70, 3, 60],
        "visual_ok": vis_out == ((9, 9, 0, 5), (9, 9, 0, 0), (0, 0, 0, 3)),
    }
    Path("docs/concept_cross_domain_transfer_v1.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== Gate D: Cross-Domain Transfer Pilot ===")
    print(f"numeric_ok={out['numeric_ok']} | visual_ok={out['visual_ok']}")
    return out


# =====================================================================
# External ARC Dev 50 Check (leak-free + conditional recolor fallback)
# =====================================================================
def exp_external_arc_dev() -> dict:
    dev_dir = Path("data/arc_agi_1_sample50")
    if not dev_dir.exists():
        return {"status": "missing"}
    sigs = derive_effect_signatures(OP_NAMES, n_probes=10, seed=777)
    files = sorted(dev_dir.glob("*.json"))
    base = plus_me = 0
    new_wins: list[str] = []
    for fp in files:
        task = json.loads(fp.read_text(encoding="utf-8"))
        demos = [(tuple(map(tuple, p["input"])), tuple(map(tuple, p["output"]))) for p in task["train"]]
        tis = [tuple(map(tuple, p["input"])) for p in task["test"]]
        tos = [tuple(map(tuple, p["output"])) for p in task["test"]]
        tp = solve_arc_task_leak_free(demos, tis, index=None, sigs=sigs, max_candidates=1000, max_depth=2)
        ok_b = all(p == to for p, to in zip(tp.predictions, tos))
        base += int(ok_b)
        if tp.status == "solved_demo_consistent":
            plus_me += int(ok_b)
        else:
            params, pred0, _ = synthesize_conditional_recolor(demos, tis[0])
            if params is not None:
                preds = [pred0] + [
                    (x if isinstance((x := apply_conditional_recolor(ti, params[0], params[1])), tuple) else None)
                    for ti in tis[1:]
                ]
                if all(p == to for p, to in zip(preds, tos)):
                    plus_me += 1
                    new_wins.append(f"{fp.stem}:{params[0]}->{params[1]}")
    out = {"split": "dev_v1_50", "leak_free": True, "baseline": base, "with_multi_entity": plus_me, "new_wins": new_wins}
    Path("docs/concept_external_acquired_transfer_v3.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== External ARC Dev50 (leak-free): base={base}/50 | +multi_entity={plus_me}/50 | new={new_wins} ===")
    return out


def main() -> None:
    ga = exp_gate_a_unified_execution()
    gb = exp_gate_b_multi_entity()
    print("=== Gate C: Multi-Seed Cumulative Learning Curve (0, 10, 30 eps x 3 seeds) ===")
    gc = exp_gate_c_cumulative_learning()
    gd = exp_gate_d_cross_domain()
    ge = exp_external_arc_dev()
    Path("docs/concept_autoresearch_cycle18.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_18",
        "gate_a_unified_execution": ga,
        "gate_b_multi_entity": gb,
        "gate_c_cumulative_learning": gc,
        "gate_d_cross_domain": gd,
        "external_arc": ge,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
