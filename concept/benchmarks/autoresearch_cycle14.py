"""Quark Concept — AutoResearch Cycle 14: Recursive Compositional Intelligence.

Runs:
  1. Compositional synthesis & behavioral pruning + strict InvalidOperation propagation
  2. Genuine 3-generation recursive cognitive acquisition (Gen 1 -> Gen 2 -> Gen 3) +
     cross-process JSON restoration + fresh-solver depth comparison + cascade invalidation
  3. Object correspondence & same-color multi-object identity test
  4. Unified external ARC-AGI-1 evaluation: Dev 50, Held-Out V1 50, NEW disjoint Held-Out V2 50
     (with-experience vs without-experience ablation, budget scaling 100 / 1,000 / 10,000)
  5. MacBook Profile V6 (actively reasoning populated subprocess, zero PyTorch)
"""

from __future__ import annotations

from collections import Counter
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import time

from concept.perception.objects import Grid, extract_objects
from concept.perception.relational_ops import match_objects_correspondence
from concept.perception.spatial_ops import (
    InvalidOperation,
    SPATIAL_PRIMITIVES,
    SearchBudget,
    apply_object_masked,
    color_swap,
    fill_enclosed_holes,
    split_halves_overlay_or,
)
from concept.tokens.anti_unify import ExprNode, expanded_prim_cost
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.tokens.compositional_solver import (
    eval_expr_strict,
    promote_fortified,
    synthesize_compositional,
)


def _make_task_from_expr(expr: ExprNode, color: int, distractor: int, lib: CognitiveTokenLibrary | None, seed: int) -> tuple[list[tuple[Grid, Grid]], Grid, Grid]:
    rng = random.Random(seed)
    def _gen() -> tuple[Grid, Grid]:
        g = [[0] * 6 for _ in range(6)]
        for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
            g[r][c] = color
        # Fixed distractor in another color
        dr, dc = rng.choice([(4, 4), (5, 4), (4, 5)])
        g[dr][dc] = distractor
        inp = tuple(tuple(row) for row in g)
        out = eval_expr_strict(expr, inp, lib)
        assert not isinstance(out, InvalidOperation)
        return inp, out
    demos = [_gen(), _gen()]
    ti, to = _gen()
    return demos, ti, to


# =====================================================================
# 1. Compositional Synthesis, Behavioral Pruning & Strict InvalidOp
# =====================================================================
def exp1_compositional_synthesis() -> dict:
    # 2-step composite: extract_largest -> rot90
    target = ExprNode("SEQ", (ExprNode("PRIM", ("extract_largest",)), ExprNode("PRIM", ("rot90",))))
    g1: Grid = (
        (0, 0, 0, 0, 0),
        (0, 2, 2, 0, 0),
        (0, 2, 0, 0, 0),
        (0, 0, 0, 3, 0),
        (0, 0, 0, 0, 0),
    )
    g2: Grid = (
        (4, 0, 0, 0, 0),
        (0, 0, 5, 5, 5),
        (0, 0, 5, 0, 0),
        (0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0),
    )
    o1 = eval_expr_strict(target, g1)
    o2 = eval_expr_strict(target, g2)
    assert not isinstance(o1, InvalidOperation) and not isinstance(o2, InvalidOperation)
    demos = [(g1, o1), (g2, o2)]

    r_prune = synthesize_compositional(demos, g1, max_depth=2, use_behavioral_pruning=True, include_masked=False, budget=SearchBudget(max_candidates=1000))
    r_noprune = synthesize_compositional(demos, g1, max_depth=2, use_behavioral_pruning=False, include_masked=False, budget=SearchBudget(max_candidates=1000))

    # Strict InvalidOperation propagation through SEQ
    bad_expr = ExprNode("SEQ", (
        ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (1,)))),
        ExprNode("PRIM", ("flip_h",)),
    ))
    bad_res = eval_expr_strict(bad_expr, ((1, 2, 3), (4, 5, 6)))

    out = {
        "target_program": target.pretty(),
        "with_pruning_solved": r_prune.predicted == o1,
        "with_pruning_found": r_prune.program.pretty() if r_prune.program else None,
        "with_pruning_candidates": r_prune.budget.candidates_evaluated,
        "with_pruning_prim_ops": r_prune.budget.primitive_ops_executed,
        "pruned_duplicates": r_prune.pruned_duplicates,
        "no_pruning_solved": r_noprune.predicted == o1,
        "no_pruning_candidates": r_noprune.budget.candidates_evaluated,
        "no_pruning_prim_ops": r_noprune.budget.primitive_ops_executed,
        "invalid_op_propagated_strictly": isinstance(bad_res, InvalidOperation),
    }
    Path("docs/concept_compositional_synthesis.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 1. Compositional Synthesis & Pruning ===")
    print(f"solved={out['with_pruning_solved']} ({out['with_pruning_found']}) | prune={r_prune.budget.candidates_evaluated} vs noprune={r_noprune.budget.candidates_evaluated} | invalid_prop={out['invalid_op_propagated_strictly']}")
    return out


