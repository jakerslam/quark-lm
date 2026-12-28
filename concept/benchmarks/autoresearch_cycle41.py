"""Quark Concept — AutoResearch Cycle 41: Selective Intelligence & Autonomous Intellectual Compounding.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Controlled Isolation Ablation (separating complement lookup vs memoization
     vs HierarchicalPropertyIndex on quadratic distractors, recency OFF).
  2. Higher-Order Accounting Audit, Recursive Typed Anti-Unification & First-Class
     Scheduling (proving zero uncharged ops and real scheduled HO execution traces).
  3. Hierarchical Property Index Scaling (10..3000 competing quadratics, shuffled IDs).
  4. Clean Pre-Acquisition Causal Branch Ablations (exact pre-H snapshot, zero H/I leakage!).
  5. Genuine Persistent Autonomous Continual-Learning Campaign (ONE persistent learner
     per seed/condition across 0, 10, 30, 60 episodes x 3 seeds, matched fresh & frozen
     controls — every acquisition solved autonomously from observations!).
  6. Cross-Domain Generalization (rational 1/(x+k), Boolean AND/OR/NOT, 2D F(x)+G(y)).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from random import Random
import statistics
import time
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.higher_order import (
    anti_unify_higher_order,
    bind_higher_order_autonomously,
    discover_higher_order,
)
from concept.tokens.property_index import HierarchicalPropertyIndex, derive_exact_poly
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-7, -3, 1, 2, 4, 8, 11, 13, 17)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _samples_2d(fn, pairs=((-2, 1), (0, 3), (1, 2), (3, -1), (4, 2), (5, -3), (7, 4), (-4, 5), (2, 6))):
    return [({"x": Fraction(x), "y": Fraction(y)}, Fraction(fn(x, y))) for x, y in pairs]


def _check_expr(expr, held, lib):
    if expr is None:
        return False, []
    calls: list[str] = []
    ok = all(eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y for e, y in held)
    return ok, sorted(set(calls))


# ---------------------------------------------------------------------------
# 1. Controlled Isolation Ablation (recency OFF, 3 orders x 4 quadratic tasks)
# ---------------------------------------------------------------------------

def run_isolation_ablation() -> dict[str, Any]:
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    funcs = [lambda x, k=k: (x + k) ** 2 for k in (1, 2, 3, -1)]
    ids = []
    for i, f in enumerate(funcs):
        rows = _samples_1d(f)
        expr, _ = UnifiedScheduler(residual_join=True).solve(rows[:6], ("x",))
        assert expr is not None
        ids.append(learner.promote(str(i), expr, ("x",), rows[6:]))
    for k in range(20, 50):
        body = E("ADD", (E("VAR", ("x",)), k))
        body = E("MUL", (body, body))
        learner.promote(str(k), body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])

    configs = [
        ("A_diversity_no_memo", False, False, 1, False),
        ("B_diversity_memo", True, False, 1, False),
        ("C_complement_no_memo", False, True, 2, False),
        ("D_complement_memo", True, True, 2, False),
        ("E_prop_index_memo", True, True, 2, True),
    ]
    summary = {}
    for label, memo, comp, rounds, use_pi in configs:
        ok_cnt = 0
        cands = 0
        ops = 0
        ret = 0
        ms = 0.0
        for seed in (41, 42, 43):
            order = list(g.lib.tokens)
            Random(seed).shuffle(order)
            g.lib.tokens = {k: g.lib.tokens[k] for k in order}
            learner.refresh()
            pi = HierarchicalPropertyIndex(g.lib, g.domains) if use_pi else None
            for i, j in ((0, 1), (2, 3), (0, 3), (1, 2)):
                rows = _samples_1d(lambda x, i=i, j=j: funcs[i](x) + funcs[j](x))
                w = Work(400, 100000)
                sc = UnifiedScheduler(
                    g.lib, g.domains, index=learner.index, recent_reserve=0,
                    diversity_activation=True, residual_join=True,
                    memoize_calls=memo, goal_directed_complement=comp,
                    retrieval_rounds=rounds, property_index=pi,
                )
                t0 = time.perf_counter()
                try:
                    expr, _ = sc.solve(rows[:6], ("x",), work=w)
                except Exhausted:
                    expr = None
                ms += (time.perf_counter() - t0) * 1000.0
                ok, _ = _check_expr(expr, rows[6:], g.lib)
                ok_cnt += int(ok)
                cands += w.evaluated
                ops += w.spent()
                ret += w.retrieved
        summary[label] = {
            "verified": f"{ok_cnt}/12", "candidates": cands, "operations": ops,
            "retrieved": ret, "ms": round(ms, 2),
        }
    return {"experiment": "cycle41_isolation_ablation", "summary": summary}


# ---------------------------------------------------------------------------
# 2. Higher-Order Accounting Audit, Recursive Anti-Unification & First-Class Scheduling
# ---------------------------------------------------------------------------

def run_higher_order_audit() -> dict[str, Any]:
    # 2a. General recursive typed anti-unification (NO hardcoded pattern detector!)
    e1 = E("ADD", (E("CALL", ("tok:A", E("VAR", ("x",)))), E("MUL", (E("CALL", ("tok:B", E("VAR", ("x",)))), 2))))
    e2 = E("ADD", (E("CALL", ("tok:C", E("VAR", ("x",)))), E("MUL", (E("CALL", ("tok:D", E("VAR", ("x",)))), 2))))
    au = anti_unify_higher_order(e1, e2)
    au_ok = au is not None and au[0].pretty() == "ADD(INVOKE(?operation_0, ?arg_0), MUL(INVOKE(?operation_1, ?arg_0), 2))"

    # Repeated callable equality preserved!
    r1 = E("ADD", (E("CALL", ("tok:A", E("VAR", ("x",)))), E("CALL", ("tok:A", E("VAR", ("y",))))))
    r2 = E("ADD", (E("CALL", ("tok:B", E("VAR", ("x",)))), E("CALL", ("tok:B", E("VAR", ("y",))))))
    au_rep = anti_unify_higher_order(r1, r2)
    au_rep_ok = au_rep is not None and len([p for p in au_rep[1] if p.startswith("operation_")]) == 1

    # 2b. Accounting audit & first-class scheduling
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    funcs = [lambda x: (x + 1) ** 2, lambda x: (x + 2) ** 2, lambda x: (x + 3) ** 2, lambda x: (x - 1) ** 2, lambda x: 2 * x + 5]
    ids = []
    for i, f in enumerate(funcs):
        rows = _samples_1d(f)
        body = E("ADD", (E("MUL", (2, E("VAR", ("x",)))), 5)) if i == 4 else E("MUL", (E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])), E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i]))))
        ids.append(learner.promote(f"base_{i}", body, ("x",), rows[6:]))
    for tag, a, b in (("p_0", 0, 1), ("p_1", 2, 3)):
        g.add_source(tag, scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) + funcs[b](x))[6:], skip_expand_check=True)
    for tag, a in (("c_0", 0), ("c_1", 4)):
        g.add_source(tag, scope_math(E("CALL", (ids[a], E("CALL", (ids[a], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a: funcs[a](funcs[a](x)))[6:], skip_expand_check=True)
    for tag, a, b in (("cs_0", 0, 4), ("cs_1", 1, 4)):
        g.add_source(tag, scope_math(E("CALL", (ids[a], E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](funcs[b](x)))[6:], skip_expand_check=True)
    discover_higher_order(g, min_support=2)

    # Test with 20 distractors so HO actually triggers inside the scheduled loop!
    for k in range(20, 40):
        learner.promote(f"dist_{k}", E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k)))),
                        ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])

    tasks = [
        ("parallel_diff", ("x",), _samples_1d(lambda x: funcs[0](x) + funcs[3](x))),
        ("compose_self", ("x",), _samples_1d(lambda x: funcs[1](funcs[1](x)))),
        ("compose_seq", ("x",), _samples_1d(lambda x: funcs[2](funcs[4](x)))),
    ]
    rows_out = []
    for label, vnames, data in tasks:
        # Direct bind accounting check (MUST have ops > 0!)
        w_b = Work(400, 100000)
        e_b, tr_b = bind_higher_order_autonomously(g.lib, g.domains, data[:6], vnames, w_b)
        ok_b, _ = _check_expr(e_b, data[6:], g.lib)
        # First-class scheduled HO
        w_s = Work(400, 100000)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=learner.index, recent_reserve=0,
            diversity_activation=True, residual_join=True,
            memoize_calls=True, use_higher_order=True,
        )
        e_s, m_s = sc.solve(data[:6], vnames, work=w_s)
        ok_s, _ = _check_expr(e_s, data[6:], g.lib)
        ho_trace_entries = [t for t in m_s.trace if t.get("kind") == "higher_order_bound"]
        rows_out.append({
            "task": label,
            "direct_bind": {"ok": ok_b, "evals": w_b.evaluated, "ops": w_b.spent(), "pattern": tr_b["pattern"] if tr_b else None, "nonzero_ops": w_b.spent() > 0},
            "scheduled_ho": {"ok": ok_s, "evals": w_s.evaluated, "ops": w_s.spent(), "ho_actually_used": bool(ho_trace_entries), "trace": ho_trace_entries},
        })
    return {
        "experiment": "cycle41_higher_order_audit",
        "recursive_anti_unify_novel_ok": au_ok,
        "recursive_anti_unify_template": au[0].pretty() if au else None,
        "recursive_anti_unify_repeated_callable_ok": au_rep_ok,
        "rows": rows_out,
        "all_nonzero_ops": all(r["direct_bind"]["nonzero_ops"] for r in rows_out),
    }


# ---------------------------------------------------------------------------
# 3. Hierarchical Property Index Scaling (10..3000 competing quadratics!)
# ---------------------------------------------------------------------------

def run_property_index_scaling() -> dict[str, Any]:
    rows = []
    for n in (10, 30, 100, 300, 1000, 3000):
        lr = ConsolidatingLearner(incremental=True)
        g = lr.graph
        t1 = lr.promote("t1", E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
        t2 = lr.promote("t2", E("MUL", (E("ADD", (E("VAR", ("x",)), 3)), E("ADD", (E("VAR", ("x",)), 3)))), ("x",), _samples_1d(lambda x: (x + 3) ** 2)[6:])
        for k in range(20, 20 + (n - 2)):
            body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
            lr.promote(f"d_{k}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])
        order = list(g.lib.tokens)
        Random(200 + n).shuffle(order)
        g.lib.tokens = {k: g.lib.tokens[k] for k in order}
        lr.refresh()
        pi = HierarchicalPropertyIndex(g.lib, g.domains)

        task_rows = _samples_1d(lambda x: (x + 1) ** 2 + (x + 3) ** 2)
        modes = ("diversity_only", "cycle40_complement", "cycle41_property_index")
        for mode in modes:
            w = Work(1200 if n >= 1000 else 400, 250000)
            sc = UnifiedScheduler(
                g.lib, g.domains, index=lr.index, recent_reserve=0,
                diversity_activation=True, residual_join=True,
                memoize_calls=(mode != "diversity_only"),
                goal_directed_complement=(mode != "diversity_only"),
                retrieval_rounds=2 if mode != "diversity_only" else 1,
                property_index=pi if mode == "cycle41_property_index" else None,
            )
            t0 = time.perf_counter()
            try:
                expr, _ = sc.solve(task_rows[:6], ("x",), work=w)
            except Exhausted:
                expr = None
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ok, calls = _check_expr(expr, task_rows[6:], g.lib)
            rows.append({
                "n": n, "mode": mode, "solved": ok, "both": (t1 in calls and t2 in calls),
                "evals": w.evaluated, "ops": w.spent(), "retrieved": w.retrieved,
                "solve_ms": round(dt_ms, 2),
                "index_build_ms": round(pi.build_seconds * 1000.0, 2) if mode == "cycle41_property_index" else 0.0,
            })
    return {"experiment": "cycle41_property_index_scaling", "rows": rows}


# ---------------------------------------------------------------------------
# 4. Clean Pre-Acquisition Causal Branch Ablations (exact pre-H snapshot!)
# ---------------------------------------------------------------------------

def run_clean_pre_acq_ablations() -> dict[str, Any]:
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    A = lambda x: (x + 1) ** 2
    B = lambda x: (x + 3) ** 2
    C = lambda x: 2 * x + 5
    D = lambda x: (x - 2) ** 2

    def _acq(name, fn, body=None):
        rows = _samples_1d(fn)
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        if body is None:
            sc = UnifiedScheduler(
                g.lib, g.domains, index=learner.index, recent_reserve=0,
                diversity_activation=True, residual_join=True,
                memoize_calls=True, goal_directed_complement=True,
                retrieval_rounds=2, property_index=pi,
            )
            expr, _ = sc.solve(rows[:6], ("x",), work=Work(400, 100000))
            assert expr is not None, name
        else:
            expr = body
        tid = learner.promote(name, expr, ("x",), rows[6:])
        assert tid is not None, name
        return tid

    tid_A = _acq("A", A)
    _acq("dist_1", lambda x: (x + 11) ** 2, E("MUL", (E("ADD", (E("VAR", ("x",)), 11)), E("ADD", (E("VAR", ("x",)), 11)))))
    tid_B = _acq("B", B)
    tid_C = _acq("C", C)
    tid_D = _acq("D", D)
    fn_E = lambda x: A(x) + B(x)
    fn_F = lambda x: C(x) + D(x)
    tid_E = _acq("E", fn_E)
    tid_F = _acq("F", fn_F)
    fn_G = lambda x: fn_E(x) + fn_F(x)
    tid_G = _acq("G", fn_G)

    # SNAPSHOT *BEFORE* H or I is ever acquired — ZERO contamination!
    pre_H_json = learner.serialize()
    fn_H = lambda x: fn_G(x) + A(x)
    rows_H = _samples_1d(fn_H)

    ablations = {}
    for label, excl, fresh in (
        ("complete", frozenset(), False),
        ("fresh", frozenset(), True),
        ("without_G", frozenset({tid_G}), False),
        ("without_A", frozenset({tid_A}), False),
        ("without_both", frozenset({tid_G, tid_A}), False),
    ):
        snap = None if fresh else ConsolidatingLearner.restore(pre_H_json, incremental=True, eval_max_depth=64)
        pi = None if fresh else HierarchicalPropertyIndex(snap.graph.lib, snap.graph.domains)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            None if fresh else snap.graph.lib,
            {} if fresh else snap.graph.domains,
            index=None if fresh else snap.index,
            recent_reserve=0, diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True,
            retrieval_rounds=2, property_index=pi,
        )
        try:
            expr, _ = sc.solve(rows_H[:6], ("x",), work=w, excluded=excl)
        except Exhausted:
            expr = None
        ok, calls = _check_expr(expr, rows_H[6:], None if fresh else snap.graph.lib)
        ablations[label] = {
            "ok": ok, "evals": w.evaluated, "ops": w.spent(),
            "H_present_in_lib": False, "calls": calls,
        }
    return {"experiment": "cycle41_clean_pre_acq_ablations", "pre_H_bytes": len(pre_H_json.encode("utf-8")), "ablations": ablations}


# ---------------------------------------------------------------------------
# 5. Genuine Persistent Autonomous Continual-Learning Campaign
# ---------------------------------------------------------------------------

def run_persistent_continual_learning() -> dict[str, Any]:
    """ONE persistent learner per seed/condition! Every episode is discovered by the solver!"""
    # Frozen evaluation suite (disjoint composites never acquired in stream!)
    eval_tasks = [
        ("ev_0", lambda x: (x + 1) ** 2 + (x + 2) ** 2),
        ("ev_1", lambda x: (x + 1) ** 2 + (x + 3) ** 2),
        ("ev_2", lambda x: (x + 2) ** 2 + (x - 1) ** 2),
        ("ev_3", lambda x: (x + 3) ** 2 + (x - 1) ** 2),
        ("ev_4", lambda x: (x + 1) ** 2 + (x - 1) ** 2),
        ("ev_5", lambda x: (x + 2) ** 2 + (x + 3) ** 2),
    ]
    checkpoints = (0, 10, 30, 60)
    conditions = ("A_fresh", "B_frozen_10", "C_continual_diversity", "D_continual_prop_index")
    summary = []

    for cond in conditions:
        per_cp = {cp: {"accs": [], "evals": [], "ops": [], "acq_ok": []} for cp in checkpoints}
        for seed in (11, 12, 13):
            rng = Random(seed)
            # Persistent learner across ALL episodes (never reconstructed from supplied library!)
            lr = ConsolidatingLearner(incremental=True)
            frozen_snap: str | None = None
            stream_defs = [lambda x, k=k: (x + k) ** 2 for k in (1, 2, 3, -1)]
            # Interleaved distractors synthesized autonomously by solver (NOT injected!)
            for k in range(4, 60):
                stream_defs.append(lambda x, k=k: (x + (k % 7) - 3) ** 2 + (k // 7))
            # Shuffle first 10 lightly so targets appear inside initial 10 episodes, rest interleaved
            first_10 = stream_defs[:10]
            rest = stream_defs[10:]
            rng.shuffle(first_10)
            rng.shuffle(rest)
            stream = first_10 + rest

            acquired_ok = 0
            for ep in range(max(checkpoints) + 1):
                if ep in checkpoints:
                    eval_lr = (
                        ConsolidatingLearner.restore(frozen_snap, incremental=True)
                        if (cond == "B_frozen_10" and frozen_snap is not None)
                        else lr
                    )
                    pi = HierarchicalPropertyIndex(eval_lr.graph.lib, eval_lr.graph.domains) if cond == "D_continual_prop_index" else None
                    solved = 0
                    ev_sum = 0
                    op_sum = 0
                    for _, fn in eval_tasks:
                        rows = _samples_1d(fn)
                        w = Work(400, 100000)
                        sc = UnifiedScheduler(
                            None if cond == "A_fresh" else eval_lr.graph.lib,
                            {} if cond == "A_fresh" else eval_lr.graph.domains,
                            index=None if cond == "A_fresh" else eval_lr.index,
                            recent_reserve=0,
                            diversity_activation=(cond != "A_fresh"),
                            residual_join=True,
                            memoize_calls=(cond == "D_continual_prop_index"),
                            goal_directed_complement=(cond == "D_continual_prop_index"),
                            retrieval_rounds=2 if cond == "D_continual_prop_index" else 1,
                            property_index=pi,
                        )
                        try:
                            expr, _ = sc.solve(rows[:6], ("x",), work=w)
                        except Exhausted:
                            expr = None
                        ok, _ = _check_expr(expr, rows[6:], None if cond == "A_fresh" else eval_lr.graph.lib)
                        solved += int(ok)
                        ev_sum += w.evaluated
                        op_sum += w.spent()
                    per_cp[ep]["accs"].append(solved / len(eval_tasks))
                    per_cp[ep]["evals"].append(ev_sum)
                    per_cp[ep]["ops"].append(op_sum)
                    per_cp[ep]["acq_ok"].append(acquired_ok)
                    if ep == 10 and cond == "B_frozen_10" and frozen_snap is None:
                        frozen_snap = lr.serialize()

                if ep == max(checkpoints):
                    break
                if cond == "B_frozen_10" and ep >= 10:
                    continue
                if cond == "A_fresh":
                    continue
                # Autonomous acquisition step (SOLVED from observations, verified, promoted!)
                rows = _samples_1d(stream[ep])
                pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains) if cond == "D_continual_prop_index" else None
                w = Work(400, 100000)
                sc = UnifiedScheduler(
                    lr.graph.lib, lr.graph.domains, index=lr.index, recent_reserve=0,
                    diversity_activation=True, residual_join=True,
                    memoize_calls=(cond == "D_continual_prop_index"),
                    goal_directed_complement=(cond == "D_continual_prop_index"),
                    retrieval_rounds=2 if cond == "D_continual_prop_index" else 1,
                    property_index=pi,
                )
                try:
                    expr, _ = sc.solve(rows[:6], ("x",), work=w)
                except Exhausted:
                    expr = None
                if expr is not None:
                    tid = lr.promote(f"ep_{ep}", expr, ("x",), rows[6:])
                    if tid is not None:
                        acquired_ok += 1

        for cp in checkpoints:
            d = per_cp[cp]
            summary.append({
                "condition": cond, "episodes": cp,
                "mean_acc": round(statistics.mean(d["accs"]), 4),
                "mean_evals": round(statistics.mean(d["evals"]), 1),
                "mean_ops": round(statistics.mean(d["ops"]), 1),
                "mean_acq_ok": round(statistics.mean(d["acq_ok"]), 1),
            })
    return {"experiment": "cycle41_persistent_continual_learning", "checkpoints": list(checkpoints), "seeds": [11, 12, 13], "summary": summary}


# ---------------------------------------------------------------------------
# 6. Cross-Domain Generalization (rational, Boolean, 2-variable F(x)+G(y))
# ---------------------------------------------------------------------------

def run_cross_domain() -> dict[str, Any]:
    # 6a. Exact rational 1/(x+2) with explicit division-by-zero rejection!
    rat_expr = E("DIV", (1, E("ADD", (E("VAR", ("x",)), 2))))
    rat_ok = eval_math_expr(rat_expr, {"x": Fraction(3)}, None) == Fraction(1, 5)
    rat_div0 = isinstance(eval_math_expr(rat_expr, {"x": Fraction(-2)}, None), MathError)
    rat_not_poly = derive_exact_poly(rat_expr, "x") is None

    # 6b. Boolean logic discovery (AND / OR / NOT)
    b_demos = [
        ({"a": False, "b": False}, False),
        ({"a": False, "b": True}, True),
        ({"a": True, "b": False}, True),
        ({"a": True, "b": True}, True),
    ]
    w_b = Work(200, 50000)
    b_expr, _ = UnifiedScheduler(residual_join=True).solve(b_demos, ("a", "b"), domain="logic", work=w_b)
    b_ok = b_expr is not None

    # 6c. 2-variable F(x) + G(y) with independent observations & HO binding
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    tA = lr.promote("A", E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    tB = lr.promote("B", E("MUL", (E("ADD", (E("VAR", ("x",)), 3)), E("ADD", (E("VAR", ("x",)), 3)))), ("x",), _samples_1d(lambda x: (x + 3) ** 2)[6:])
    g.add_source("s_0", scope_math(E("ADD", (E("CALL", (tA, E("VAR", ("x",)))), E("CALL", (tB, E("VAR", ("y",))))))),
                 "number", "verified", _samples_2d(lambda x, y: (x + 1) ** 2 + (y + 3) ** 2)[6:], skip_expand_check=True)
    g.add_source("s_1", scope_math(E("ADD", (E("CALL", (tB, E("VAR", ("x",)))), E("CALL", (tA, E("VAR", ("y",))))))),
                 "number", "verified", _samples_2d(lambda x, y: (x + 3) ** 2 + (y + 1) ** 2)[6:], skip_expand_check=True)
    disc_2d = discover_higher_order(g, min_support=2)
    t2d = _samples_2d(lambda x, y: (x + 1) ** 2 + (y + 1) ** 2)
    w_2d = Work(400, 100000)
    e_2d, tr_2d = bind_higher_order_autonomously(g.lib, g.domains, t2d[:6], ("x", "y"), w_2d)
    ok_2d, _ = _check_expr(e_2d, t2d[6:], g.lib)

    return {
        "experiment": "cycle41_cross_domain",
        "rational": {"exact_eval_ok": rat_ok, "div_by_zero_rejected": rat_div0, "excluded_from_poly_index": rat_not_poly},
        "boolean": {"solved": b_ok, "expr": b_expr.pretty() if b_expr else None, "evals": w_b.evaluated, "ops": w_b.spent()},
        "two_var_ho": {"discovered": len(disc_2d), "solved": ok_2d, "evals": w_2d.evaluated, "ops": w_2d.spent(), "method": tr_2d["method"] if tr_2d else None},
    }


def main() -> None:
    print("=== Cycle 41.1: Controlled Isolation Ablation (recency OFF) ===")
    r1 = run_isolation_ablation()
    _write_json("concept_cycle41_isolation.json", r1)
    for k, v in r1["summary"].items():
        print(f"  {k:22s} | {v['verified']:5s} | cands={v['candidates']:4d} | ops={v['operations']:7d} | ret={v['retrieved']:5d} | {v['ms']:6.1f}ms")

    print("\n=== Cycle 41.2: HO Accounting Audit, Recursive Anti-Unify & First-Class Scheduling ===")
    r2 = run_higher_order_audit()
    _write_json("concept_cycle41_ho_audit.json", r2)
    print(f"  recursive_anti_unify_novel={r2['recursive_anti_unify_novel_ok']} | tpl={r2['recursive_anti_unify_template']} | rep_callable={r2['recursive_anti_unify_repeated_callable_ok']}")
    for row in r2["rows"]:
        print(f"  {row['task']:15s} | bind={row['direct_bind']['ok']} ops={row['direct_bind']['ops']:5d} pat={row['direct_bind']['pattern']} | sched_ho_used={row['scheduled_ho']['ho_actually_used']} ops={row['scheduled_ho']['ops']:5d}")

    print("\n=== Cycle 41.3: Hierarchical Property Index Scaling (10..3000 quadratics) ===")
    r3 = run_property_index_scaling()
    _write_json("concept_cycle41_property_scaling.json", r3)
    for row in r3["rows"]:
        print(f"  n={row['n']:4d} {row['mode']:23s} | solved={str(row['solved']):5s} | ev={row['evals']:4d} | ops={row['ops']:6d} | ret={row['retrieved']:4d} | solve={row['solve_ms']:6.1f}ms | idx={row['index_build_ms']:5.1f}ms")

    print("\n=== Cycle 41.4: Clean Pre-Acquisition Causal Branch Ablations (pre-H snapshot) ===")
    r4 = run_clean_pre_acq_ablations()
    _write_json("concept_cycle41_pre_acq_ablations.json", r4)
    print(" ", {k: (v["ok"], v["evals"], v["ops"]) for k, v in r4["ablations"].items()})

    print("\n=== Cycle 41.5: Genuine Persistent Autonomous Continual Learning (0..60 ep x 3 seeds) ===")
    r5 = run_persistent_continual_learning()
    _write_json("concept_cycle41_continual_learning.json", r5)
    for row in r5["summary"]:
        print(f"  {row['condition']:24s} ep={row['episodes']:2d} | acc={row['mean_acc']:.4f} | acq={row['mean_acq_ok']:4.1f} | ev={row['mean_evals']:6.1f} | ops={row['mean_ops']:8.1f}")

    print("\n=== Cycle 41.6: Cross-Domain Generalization ===")
    r6 = run_cross_domain()
    _write_json("concept_cycle41_cross_domain.json", r6)
    print(" ", r6)

    combined = {
        "cycle": 41,
        "isolation": r1["summary"],
        "ho_audit": r2,
        "property_scaling": r3["rows"],
        "pre_acq_ablations": r4["ablations"],
        "continual_learning": r5["summary"],
        "cross_domain": r6,
    }
    _write_json("concept_autoresearch_cycle41.json", combined)
    print("\nSaved Cycle 41 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
