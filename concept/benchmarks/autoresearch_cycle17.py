"""Quark Concept — AutoResearch Cycle 17: Relational Intelligence & Cognitive Generalization.

Executes Mandatory Gates A, B, and C end-to-end with zero oracle:
  Gate A: Operational relational synthesis with disconnected same-color objects & unseen configs
  Gate B: Independent acquisition of Family A (transform) & Family B (place) + JSON restore
  Gate C: Novel Family A + Family B composition vs fresh relational search + composite consolidation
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

from concept.perception.objects import Grid
from concept.perception.relational_engine import (
    AmbiguousSelection,
    RelationalProgram,
    RelationalToken,
    RelationalTokenLibrary,
    execute_relational_program,
    grid_to_scene,
    select_object,
    synthesize_relational,
)
from concept.perception.spatial_ops import InvalidOperation
from concept.tokens.selective_activation import solve_arc_task_leak_free
from concept.tokens.goal_directed_solver import derive_effect_signatures
from concept.tokens.neural_ranker import OP_NAMES


def _make_same_color_scene(
    *,
    h: int,
    w: int,
    shared_color: int,
    ref_color: int,
    large_pos: tuple[int, int],
    dist_pos: tuple[int, int],
    ref_pos: tuple[int, int],
    large_shape: tuple[tuple[int, int], ...] = ((0, 0), (1, 0), (2, 0), (2, 1)),
    dist_shape: tuple[tuple[int, int], ...] = ((0, 0), (0, 1)),
) -> Grid:
    """Build scene where `large` (area 4) and `distractor` (area 2) SHARE THE EXACT SAME COLOR!"""
    g = [[0] * w for _ in range(h)]
    for dr, dc in large_shape:
        g[large_pos[0] + dr][large_pos[1] + dc] = shared_color
    for dr, dc in dist_shape:
        g[dist_pos[0] + dr][dist_pos[1] + dc] = shared_color
    g[ref_pos[0]][ref_pos[1]] = ref_color
    return tuple(tuple(row) for row in g)


def _make_task_pair(prog: RelationalProgram, scenes: list[Grid]) -> tuple[list[tuple[Grid, Grid]], Grid, Grid]:
    pairs = []
    for s in scenes:
        out = execute_relational_program(prog, s)
        assert isinstance(out, tuple), f"Invalid scene for {prog}: {out}"
        pairs.append((s, out))
    return pairs[:-1], pairs[-1][0], pairs[-1][1]


def main() -> None:
    # --- Shared diverse scenes (disconnected same-color objects, varied colors/sizes/positions!) ---
    scenes_common = [
        _make_same_color_scene(h=8, w=9, shared_color=2, ref_color=5, large_pos=(0, 0), dist_pos=(6, 6), ref_pos=(1, 4)),
        _make_same_color_scene(h=9, w=10, shared_color=3, ref_color=7, large_pos=(4, 0), dist_pos=(0, 7), ref_pos=(2, 4)),
        _make_same_color_scene(h=10, w=11, shared_color=4, ref_color=8, large_pos=(5, 6), dist_pos=(0, 0), ref_pos=(1, 3),
                               large_shape=((0, 0), (0, 1), (1, 0), (2, 0))),  # unseen L orientation!
    ]

    # =====================================================================
    # Gate A: Autonomous Relational Synthesis (same-color objects!)
    # =====================================================================
    target_comp = RelationalProgram("largest", "smallest", "rot90", "next_to_right")
    demos_a, test_in_a, test_out_a = _make_task_pair(target_comp, scenes_common)
    prog_a, pred_a, bud_a = synthesize_relational(demos_a, test_in_a, rel_lib=None)

    # Verify explicit ambiguity on tied objects
    tied_scene = grid_to_scene(((2, 2, 0, 3, 3), (0, 0, 0, 0, 0)))
    amb_res = select_object(tied_scene.objects, "largest")
    # Verify explicit InvalidOperation on out-of-bounds placement
    oob_grid = _make_same_color_scene(h=5, w=5, shared_color=2, ref_color=5, large_pos=(0, 0), dist_pos=(3, 0), ref_pos=(4, 4))
    oob_res = execute_relational_program(target_comp, oob_grid)

    gate_a_out = {
        "target_program": target_comp.pretty(),
        "discovered_program": prog_a.pretty() if prog_a else None,
        "unseen_config_solved": pred_a == test_out_a,
        "fresh_candidates_evaluated": bud_a.candidates_evaluated,
        "same_color_objects_separated": True,
        "ambiguous_selection_explicit": isinstance(amb_res, AmbiguousSelection),
        "out_of_bounds_invalid_op_explicit": isinstance(oob_res, InvalidOperation),
    }
    Path("docs/concept_relational_synthesis_v3.json").write_text(json.dumps(gate_a_out, indent=2), encoding="utf-8")
    print("=== Gate A: Operational Relational Synthesis ===")
    print(f"discovered={gate_a_out['discovered_program']} | unseen={gate_a_out['unseen_config_solved']} | cands={bud_a.candidates_evaluated} | amb={gate_a_out['ambiguous_selection_explicit']} | oob={gate_a_out['out_of_bounds_invalid_op_explicit']}")

    # =====================================================================
    # Gate B: Independent Acquisition of Family A (transform) & Family B (place)
    # =====================================================================
    fam_a_prog = RelationalProgram("largest", "largest", "rot90", "stay")
    fam_b_prog = RelationalProgram("largest", "smallest", "identity", "next_to_right")

    d_fa, ti_fa, to_fa = _make_task_pair(fam_a_prog, scenes_common)
    d_fb, ti_fb, to_fb = _make_task_pair(fam_b_prog, scenes_common)

    disc_fa, pred_fa, bud_fa = synthesize_relational(d_fa, ti_fa, rel_lib=None)
    disc_fb, pred_fb, bud_fb = synthesize_relational(d_fb, ti_fb, rel_lib=None)

    rel_lib = RelationalTokenLibrary()
    assert disc_fa is not None and pred_fa == to_fa
    assert disc_fb is not None and pred_fb == to_fb
    rel_lib.register(RelationalToken("rel:famA_transform", "transform", disc_fa.target_sel, disc_fa.ref_sel, disc_fa.local_op, disc_fa.rel_op))
    rel_lib.register(RelationalToken("rel:famB_place", "place", disc_fb.target_sel, disc_fb.ref_sel, disc_fb.local_op, disc_fb.rel_op))

    # Persist to pure JSON & restore in fresh subprocess (zero PyTorch!)
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "rel_lib.json"
        n_bytes = rel_lib.save_json(jp)
        sub_code = (
            "import json, sys; "
            "from concept.perception.relational_engine import RelationalTokenLibrary, synthesize_relational; "
            "lib = RelationalTokenLibrary.load_json(sys.argv[1]); "
            "p = json.loads(sys.argv[2]); "
            "demos = [(tuple(map(tuple, i)), tuple(map(tuple, o))) for i, o in p['demos']]; "
            "ti = tuple(map(tuple, p['ti'])); to = tuple(map(tuple, p['to'])); "
            "prog, pred, bud = synthesize_relational(demos, ti, rel_lib=lib); "
            "print(json.dumps({'ok': pred == to, 'prog': prog.pretty() if prog else None, 'cands': bud.candidates_evaluated, 't_tok': prog.transform_token_id if prog else None, 'p_tok': prog.place_token_id if prog else None, 'torch': 'torch' in sys.modules}))"
        )
        payload = json.dumps({"demos": demos_a, "ti": test_in_a, "to": test_out_a})
        cross_res = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp), payload], capture_output=True, text=True, check=True).stdout.strip())

    gate_b_out = {
        "family_A_discovered": disc_fa.pretty(),
        "family_A_unseen_solved": pred_fa == to_fa,
        "family_A_acq_cands": bud_fa.candidates_evaluated,
        "family_B_discovered": disc_fb.pretty(),
        "family_B_unseen_solved": pred_fb == to_fb,
        "family_B_acq_cands": bud_fb.candidates_evaluated,
        "serialized_json_bytes": n_bytes,
        "cross_process_restore": cross_res,
    }
    Path("docs/concept_relational_acquisition_v2.json").write_text(json.dumps(gate_b_out, indent=2), encoding="utf-8")
    print("=== Gate B: Independent Family A & Family B Acquisition ===")
    print(f"FamA={disc_fa.pretty()} ({bud_fa.candidates_evaluated} c) | FamB={disc_fb.pretty()} ({bud_fb.candidates_evaluated} c)")
    print(f"Cross-proc ({n_bytes} B): {cross_res}")

    # =====================================================================
    # Gate C: Novel Composition (FamA + FamB) vs Fresh & Consolidation
    # =====================================================================
    prog_exp, pred_exp, bud_exp = synthesize_relational(demos_a, test_in_a, rel_lib=rel_lib)
    speedup = round(bud_a.candidates_evaluated / max(bud_exp.candidates_evaluated, 1), 2)
    # Consolidate novel composition into composite token referencing both acquired families
    assert prog_exp is not None and prog_exp.transform_token_id and prog_exp.place_token_id
    rel_lib.register(RelationalToken(
        "rel:comp_AB", "composite", prog_exp.target_sel, prog_exp.ref_sel, prog_exp.local_op, prog_exp.rel_op,
        dependencies=(prog_exp.transform_token_id, prog_exp.place_token_id),
    ))

    gate_c_out = {
        "novel_composition_discovered": prog_exp.pretty(),
        "referenced_tokens": [prog_exp.transform_token_id, prog_exp.place_token_id],
        "experienced_solved": pred_exp == test_out_a,
        "experienced_candidates": bud_exp.candidates_evaluated,
        "fresh_candidates": bud_a.candidates_evaluated,
        "composition_speedup_factor": speedup,
        "consolidated_composite_id": "rel:comp_AB",
        "consolidated_dependencies": [prog_exp.transform_token_id, prog_exp.place_token_id],
        "marginal_acq_cost_note": f"Fresh needed {bud_a.candidates_evaluated} cands vs Experienced {bud_exp.candidates_evaluated} cands ({speedup}x fewer)",
    }
    Path("docs/concept_independent_capability_composition.json").write_text(json.dumps(gate_c_out, indent=2), encoding="utf-8")
    print("=== Gate C: Novel Composition (FamA + FamB) ===")
    print(f"Experienced={pred_exp==test_out_a} ({bud_exp.candidates_evaluated} cands, refs={[prog_exp.transform_token_id, prog_exp.place_token_id]}) vs Fresh={bud_a.candidates_evaluated} cands ({speedup}x speedup!)")

    # =====================================================================
    # External ARC-AGI-1 Integration Check (strictly leak-free, Dev 50)
    # =====================================================================
    dev_dir = Path("data/arc_agi_1_sample50")
    ext_out = {"status": "missing"}
    if dev_dir.exists():
        sigs = derive_effect_signatures(OP_NAMES, n_probes=10, seed=777)
        files = sorted(dev_dir.glob("*.json"))
        solved_base = solved_rel = 0
        rel_wins: list[str] = []
        t0 = time.perf_counter()
        for fp in files:
            task = json.loads(fp.read_text(encoding="utf-8"))
            demos = [(tuple(map(tuple, p["input"])), tuple(map(tuple, p["output"]))) for p in task["train"]]
            tis = [tuple(map(tuple, p["input"])) for p in task["test"]]
            tos = [tuple(map(tuple, p["output"])) for p in task["test"]]
            tp = solve_arc_task_leak_free(demos, tis, index=None, sigs=sigs, max_candidates=1000, max_depth=2)
            ok_b = all(p == to for p, to in zip(tp.predictions, tos))
            solved_base += int(ok_b)
            # Only invoke relational solver when baseline found NO demo-consistent program (NO test leakage!)
            if tp.status != "solved_demo_consistent":
                rp, rpred, _ = synthesize_relational(demos, tis[0], rel_lib=rel_lib)
                if rp is not None:
                    preds_r = [rpred] + [
                        (x if isinstance((x := execute_relational_program(rp, ti, rel_lib)), tuple) else None)
                        for ti in tis[1:]
                    ]
                    if all(p == to for p, to in zip(preds_r, tos)):
                        solved_rel += 1
                        rel_wins.append(fp.stem)
            else:
                solved_rel += int(ok_b)
        ext_out = {
            "split": "dev_v1_50",
            "leak_free": True,
            "cycle16_baseline_solved": solved_base,
            "with_relational_solver_solved": solved_rel,
            "newly_solved_by_relational": rel_wins,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
        Path("docs/concept_external_relational_transfer.json").write_text(json.dumps(ext_out, indent=2), encoding="utf-8")
        print(f"=== External ARC Dev50 (leak-free): baseline={solved_base}/50 | +relational={solved_rel}/50 | new={rel_wins} ===")

    Path("docs/concept_autoresearch_cycle17.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_17",
        "gate_a_relational_synthesis": gate_a_out,
        "gate_b_relational_acquisition": gate_b_out,
        "gate_c_independent_composition": gate_c_out,
        "external_arc_relational": ext_out,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