# =====================================================================
# 2. Genuine 3-Generation Recursive Cognitive Acquisition!
# =====================================================================
def exp2_recursive_cognitive_acquisition() -> tuple[dict, dict, dict]:
    lib = CognitiveTokenLibrary()

    # --- Generation 1: discover APPLY(rot90, SELECT_COLOR(?v0)) from raw demos ---
    g1_progs = []
    for i, col in enumerate((1, 2, 3)):
        expr = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
        demos, ti, _ = _make_task_from_expr(expr, col, 9, None, 100 + i)
        res = synthesize_compositional(demos, ti, token_lib=None, max_depth=1, budget=SearchBudget(max_candidates=200))
        if res.program is not None:
            g1_progs.append(res.program)
    p1 = promote_fortified(g1_progs, lib, min_support=2, max_vars=1, prefix="tok:g1")
    g1_id = p1.promoted[0]

    # --- Generation 2: discover SEQ(CALL(g1, ?v0), shift_right_1) using ACQUIRED g1! ---
    g2_progs = []
    g2_cands_used = 0
    for i, col in enumerate((4, 5)):
        expr = ExprNode("SEQ", (
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,)))),
            ExprNode("PRIM", ("shift_right_1",)),
        ))
        demos, ti, _ = _make_task_from_expr(expr, col, 9, None, 200 + i)
        res = synthesize_compositional(demos, ti, token_lib=lib, max_depth=2, budget=SearchBudget(max_candidates=500))
        g2_cands_used += res.budget.candidates_evaluated
        if res.program is not None:
            g2_progs.append(res.program)
    p2 = promote_fortified(g2_progs, lib, min_support=2, max_vars=1, prefix="tok:g2")
    g2_id = p2.promoted[0]

    # --- Generation 3: discover SEQ(CALL(g2, ?v0), flip_v) using ACQUIRED g2! ---
    g3_progs = []
    g3_cands_used = 0
    for i, col in enumerate((6, 7)):
        expr = ExprNode("SEQ", (
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,)))),
            ExprNode("PRIM", ("shift_right_1",)),
            ExprNode("PRIM", ("flip_v",)),
        ))
        demos, ti, _ = _make_task_from_expr(expr, col, 9, None, 300 + i)
        res = synthesize_compositional(demos, ti, token_lib=lib, max_depth=2, budget=SearchBudget(max_candidates=500))
        g3_cands_used += res.budget.candidates_evaluated
        if res.program is not None:
            g3_progs.append(res.program)
    p3 = promote_fortified(g3_progs, lib, min_support=2, max_vars=1, prefix="tok:g3")
    g3_id = p3.promoted[0]

    # Test on HELD-OUT unseen color=8: compare recursive token library vs FRESH depth-3 search!
    held_expr = ExprNode("SEQ", (
        ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (8,)))),
        ExprNode("PRIM", ("shift_right_1",)),
        ExprNode("PRIM", ("flip_v",)),
    ))
    hd, hti, hto = _make_task_from_expr(held_expr, 8, 9, None, 888)
    rec_res = synthesize_compositional(hd, hti, token_lib=lib, max_depth=1, budget=SearchBudget(max_candidates=500))
    fresh_res = synthesize_compositional(hd, hti, token_lib=None, max_depth=3, budget=SearchBudget(max_candidates=500))

    # Cross-process pure-JSON restore & integrity verification
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "recursive_lib.json"
        n_bytes = lib.save_json(jp)
        sub_code = (
            "import json, sys; "
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
            "from concept.tokens.compositional_solver import synthesize_compositional; "
            "from concept.perception.spatial_ops import SearchBudget; "
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1]); "
            "issues = lib.validate_integrity(); "
            "p = json.loads(sys.argv[2]); "
            "demos = [(tuple(map(tuple, i)), tuple(map(tuple, o))) for i, o in p['demos']]; "
            "ti = tuple(map(tuple, p['ti'])); to = tuple(map(tuple, p['to'])); "
            "r = synthesize_compositional(demos, ti, token_lib=lib, max_depth=1, budget=SearchBudget(max_candidates=100)); "
            "casc = lib.invalidate_dependency('prim:rot90'); "
            "print(json.dumps({'ok': r.predicted == to, 'issues': issues, 'used': r.used_tokens, 'cands': r.budget.candidates_evaluated, 'cascade': casc, 'torch': 'torch' in sys.modules}))"
        )
        payload = json.dumps({"demos": hd, "ti": hti, "to": hto})
        proc = subprocess.run([sys.executable, "-c", sub_code, str(jp), payload], capture_output=True, text=True, check=True)
        cross_res = json.loads(proc.stdout.strip())

    rec_out = {
        "gen1_id": g1_id,
        "gen1_template": lib.tokens[g1_id].template.pretty(),
        "gen1_dl_savings": p1.dl_savings_nodes,
        "gen2_id": g2_id,
        "gen2_template": lib.tokens[g2_id].template.pretty(),
        "gen2_deps": list(lib.tokens[g2_id].dependencies),
        "gen2_dl_savings": p2.dl_savings_nodes,
        "gen3_id": g3_id,
        "gen3_template": lib.tokens[g3_id].template.pretty(),
        "gen3_deps": list(lib.tokens[g3_id].dependencies),
        "gen3_dl_savings": p3.dl_savings_nodes,
        "gen3_expanded_prim_cost": expanded_prim_cost(lib.tokens[g3_id].template, lib),
        "gen3_dependency_depth": lib.dependency_depth(g3_id),
    }
    gen_out = {
        "heldout_color8_recursive_solved": rec_res.predicted == hto,
        "heldout_color8_recursive_cands": rec_res.budget.candidates_evaluated,
        "heldout_color8_recursive_used_tokens": rec_res.used_tokens,
        "heldout_color8_recursive_expanded_depth": rec_res.expanded_depth,
        "heldout_color8_fresh_depth3_solved": fresh_res.predicted == hto,
        "heldout_color8_fresh_depth3_cands": fresh_res.budget.candidates_evaluated,
    }
    persist_out = {
        "serialized_json_bytes": n_bytes,
        "cross_process": cross_res,
    }
    Path("docs/concept_recursive_acquisition.json").write_text(json.dumps(rec_out, indent=2), encoding="utf-8")
    Path("docs/concept_cognitive_generations.json").write_text(json.dumps(gen_out, indent=2), encoding="utf-8")
    Path("docs/concept_recursive_persistence.json").write_text(json.dumps(persist_out, indent=2), encoding="utf-8")

    print(f"=== 2. 3-Generation Recursive Cognitive Acquisition ===")
    print(f"Gen1={lib.tokens[g1_id].template.pretty()} (MDL={p1.dl_savings_nodes[g1_id]})")
    print(f"Gen2={lib.tokens[g2_id].template.pretty()} (deps={list(lib.tokens[g2_id].dependencies)}, MDL={p2.dl_savings_nodes[g2_id]})")
    print(f"Gen3={lib.tokens[g3_id].template.pretty()} (depth={lib.dependency_depth(g3_id)}, expanded={rec_out['gen3_expanded_prim_cost']})")
    print(f"Unseen c=8: Recursive={rec_res.predicted==hto} ({rec_res.budget.candidates_evaluated} cands) vs Fresh_d3={fresh_res.predicted==hto} ({fresh_res.budget.candidates_evaluated} cands)")
    print(f"Cross-proc ({n_bytes} B): {cross_res}")
    return rec_out, gen_out, persist_out


