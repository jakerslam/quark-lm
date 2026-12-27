"""Quark Concept — AutoResearch Cycle 20: Continuous Cognitive Growth & Complexity Frontier.

Runs:
  Gate A: 4-generation continuous acquisition (G1 -> G2 -> G3 -> G4) inside ONE ContinuousLearner
          + interrupt after G2 -> pure-JSON save -> resume G3 & G4 in fresh subprocess (zero PyTorch)
  Gate B: Complexity frontier (Levels 1, 2, 3, 4 on unseen colors/positions) — Fresh vs Experienced
  Gate C: Practical intelligence pilot (teach / solve / explain / save / load)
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

from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SearchBudget
from concept.tokens.anti_unify import ExprNode
from concept.tokens.compositional_solver import eval_expr_strict, synthesize_compositional
from concept.tokens.continuous_learner import ContinuousLearner


def _l_scene(col: int, dist: int, seed: int) -> Grid:
    rng = random.Random(seed)
    g = [[0] * 6 for _ in range(6)]
    for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
        g[r][c] = col
    dr, dc = rng.choice([(4, 4), (4, 3), (3, 4), (5, 4)])
    g[dr][dc] = dist
    return tuple(tuple(row) for row in g)


def _gen_expr(level: int, col: int) -> ExprNode:
    base = ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (col,))))
    if level == 1:
        return base
    if level == 2:
        return ExprNode("SEQ", (base, ExprNode("PRIM", ("shift_right_1",))))
    if level == 3:
        return ExprNode("SEQ", (base, ExprNode("PRIM", ("shift_right_1",)), ExprNode("PRIM", ("flip_v",))))
    return ExprNode("SEQ", (base, ExprNode("PRIM", ("shift_right_1",)), ExprNode("PRIM", ("flip_v",)), ExprNode("PRIM", ("flip_h",))))


def _make_demos(level: int, col: int, seed: int) -> tuple[list[tuple[Grid, Grid]], Grid, Grid]:
    e = _gen_expr(level, col)
    d1, d2, ti = _l_scene(col, 9, seed), _l_scene(col, 9, seed + 1), _l_scene(col, 9, seed + 2)
    o1, o2, to = eval_expr_strict(e, d1), eval_expr_strict(e, d2), eval_expr_strict(e, ti)
    assert not any(isinstance(x, InvalidOperation) for x in (o1, o2, to))
    return [(d1, o1), (d2, o2)], ti, to


# =====================================================================
# Gate A: 4-Gen Continuous Learning + Interrupt/Resume Equivalence
# =====================================================================
def exp_gate_a_continuous_4gen() -> tuple[dict, dict, ContinuousLearner]:
    learner = ContinuousLearner()
    mid_state_bytes = 0
    resume_res: dict = {}

    with tempfile.TemporaryDirectory() as td:
        mid_path = Path(td) / "mid_g2.json"
        # Gen 1 (colors 1, 2)
        for i, col in enumerate((1, 2)):
            demos, _, _ = _make_demos(1, col, 100 + i * 10)
            learner.observe_and_learn(demos, max_depth=1, budget_n=250, gen_prefix="tok:g1")
        # Gen 2 (colors 3, 4)
        for i, col in enumerate((3, 4)):
            demos, _, _ = _make_demos(2, col, 200 + i * 10)
            learner.observe_and_learn(demos, max_depth=2, budget_n=500, gen_prefix="tok:g2")

        # Interrupt & save checkpoint after G2!
        mid_state_bytes = learner.save(mid_path)

        # Uninterrupted continuation: Gen 3 (colors 5, 6) & Gen 4 (colors 1, 2)
        for i, col in enumerate((5, 6)):
            demos, _, _ = _make_demos(3, col, 300 + i * 10)
            learner.observe_and_learn(demos, max_depth=2, budget_n=600, gen_prefix="tok:g3")
        for i, col in enumerate((1, 2)):
            demos, _, _ = _make_demos(4, col, 400 + i * 10)
            learner.observe_and_learn(demos, max_depth=2, budget_n=600, gen_prefix="tok:g4")

        # Subprocess RESUME from G2 checkpoint (zero PyTorch!) and continue G3 & G4!
        sub_code = (
            "import json, sys\n"
            "from concept.tokens.continuous_learner import ContinuousLearner\n"
            "from concept.benchmarks.autoresearch_cycle20 import _make_demos\n"
            "L = ContinuousLearner.load(sys.argv[1])\n"
            "for i, col in enumerate((5, 6)):\n"
            "    d, _, _ = _make_demos(3, col, 300 + i * 10)\n"
            "    L.observe_and_learn(d, max_depth=2, budget_n=600, gen_prefix='tok:g3')\n"
            "for i, col in enumerate((1, 2)):\n"
            "    d, _, _ = _make_demos(4, col, 400 + i * 10)\n"
            "    L.observe_and_learn(d, max_depth=2, budget_n=600, gen_prefix='tok:g4')\n"
            "hd, hti, hto = _make_demos(4, 8, 8888)\n"
            "pred, prog, cands = L.solve(hd, hti, max_depth=2, budget_n=250)\n"
            "print(json.dumps({'ok': pred == hto, 'cands': cands, 'tokens': len(L.lib.tokens), 'max_depth': max((x['depth'] for x in L.lineage), default=0), 'prog': prog.pretty() if prog else None, 'torch': 'torch' in sys.modules}))\n"
        )
        resume_res = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(mid_path)], capture_output=True, text=True, check=True).stdout.strip())

    max_depth = max((x["depth"] for x in learner.lineage), default=0)
    max_exp = max((x["expanded_cost"] for x in learner.lineage), default=0)
    gate_a = {
        "episodes_total": learner.episode_count,
        "total_acq_candidates": learner.total_acq_candidates,
        "tokens_acquired": len(learner.lib.tokens),
        "max_dependency_depth": max_depth,
        "max_expanded_prim_cost": max_exp,
        "lineage": learner.lineage,
    }
    resume_out = {"mid_checkpoint_bytes": mid_state_bytes, "resumed_subprocess": resume_res}
    Path("docs/concept_continuous_acquisition.json").write_text(json.dumps(gate_a, indent=2), encoding="utf-8")
    Path("docs/concept_cognitive_lineages.json").write_text(json.dumps({"lineage": learner.lineage}, indent=2), encoding="utf-8")
    Path("docs/concept_persistent_learning_resume.json").write_text(json.dumps(resume_out, indent=2), encoding="utf-8")

    print("=== Gate A: 4-Gen Continuous Learning & Interrupt/Resume ===")
    print(f"tokens={len(learner.lib.tokens)} | max_depth={max_depth} | max_expanded_cost={max_exp} | total_acq={learner.total_acq_candidates} c")
    print(f"Resumed subprocess ({mid_state_bytes} B mid): {resume_res}")
    return gate_a, resume_out, learner


# =====================================================================
# Gate B: Complexity Frontier (Levels 1, 2, 3, 4 — Fresh vs Experienced)
# =====================================================================
def exp_gate_b_complexity_frontier(learner: ContinuousLearner) -> dict:
    rows = []
    unseen_cols = (7, 8, 9)
    for lvl in (1, 2, 3, 4):
        f_ok = f_c = e_ok = e_c = 0
        for col in unseen_cols:
            if col == 9:
                # Use distractor color 8 so target color 9 is distinct
                e = _gen_expr(lvl, 9)
                d1, d2, ti = _l_scene(9, 4, 700 + lvl), _l_scene(9, 4, 710 + lvl), _l_scene(9, 4, 720 + lvl)
                demos = [(d1, eval_expr_strict(e, d1)), (d2, eval_expr_strict(e, d2))]
                to = eval_expr_strict(e, ti)
            else:
                demos, ti, to = _make_demos(lvl, col, 700 + lvl * 100 + col)

            rf = synthesize_compositional(demos, ti, token_lib=None, max_depth=lvl, budget=SearchBudget(250))
            f_ok += int(rf.predicted == to)
            f_c += rf.budget.candidates_evaluated

            pred_e, _, ce = learner.solve(demos, ti, max_depth=2, budget_n=250)
            e_ok += int(pred_e == to)
            e_c += ce

        n = len(unseen_cols)
        row = {
            "level": lvl,
            "fresh_solved": f_ok,
            "fresh_total": n,
            "fresh_mean_cands": round(f_c / n, 1),
            "experienced_solved": e_ok,
            "experienced_total": n,
            "experienced_mean_cands": round(e_c / n, 1),
        }
        rows.append(row)
        print(f"  L{lvl}: Fresh={f_ok}/{n} ({row['fresh_mean_cands']:5.1f} c) | Experienced={e_ok}/{n} ({row['experienced_mean_cands']:5.1f} c)")

    out = {"budget": 250, "unseen_colors": list(unseen_cols), "levels": rows}
    Path("docs/concept_complexity_frontier_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


# =====================================================================
# Gate C: Practical Intelligence Pilot (teach / solve / explain / save / load)
# =====================================================================
def exp_gate_c_practical_pilot() -> dict:
    teacher = ContinuousLearner()
    # Natural worked-example progression: teach L1 (rot90 on color) then L2 (rot90 + shift_right_1)
    l1_a, _, _ = _make_demos(1, 1, 480)
    l1_b, _, _ = _make_demos(1, 2, 490)
    l2_a, _, _ = _make_demos(2, 3, 500)
    l2_b, _, _ = _make_demos(2, 4, 520)
    promoted = teacher.teach([l1_a, l1_b, l2_a, l2_b], max_depth=2, budget_n=500)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "practical.json"
        n_bytes = teacher.save(p)
        student = ContinuousLearner.load(p)
        hd, hti, hto = _make_demos(2, 5, 555)
        pred, prog, cands = student.solve(hd, hti, max_depth=2, budget_n=250)
        explanation = student.explain(prog, hti) if prog is not None else None
    out = {
        "promoted_during_teach": promoted,
        "saved_bytes": n_bytes,
        "unseen_color5_solved": pred == hto,
        "unseen_color5_candidates": cands,
        "explanation": explanation,
    }
    Path("docs/concept_practical_intelligence_pilot.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Gate C: Practical Pilot (teach/solve/explain/save/load) ===")
    print(f"taught={promoted} | saved={n_bytes} B | unseen c=5: ok={out['unseen_color5_solved']} ({cands} c) | explain={explanation}")
    return out


def main() -> None:
    ga, gr, learner = exp_gate_a_continuous_4gen()
    print("=== Gate B: Complexity Frontier (L1-L4, unseen colors 7/8/9, b=250) ===")
    gb = exp_gate_b_complexity_frontier(learner)
    gc = exp_gate_c_practical_pilot()
    Path("docs/concept_autoresearch_cycle20.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_20",
        "gate_a_continuous_4gen": ga,
        "gate_a_resume": gr,
        "gate_b_complexity_frontier": gb,
        "gate_c_practical_pilot": gc,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
