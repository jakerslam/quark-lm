"""Quark Concept — Cycle 48.1: Autonomous Structural Acquisition & Intellectual Compounding Siege.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Runs an UNCONTAMINATED Level C -> D -> E -> F audit starting from an empty learner:
  - Gate 1: Autonomous discovery of foundational capabilities from observations alone.
  - Gate 2: Autonomous discovery of coupled supporting compositions (F(G(x))-F(x) and
            F(G(x))+G(F(x))) — honestly reporting whether ordinary search discovers
            the coupled structure, a simpler equivalent expression, or hits budget!
  - Gate 3: Automatic higher-order abstraction emergence inside promote(..., auto_abstract=True).
  - Gate 4/5: Activation telemetry (total, retrieved, executed) & exact MathError.reason
              compilation parity audit.
  - Gate 7: Schema v32 persistence roundtrip verification.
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
from concept.tokens.compile_ho import compile_bound_ho, verify_compiled_parity
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-3, -1, 1, 2, 4, 6, 8)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _has_nested_call(expr: Any) -> bool:
    if not isinstance(expr, E):
        return False
    if expr.op == "CALL" and any(isinstance(a, E) and a.op == "CALL" for a in expr.args[1:]):
        return True
    return any(_has_nested_call(a) for a in expr.args)


def run_autonomous_loop_audit() -> dict[str, Any]:
    t0 = perf_counter()
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph

    # Gate 1: Autonomous foundations from observations alone (NO supplied expressions!)
    bases = [
        ("a1", lambda v: 2 * v + 3),
        ("a2", lambda v: 3 * v + 1),
        ("a3", lambda v: 2 * v - 5),
        ("sq", lambda v: v * v),
    ]
    base_results = {}
    base_tids = {}
    for nm, fn in bases:
        rows = _samples_1d(fn)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=lr.index, recent_reserve=0,
            diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2,
            property_index=HierarchicalPropertyIndex(g.lib, g.domains),
        )
        try:
            expr, m = sc.solve(rows[:5], ("x",), work=w)
        except Exhausted:
            expr = None
            m = None
        tid = lr.promote(nm, expr, ("x",), rows[5:], auto_abstract=True) if expr is not None else None
        base_tids[nm] = tid
        base_results[nm] = {
            "solved": tid is not None,
            "program": expr.pretty() if expr else None,
            "evals": w.evaluated,
            "ops": w.spent(),
            "token": tid,
        }
    gate1_ok = all(r["solved"] for r in base_results.values())

    # Gate 2: Autonomous discovery of coupled supporting compositions!
    # We test BOTH:
    #   - Repeated outer callable: F(G(x)) - F(x)
    #   - Reciprocal nested composition: F(G(x)) + G(F(x))
    supporting_tasks = [
        ("rep_outer_1", lambda v: (3 * (v * v) + 1) - (3 * v + 1)),            # a2(sq(x)) - a2(x)
        ("rep_outer_2", lambda v: (2 * (v * v) + 3) - (2 * v + 3)),            # a1(sq(x)) - a1(x)
        ("recip_1", lambda v: (2 * v + 3) ** 2 + (2 * (v * v) + 3)),           # sq(a1(x)) + a1(sq(x))
        ("recip_2", lambda v: (3 * v + 1) ** 2 + (3 * (v * v) + 1)),           # sq(a2(x)) + a2(sq(x))
    ]
    supp_results = {}
    for nm, fn in supporting_tasks:
        rows = _samples_1d(fn)
        w = Work(1200, 200000)
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=lr.index, recent_reserve=0,
            diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2, property_index=pi,
        )
        t_s = perf_counter()
        try:
            expr, m = sc.solve(rows[:5], ("x",), work=w)
        except Exhausted:
            expr = None
            m = None
        dt_ms = (perf_counter() - t_s) * 1000.0
        calls_used: list[str] = []
        ok_held = expr is not None and all(
            eval_math_expr(expr, e, g.lib, _max_depth=64, _on_call=calls_used.append) == y
            for e, y in rows[5:]
        )
        tid = lr.promote(nm, expr, ("x",), rows[5:], auto_abstract=True) if ok_held else None
        supp_results[nm] = {
            "solved": ok_held,
            "promoted": tid is not None,
            "nested_call_structure": _has_nested_call(expr) if expr else False,
            "program": expr.pretty() if expr else None,
            "evals": w.evaluated,
            "ops": w.spent(),
            "total_available_concepts": len(g.lib.tokens),
            "retrieved_concepts": len(w.retrieved_ids),
            "executed_concepts": len(set(calls_used)),
            "ms": round(dt_ms, 2),
        }

    # Gate 3: Did any HO abstraction emerge automatically inside promote()?
    ho_tokens = sorted(t for t in g.lib.tokens if t.startswith("tok:ho:"))
    auto_events = [e for e in lr.events if e.get("kind") == "auto_abstracted"]

    # Gate 7: Persistence roundtrip
    raw = lr.serialize()
    restored = ConsolidatingLearner.restore(raw, incremental=True, eval_max_depth=64)
    persisted_ok = (len(restored.graph.lib.tokens) == len(g.lib.tokens)) and all(
        h in restored.graph.lib.tokens for h in ho_tokens
    )

    return {
        "experiment": "cycle48_1_autonomous_loop_audit",
        "elapsed_ms": round((perf_counter() - t0) * 1000.0, 2),
        "gate1_foundations": {"passed": gate1_ok, "tasks": base_results},
        "gate2_supporting_structures": supp_results,
        "gate3_auto_abstraction": {
            "ho_tokens_emerged": ho_tokens,
            "auto_events": auto_events,
            "emerged": bool(ho_tokens),
        },
        "gate7_persistence": {
            "schema_v": json.loads(raw)["v"],
            "serialized_bytes": len(raw.encode("utf-8")),
            "persisted_ok": persisted_ok,
        },
    }


def run_compile_error_reason_audit() -> dict[str, Any]:
    """Gate 8: verify compile_ho matches EXACT MathError.reason strings, not just failure."""
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    t_rat = "tok:rat_5"
    t_aff = lr.promote("aff", E("ADD", (x, 2)), ("x",), _samples_1d(lambda v: v + 2)[5:])
    g.lib.register(CognitiveToken(t_rat, scope_math(E("DIV", (1, E("ADD", (x, 5))))), ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[t_rat] = "number"
    fp, gp, xp = P("operation_0", "callable"), P("operation_1", "callable"), P("arg_0", "number")
    tpl = E("ADD", (E("INVOKE", (fp, E("INVOKE", (gp, xp)))), E("INVOKE", (gp, E("INVOKE", (fp, xp))))))
    ho_tid = "tok:ho:recip"
    g.lib.register(CognitiveToken(ho_tid, g.intern(tpl), ("arg_0", "operation_0", "operation_1"), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[ho_tid] = "number"

    ho_expr = E("CALL", (ho_tid, x, t_rat, t_aff))
    co_expr, meta = compile_bound_ho(ho_expr, g.lib)
    envs = [{"x": Fraction(v)} for v in (-7, -5, -1, 0, Fraction(1, 3), 4)]
    parity = verify_compiled_parity(ho_expr, co_expr, envs, g.lib)
    return {
        "experiment": "cycle48_1_compile_error_reason_audit",
        "status": meta["status"],
        "parity": parity,
        "ok": parity["ok"] and parity["error_cases"] >= 2,
    }


def main() -> None:
    print("=== Cycle 48.1.1: Uncontaminated Autonomous Loop Audit (Levels C -> D -> E -> F) ===")
    r1 = run_autonomous_loop_audit()
    _write_json("concept_cycle48_1_autonomous_loop.json", r1)
    print(f"  elapsed={r1['elapsed_ms']}ms | gate1={r1['gate1_foundations']['passed']} | gate3_emerged={r1['gate3_auto_abstraction']['emerged']} | gate7={r1['gate7_persistence']['persisted_ok']}")
    for nm, info in r1["gate2_supporting_structures"].items():
        print(f"  {nm:12s} | solved={str(info['solved']):5s} | nested={str(info['nested_call_structure']):5s} | ev={info['evals']:4d} | ops={info['ops']:6d} | act={info['executed_concepts']}/{info['retrieved_concepts']}/{info['total_available_concepts']} | {info['ms']:6.1f}ms | {info['program']}")

    print("\n=== Cycle 48.1.2: Exact MathError.reason Compilation Parity Audit ===")
    r2 = run_compile_error_reason_audit()
    _write_json("concept_cycle48_1_compile_audit.json", r2)
    print(" ", r2)

    _write_json("concept_autoresearch_cycle48_1.json", {
        "cycle": "48.1",
        "autonomous_loop": r1,
        "compile_audit": r2,
    })
    print("\nSaved Cycle 48.1 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
