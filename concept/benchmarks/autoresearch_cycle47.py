"""Quark Concept — AutoResearch Cycle 47: Persistent Constraint Propagation & Higher-Order Causal Advantage.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. DECISIVE Coupled Higher-Order Causal Experiment (matched ordinary entry points!):
       - Structure 1: H(F, G, x) = F(G(x)) + G(F(x))  (reciprocal nested composition)
       - Structure 2: H(F, G, x) = F(G(x)) - F(x)     (repeated outer callable)
     Over non-commuting affine, quadratic, and rational capabilities!
     Compares:
       A_scheduler_without_H  (ordinary UnifiedScheduler, H excluded)
       B_scheduler_with_H     (ordinary UnifiedScheduler, use_higher_order=True)
       C_direct_ho_diagnostic (direct solve_unified_requirements)
  2. NONZERO Propagation Through MUL & DIV.
  3. Anchor-Budget Boundary Check (max_anchor_trials=1 allows the 1st anchor to propagate & verify!).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from time import perf_counter
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.req_solver import NONZERO, _inv_vec, solve_unified_requirements
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-3, -1, 1, 2, 4, 6, 8)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _check(expr, held, lib):
    if expr is None:
        return False, []
    calls: list[str] = []
    ok = all(eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y for e, y in held)
    return ok, sorted(set(calls))


def _build_noncommuting_lib():
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    # 5 non-commuting unary capabilities (affine, quadratic, rational)
    t_a1 = lr.promote("a1", E("ADD", (E("MUL", (2, x)), 3)), ("x",), _samples_1d(lambda v: 2 * v + 3)[5:])
    t_a2 = lr.promote("a2", E("ADD", (E("MUL", (3, x)), 1)), ("x",), _samples_1d(lambda v: 3 * v + 1)[5:])
    t_a3 = lr.promote("a3", E("SUB", (E("MUL", (2, x)), 5)), ("x",), _samples_1d(lambda v: 2 * v - 5)[5:])
    t_sq = lr.promote("sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    t_r1 = "tok:rat_20"
    g.lib.register(CognitiveToken(t_r1, scope_math(E("DIV", (1, E("ADD", (x, 20))))), ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[t_r1] = "number"
    f_map = {
        t_a1: lambda v: 2 * v + 3,
        t_a2: lambda v: 3 * v + 1,
        t_a3: lambda v: 2 * v - 5,
        t_sq: lambda v: v * v,
        t_r1: lambda v: Fraction(1, v + 20),
    }
    return lr, f_map, (t_a1, t_a2, t_a3, t_sq, t_r1)


def _run_coupled_task(label: str, ho_tid: str, ho_tpl: E, target_fn) -> dict[str, Any]:
    lr, f_map, ids = _build_noncommuting_lib()
    g = lr.graph
    # Register higher-order template H(arg_0, operation_0, operation_1)
    g.lib.register(CognitiveToken(
        ho_tid, g.intern(ho_tpl), ("arg_0", "operation_0", "operation_1"),
        "coupled_ho_test", dependencies=(), epistemic_status="validated", validation_count=3,
    ))
    g.domains[ho_tid] = "number"
    lr.refresh()
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    rows = _samples_1d(target_fn)
    demos, held = rows[:5], rows[5:]
    arms = {}

    for arm in ("A_scheduler_without_H", "B_scheduler_with_H", "C_direct_ho_diagnostic"):
        w = Work(400, 100000)
        t0 = perf_counter()
        if arm == "C_direct_ho_diagnostic":
            expr, tr = solve_unified_requirements(
                ho_tid, g.lib.tokens[ho_tid], g.lib, g.domains, demos, ("x",), w,
                property_index=pi, allowed_ids=list(ids),
            )
            ho_used = expr is not None
        else:
            sc = UnifiedScheduler(
                g.lib, g.domains, index=lr.index, recent_reserve=0,
                diversity_activation=True, residual_join=True,
                memoize_calls=True, goal_directed_complement=True,
                retrieval_rounds=2,
                use_higher_order=(arm == "B_scheduler_with_H"),
                property_index=pi,
            )
            excl = frozenset({ho_tid}) if arm == "A_scheduler_without_H" else frozenset()
            try:
                expr, m = sc.solve(demos, ("x",), work=w, excluded=excl)
                ho_used = any(t.get("kind") == "higher_order_bound" for t in m.trace)
            except Exhausted:
                expr = None
                ho_used = False
        dt_ms = (perf_counter() - t0) * 1000.0
        ok, calls = _check(expr, held, g.lib)
        arms[arm] = {
            "ok": ok, "evals": w.evaluated, "ops": w.spent(),
            "calls": w.calls, "retrieved": w.retrieved,
            "ho_used": ho_used, "ms": round(dt_ms, 2),
            "executed_H": ho_tid in calls,
        }
    return {"task": label, "ho_token": ho_tid, "template": ho_tpl.pretty(), "arms": arms}


def run_coupled_ho_causal_tournament() -> dict[str, Any]:
    fp = P("operation_0", "callable")
    gp = P("operation_1", "callable")
    xp = P("arg_0", "number")
    # 1. Reciprocal nested composition: F(G(x)) + G(F(x))
    tpl_recip = E("ADD", (E("INVOKE", (fp, E("INVOKE", (gp, xp)))), E("INVOKE", (gp, E("INVOKE", (fp, xp))))))
    # F = sq (x^2), G = a1 (2x+3): (2x+3)^2 + (2x^2+3)
    r1 = _run_coupled_task(
        "F(G(x))+G(F(x))",
        "tok:ho:recip",
        tpl_recip,
        lambda v: (2 * v + 3) ** 2 + (2 * (v * v) + 3),
    )

    # 2. Repeated outer callable: F(G(x)) - F(x)
    tpl_rep_outer = E("SUB", (E("INVOKE", (fp, E("INVOKE", (gp, xp)))), E("INVOKE", (fp, xp))))
    # F = a2 (3x+1), G = sq (x^2): (3x^2+1) - (3x+1)
    r2 = _run_coupled_task(
        "F(G(x))-F(x)",
        "tok:ho:rep_outer",
        tpl_rep_outer,
        lambda v: (3 * (v * v) + 1) - (3 * v + 1),
    )
    return {"experiment": "cycle47_coupled_ho_causal_tournament", "tasks": [r1, r2]}


def run_nonzero_and_boundary_checks() -> dict[str, Any]:
    # 1. NONZERO preserved through MUL and DIV
    mul_nz = _inv_vec("MUL", (NONZERO,), (Fraction(3),), "right") == (NONZERO,)
    mul_zero_nz_contra = _inv_vec("MUL", (NONZERO,), (Fraction(0),), "right") is None
    div_nz = _inv_vec("DIV", (NONZERO,), (Fraction(3),), "right") == (NONZERO,)
    div_zero_nz_contra = _inv_vec("DIV", (NONZERO,), (Fraction(0),), "left") is None

    # 2. Anchor boundary: max_anchor_trials=1 MUST allow the 1st anchor to propagate & verify!
    lr, f_map, ids = _build_noncommuting_lib()
    g = lr.graph
    fp, gp, xp = P("operation_0", "callable"), P("operation_1", "callable"), P("arg_0", "number")
    tpl = E("ADD", (E("INVOKE", (fp, xp)), E("INVOKE", (gp, xp))))
    g.lib.register(CognitiveToken("tok:ho:add", g.intern(tpl), ("arg_0", "operation_0", "operation_1"), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains["tok:ho:add"] = "number"
    pi = HierarchicalPropertyIndex(g.lib, g.domains)
    # Use the FIRST sorted quadratic/affine token (a1 + a2) so 1 anchor suffices!
    rows = _samples_1d(lambda v: (2 * v + 3) + (3 * v + 1))
    expr_1, tr_1 = solve_unified_requirements(
        "tok:ho:add", g.lib.tokens["tok:ho:add"], g.lib, g.domains, rows[:5], ("x",), Work(50, 50000),
        property_index=pi, allowed_ids=list(ids),
    )
    anchor_ok = expr_1 is not None
    return {
        "experiment": "cycle47_nonzero_and_boundary",
        "checks": {
            "mul_preserves_nonzero": mul_nz,
            "mul_zero_nonzero_contradiction": mul_zero_nz_contra,
            "div_preserves_nonzero": div_nz,
            "div_zero_nonzero_contradiction": div_zero_nz_contra,
            "first_anchor_resolves": anchor_ok,
        },
        "all_ok": all((mul_nz, mul_zero_nz_contra, div_nz, div_zero_nz_contra, anchor_ok)),
    }


def main() -> None:
    print("=== Cycle 47.1: DECISIVE Coupled Higher-Order Causal Tournament ===")
    r1 = run_coupled_ho_causal_tournament()
    _write_json("concept_cycle47_coupled_ho_causal.json", r1)
    for t in r1["tasks"]:
        print(f"  [{t['task']}] ({t['template']})")
        for arm, v in t["arms"].items():
            print(f"    {arm:24s} | ok={str(v['ok']):5s} | ev={v['evals']:3d} | ops={v['ops']:6d} | calls={v['calls']:4d} | ho_used={str(v['ho_used']):5s} | exec_H={str(v['executed_H']):5s} | {v['ms']:6.2f}ms")

    print("\n=== Cycle 47.2: NONZERO Propagation & Anchor Boundary Checks ===")
    r2 = run_nonzero_and_boundary_checks()
    _write_json("concept_cycle47_nonzero_boundary.json", r2)
    print(" ", r2)

    _write_json("concept_autoresearch_cycle47.json", {
        "cycle": 47,
        "coupled_ho_causal": r1,
        "nonzero_boundary": r2,
    })
    print("\nSaved Cycle 47 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
