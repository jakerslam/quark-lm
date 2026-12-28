"""Quark Concept — Cycle 50: Progressive Intellectual Distillation & Adaptive Snowball Learning.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Autonomous Extraction & Transactional Canonical Restructuring (poly + rational!).
  2. Independent Counterfactual Utility Confirmation (pre-specified calibration ->
     disjoint mixed confirmation suite; reports BOTH active & archive bytes honestly!).
  3. Acquisition-Distillation Cadence Tournament (acquisition_only vs periodic_distill
     across a 2-round snowball stream!).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from time import perf_counter
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.distill import (
    distill_rewrite_sources,
    evaluate_counterfactual_utility,
    extract_shared_subtrees,
)
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-3, -1, 1, 2, 4, 6, 8)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _solve_raw(lr: ConsolidatingLearner, rows, *, excluded=frozenset(), budget=400, op_cap=100000):
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    w = Work(budget, op_cap)
    sc = UnifiedScheduler(
        lr.graph.lib, lr.graph.domains, index=lr.index, recent_reserve=0,
        diversity_activation=True, residual_join=True,
        memoize_calls=True, goal_directed_complement=True,
        retrieval_rounds=2, property_index=pi,
    )
    try:
        expr, _ = sc.solve(rows[:5], ("x",), work=w, excluded=excluded)
    except Exhausted:
        expr = None
    ok = expr is not None and all(
        eval_math_expr(expr, e, lr.graph.lib, _max_depth=64) == y
        for e, y in rows[5:]
    )
    return ok, expr, w.evaluated, w.spent()


# ---------------------------------------------------------------------------
# 1. Autonomous Extraction & Transactional Canonical Restructuring (Poly + Rational)
# ---------------------------------------------------------------------------

def run_extraction_and_restructure() -> dict[str, Any]:
    # 1a. Polynomial family (from empty learner!)
    lr = ConsolidatingLearner(incremental=True)
    poly_tasks = [
        ("p1", lambda v: v * v + 2 * v),
        ("p2", lambda v: v * v - 2 * v),
        ("p3", lambda v: (v + 1) ** 2),
        ("p4", lambda v: v * v - 1),
    ]
    for nm, fn in poly_tasks:
        rows = _samples_1d(fn)
        ok, expr, _, _ = _solve_raw(lr, rows)
        assert ok, nm
        lr.promote(nm, expr, ("x",), rows[5:])
    bytes_before = len(lr.serialize().encode("utf-8"))

    cands = extract_shared_subtrees(lr.graph, min_support=2, min_nodes=3)
    rewrites = []
    for c in cands[:2]:
        rw = distill_rewrite_sources(lr.graph, c["expr"], c["var_name"])
        rewrites.append(rw)
    lr.refresh()
    bytes_after = len(lr.serialize().encode("utf-8"))

    # Verify ALL rewritten sources survive v32 serialize -> restore -> execute!
    raw = lr.serialize()
    restored = ConsolidatingLearner.restore(raw, incremental=True, eval_max_depth=64)
    all_preserved = True
    for nm, fn in poly_tasks:
        src = restored.graph.sources[nm]
        if eval_math_expr(src.body, {"x": Fraction(11)}, restored.graph.lib, _max_depth=64) != Fraction(fn(11)):
            all_preserved = False

    # 1b. Non-polynomial rational family (proves structural generality!)
    lr_r = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    for nm, (c1, c2) in (("r12", (2, 3)), ("r15", (2, 5)), ("r35", (3, 5))):
        body = scope_math(E("ADD", (E("DIV", (1, E("ADD", (x, c1)))), E("DIV", (1, E("ADD", (x, c2)))))))
        rows = _samples_1d(lambda v, a=c1, b=c2: Fraction(1, v + a) + Fraction(1, v + b), xs=(-1, 1, 2, 4, 6, 8, 10))
        lr_r.graph.add_source(nm, body, "number", "rational_source", rows[5:], skip_expand_check=True)
    rat_cands = extract_shared_subtrees(lr_r.graph, min_support=2, min_nodes=3)

    return {
        "experiment": "cycle50_extraction_and_restructure",
        "poly_candidates": [{k: v for k, v in c.items() if k != "expr"} for c in cands],
        "poly_rewrites": rewrites,
        "poly_bytes_before": bytes_before,
        "poly_bytes_after_total": bytes_after,
        "poly_all_preserved_after_restore": all_preserved,
        "rational_candidates": [{k: v for k, v in c.items() if k != "expr"} for c in rat_cands],
        "ok": bool(cands) and all_preserved and bool(rat_cands) and all(r["ok"] for r in rewrites),
    }


# ---------------------------------------------------------------------------
# 2. Independent Counterfactual Utility Confirmation (Zero Post-Hoc Leakage!)
# ---------------------------------------------------------------------------

def run_utility_confirmation() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    t_sq = lr.promote("sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    t_dbl = lr.promote("dbl", E("ADD", (x, x)), ("x",), _samples_1d(lambda v: v + v)[5:])

    # Pre-specified calibration suite
    cal_tasks = [
        ("c_sq_x", _samples_1d(lambda v: v * v + v)),
        ("c_sq_1", _samples_1d(lambda v: v * v + 1)),
        ("c_sq_mx", _samples_1d(lambda v: v * v - v)),
    ]
    u_sq = evaluate_counterfactual_utility(lr, cal_tasks, t_sq)
    u_dbl = evaluate_counterfactual_utility(lr, cal_tasks, t_dbl)

    # Disjoint mixed confirmation suite (NEVER seen during calibration!)
    conf_tasks = [
        ("k_cub", _samples_1d(lambda v: v ** 3 + v)),
        ("k_cub_sq", _samples_1d(lambda v: (v ** 3 + v) ** 2)),
        ("k_2sq3", _samples_1d(lambda v: 2 * v * v + 3)),
        ("k_sq3x", _samples_1d(lambda v: v * v + 3 * v)),
        ("k_lin", _samples_1d(lambda v: 3 * v - 1)),
        ("k_rat", _samples_1d(lambda v: Fraction(1, v + 2))),
    ]
    conf_res = {}
    archived = frozenset(t for t, u in ((t_sq, u_sq), (t_dbl, u_dbl)) if not u["keep_active"])
    for arm, excl in (("all_active", frozenset()), ("utility_pruned", archived)):
        solved, ev_s, op_s = 0, 0, 0
        for _, rows in conf_tasks:
            ok, _, ev, op_c = _solve_raw(lr, rows, excluded=excl)
            solved += int(ok)
            ev_s += ev
            op_s += op_c
        conf_res[arm] = {"solved": f"{solved}/{len(conf_tasks)}", "evals": ev_s, "ops": op_s}

    return {
        "experiment": "cycle50_utility_confirmation",
        "calibration": {"sq": u_sq, "dbl": u_dbl},
        "archived_by_utility": sorted(archived),
        "confirmation": conf_res,
        "ok": u_sq["keep_active"] and conf_res["utility_pruned"]["ops"] <= conf_res["all_active"]["ops"],
    }


# ---------------------------------------------------------------------------
# 3. Acquisition-Distillation Cadence Tournament (2-Round Snowball Stream)
# ---------------------------------------------------------------------------

def run_snowball_cadence() -> dict[str, Any]:
    r1_tasks = [
        ("b1", lambda v: v * v + 2 * v),
        ("b2", lambda v: v * v - 2 * v),
        ("b3", lambda v: (v + 1) ** 2),
        ("b4", lambda v: v * v - 1),
    ]
    r2_tasks = [
        ("h1", lambda v: v ** 3 + v),
        ("h2", lambda v: 2 * v * v + 3),
        ("h3", lambda v: v * v + 3 * v),
        ("h4", lambda v: v * v - 3 * v + 1),
    ]
    out = {}
    for arm in ("A_acquisition_only", "B_periodic_distill"):
        lr = ConsolidatingLearner(incremental=True)
        t0 = perf_counter()
        r1_ops, r2_ops, distill_ops = 0, 0, 0
        solved_r2 = 0
        for nm, fn in r1_tasks:
            rows = _samples_1d(fn)
            ok, expr, _, op_c = _solve_raw(lr, rows)
            r1_ops += op_c
            if ok:
                lr.promote(nm, expr, ("x",), rows[5:])
        archived: set[str] = set()
        if arm == "B_periodic_distill":
            cands = extract_shared_subtrees(lr.graph, min_support=2, min_nodes=3)
            for c in cands[:2]:
                rw = distill_rewrite_sources(lr.graph, c["expr"], c["var_name"])
                if rw["ok"]:
                    tid = rw["token"]
                    cal = [
                        ("c1", _samples_1d(lambda v: v * v + v)),
                        ("c2", _samples_1d(lambda v: v * v - v)),
                    ]
                    u = evaluate_counterfactual_utility(lr, cal, tid)
                    distill_ops += u["with"]["ops"] + u["without"]["ops"]
                    if not u["keep_active"]:
                        archived.add(tid)
            lr.refresh()
        for nm, fn in r2_tasks:
            rows = _samples_1d(fn)
            ok, expr, _, op_c = _solve_raw(lr, rows, excluded=frozenset(archived))
            r2_ops += op_c
            solved_r2 += int(ok)
            if ok:
                lr.promote(nm, expr, ("x",), rows[5:])
        out[arm] = {
            "r1_ops": r1_ops,
            "distill_cal_ops": distill_ops,
            "r2_ops": r2_ops,
            "r2_solved": f"{solved_r2}/{len(r2_tasks)}",
            "archived_count": len(archived),
            "total_bytes_v32": len(lr.serialize().encode("utf-8")),
            "ms": round((perf_counter() - t0) * 1000.0, 2),
        }
    return {"experiment": "cycle50_snowball_cadence", "arms": out}


def main() -> None:
    print("=== Cycle 50.1: Autonomous Extraction & Transactional Canonical Restructuring ===")
    r1 = run_extraction_and_restructure()
    _write_json("concept_cycle50_distillation.json", r1)
    print(f"  ok={r1['ok']} | poly_cands={len(r1['poly_candidates'])} | rat_cands={len(r1['rational_candidates'])} | bytes: {r1['poly_bytes_before']} -> {r1['poly_bytes_after_total']} | preserved={r1['poly_all_preserved_after_restore']}")

    print("\n=== Cycle 50.2: Independent Counterfactual Utility Confirmation ===")
    r2 = run_utility_confirmation()
    _write_json("concept_cycle50_utility.json", r2)
    print(f"  sq_keep={r2['calibration']['sq']['keep_active']} (d_ops={r2['calibration']['sq']['delta_ops_saved']}) | dbl_keep={r2['calibration']['dbl']['keep_active']} (d_ops={r2['calibration']['dbl']['delta_ops_saved']})")
    print("  confirmation:", r2["confirmation"])

    print("\n=== Cycle 50.3: Acquisition-Distillation Cadence Tournament ===")
    r3 = run_snowball_cadence()
    _write_json("concept_cycle50_snowball.json", r3)
    for arm, v in r3["arms"].items():
        print(f"  {arm:20s} | r1={v['r1_ops']:5d} | cal={v['distill_cal_ops']:5d} | r2={v['r2_ops']:5d} | r2_ok={v['r2_solved']} | arch={v['archived_count']} | {v['total_bytes_v32']}B | {v['ms']}ms")

    _write_json("concept_autoresearch_cycle50.json", {
        "cycle": 50,
        "distillation": r1,
        "utility": r2,
        "snowball": r3,
    })
    print("\nSaved Cycle 50 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
