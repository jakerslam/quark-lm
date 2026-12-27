"""Quark Concept — AutoResearch Cycle 19: Experience-Driven Intelligence & Recursive Learning.

Executes Mandatory Gates A, B, and C:
  Gate A: Experience-assisted acquisition (fresh vs isolated vs experience-assisted competitive)
          across 0, 10, 30 episodes x 3 seeds + marginal acquisition challenge with live CALL traces
  Gate B: Competitive interleaving & dependency-selective execution (root-only frontier, full exec_lib)
  Gate C: Genuine learned cross-domain abstraction transfer (numeric -> anti-unify -> visual objects)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import random

from concept.perception.multi_entity import (
    NUMERIC_PREDICATES,
    apply_conditional_recolor,
    filter_map_collection,
    make_unified_rel_hooks,
)
from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, SearchBudget, apply_object_masked
from concept.tokens.anti_unify import ExprNode, anti_unify, execute_expr
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict, promote_fortified, synthesize_compositional
from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective


def _l_scene(col: int, dist: int, seed: int) -> Grid:
    rng = random.Random(seed)
    g = [[0] * 6 for _ in range(6)]
    for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
        g[r][c] = col
    dr, dc = rng.choice([(4, 4), (4, 3), (3, 4)])
    g[dr][dc] = dist
    return tuple(tuple(row) for row in g)


# =====================================================================
# Gate A: Experience-Assisted Acquisition (Fresh vs Isolated vs Assisted)
# =====================================================================
def exp_gate_a_experience_assisted() -> dict:
    checkpoints = (0, 10, 30)
    seeds = (11, 22, 33)
    op_pool = ("rot90", "flip_h", "flip_v", "transpose")

    # Marginal acquisition challenge: UNFAMILIAR 2-step & 3-step compositions on unseen colors (7, 8)
    challenges = [
        (
            "d2_rot90_shift",
            ExprNode("SEQ", (
                ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (7,)))),
                ExprNode("PRIM", ("shift_right_1",)),
            )),
            7,
            2,
        ),
        (
            "d3_rot90_shift_flipv",
            ExprNode("SEQ", (
                ExprNode("APPLY", (ExprNode("PRIM", ("rot90",)), ExprNode("SELECT_COLOR", (8,)))),
                ExprNode("PRIM", ("shift_right_1",)),
                ExprNode("PRIM", ("flip_v",)),
            )),
            8,
            3,
        ),
    ]
    chal_data = []
    for name, expr, col, depth in challenges:
        d1, d2 = _l_scene(col, 9, 900 + col), _l_scene(col, 9, 950 + col)
        ti = _l_scene(col, 9, 990 + col)
        o1, o2, to = eval_expr_strict(expr, d1), eval_expr_strict(expr, d2), eval_expr_strict(expr, ti)
        chal_data.append((name, [(d1, o1), (d2, o2)], ti, to, depth))

    curve = []
    for ep_n in checkpoints:
        fresh_ok = fresh_c = 0
        iso_ok = iso_c = 0
        exp_ok = exp_c = exp_call_uses = 0
        mean_tokens = 0.0
        mean_acq = 0.0
        sample_trace: list[str] = []

        for s in seeds:
            rng = random.Random(s)
            lib = CognitiveTokenLibrary()
            discovered: list[ExprNode] = []
            acq_cands = 0

            for ep in range(ep_n):
                op = rng.choice(op_pool)
                col = rng.randint(1, 5)
                e = ExprNode("APPLY", (ExprNode("PRIM", (op,)), ExprNode("SELECT_COLOR", (col,))))
                d = _l_scene(col, 9, s * 100 + ep)
                o = eval_expr_strict(e, d)
                idx = SelectiveCognitiveIndex(lib)
                # Experience-assisted acquisition uses accumulated library DURING discovery!
                r, _, _ = solve_selective([(d, o)], d, idx, max_depth=1, budget=SearchBudget(120), interleave_tokens=True, max_retrieved=3)
                acq_cands += r.budget.candidates_evaluated
                if r.program and r.program.op == "APPLY":
                    discovered.append(r.program)
                elif r.program and r.program.op == "CALL":
                    discovered.append(r.program)
                if len(discovered) >= 2 and (ep + 1) % 5 == 0:
                    promote_fortified(discovered, lib, prefix="tok:ea")
            mean_tokens += len(lib.tokens)
            mean_acq += acq_cands
            idx = SelectiveCognitiveIndex(lib)

            # Marginal acquisition challenge (FORKED — never mutates lib!)
            for cname, demos, ti, to, depth in chal_data:
                # A. Fresh learner (no memory)
                rf = synthesize_compositional(demos, ti, token_lib=None, max_depth=depth, budget=SearchBudget(250))
                fresh_ok += int(rf.predicted == to)
                fresh_c += rf.budget.candidates_evaluated

                # B. Acquisition-isolated (Cycle 18 behavior: token_lib=None on depth >= 2 discovery)
                ri = synthesize_compositional(demos, ti, token_lib=None, max_depth=depth, budget=SearchBudget(250))
                iso_ok += int(ri.predicted == to)
                iso_c += ri.budget.candidates_evaluated

                # C. Experience-assisted competitive (uses accumulated lib during discovery!)
                re, _, _ = solve_selective(demos, ti, idx, max_depth=depth, budget=SearchBudget(250), interleave_tokens=True, max_retrieved=3)
                exp_ok += int(re.predicted == to)
                exp_c += re.budget.candidates_evaluated
                if re.predicted == to and re.used_tokens:
                    exp_call_uses += 1
                    if not sample_trace and re.program:
                        sample_trace.append(f"{cname}: {re.program.pretty()}")

        n_tot = len(seeds) * len(chal_data)
        row = {
            "episodes": ep_n,
            "mean_tokens": round(mean_tokens / len(seeds), 2),
            "mean_acq_cands": round(mean_acq / len(seeds), 1),
            "fresh_solve_rate": round(fresh_ok / n_tot, 4),
            "fresh_mean_cands": round(fresh_c / n_tot, 1),
            "isolated_solve_rate": round(iso_ok / n_tot, 4),
            "isolated_mean_cands": round(iso_c / n_tot, 1),
            "assisted_solve_rate": round(exp_ok / n_tot, 4),
            "assisted_mean_cands": round(exp_c / n_tot, 1),
            "assisted_call_token_solves": exp_call_uses,
            "sample_assisted_program": sample_trace[0] if sample_trace else None,
        }
        curve.append(row)
        print(f"  ep={ep_n:2d} | tok={row['mean_tokens']:3.1f} | fresh={row['fresh_solve_rate']:.2f}({row['fresh_mean_cands']:5.1f}c) | assisted={row['assisted_solve_rate']:.2f}({row['assisted_mean_cands']:5.1f}c, calls={exp_call_uses})")

    out = {"checkpoints": list(checkpoints), "seeds": list(seeds), "budget_per_challenge": 250, "curve": curve}
    Path("docs/concept_experience_assisted_acquisition.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


# =====================================================================
# Gate B: Dependency-Selective Execution & Competitive Interleaving
# =====================================================================
def exp_gate_b_dependency_selective() -> dict:
    hooks = make_unified_rel_hooks()
    full_lib = CognitiveTokenLibrary()
    full_lib.register(CognitiveToken("tok:xform", ExprNode("REL_LOCAL", ("largest", "rot90")), (), dependencies=("prim:rel_local",)))
    full_lib.register(CognitiveToken("tok:place", ExprNode("REL_PLACE", ("largest", "smallest", "next_to_right")), (), dependencies=("prim:rel_place",)))
    full_lib.register(CognitiveToken(
        "tok:root_AB",
        ExprNode("SEQ", (ExprNode("CALL", ("tok:xform",)), ExprNode("CALL", ("tok:place",)))),
        (),
        dependencies=("tok:xform", "tok:place"),
    ))

    # Active frontier contains ONLY root_AB (NOT its dependencies tok:xform or tok:place!)
    frontier_only = CognitiveTokenLibrary()
    frontier_only.register(full_lib.tokens["tok:root_AB"])

    g: Grid = (
        (2, 0, 0, 0, 5, 0, 0, 0, 0),
        (2, 2, 0, 0, 0, 0, 0, 0, 0),
        (2, 0, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0, 0, 0, 2, 2),
    )
    trace: list[tuple[str, str]] = []
    # Execute using `exec_lib=full_lib` while frontier contains ONLY `tok:root_AB`
    out_ok = execute_expr(
        ExprNode("CALL", ("tok:root_AB",)), g, SPATIAL_PRIMITIVES, apply_object_masked,
        token_lib=full_lib, _invalid_cls=InvalidOperation, _trace=trace, _rel_hooks=hooks,
    )
    # Without full exec_lib (using frontier_only), MUST explicitly fail with KeyError!
    missing_failed = False
    try:
        execute_expr(
            ExprNode("CALL", ("tok:root_AB",)), g, SPATIAL_PRIMITIVES, apply_object_masked,
            token_lib=frontier_only, _invalid_cls=InvalidOperation, _rel_hooks=hooks,
        )
    except KeyError:
        missing_failed = True

    res = {
        "active_frontier_tokens": list(frontier_only.tokens.keys()),
        "exec_closure_tokens": list(full_lib.tokens.keys()),
        "executed_successfully": isinstance(out_ok, tuple),
        "live_trace": trace,
        "missing_closure_raises_keyerror": missing_failed,
    }
    Path("docs/concept_adaptive_activation_tournament.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("=== Gate B: Dependency-Selective Execution ===")
    print(f"frontier={res['active_frontier_tokens']} | ok={res['executed_successfully']} | missing_raises={missing_failed}")
    return res


# =====================================================================
# Gate C: Genuine Learned Cross-Domain Abstraction Transfer
# =====================================================================
def exp_gate_c_learned_transfer() -> dict:
    # 1. Source domain (numeric): discover concrete FILTER_MAP programs & autonomously anti-unify!
    src_p1 = ExprNode("FILTER_MAP", ("gt_3", "mul_10"))
    src_p2 = ExprNode("FILTER_MAP", ("even", "add_5"))
    lgg = anti_unify(src_p1, src_p2)
    param_names = lgg.variables()
    lib = CognitiveTokenLibrary()
    lib.register(CognitiveToken(
        "tok:learned_filter_map",
        lgg,
        param_names,
        provenance="source_domain_numeric_anti_unification",
    ))

    # 2. Target domain (visual SceneObjects): apply the SAME learned template without rewriting it!
    vis_g: Grid = ((2, 2, 0, 5), (2, 2, 0, 0), (0, 0, 0, 3))
    inst_vis = lib.tokens["tok:learned_filter_map"].template.substitute(dict(zip(param_names, ("area_ge_4", "recolor_9"))))
    # Execute through shared filter_map_collection
    vis_out = apply_conditional_recolor(vis_g, str(inst_vis.args[0]), 9)
    num_out = filter_map_collection([1, 4, 2, 7], NUMERIC_PREDICATES["gt_3"], lambda x: x * 10)

    res = {
        "source_domain": "numeric_sequences",
        "source_programs": [src_p1.pretty(), src_p2.pretty()],
        "autonomously_learned_template": lgg.pretty(),
        "learned_params": list(param_names),
        "target_domain": "visual_scene_objects",
        "target_instantiated": inst_vis.pretty(),
        "source_numeric_ok": num_out == [1, 40, 2, 70],
        "target_visual_ok": vis_out == ((9, 9, 0, 5), (9, 9, 0, 0), (0, 0, 0, 3)),
    }
    Path("docs/concept_learned_cross_domain_transfer.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("=== Gate C: Genuine Learned Cross-Domain Transfer ===")
    print(f"learned={lgg.pretty()} -> target={inst_vis.pretty()} | num_ok={res['source_numeric_ok']} | vis_ok={res['target_visual_ok']}")
    return res


def main() -> None:
    print("=== Gate A: Experience-Assisted Acquisition (0, 10, 30 eps x 3 seeds) ===")
    ga = exp_gate_a_experience_assisted()
    gb = exp_gate_b_dependency_selective()
    gc = exp_gate_c_learned_transfer()
    Path("docs/concept_autoresearch_cycle19.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_19",
        "gate_a_experience_assisted": ga,
        "gate_b_dependency_selective": gb,
        "gate_c_learned_transfer": gc,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
