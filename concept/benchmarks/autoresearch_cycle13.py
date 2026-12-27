"""Quark Concept — AutoResearch Cycle 13: Object-Centric Intelligence & Autonomous Acquisition.

Runs:
  1. Production WatchedRuleEngine.closure() audit across 1,000 randomized positive Horn worlds
  2. Multi-resolution object perception & spatial primitive validation
  3. End-to-end autonomous acquisition loop + cross-process JSON restore + binding tournament
  4. External ARC-AGI-1 evaluation: 50 dev tasks + frozen disjoint 50 held-out tasks
  5. MacBook pure-Python subprocess efficiency profile V5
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

from concept.perception.objects import (
    CONCEPT_URIS,
    Grid,
    analyze_scene,
    extract_objects,
    same_shape,
)
from concept.perception.spatial_ops import (
    InvalidOperation,
    SPATIAL_PRIMITIVES,
    SearchBudget,
    apply_object_masked,
    color_swap,
    fill_enclosed_holes,
    most_frequent_nonzero_color,
    recolor_mask,
    rot90_rect,
    scale_k,
    split_halves_overlay_or,
)
from concept.tokens.acquisition_loop import (
    discover_and_promote_abstractions,
    solve_with_cognitive_tokens,
    synthesize_concrete_program,
)
from concept.tokens.anti_unify import ExprNode, execute_expr
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.watched_engine import HornRule, WatchedRuleEngine, reference_fixpoint_horn


# =====================================================================
# 1. Production WatchedRuleEngine.closure() Audit (1,000 worlds)
# =====================================================================
def exp1_production_closure_audit(n_worlds: int = 1000) -> dict:
    rng = random.Random(202613)
    matches = 0
    proof_checks = 0
    budget_checks = 0
    t0 = time.perf_counter()

    for w in range(n_worlds):
        n_atoms = rng.randint(6, 16)
        atoms = [f"a{i}" for i in range(n_atoms)]
        n_rules = rng.randint(4, 24)
        rules: list[HornRule] = []
        for i in range(n_rules):
            # Include empty-premise rules (~10%), single-premise, multi-premise, and cycles
            p = rng.random()
            if p < 0.10:
                prems: frozenset[str] = frozenset()
            elif p < 0.45:
                prems = frozenset([rng.choice(atoms)])
            else:
                k = rng.randint(2, min(4, n_atoms))
                prems = frozenset(rng.sample(atoms, k))
            conc = rng.choice(atoms)
            rules.append(HornRule(f"r{i}", prems, conc))
        rng.shuffle(rules)
        init = set(rng.sample(atoms, rng.randint(0, max(1, n_atoms // 3))))

        eng = WatchedRuleEngine(rules)
        # Call PRODUCTION closure() method directly — NO duplicated logic!
        res = eng.closure(init, record_proofs=(w % 10 == 0))
        _, ref_facts = reference_fixpoint_horn(rules, init, atoms[0])

        if res.completed and not res.budget_exhausted and res.derived_facts == ref_facts:
            matches += 1
        if res.proofs is not None:
            # Verify every proven fact traces to valid rule premises
            ok_proof = all(
                (f in init if src[0] == "__FACT__" else set(src[1]).issubset(res.derived_facts))
                for f, src in res.proofs.items()
            )
            if ok_proof:
                proof_checks += 1
        if w == 0:
            # Verify budget exhaustion is strictly distinguished from 'unknown'
            br = eng.closure(init, max_rules_examined=1)
            if br.budget_exhausted and not br.completed and br.status_for("unreachable_xyz") == "budget_exhausted":
                budget_checks += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    out = {
        "n_worlds": n_worlds,
        "exact_production_closure_matches": matches,
        "equivalence_rate": round(matches / n_worlds, 4),
        "proof_audits_passed": proof_checks,
        "budget_exhausted_status_distinguished": budget_checks == 1,
        "elapsed_ms": round(elapsed_ms, 2),
    }
    Path("docs/concept_production_closure_audit.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 1. Production Closure Audit (1,000 worlds): {matches}/{n_worlds} ({out['equivalence_rate']:.3f}) | {elapsed_ms:.1f}ms ===")
    return out


# =====================================================================
# 2. Object-Centric Representation & Spatial Primitive Validation
# =====================================================================
def exp2_object_representation_and_spatial_ops() -> tuple[dict, dict]:
    # Multi-resolution scene: hollow frame enclosing an inner dot + separate same-shape L-shapes
    scene_grid: Grid = (
        (2, 2, 2, 2, 2, 0, 0, 0),
        (2, 0, 0, 0, 2, 0, 3, 0),
        (2, 0, 4, 0, 2, 0, 3, 3),
        (2, 0, 0, 0, 2, 0, 0, 0),
        (2, 2, 2, 2, 2, 0, 0, 0),
        (0, 0, 0, 0, 0, 5, 5, 0),
        (0, 0, 0, 0, 0, 0, 5, 0),
    )
    rep = analyze_scene(scene_grid, scene_id="demo", connectivity=4, multicolor=False, background=0)
    preds = Counter(r.predicate for r in rep.relations)
    objs_by_col = {o.primary_color: o for o in rep.objects}
    rot_equiv = same_shape(
        objs_by_col[3], objs_by_col[5],
        ignore_translation=True, ignore_rotation=True, ignore_reflection=True, ignore_color=True,
    )
    strict_eq = same_shape(
        objs_by_col[3], objs_by_col[5],
        ignore_translation=False, ignore_rotation=False, ignore_reflection=False, ignore_color=False,
    )
    # Non-zero background test
    nz_grid: Grid = (
        (8, 8, 8, 8),
        (8, 1, 1, 8),
        (8, 8, 8, 8),
    )
    nz_objs = extract_objects(nz_grid, background=None, scene_id="nz")

    # Multicolor 8-connected test
    mc_grid: Grid = (
        (1, 0, 0),
        (0, 2, 0),
        (0, 0, 0),
    )
    mc4 = extract_objects(mc_grid, connectivity=4, multicolor=True, background=0)
    mc8 = extract_objects(mc_grid, connectivity=8, multicolor=True, background=0)

    obj_out = {
        "objects_detected": len(rep.objects),
        "frame_holes_detected": objs_by_col[2].holes,
        "encloses_relation_count": preds[CONCEPT_URIS["encloses"]],
        "left_of_relation_count": preds[CONCEPT_URIS["left_of"]],
        "same_shape_with_rot_ref_ignore_color": rot_equiv,
        "same_shape_strict_exact": strict_eq,
        "nonzero_background_objects_extracted": len(nz_objs),
        "multicolor_4conn_count": len(mc4),
        "multicolor_8conn_count": len(mc8),
        "canonical_uri_sample": objs_by_col[2].concept_uri,
        "distinct_local_ids": all(o.local_id.startswith("demo.obj_") for o in rep.objects),
    }
    Path("docs/concept_object_representation.json").write_text(json.dumps(obj_out, indent=2), encoding="utf-8")

    # Spatial op validation: rectangular rotation & explicit InvalidOperation
    rect: Grid = ((1, 2, 3), (4, 5, 6))
    r90 = rot90_rect(rect)
    inv_mask = apply_object_masked(rect, 1, rot90_rect)
    spatial_out = {
        "rect_rot90_shape": [len(r90), len(r90[0])],
        "rect_rot90_valid": r90 == ((4, 1), (5, 2), (6, 3)),
        "masked_rect_rot90_returns_invalid_op": isinstance(inv_mask, InvalidOperation),
        "invalid_op_reason": inv_mask.reason if isinstance(inv_mask, InvalidOperation) else None,
        "invalid_scale_returns_invalid_op": isinstance(scale_k(rect, 99), InvalidOperation),
        "n_spatial_primitives": len(SPATIAL_PRIMITIVES),
    }
    Path("docs/concept_spatial_primitive_validation.json").write_text(json.dumps(spatial_out, indent=2), encoding="utf-8")
    print(f"=== 2. Object Perception & Spatial Ops ===")
    print(f"objs={len(rep.objects)} | holes={objs_by_col[2].holes} | encloses={preds[CONCEPT_URIS['encloses']]} | rot_equiv={rot_equiv} | rect_inv={isinstance(inv_mask, InvalidOperation)}")
    return obj_out, spatial_out


# =====================================================================
# 3. End-to-End Autonomous Acquisition Loop & Binding Tournament
# =====================================================================
def _make_color_masked_task(color: int, distractor: int, op_name: str, seed: int) -> tuple[list[tuple[Grid, Grid]], Grid, Grid]:
    rng = random.Random(seed)
    fn = SPATIAL_PRIMITIVES[op_name]
    def _gen() -> tuple[Grid, Grid]:
        g = [[0] * 5 for _ in range(5)]
        # Place asymmetric L-shape in target color
        for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
            g[r][c] = color
        # Place a fixed distractor cell in another color
        dr, dc = rng.choice([(4, 4), (3, 4), (4, 3)])
        g[dr][dc] = distractor
        inp = tuple(tuple(row) for row in g)
        out = apply_object_masked(inp, color, fn)
        assert not isinstance(out, InvalidOperation)
        return inp, out
    demos = [_gen(), _gen()]
    ti, to = _gen()
    return demos, ti, to


def exp3_autonomous_acquisition_and_binding_tournament() -> tuple[dict, dict]:
    # Acquisition tasks (NO human-supplied programs, colors, or token IDs!)
    acq_tasks = [
        _make_color_masked_task(1, 9, "rot90", 101)[0],
        _make_color_masked_task(2, 9, "rot90", 102)[0],
        _make_color_masked_task(7, 8, "flip_h", 103)[0],  # mixed distractor op!
    ]
    acq_budget = SearchBudget(max_candidates=500)
    discovered = []
    for demos in acq_tasks:
        prog = synthesize_concrete_program(demos, budget=acq_budget)
        if prog is not None:
            discovered.append(prog)

    lib = CognitiveTokenLibrary()
    promo = discover_and_promote_abstractions(discovered, lib, min_support=2, max_vars=1)

    # Save JSON and verify cross-process restoration + autonomous binding on unseen color=4
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "acq_tokens.json"
        n_bytes = lib.save_json(jp)
        test_demos, test_in, test_out = _make_color_masked_task(4, 8, "rot90", 404)
        sub_code = (
            "import json, sys; from pathlib import Path; "
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
            "from concept.tokens.acquisition_loop import solve_with_cognitive_tokens; "
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1]); "
            "p = json.loads(sys.argv[2]); "
            "demos = [(tuple(map(tuple, i)), tuple(map(tuple, o))) for i, o in p['demos']]; "
            "ti = tuple(map(tuple, p['ti'])); to = tuple(map(tuple, p['to'])); "
            "pred, expr, binds = solve_with_cognitive_tokens(demos, ti, lib, binding_strategy='property_diff'); "
            "print(json.dumps({'ok': pred == to, 'binds': binds, 'expr': expr.pretty() if expr else None, 'torch': 'torch' in sys.modules}))"
        )
        payload = json.dumps({"demos": test_demos, "ti": test_in, "to": test_out})
        proc = subprocess.run([sys.executable, "-c", sub_code, str(jp), payload], capture_output=True, text=True, check=True)
        cross_res = json.loads(proc.stdout.strip())

    # Evaluate held-out unseen colors (3, 4, 5, 6) with 4 extra distractor colors present!
    unseen_colors = (3, 4, 5, 6)
    fresh_solved = fresh_cands = 0
    fixed_solved = 0
    exh_solved = exh_binds = 0
    pd_solved = pd_binds = 0

    for idx, col in enumerate(unseen_colors):
        demos, ti, to = _make_color_masked_task(col, 9, "rot90", 500 + idx)
        # Add 3 extra static distractor colors to test binding efficiency
        def _add_distractors(g: Grid) -> Grid:
            m = [list(r) for r in g]
            for pos, dc in (((0, 4), 1), ((1, 4), 2), ((2, 4), 7)):
                if m[pos[0]][pos[1]] == 0:
                    m[pos[0]][pos[1]] = dc
            return tuple(tuple(r) for r in m)
        demos = [(_add_distractors(i), _add_distractors(o)) for i, o in demos]
        ti = _add_distractors(ti)
        to = _add_distractors(to)

        # A. Fresh primitive solver
        fb = SearchBudget(max_candidates=200)
        fp = synthesize_concrete_program(demos, budget=fb)
        fresh_cands += fb.candidates_evaluated
        if fp and execute_expr(fp, ti, SPATIAL_PRIMITIVES, lambda g, c, fn: apply_object_masked(g, c, fn)) == to:
            fresh_solved += 1

        # B. Fixed macro (only colors 1, 2 acquired)
        if any(
            all(execute_expr(p, i, SPATIAL_PRIMITIVES, lambda g, c, fn: apply_object_masked(g, c, fn)) == o for i, o in demos)
            for p in discovered
        ):
            fixed_solved += 1

        # D1. Autonomous parameterized token — exhaustive binding
        pred_e, _, be = solve_with_cognitive_tokens(demos, ti, lib, binding_strategy="exhaustive")
        exh_binds += be
        if pred_e == to:
            exh_solved += 1

        # D2. Autonomous parameterized token — property_diff binding
        pred_p, _, bp = solve_with_cognitive_tokens(demos, ti, lib, binding_strategy="property_diff")
        pd_binds += bp
        if pred_p == to:
            pd_solved += 1

    # Verify transitive cascade invalidation (A -> B -> C)
    inv_lib = CognitiveTokenLibrary()
    inv_lib.register(CognitiveToken("tok:A", ExprNode("PRIM", ("rot90",)), (), dependencies=("prim:rot90",)))
    inv_lib.register(CognitiveToken("tok:B", ExprNode("CALL", ("tok:A",)), (), dependencies=("tok:A",)))
    inv_lib.register(CognitiveToken("tok:C", ExprNode("CALL", ("tok:B",)), (), dependencies=("tok:B",)))
    cascaded = inv_lib.invalidate_dependency("prim:rot90")

    acq_out = {
        "discovered_programs": [p.pretty() for p in discovered],
        "clusters_formed": promo.clusters_formed,
        "pairs_considered": promo.pairs_considered,
        "promoted_tokens": promo.promoted,
        "rejected": promo.rejected,
        "serialized_json_bytes": n_bytes,
        "cross_process_restore": cross_res,
        "transitive_invalidation_removed": cascaded,
    }
    bind_out = {
        "unseen_colors": list(unseen_colors),
        "fresh_primitive_solved": fresh_solved,
        "fresh_primitive_candidates": fresh_cands,
        "fixed_macro_solved": fixed_solved,
        "token_exhaustive_solved": exh_solved,
        "token_exhaustive_bindings": exh_binds,
        "token_property_diff_solved": pd_solved,
        "token_property_diff_bindings": pd_binds,
    }
    Path("docs/concept_autonomous_acquisition_v2.json").write_text(json.dumps(acq_out, indent=2), encoding="utf-8")
    Path("docs/concept_parameter_binding_tournament.json").write_text(json.dumps(bind_out, indent=2), encoding="utf-8")
    print(f"=== 3. Autonomous Acquisition & Binding Tournament ===")
    print(f"discovered={len(discovered)} | promoted={promo.promoted} | cross_proc={cross_res} | cascade={cascaded}")
    print(f"Fresh={fresh_solved}/4 ({fresh_cands} cands) | Fixed={fixed_solved}/4 | Exh={exh_solved}/4 ({exh_binds} binds) | PropDiff={pd_solved}/4 ({pd_binds} binds)")
    return acq_out, bind_out


# =====================================================================
# 4. External ARC-AGI-1 Evaluation (Dev 50 + Disjoint Frozen Held-Out 50)
# =====================================================================
def _to_grid(mat: list[list[int]]) -> Grid:
    return tuple(tuple(int(v) for v in row) for row in mat)


def _solve_adaptive_budgeted(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    budget: SearchBudget,
) -> tuple[Grid | None, str | None]:
    """General multi-resolution solver with ONE shared SearchBudget across all stages.

    Zero ARC-specific hacks — only general spatial, object, and color primitives.
    """
    # Stage 1: Global spatial primitives (including dimension-changing ops!)
    for name, fn in SPATIAL_PRIMITIVES.items():
        if not budget.charge_candidate():
            return None, None
        budget.primitive_ops_executed += len(demos)
        if name.startswith("extract_"):
            budget.object_extractions += len(demos)
        ok = True
        for inp, out in demos:
            res = fn(inp)
            if isinstance(res, InvalidOperation) or res != out:
                ok = False
                break
        if ok:
            pred = fn(test_in)
            if not isinstance(pred, InvalidOperation):
                return pred, f"global:{name}"

    # Stage 2: General color-swap & single-color recolor (only if same dims)
    same_dims = all(len(i) == len(o) and len(i[0]) == len(o[0]) for i, o in demos)
    if same_dims:
        in_cols = sorted({v for i, _ in demos for r in i for v in r})
        out_cols = sorted({v for _, o in demos for r in o for v in r})
        all_cols = sorted(set(in_cols) | set(out_cols))
        for i_idx in range(len(all_cols)):
            for j_idx in range(i_idx + 1, len(all_cols)):
                if not budget.charge_candidate():
                    return None, None
                c1, c2 = all_cols[i_idx], all_cols[j_idx]
                budget.primitive_ops_executed += len(demos)
                if all(color_swap(inp, c1, c2) == out for inp, out in demos):
                    return color_swap(test_in, c1, c2), f"color_swap:{c1}<->{c2}"

        # Stage 3: Fill enclosed holes with inferred color
        new_cols = [c for c in out_cols if c != 0]
        for fc in new_cols:
            if not budget.charge_candidate():
                return None, None
            budget.object_extractions += len(demos)
            budget.primitive_ops_executed += len(demos)
            if all(fill_enclosed_holes(inp, fc) == out for inp, out in demos):
                return fill_enclosed_holes(test_in, fc), f"fill_holes:{fc}"

        # Stage 4: Single-color masked spatial transforms
        nz_cols = [c for c in in_cols if c != 0]
        for name in ("rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose"):
            fn = SPATIAL_PRIMITIVES[name]
            for c in nz_cols:
                if not budget.charge_candidate():
                    return None, None
                budget.primitive_ops_executed += len(demos)
                ok = True
                for inp, out in demos:
                    res = apply_object_masked(inp, c, fn)  # type: ignore[arg-type]
                    if isinstance(res, InvalidOperation) or res != out:
                        ok = False
                        break
                if ok:
                    pred = apply_object_masked(test_in, c, fn)  # type: ignore[arg-type]
                    if not isinstance(pred, InvalidOperation):
                        return pred, f"masked:{name}(c={c})"

    # Stage 5: General separator-split AND overlay (handles dimension change!)
    if not same_dims:
        in_cols = sorted({v for i, _ in demos for r in i for v in r if v != 0})
        out_cols = sorted({v for _, o in demos for r in o for v in r if v != 0})
        if len(out_cols) == 1:
            oc = out_cols[0]
            for sc in in_cols:
                if not budget.charge_candidate():
                    return None, None
                budget.primitive_ops_executed += len(demos)
                ok = True
                for inp, out in demos:
                    res = split_halves_overlay_or(inp, sc, oc)
                    if isinstance(res, InvalidOperation) or res != out:
                        ok = False
                        break
                if ok:
                    pred = split_halves_overlay_or(test_in, sc, oc)
                    if not isinstance(pred, InvalidOperation):
                        return pred, f"split_and_overlay:sep={sc},out={oc}"

    return None, None


def _eval_arc_dir(task_dir: Path, max_candidates: int = 1000) -> dict:
    files = sorted(task_dir.glob("*.json"))
    solved = 0
    solved_ids: list[str] = []
    solved_ops: dict[str, str] = {}
    dim_change_total = 0
    dim_change_solved = 0
    total_cands = 0
    total_prim_ops = 0
    budget_exhausted_count = 0
    failures: Counter = Counter()
    t0 = time.perf_counter()

    for fp in files:
        task = json.loads(fp.read_text(encoding="utf-8"))
        demos = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["train"]]
        test_pairs = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["test"]]
        dim_change = any(len(i) != len(o) or len(i[0]) != len(o[0]) for i, o in demos)
        if dim_change:
            dim_change_total += 1

        budget = SearchBudget(max_candidates=max_candidates)
        all_ok = True
        found_any = True
        chosen_op = ""
        for ti, to in test_pairs:
            pred, op_str = _solve_adaptive_budgeted(demos, ti, budget)
            if pred is None:
                found_any = False
                all_ok = False
                break
            chosen_op = op_str or ""
            if pred != to:
                all_ok = False

        total_cands += budget.candidates_evaluated
        total_prim_ops += budget.primitive_ops_executed
        if budget.exhausted():
            budget_exhausted_count += 1

        if all_ok:
            solved += 1
            solved_ids.append(fp.stem)
            solved_ops[fp.stem] = chosen_op
            if dim_change:
                dim_change_solved += 1
        elif budget.exhausted():
            failures["search_budget_exhausted"] += 1
        elif not found_any:
            if dim_change:
                failures["unsupported_dim_change_composition"] += 1
            else:
                failures["missing_primitive_or_composition"] += 1
        else:
            failures["demo_consistent_but_test_mismatch"] += 1

    elapsed_s = time.perf_counter() - t0
    return {
        "tasks_evaluated": len(files),
        "budget_max_candidates": max_candidates,
        "solved": solved,
        "solve_rate": round(solved / len(files), 4) if files else 0.0,
        "dim_change_tasks": dim_change_total,
        "dim_change_solved": dim_change_solved,
        "solved_task_ids": solved_ids,
        "solved_programs": solved_ops,
        "total_candidates_evaluated": total_cands,
        "total_primitive_ops_executed": total_prim_ops,
        "budget_exhausted_tasks": budget_exhausted_count,
        "failure_taxonomy": dict(failures),
        "elapsed_seconds": round(elapsed_s, 3),
    }


def exp4_arc_development_and_heldout_eval() -> tuple[dict, dict, dict]:
    dev_dir = Path("data/arc_agi_1_sample50")
    held_dir = Path("data/arc_agi_1_heldout50")

    dev_100 = _eval_arc_dir(dev_dir, max_candidates=100)
    dev_1000 = _eval_arc_dir(dev_dir, max_candidates=1000)
    dev_out = {
        "split": "development_visible_cycle12",
        "manifest": "docs/arc_dev_manifest_v1.json",
        "cycle12_baseline_solved": 3,
        "budget_100": dev_100,
        "budget_1000": dev_1000,
    }
    Path("docs/concept_arc_development_v2.json").write_text(json.dumps(dev_out, indent=2), encoding="utf-8")

    # Frozen held-out evaluation (run ONCE, zero inspection of individual held-out tasks!)
    held_1000 = _eval_arc_dir(held_dir, max_candidates=1000)
    held_out = {
        "split": "held_out_cycle13_frozen",
        "manifest": "docs/arc_heldout_manifest_v1.json",
        "disjoint_from_dev": True,
        "budget_1000": held_1000,
    }
    Path("docs/concept_arc_heldout_v1.json").write_text(json.dumps(held_out, indent=2), encoding="utf-8")

    autopsy = {
        "dev_failure_taxonomy": dev_1000["failure_taxonomy"],
        "heldout_failure_taxonomy": held_1000["failure_taxonomy"],
        "dev_dim_change_solved_of_total": f"{dev_1000['dim_change_solved']}/{dev_1000['dim_change_tasks']}",
        "heldout_dim_change_solved_of_total": f"{held_1000['dim_change_solved']}/{held_1000['dim_change_tasks']}",
    }
    Path("docs/concept_arc_failure_autopsy_v2.json").write_text(json.dumps(autopsy, indent=2), encoding="utf-8")

    print(f"=== 4. ARC-AGI-1 Evaluation (Dev 50 + Frozen Held-Out 50) ===")
    print(f"Dev (b=100)     : {dev_100['solved']}/50 ({dev_100['solve_rate']:.3f}) | dim_change={dev_100['dim_change_solved']}/{dev_100['dim_change_tasks']}")
    print(f"Dev (b=1000)    : {dev_1000['solved']}/50 ({dev_1000['solve_rate']:.3f}) | ops={dev_1000['solved_programs']}")
    print(f"Held-out (b=1000): {held_1000['solved']}/50 ({held_1000['solve_rate']:.3f}) | dim_change={held_1000['dim_change_solved']}/{held_1000['dim_change_tasks']}")
    return dev_out, held_out, autopsy


# =====================================================================
# 5. MacBook Subprocess Efficiency Profile V5 (Pure Python, zero PyTorch)
# =====================================================================
def exp5_macbook_profile_v5() -> dict:
    code = (
        "import json, resource, sys, time; "
        "t0 = time.perf_counter(); "
        "from concept.perception.objects import analyze_scene; "
        "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
        "from concept.tokens.watched_engine import WatchedRuleEngine; "
        "startup_ms = (time.perf_counter() - t0) * 1000.0; "
        "rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024); "
        "print(json.dumps({'startup_ms': round(startup_ms, 2), 'peak_rss_mb': round(rss_mb, 2), 'torch_imported': 'torch' in sys.modules}))"
    )
    runs = []
    for _ in range(3):
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
        runs.append(json.loads(p.stdout.strip()))
    startups = sorted(r["startup_ms"] for r in runs)
    rss_vals = sorted(r["peak_rss_mb"] for r in runs)
    out = {
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "runs": runs,
        "median_startup_ms": startups[1],
        "median_peak_rss_mb": rss_vals[1],
        "torch_imported": any(r["torch_imported"] for r in runs),
    }
    Path("docs/concept_macbook_intelligence_profile_v5.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 5. MacBook Profile V5: startup={out['median_startup_ms']}ms | peak_rss={out['median_peak_rss_mb']} MB | torch={out['torch_imported']} ===")
    return out


def main() -> None:
    r1 = exp1_production_closure_audit(1000)
    r2_obj, r2_sp = exp2_object_representation_and_spatial_ops()
    r3_acq, r3_bind = exp3_autonomous_acquisition_and_binding_tournament()
    r4_dev, r4_held, r4_aut = exp4_arc_development_and_heldout_eval()
    r5 = exp5_macbook_profile_v5()
    summary = {
        "cycle": "autoresearch_cycle_13",
        "production_closure_audit": r1,
        "object_representation": r2_obj,
        "spatial_primitive_validation": r2_sp,
        "autonomous_acquisition": r3_acq,
        "parameter_binding_tournament": r3_bind,
        "arc_development": r4_dev,
        "arc_heldout": r4_held,
        "arc_failure_autopsy": r4_aut,
        "macbook_profile_v5": r5,
    }
    Path("docs/concept_autoresearch_cycle13.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
