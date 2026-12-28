"""Quark Concept — AutoResearch Cycle 43: Autonomous Abstraction & Higher-Order Intellectual Compounding.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. End-to-End Autonomous Higher-Order Compounding Pathway (ZERO supplied templates,
     ZERO supplied composites, ZERO supplied bindings):
       Acquire A,B,C,D -> Compose A+B, C+D -> Auto-abstract H(F,G,x)=F(x)+G(x)
       -> Pre-target snapshot -> Autonomous selection & indexed binding of H on A+D
       -> Promote E -> Subsequent discovery E+C (causal compounding!) -> v32 restore!
  2. Generalized Weighted & Operator-Specific Indexed HO Binding:
       F(x)+2*G(x) and F(x)-G(x) (proving SUB never stops early on ADD!).
  3. Strengthened Transitive Exclusion Test:
       Direct exclusion + wrapper exclusion + valid alternative STILL discovered!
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
from concept.tokens.higher_order import bind_higher_order_autonomously, discover_recursive_abstractions
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-7, -3, 1, 2, 4, 8, 11, 13, 17)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _check_expr(expr, held, lib):
    if expr is None:
        return False, []
    calls: list[str] = []
    ok = all(eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y for e, y in held)
    return ok, sorted(set(calls))


# ---------------------------------------------------------------------------
# 1. End-to-End Autonomous Higher-Order Compounding Pathway
# ---------------------------------------------------------------------------

def run_end_to_end_autonomous_ho_pathway() -> dict[str, Any]:
    t0_all = perf_counter()
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph

    A = lambda x: (x + 1) ** 2
    B = lambda x: (x + 2) ** 2
    C = lambda x: (x + 3) ** 2
    D = lambda x: (x - 1) ** 2

    def _acquire(name: str, fn, *, auto_abstract: bool = False):
        rows = _samples_1d(fn)
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=lr.index, recent_reserve=0,
            diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2, property_index=pi,
        )
        expr, m = sc.solve(rows[:6], ("x",), work=w)
        assert expr is not None, f"autonomous_solve_failed:{name}"
        tid = lr.promote(name, expr, ("x",), rows[6:], auto_abstract=auto_abstract)
        assert tid is not None, f"promote_failed:{name}"
        return tid, expr.pretty(), w.evaluated, w.spent()

    # Stage 0: Autonomously discover A, B, C, D from observations alone!
    base_log = {}
    tids = {}
    for nm, fn in (("A", A), ("B", B), ("C", C), ("D", D)):
        tid, prog, ev, op_c = _acquire(nm, fn, auto_abstract=False)
        tids[nm] = tid
        base_log[nm] = {"token": tid, "program": prog, "evals": ev, "ops": op_c}

    # Stage 1: Autonomously discover S1=A+B and S2=C+D with auto_abstract=True!
    # Higher-order abstraction H MUST emerge automatically inside promote()!
    s1_tid, s1_prog, s1_ev, s1_ops = _acquire("S1", lambda x: A(x) + B(x), auto_abstract=True)
    s2_tid, s2_prog, s2_ev, s2_ops = _acquire("S2", lambda x: C(x) + D(x), auto_abstract=True)
    auto_events = [ev for ev in lr.events if ev.get("kind") == "auto_abstracted"]
    ho_tokens = sorted(t for t in g.lib.tokens if t.startswith("tok:ho:"))

    # Stage 2: Exact pre-target snapshot BEFORE T1=A+D is solved or promoted!
    pre_t1_json = lr.serialize()

    # Stage 3: Solve novel task T1 = A+D (interventions: complete w/ HO, without_H, fresh)
    fn_T1 = lambda x: A(x) + D(x)
    rows_T1 = _samples_1d(fn_T1)
    t1_results = {}
    t1_expr_complete = None
    for label, mode in (("complete_ho", "ho"), ("without_H", "no_ho"), ("fresh", "fresh")):
        snap = None if mode == "fresh" else ConsolidatingLearner.restore(pre_t1_json, incremental=True, eval_max_depth=64)
        pi = None if mode == "fresh" else HierarchicalPropertyIndex(snap.graph.lib, snap.graph.domains)
        w = Work(400, 100000)
        excl = frozenset(ho_tokens) if mode == "no_ho" else frozenset()
        sc = UnifiedScheduler(
            None if mode == "fresh" else snap.graph.lib,
            {} if mode == "fresh" else snap.graph.domains,
            index=None if mode == "fresh" else snap.index,
            recent_reserve=0, diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2, use_higher_order=(mode == "ho"), property_index=pi,
        )
        # Check direct indexed HO binding trace when mode == "ho"
        if mode == "ho":
            e_ho, tr_ho = bind_higher_order_autonomously(
                snap.graph.lib, snap.graph.domains, rows_T1[:6], ("x",), w,
                property_index=pi,
            )
            ok, calls = _check_expr(e_ho, rows_T1[6:], snap.graph.lib)
            t1_expr_complete = e_ho
            t1_results[label] = {
                "ok": ok, "evals": w.evaluated, "ops": w.spent(),
                "ho_used": bool(tr_ho), "trace": tr_ho, "calls": calls,
            }
        else:
            try:
                e_f, _ = sc.solve(rows_T1[:6], ("x",), work=w, excluded=excl)
            except Exhausted:
                e_f = None
            ok, calls = _check_expr(e_f, rows_T1[6:], None if mode == "fresh" else snap.graph.lib)
            t1_results[label] = {"ok": ok, "evals": w.evaluated, "ops": w.spent(), "ho_used": False, "calls": calls}

    # Promote E = T1 onto the persistent learner!
    tid_E = lr.promote("E_from_HO", t1_expr_complete, ("x",), rows_T1[6:], auto_abstract=False)
    assert tid_E is not None

    # Stage 4: Subsequent unfamiliar discovery T2 = E(x) + C(x) — causal compounding check!
    fn_T2 = lambda x: fn_T1(x) + C(x)
    rows_T2 = _samples_1d(fn_T2)
    t2_results = {}
    for label, excl in (("with_E", frozenset()), ("without_E", frozenset({tid_E}))):
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=lr.index, recent_reserve=0,
            diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2, property_index=pi,
        )
        try:
            e2, _ = sc.solve(rows_T2[:6], ("x",), work=w, excluded=excl)
        except Exhausted:
            e2 = None
        ok, calls = _check_expr(e2, rows_T2[6:], g.lib)
        t2_results[label] = {"ok": ok, "evals": w.evaluated, "ops": w.spent(), "calls": calls}

    # Stage 5: Schema v32 serialize -> restore -> verify ALL including H, E!
    raw_final = lr.serialize()
    restored = ConsolidatingLearner.restore(raw_final, incremental=True, eval_max_depth=64)
    v_E = eval_math_expr(E("CALL", (tid_E, Fraction(19))), {}, restored.graph.lib, _max_depth=64, _memo={})
    restored_ok = (v_E == Fraction(fn_T1(19))) and all(h in restored.graph.lib.tokens for h in ho_tokens)

    return {
        "experiment": "cycle43_autonomous_ho_pathway",
        "elapsed_ms": round((perf_counter() - t0_all) * 1000.0, 2),
        "stage0_bases": base_log,
        "stage1_composites": {
            "S1": {"token": s1_tid, "program": s1_prog, "evals": s1_ev, "ops": s1_ops},
            "S2": {"token": s2_tid, "program": s2_prog, "evals": s2_ev, "ops": s2_ops},
        },
        "auto_abstracted_events": auto_events,
        "ho_tokens_emerged": ho_tokens,
        "stage3_T1_ablations": t1_results,
        "stage3_promoted_E": tid_E,
        "stage4_T2_compounding": t2_results,
        "persistence": {
            "schema_v": json.loads(raw_final)["v"],
            "serialized_bytes": len(raw_final.encode("utf-8")),
            "restored_ok": restored_ok,
        },
        "all_gates_ok": (
            bool(ho_tokens)
            and t1_results["complete_ho"]["ok"]
            and t1_results["complete_ho"]["ho_used"]
            and t2_results["with_E"]["ok"]
            and restored_ok
        ),
    }


# ---------------------------------------------------------------------------
# 2. Generalized Weighted & Operator-Specific (SUB) Indexed HO Binding
# ---------------------------------------------------------------------------

def run_generalized_indexed_ho() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    funcs = [lambda x: (x + 1) ** 2, lambda x: (x + 2) ** 2, lambda x: (x + 3) ** 2, lambda x: (x - 1) ** 2]
    ids = []
    for i, f in enumerate(funcs):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])), E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i]))))
        ids.append(lr.promote(f"f_{i}", body, ("x",), _samples_1d(f)[6:]))
    for k in range(20, 40):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
        lr.promote(f"d_{k}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])

    # Weighted ADD: F(x) + 2*G(x)
    for tag, a, b in (("w0", 0, 1), ("w1", 2, 3)):
        g.add_source(tag, scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("MUL", (E("CALL", (ids[b], E("VAR", ("x",)))), 2))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) + 2 * funcs[b](x))[6:], skip_expand_check=True)
    # SUB: F(x) - G(x)
    for tag, a, b in (("s0", 0, 1), ("s1", 2, 3)):
        g.add_source(tag, scope_math(E("SUB", (E("CALL", (ids[a], E("VAR", ("x",)))), E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) - funcs[b](x))[6:], skip_expand_check=True)
    discover_recursive_abstractions(g, min_support=2)
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Test weighted ADD on novel pair (0, 3)
    d_w = _samples_1d(lambda x: funcs[0](x) + 2 * funcs[3](x))
    w1 = Work(200, 50000)
    ew, trw = bind_higher_order_autonomously(g.lib, g.domains, d_w[:6], ("x",), w1, property_index=pi)
    ok_w, _ = _check_expr(ew, d_w[6:], g.lib)

    # Test SUB on novel pair (2, 0) — MUST NOT be blocked by ADD!
    d_s = _samples_1d(lambda x: funcs[2](x) - funcs[0](x))
    w2 = Work(200, 50000)
    es, trs = bind_higher_order_autonomously(g.lib, g.domains, d_s[:6], ("x",), w2, property_index=pi)
    ok_s, _ = _check_expr(es, d_s[6:], g.lib)

    return {
        "experiment": "cycle43_generalized_indexed_ho",
        "weighted_add": {"ok": ok_w, "evals": w1.evaluated, "ops": w1.spent(), "method": trw["method"] if trw else None},
        "operator_specific_sub": {"ok": ok_s, "evals": w2.evaluated, "ops": w2.spent(), "method": trs["method"] if trs else None},
        "ok": ok_w and ok_s,
    }


# ---------------------------------------------------------------------------
# 3. Strengthened Transitive Exclusion Test (Alternative STILL Discoverable!)
# ---------------------------------------------------------------------------

def run_strengthened_exclusion() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    t_base = lr.promote("base", E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    t_wrap = lr.promote("wrap", E("ADD", (E("CALL", (t_base, E("VAR", ("x",)))), 0)), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    t_alt = lr.promote("alt", E("ADD", (E("MUL", (E("VAR", ("x",)), E("VAR", ("x",)))), E("ADD", (E("MUL", (2, E("VAR", ("x",)))), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    t_other = lr.promote("other", E("MUL", (E("ADD", (E("VAR", ("x",)), 3)), E("ADD", (E("VAR", ("x",)), 3)))), ("x",), _samples_1d(lambda x: (x + 3) ** 2)[6:])
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Excluding t_base MUST block t_base & t_wrap, AND STILL discover t_alt + t_other!
    rows = _samples_1d(lambda x: (x + 1) ** 2 + (x + 3) ** 2)
    sc = UnifiedScheduler(
        g.lib, g.domains, index=lr.index, recent_reserve=0,
        diversity_activation=True, residual_join=True,
        memoize_calls=True, goal_directed_complement=True,
        retrieval_rounds=2, property_index=pi,
    )
    expr, _ = sc.solve(rows[:6], ("x",), work=Work(200, 50000), excluded=frozenset({t_base}))
    ok, calls = _check_expr(expr, rows[6:], g.lib)
    return {
        "experiment": "cycle43_strengthened_exclusion",
        "solved_via_alt": ok,
        "used_excluded_or_wrapper": (t_base in calls) or (t_wrap in calls),
        "used_alt": t_alt in calls,
        "used_other": t_other in calls,
        "ok": ok and (t_base not in calls) and (t_wrap not in calls) and (t_alt in calls),
    }


def main() -> None:
    print("=== Cycle 43.1: End-to-End Autonomous Higher-Order Compounding Pathway ===")
    r1 = run_end_to_end_autonomous_ho_pathway()
    _write_json("concept_cycle43_autonomous_ho_pathway.json", r1)
    print(f"  elapsed={r1['elapsed_ms']}ms | auto_ho={len(r1['ho_tokens_emerged'])} | events={len(r1['auto_abstracted_events'])} | all_gates_ok={r1['all_gates_ok']}")
    print("  stage3_T1:", {k: (v["ok"], v["evals"], v["ops"], v["ho_used"]) for k, v in r1["stage3_T1_ablations"].items()})
    print("  stage4_T2:", {k: (v["ok"], v["evals"], v["ops"]) for k, v in r1["stage4_T2_compounding"].items()})
    print("  persistence:", r1["persistence"])

    print("\n=== Cycle 43.2: Generalized Weighted & SUB Indexed HO Binding ===")
    r2 = run_generalized_indexed_ho()
    _write_json("concept_cycle43_generalized_indexed_ho.json", r2)
    print(" ", r2)

    print("\n=== Cycle 43.3: Strengthened Transitive Exclusion (Alternative Discoverable) ===")
    r3 = run_strengthened_exclusion()
    _write_json("concept_cycle43_strengthened_exclusion.json", r3)
    print(" ", r3)

    _write_json("concept_autoresearch_cycle43.json", {
        "cycle": 43,
        "autonomous_ho_pathway": r1,
        "generalized_indexed_ho": r2,
        "strengthened_exclusion": r3,
    })
    print("\nSaved Cycle 43 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