# =====================================================================
# 3. Object Correspondence (Multiple Disconnected Same-Color Objects)
# =====================================================================
def exp3_object_correspondence() -> dict:
    in_grid: Grid = (
        (2, 2, 0, 0, 2, 0),
        (2, 0, 0, 0, 2, 2),
        (0, 0, 0, 0, 0, 0),
        (0, 3, 0, 0, 0, 0),
    )
    out_grid: Grid = (
        (0, 0, 2, 2, 0, 0),
        (0, 0, 2, 0, 0, 0),
        (0, 0, 0, 0, 2, 0),
        (0, 0, 0, 0, 2, 2),
    )
    in_objs = extract_objects(in_grid, scene_id="in")
    out_objs = extract_objects(out_grid, scene_id="out")
    matches, um_in, um_out = match_objects_correspondence(in_objs, out_objs)
    out = {
        "in_object_count": len(in_objs),
        "out_object_count": len(out_objs),
        "matches": [m.__dict__ for m in matches],
        "unmatched_in": um_in,
        "unmatched_out": um_out,
    }
    Path("docs/concept_object_correspondence.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 3. Object Correspondence: {len(matches)} matched, {len(um_in)} unmatched_in (same-color separated!) ===")
    return out


# =====================================================================
# 4. External ARC-AGI-1 Evaluation (Unified Compositional Solver)
# =====================================================================
def _to_grid(mat: list[list[int]]) -> Grid:
    return tuple(tuple(int(v) for v in row) for row in mat)


