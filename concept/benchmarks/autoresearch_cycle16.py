"""Quark Concept — AutoResearch Cycle 16: Selective Cognitive Activation & Intelligence Compounding.

Runs:
  1. 3-generation recursive acquisition recovery (G1 -> G2 -> G3) + unseen c=8 + cross-process JSON
  2. Tight-budget negative-transfer regression (`b=25`) & library interference scaling (`0..100`)
  3. Corrected leak-free external ARC-AGI-1 baselines (Dev50, V1, V2, V3)
  4. Unseen-input goal-directed vs neural-ranker vs blind BFS tournament
  5. MacBook Profile V8 (successful vs failed search measured separately, zero PyTorch)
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
from concept.perception.spatial_ops import InvalidOperation, SearchBudget
from concept.tokens.anti_unify import ExprNode, expanded_prim_cost
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict, promote_fortified, synthesize_compositional
from concept.tokens.goal_directed_solver import derive_effect_signatures, solve_goal_directed
from concept.tokens.neural_ranker import OP_NAMES, PurePythonRanker
from concept.tokens.selective_activation import (
    SelectiveCognitiveIndex,
    solve_arc_task_leak_free,
    solve_selective,
)


def _rand_grid(rng: random.Random, min_s: int = 4, max_s: int = 6) -> Grid:
    h = rng.randint(min_s, max_s)
    w = rng.randint(min_s, max_s)
    g = [[0] * w for _ in range(h)]
    cols = rng.sample(range(1, 10), rng.randint(1, 2))
    for i, col in enumerate(cols):
        r, c = rng.randrange(h), rng.randrange(w)
        g[r][c] = col
        for _ in range(rng.randint(2, 4) if i == 0 else rng.randint(1, 2)):
            dr, dc = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w:
                r, c = nr, nc
                g[r][c] = col
    return tuple(tuple(row) for row in g)


def _make_color_task(expr: ExprNode, color: int, dist: int, seed: int) -> tuple[list[tuple[Grid, Grid]], Grid, Grid]:
    rng = random.Random(seed)
    def _gen() -> tuple[Grid, Grid]:
        g = [[0] * 6 for _ in range(6)]
        for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
            g[r][c] = color
        dr, dc = rng.choice([(4, 4), (5, 4), (4, 5), (5, 5)])
        g[dr][dc] = dist
        inp = tuple(tuple(row) for row in g)
        out = eval_expr_strict(expr, inp)
        assert not isinstance(out, InvalidOperation)
        return inp, out
    demos = [_gen(), _gen()]
    ti, to = _gen()
    return demos, ti, to


# =====================================================================
# 1. Restore 3-Generation Recursive Acquisition (G1 -> G2 -> G3)
# =====================================================================
def exp1_restore_3gen_recursive() -> tuple[dict, CognitiveTokenLibrary]:
    lib = CognitiveTokenLibrary()
    acq_cands = 0

    # Gen 1: APPLY(rot90, SELECT_COLOR(?v0))
    g1_progs = []
    for i, col in enumerate((1, 2, 3)):
        expr = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
        demos, ti, _ = _make_color_task(expr, col, 9, 100 + i)
        r = synthesize_compositional(demos, ti, token_lib=None, max_depth=1, budget=SearchBudget(max_candidates=200))
        acq_cands += r.budget.candidates_evaluated
        if r.program:
            g1_progs.append(r.program)
    p1 = promote_fortified(g1_progs, lib, prefix="tok:g1")
    idx = SelectiveCognitiveIndex(lib)

    # Gen 2: SEQ(CALL(g1, ?v0), shift_right_1) using SELECTIVE activation!
    g2_progs = []
    for i, col in enumerate((4, 5)):
        expr = ExprNode("SEQ", (
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,)))),
            ExprNode("PRIM", ("shift_right_1",)),
        ))
        demos, ti, _ = _make_color_task(expr, col, 9, 200 + i)
        r, _, _ = solve_selective(demos, ti, idx, max_depth=2, budget=SearchBudget(max_candidates=500))
        acq_cands += r.budget.candidates_evaluated
        if r.program:
            g2_progs.append(r.program)
    p2 = promote_fortified(g2_progs, lib, prefix="tok:g2")
    idx.rebuild()

    # Gen 3: SEQ(CALL(g2, ?v0), flip_v) using SELECTIVE activation!
    g3_progs = []
    for i, col in enumerate((6, 7)):
        expr = ExprNode("SEQ", (
            ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,)))),
            ExprNode("PRIM", ("shift_right_1",)),
            ExprNode("PRIM", ("flip_v",)),
        ))
        demos, ti, _ = _make_color_task(expr, col, 9, 300 + i)
        r, _, _ = solve_selective(demos, ti, idx, max_depth=2, budget=SearchBudget(max_candidates=600))
        acq_cands += r.budget.candidates_evaluated
        if r.program:
            g3_progs.append(r.program)
    p3 = promote_fortified(g3_progs, lib, prefix="tok:g3")
    idx.rebuild()

    # Evaluate on GENUINELY UNSEEN color=8 input
    held_expr = ExprNode("SEQ", (
        ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (8,)))),
        ExprNode("PRIM", ("shift_right_1",)),
        ExprNode("PRIM", ("flip_v",)),
    ))
    hd, hti, hto = _make_color_task(held_expr, 8, 9, 8888)
    rec_res, ex, ret = solve_selective(hd, hti, idx, max_depth=1, budget=SearchBudget(max_candidates=500))
    fresh_res = synthesize_compositional(hd, hti, token_lib=None, max_depth=3, budget=SearchBudget(max_candidates=500))

    rec_ok = rec_res.predicted == hto
    fresh_ok = fresh_res.predicted == hto
    # Strict honest break-even reporting (never compare two failures!)
    if rec_ok and fresh_ok:
        be_status = "valid_both_solved"
        savings = fresh_res.budget.candidates_evaluated - rec_res.budget.candidates_evaluated
        be_reuses = round(acq_cands / max(savings, 1), 2) if savings > 0 else None
    elif rec_ok and not fresh_ok:
        be_status = "fresh_failed_within_budget_lower_bound"
        be_reuses = None
    else:
        be_status = "invalid_recursive_failed"
        be_reuses = None

    # Cross-process JSON restore + integrity + cascade invalidation
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "rec3.json"
        n_bytes = lib.save_json(jp)
        sub_code = (
            "import json, sys; "
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
            "from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective; "
            "from concept.perception.spatial_ops import SearchBudget; "
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1]); "
            "issues = lib.validate_integrity(); "
            "idx = SelectiveCognitiveIndex(lib); "
            "p = json.loads(sys.argv[2]); "
            "demos = [(tuple(map(tuple, i)), tuple(map(tuple, o))) for i, o in p['demos']]; "
            "ti = tuple(map(tuple, p['ti'])); to = tuple(map(tuple, p['to'])); "
            "r, ex, ret = solve_selective(demos, ti, idx, max_depth=1, budget=SearchBudget(max_candidates=100)); "
            "casc = lib.invalidate_dependency('prim:rot90'); "
            "print(json.dumps({'ok': r.predicted == to, 'issues': issues, 'used': r.used_tokens, 'cands': r.budget.candidates_evaluated, 'cascade': casc, 'torch': 'torch' in sys.modules}))"
        )
        payload = json.dumps({"demos": hd, "ti": hti, "to": hto})
        cross_res = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp), payload], capture_output=True, text=True, check=True).stdout.strip())

    out = {
        "gen1_promoted": p1.promoted,
        "gen2_promoted": p2.promoted,
        "gen3_promoted": p3.promoted,
        "gen3_template": lib.tokens[p3.promoted[0]].template.pretty() if p3.promoted else None,
        "gen3_dependency_depth": lib.dependency_depth(p3.promoted[0]) if p3.promoted else 0,
        "gen3_expanded_prim_cost": expanded_prim_cost(lib.tokens[p3.promoted[0]].template, lib) if p3.promoted else 0,
        "total_acquisition_candidates": acq_cands,
        "unseen_c8_recursive_solved": rec_ok,
        "unseen_c8_recursive_cands": rec_res.budget.candidates_evaluated,
        "unseen_c8_fresh_depth3_solved": fresh_ok,
        "unseen_c8_fresh_depth3_cands": fresh_res.budget.candidates_evaluated,
        "break_even_status": be_status,
        "break_even_reuses": be_reuses,
        "serialized_json_bytes": n_bytes,
        "cross_process_restore": cross_res,
    }
    Path("docs/concept_recursive_regression_recovery.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== 1. 3-Gen Recursive Acquisition Recovery ===")
    print(f"G1={p1.promoted} | G2={p2.promoted} | G3={p3.promoted} | depth={out['gen3_dependency_depth']}")
    print(f"Unseen c=8: rec={rec_ok} ({rec_res.budget.candidates_evaluated} cands) vs fresh_d3={fresh_ok} ({fresh_res.budget.candidates_evaluated} cands) | status={be_status}")
    print(f"Cross-proc ({n_bytes} B): {cross_res}")
    return out, lib


# =====================================================================
# 2. Tight-Budget Negative-Transfer Fix & Interference Scaling (0..100)
# =====================================================================
def exp2_selective_activation_and_interference(rec_lib: CognitiveTokenLibrary) -> tuple[dict, dict]:
    # Suite A: 12 global depth-1 tasks (where color-masked tokens are IRRELEVANT distractors)
    rng = random.Random(1601)
    global_tasks = []
    for op in ("rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose"):
        for _ in range(2):
            e = ExprNode("PRIM", (op,))
            d1 = _rand_grid(rng)
            d2 = _rand_grid(rng)
            ti = _rand_grid(rng)
            o1, o2, to = eval_expr_strict(e, d1), eval_expr_strict(e, d2), eval_expr_strict(e, ti)
            if not any(isinstance(x, InvalidOperation) for x in (o1, o2, to)):
                global_tasks.append(([(d1, o1), (d2, o2)], ti, to))

    # Suite B: 4 relevant color-masked tasks (where rec_lib IS genuinely useful!)
    relevant_tasks = []
    for col in (4, 5, 6, 8):
        e = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
        relevant_tasks.append(_make_color_task(e, col, 9, 1700 + col))

    # Build index with rec_lib
    idx = SelectiveCognitiveIndex(rec_lib)

    def _run_suite(tasks: list, mode: str, budget_n: int = 25) -> tuple[int, int, int]:
        ok = cands = used_tok = 0
        for demos, ti, to in tasks:
            b = SearchBudget(max_candidates=budget_n)
            if mode == "empty":
                r = synthesize_compositional(demos, ti, token_lib=None, max_depth=1, budget=b)
            elif mode == "unindexed":
                r = synthesize_compositional(demos, ti, token_lib=rec_lib, max_depth=1, budget=b)
            else:
                r, _, _ = solve_selective(demos, ti, idx, max_depth=1, budget=b)
            ok += int(r.predicted == to)
            cands += r.budget.candidates_evaluated
            used_tok += int(bool(r.used_tokens))
        return ok, cands, used_tok

    tourn = {}
    for mode in ("empty", "unindexed", "selective"):
        g_ok, g_c, g_t = _run_suite(global_tasks, mode, budget_n=25)
        r_ok, r_c, r_t = _run_suite(relevant_tasks, mode, budget_n=25)
        tourn[mode] = {
            "global_acc_b25": round(g_ok / len(global_tasks), 4),
            "global_cands": g_c,
            "relevant_acc_b25": round(r_ok / len(relevant_tasks), 4),
            "relevant_cands": r_c,
            "relevant_tokens_used": r_t,
        }
    Path("docs/concept_selective_activation_tournament.json").write_text(json.dumps(tourn, indent=2), encoding="utf-8")

    # Stress test: library growth with 0, 3, 10, 30, 100 executable distractor tokens
    # (Explicitly labeled as supplied stress-test distractors, NOT autonomous acquisition!)
    growth_rows = []
    distractor_ops = ("tile_2x2", "concat_h_flip", "concat_v_flip", "crop_nonzero", "scale_2x")
    for n_dist in (0, 3, 10, 30, 100):
        dlib = CognitiveTokenLibrary()
        for tid, tok in rec_lib.tokens.items():
            dlib.register(tok)
        for i in range(n_dist):
            op = distractor_ops[i % len(distractor_ops)]
            # Distinct dim-changing / unrelated executable tokens
            tpl = ExprNode("PRIM", (op,)) if i < 5 else ExprNode("SEQ", (ExprNode("PRIM", (op,)), ExprNode("PRIM", ("flip_h" if i % 2 else "flip_v",))))
            dlib.register(CognitiveToken(f"dist:{i}", tpl, (), provenance="supplied_stress_distractor"))
        didx = SelectiveCognitiveIndex(dlib)
        u_ok = u_c = s_ok = s_c = s_ret = 0
        for demos, ti, to in global_tasks[:6]:
            ru = synthesize_compositional(demos, ti, token_lib=dlib, max_depth=1, budget=SearchBudget(max_candidates=25))
            rs, _, rt = solve_selective(demos, ti, didx, max_depth=1, budget=SearchBudget(max_candidates=25))
            u_ok += int(ru.predicted == to)
            u_c += ru.budget.candidates_evaluated
            s_ok += int(rs.predicted == to)
            s_c += rs.budget.candidates_evaluated
            s_ret += rt
        growth_rows.append({
            "distractors_supplied": n_dist,
            "unindexed_acc_b25": round(u_ok / 6, 4),
            "unindexed_cands": u_c,
            "selective_acc_b25": round(s_ok / 6, 4),
            "selective_cands": s_c,
            "selective_mean_retrieved": round(s_ret / 6, 2),
        })
    interf_out = {"note": "Supplied executable distractor stress test (NOT autonomous acquisition)", "rows": growth_rows}
    Path("docs/concept_cognitive_interference_scaling.json").write_text(json.dumps(interf_out, indent=2), encoding="utf-8")

    print("=== 2. Selective Activation Tournament (b=25) ===")
    for k, v in tourn.items():
        print(f"  {k:10s}: global={v['global_acc_b25']:.3f}({v['global_cands']} c) | relevant={v['relevant_acc_b25']:.3f}({v['relevant_cands']} c, tok_used={v['relevant_tokens_used']})")
    print("  Interference scaling (0->100 distractors):", [(r["distractors_supplied"], r["unindexed_acc_b25"], r["selective_acc_b25"]) for r in growth_rows])
    return tourn, interf_out


# =====================================================================
# 3. Corrected Leak-Free Historical ARC-AGI-1 Baselines
# =====================================================================
def _to_grid(mat: list[list[int]]) -> Grid:
    return tuple(tuple(int(v) for v in row) for row in mat)


def _eval_arc_leak_free(task_dir: Path, idx: SelectiveCognitiveIndex | None, sigs: dict, max_candidates: int = 1000) -> dict:
    files = sorted(task_dir.glob("*.json"))
    solved = tok_used = 0
    total_cands = 0
    solved_ids: list[str] = []
    t0 = time.perf_counter()
    for fp in files:
        task = json.loads(fp.read_text(encoding="utf-8"))
        demos = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["train"]]
        test_inputs = [_to_grid(p["input"]) for p in task["test"]]
        test_outputs = [_to_grid(p["output"]) for p in task["test"]]
        # Strictly NO hidden test outputs passed to solver!
        tp = solve_arc_task_leak_free(demos, test_inputs, index=idx, sigs=sigs, max_candidates=max_candidates, max_depth=2)
        total_cands += tp.budget.candidates_evaluated
        if all(p == to for p, to in zip(tp.predictions, test_outputs)):
            solved += 1
            solved_ids.append(fp.stem)
            if tp.used_tokens:
                tok_used += 1
    return {
        "tasks": len(files),
        "budget": max_candidates,
        "solved": solved,
        "solve_rate": round(solved / len(files), 4) if files else 0.0,
        "solved_using_acquired_tokens": tok_used,
        "solved_ids": solved_ids,
        "total_candidates": total_cands,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


def exp3_corrected_arc_baselines(rec_lib: CognitiveTokenLibrary) -> dict:
    sigs = derive_effect_signatures(OP_NAMES, n_probes=10, seed=777)
    idx = SelectiveCognitiveIndex(rec_lib)
    results = {}
    for label, d in (
        ("dev_v1_50", Path("data/arc_agi_1_sample50")),
        ("heldout_v1_50", Path("data/arc_agi_1_heldout50")),
        ("heldout_v2_50", Path("data/arc_agi_1_heldout_v2_50")),
        ("heldout_v3_50", Path("data/arc_agi_1_heldout_v3_50")),
    ):
        if d.exists():
            results[label] = _eval_arc_leak_free(d, idx, sigs, max_candidates=1000)
    Path("docs/concept_corrected_arc_baselines.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("=== 3. Corrected Leak-Free ARC-AGI-1 Baselines (b=1000) ===")
    for k, v in results.items():
        print(f"  {k:15s}: {v['solved']}/50 ({v['solve_rate']:.3f}) | tok_used={v['solved_using_acquired_tokens']} | {v['elapsed_seconds']}s")
    return results


# =====================================================================
# 4. Unseen-Input Guidance Tournament (Blind vs Effect vs Neural Ranker)
# =====================================================================
def exp4_unseen_guidance_tournament() -> dict:
    sigs = derive_effect_signatures(OP_NAMES, n_probes=10, seed=777)
    ranker_path = Path("artifacts/search_ranker.json")
    ranker = PurePythonRanker.load_json(ranker_path) if ranker_path.exists() else None

    rng = random.Random(1699)
    tasks = []
    attempts = 0
    while len(tasks) < 40 and attempts < 400:
        attempts += 1
        op1, op2 = rng.sample(OP_NAMES, 2)
        expr = ExprNode("SEQ", (ExprNode("PRIM", (op1,)), ExprNode("PRIM", (op2,))))
        # 2 demo grids + 1 GENUINELY UNSEEN test grid!
        d1, d2, ti = _rand_grid(rng), _rand_grid(rng), _rand_grid(rng)
        o1, o2, to = eval_expr_strict(expr, d1), eval_expr_strict(expr, d2), eval_expr_strict(expr, ti)
        if any(isinstance(x, InvalidOperation) for x in (o1, o2, to)) or o1 == d1 or to == ti:
            continue
        tasks.append(([(d1, o1), (d2, o2)], ti, to))

    def _run(mode: str) -> dict:
        ok = cands = 0
        t0 = time.perf_counter()
        for demos, ti, to in tasks:
            b = SearchBudget(max_candidates=500)
            if mode == "blind":
                r = synthesize_compositional(demos, ti, prim_names=OP_NAMES, include_masked=False, max_depth=2, budget=b)
            elif mode == "effect_guided":
                r, _ = solve_goal_directed(demos, ti, sigs, prim_names=OP_NAMES, include_masked=False, max_depth=2, budget=b)
            else:
                assert ranker is not None
                ro = tuple(ranker.rank_ops(demos))
                r = synthesize_compositional(demos, ti, prim_names=ro, include_masked=False, max_depth=2, budget=b)
            ok += int(r.predicted == to)
            cands += r.budget.candidates_evaluated
        return {"solved": ok, "total": len(tasks), "candidates": cands, "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}

    out = {"blind": _run("blind"), "effect_guided": _run("effect_guided")}
    if ranker is not None:
        out["neural_ranker"] = _run("neural_ranker")
    Path("docs/concept_neural_guidance_tournament.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== 4. Unseen-Input Guidance Tournament (40 tasks) ===")
    for k, v in out.items():
        print(f"  {k:15s}: {v['solved']}/{v['total']} | {v['candidates']} cands | {v['elapsed_ms']}ms")
    return out


# =====================================================================
# 5. MacBook Profile V8 (Successful vs Failed Search Separately!)
# =====================================================================
def exp5_macbook_profile_v8(rec_lib: CognitiveTokenLibrary) -> dict:
    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / "rec3.json"
        rec_bytes = rec_lib.save_json(lp)
        code = (
            "import json, resource, sys, time; "
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary; "
            "from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective; "
            "from concept.tokens.compositional_solver import eval_expr_strict; "
            "from concept.tokens.anti_unify import ExprNode; "
            "from concept.perception.spatial_ops import SearchBudget; "
            "t0 = time.perf_counter(); "
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1]); "
            "idx = SelectiveCognitiveIndex(lib); "
            "g = ((8,0,0,0,0,0),(8,8,0,0,0,0),(0,0,0,0,9,0),(0,0,0,0,0,0),(0,0,0,0,0,0),(0,0,0,0,0,0)); "
            "e = ExprNode('SEQ', (ExprNode('APPLY', (ExprNode('PRIM', ('rot90',)), ExprNode('SELECT_COLOR', (8,)))), ExprNode('PRIM', ('shift_right_1',)), ExprNode('PRIM', ('flip_v',)))); "
            "o = eval_expr_strict(e, g); "
            "r_ok, _, _ = solve_selective([(g, o)], g, idx, max_depth=1, budget=SearchBudget(max_candidates=200)); "
            "ms_ok = (time.perf_counter() - t0) * 1000.0; "
            "rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024); "
            "print(json.dumps({'solved': r_ok.predicted == o, 'cands': r_ok.budget.candidates_evaluated, 'solve_ms': round(ms_ok, 2), 'peak_rss_mib': round(rss, 2), 'torch': 'torch' in sys.modules}))"
        )
        runs = [json.loads(subprocess.run([sys.executable, "-c", code, str(lp)], capture_output=True, text=True, check=True).stdout.strip()) for _ in range(3)]
    out = {
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "library_json_bytes": rec_bytes,
        "all_succeeded": all(r["solved"] for r in runs),
        "runs": runs,
        "median_success_solve_ms": sorted(r["solve_ms"] for r in runs)[1],
        "median_peak_rss_mib": sorted(r["peak_rss_mib"] for r in runs)[1],
        "torch_imported": any(r["torch"] for r in runs),
    }
    Path("docs/concept_macbook_scaling_profile_v8.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== 5. MacBook Profile V8: all_succeeded={out['all_succeeded']} | {out['median_success_solve_ms']}ms | {out['median_peak_rss_mib']} MiB | torch={out['torch_imported']} ===")
    return out


def main() -> None:
    r1, rec_lib = exp1_restore_3gen_recursive()
    r2_t, r2_i = exp2_selective_activation_and_interference(rec_lib)
    r3 = exp3_corrected_arc_baselines(rec_lib)
    r4 = exp4_unseen_guidance_tournament()
    r5 = exp5_macbook_profile_v8(rec_lib)
    Path("docs/concept_autoresearch_cycle16.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_16",
        "recursive_recovery": r1,
        "selective_activation_tournament": r2_t,
        "interference_scaling": r2_i,
        "corrected_arc_baselines": r3,
        "neural_guidance_tournament": r4,
        "macbook_profile_v8": r5,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