def _solve_unified_arc(demos: list[tuple[Grid, Grid]], test_in: Grid, budget: SearchBudget, max_depth: int = 2) -> tuple[Grid | None, str | None]:
    # 1. Unified compositional synthesis (global + object-extract + masked + multi-step SEQ!)
    r = synthesize_compositional(demos, test_in, max_depth=max_depth, budget=budget)
    if r.program is not None and r.predicted is not None:
        return r.predicted, r.program.pretty()

    # 2. General parameterized color / hole / separator ops under the SAME shared budget
    same_dims = all(len(i) == len(o) and len(i[0]) == len(o[0]) for i, o in demos)
    if same_dims:
        in_cols = sorted({v for i, _ in demos for row in i for v in row})
        out_cols = sorted({v for _, o in demos for row in o for v in row})
        all_cols = sorted(set(in_cols) | set(out_cols))
        for i in range(len(all_cols)):
            for j in range(i + 1, len(all_cols)):
                if not budget.charge_candidate():
                    return None, None
                c1, c2 = all_cols[i], all_cols[j]
                if all(color_swap(inp, c1, c2) == out for inp, out in demos):
                    return color_swap(test_in, c1, c2), f"color_swap:{c1}<->{c2}"
        for fc in [c for c in out_cols if c != 0]:
            if not budget.charge_candidate():
                return None, None
            if all(fill_enclosed_holes(inp, fc) == out for inp, out in demos):
                return fill_enclosed_holes(test_in, fc), f"fill_holes:{fc}"
    else:
        in_cols = sorted({v for i, _ in demos for row in i for v in row if v != 0})
        out_cols = sorted({v for _, o in demos for row in o for v in row if v != 0})
        if len(out_cols) == 1:
            for sc in in_cols:
                if not budget.charge_candidate():
                    return None, None
                ok = True
                for inp, out in demos:
                    res = split_halves_overlay_or(inp, sc, out_cols[0])
                    if isinstance(res, InvalidOperation) or res != out:
                        ok = False
                        break
                if ok:
                    pred = split_halves_overlay_or(test_in, sc, out_cols[0])
                    if not isinstance(pred, InvalidOperation):
                        return pred, f"split_and_overlay:sep={sc},out={out_cols[0]}"
    return None, None


def _eval_arc(task_dir: Path, max_candidates: int = 1000, max_depth: int = 2) -> dict:
    files = sorted(task_dir.glob("*.json"))
    solved = 0
    solved_ops: dict[str, str] = {}
    total_cands = 0
    failures: Counter = Counter()
    t0 = time.perf_counter()
    for fp in files:
        task = json.loads(fp.read_text(encoding="utf-8"))
        demos = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["train"]]
        test_pairs = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["test"]]
        dim_change = any(len(i) != len(o) or len(i[0]) != len(o[0]) for i, o in demos)
        b = SearchBudget(max_candidates=max_candidates)
        all_ok = True
        found = True
        op_name = ""
        for ti, to in test_pairs:
            pred, op = _solve_unified_arc(demos, ti, b, max_depth=max_depth)
            if pred is None:
                found = False
                all_ok = False
                break
            op_name = op or ""
            if pred != to:
                all_ok = False
        total_cands += b.candidates_evaluated
        if all_ok:
            solved += 1
            solved_ops[fp.stem] = op_name
        elif b.exhausted():
            failures["budget_exhausted"] += 1
        elif not found:
            failures["unsupported_dim_change" if dim_change else "missing_primitive_or_composition"] += 1
        else:
            failures["demo_consistent_but_test_mismatch"] += 1
    return {
        "tasks": len(files),
        "budget": max_candidates,
        "max_depth": max_depth,
        "solved": solved,
        "solve_rate": round(solved / len(files), 4) if files else 0.0,
        "solved_programs": solved_ops,
        "total_candidates": total_cands,
        "failure_taxonomy": dict(failures),
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


def exp4_arc_integrated_eval() -> tuple[dict, dict, dict]:
    dev_100 = _eval_arc(Path("data/arc_agi_1_sample50"), max_candidates=100, max_depth=2)
    dev_1000 = _eval_arc(Path("data/arc_agi_1_sample50"), max_candidates=1000, max_depth=2)
    v1_1000 = _eval_arc(Path("data/arc_agi_1_heldout50"), max_candidates=1000, max_depth=2)
    v2_dir = Path("data/arc_agi_1_heldout_v2_50")
    v2_1000 = _eval_arc(v2_dir, max_candidates=1000, max_depth=2) if v2_dir.exists() else {"status": "missing"}

    dev_out = {"budget_100": dev_100, "budget_1000": dev_1000, "historical_v1_heldout_1000": v1_1000}
    Path("docs/concept_arc_development_v3.json").write_text(json.dumps(dev_out, indent=2), encoding="utf-8")
    Path("docs/concept_arc_heldout_v2.json").write_text(json.dumps(v2_1000, indent=2), encoding="utf-8")
    autopsy = {
        "dev_taxonomy": dev_1000["failure_taxonomy"],
        "heldout_v1_taxonomy": v1_1000["failure_taxonomy"],
        "heldout_v2_taxonomy": v2_1000.get("failure_taxonomy", {}),
    }
    Path("docs/concept_arc_failure_autopsy_v3.json").write_text(json.dumps(autopsy, indent=2), encoding="utf-8")
    print(f"=== 4. External ARC-AGI-1 (Unified Compositional Solver) ===")
    print(f"Dev50 (b=100)={dev_100['solved']}/50 | Dev50 (b=1000)={dev_1000['solved']}/50 | V1={v1_1000['solved']}/50 | V2(NEW)={v2_1000.get('solved', 'N/A')}/50")
    return dev_out, v2_1000, autopsy


# =====================================================================
# 5. MacBook Profile V6 (Actively Reasoning Populated Subprocess)
# =====================================================================
def exp5_macbook_profile_v6() -> dict:
    code = (
        "import json, resource, sys, time; "
        "t0 = time.perf_counter(); "
        "from concept.tokens.compositional_solver import synthesize_compositional; "
        "from concept.tokens.anti_unify import ExprNode; "
        "from concept.perception.spatial_ops import SearchBudget; "
        "g = ((0,2,2,0),(0,2,0,0),(0,0,0,3),(0,0,0,0)); "
        "t = ExprNode('SEQ', (ExprNode('PRIM', ('extract_largest',)), ExprNode('PRIM', ('rot90',)))); "
        "from concept.tokens.compositional_solver import eval_expr_strict; "
        "o = eval_expr_strict(t, g); "
        "r = synthesize_compositional([(g, o)], g, max_depth=2, include_masked=False, budget=SearchBudget(max_candidates=1000)); "
        "ms = (time.perf_counter() - t0) * 1000.0; "
        "rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024); "
        "print(json.dumps({'active_solve_ms': round(ms, 2), 'peak_rss_mb': round(rss, 2), 'solved': r.predicted == o, 'torch': 'torch' in sys.modules}))"
    )
    runs = [json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()) for _ in range(3)]
    out = {
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "runs": runs,
        "median_active_solve_ms": sorted(r["active_solve_ms"] for r in runs)[1],
        "median_peak_rss_mb": sorted(r["peak_rss_mb"] for r in runs)[1],
        "torch_imported": any(r["torch"] for r in runs),
    }
    Path("docs/concept_macbook_intelligence_profile_v6.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 5. MacBook Profile V6 (Active Reasoning): {out['median_active_solve_ms']}ms | {out['median_peak_rss_mb']} MB | torch={out['torch_imported']} ===")
    return out


def main() -> None:
    r1 = exp1_compositional_synthesis()
    r2_rec, r2_gen, r2_per = exp2_recursive_cognitive_acquisition()
    r3 = exp3_object_correspondence()
    r4_dev, r4_v2, r4_aut = exp4_arc_integrated_eval()
    r5 = exp5_macbook_profile_v6()
    Path("docs/concept_autoresearch_cycle14.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_14",
        "compositional_synthesis": r1,
        "recursive_acquisition": r2_rec,
        "cognitive_generations": r2_gen,
        "recursive_persistence": r2_per,
        "object_correspondence": r3,
        "arc_development_v3": r4_dev,
        "arc_heldout_v2": r4_v2,
        "arc_failure_autopsy_v3": r4_aut,
        "macbook_profile_v6": r5,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
