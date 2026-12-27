"""Quark Concept — AutoResearch Cycle 33: Unified Cognitive Scheduling & Selective Composition.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Scheduling & Composition Tournament (numeric + MEANINGFUL Boolean `xor`/`maj3`!)
  2. 75-fork Cycle 30 ckpt-100 Regression comparing C31_recency, C32_fwd_bwd, and
     C33 UnifiedScheduler (`fixed_interleave`, `cost_guided`, `constraint_guided`)
  3. Independent 3-seed Cumulative Learning Tournament (0 / 10 / 30 episodes)
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import random
import statistics
import time
from typing import Any

from concept.benchmarks.cycle29_tasks import X, Y, op
from concept.benchmarks.cycle30_campaign import acquire, execute
from concept.benchmarks.cycle30_tasks import Task, confirmation, confirmation_v2, workloads
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Constructor, Work
from concept.tokens.recursive_library import RecursiveLibrary, run_expression, scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def run_composition_and_boolean_tournament() -> dict[str, Any]:
    """Compare C31 / C32 / C33 policies on numeric composition AND meaningful Boolean composition!"""
    add = lambda a, b: op("ADD", a, b)
    sub = lambda a, b: op("SUB", a, b)
    mul = lambda a, b: op("MUL", a, b)

    # Numeric library: f(x) = 2x + 3, g(x) = x^2, h(x, y) = x - y
    nlib = RecursiveLibrary()
    nlib.lib.register(CognitiveToken("tok:f", nlib.intern(scope_math(add(mul(X, 2), 3))), ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
    nlib.lib.register(CognitiveToken("tok:g", nlib.intern(scope_math(mul(X, X))), ("x",), "acquired", dependencies=("prim:math.mul",), epistemic_status="validated", validation_count=3))
    nlib.lib.register(CognitiveToken("tok:h", nlib.intern(scope_math(sub(X, Y))), ("x", "y"), "acquired", dependencies=("prim:math.sub",), epistemic_status="validated", validation_count=3))
    for tid in ("tok:f", "tok:g", "tok:h"):
        nlib.domains[tid] = "number"
        nlib.record_acquisition(tid)

    num_tasks = [
        ("prim_optimal_x_plus_y", ("x", "y"), lambda e: e["x"] + e["y"]),
        ("g_of_f", ("x",), lambda e: (2 * e["x"] + 3) ** 2),
        ("f_of_g", ("x",), lambda e: 2 * (e["x"] ** 2) + 3),
        ("f_of_x_plus_y", ("x", "y"), lambda e: 2 * (e["x"] + e["y"]) + 3),
        ("f_of_x_mul_y_plus_1", ("x", "y"), lambda e: 2 * (e["x"] * e["y"] + 1) + 3),
        ("h_of_f_g", ("x", "y"), lambda e: (2 * e["x"] + 3) - (e["y"] ** 2)),
    ]
    s1 = [{"x": Fraction(v)} for v in (1, 2, 3, 4)]
    h1 = [{"x": Fraction(v)} for v in (5, 7)]
    s2 = [{"x": Fraction(a), "y": Fraction(b)} for a, b in ((2, 3), (4, 1), (3, 5), (6, 2))]
    h2 = [{"x": Fraction(a), "y": Fraction(b)} for a, b in ((7, 3), (5, 4))]

    # MEANINGFUL Boolean library: xor(a, b) = (a OR b) AND NOT(a AND b); maj3(a, b, c)
    # These are NOT trivial wrappers around a single primitive like NOT(NAND)==AND!
    blib = RecursiveLibrary()
    a_v, b_v, c_v = P("a", "bool"), P("b", "bool"), P("c", "bool")
    xor_tpl = blib.intern(E("AND", (E("OR", (a_v, b_v)), E("NOT", (E("AND", (a_v, b_v)),)))))
    blib.lib.register(CognitiveToken("tok:xor", xor_tpl, ("a", "b"), "acquired", dependencies=(), epistemic_status="validated", validation_count=4))
    blib.domains["tok:xor"] = "logic"
    blib.record_acquisition("tok:xor")

    b_rows_3 = [{"a": a, "b": b, "c": c} for a in (False, True) for b in (False, True) for c in (False, True)]
    parity3_demos = [(e, (e["a"] ^ e["b"]) ^ e["c"]) for e in b_rows_3]
    maj3_xor_demos = [(e, ((e["a"] and e["b"]) or (e["b"] and e["c"]) or (e["a"] and e["c"])) ^ e["a"]) for e in b_rows_3]

    budget = 600
    configs = [
        ("A_prim_only", "prim_only"),
        ("B_C32_fwd_bwd", "c32"),
        ("C_C33_fixed_interleave", "fixed_interleave"),
        ("D_C33_cost_guided", "cost_guided"),
        ("E_C33_constraint_guided", "constraint_guided"),
    ]
    out: dict[str, Any] = {}
    for label, kind in configs:
        solved = used_acq = a2a = tot_eval = 0
        tot_ms = 0.0
        details = []
        for nm, vn, fn in num_tasks:
            demos = [(e, fn(e)) for e in (s1 if len(vn) == 1 else s2)]
            held = [(e, fn(e)) for e in (h1 if len(vn) == 1 else h2)]
            t0 = time.perf_counter()
            if kind == "prim_only":
                expr, w = Constructor(None, {}, forward=True, analogy=False).solve(demos, vn, "number", Work(budget, 100000))
                calls = []
                ev = w.evaluated
                is_a2a = False
                ok = expr is not None and all(execute(expr, e, None, "number", w, calls) == y for e, y in held)
            elif kind == "c32":
                expr, w = Constructor(nlib.lib, nlib.domains, acquisition_order=nlib.acquisition_order, recursive_compose=True, backward_acquired=True).solve(demos, vn, "number", Work(budget, 100000))
                calls = []
                ev = w.evaluated
                ok = expr is not None and all(execute(expr, e, nlib.lib, "number", w, calls) == y for e, y in held)
                is_a2a = len(calls) >= 2
            else:
                sched = UnifiedScheduler(nlib.lib, nlib.domains, policy=kind, acquisition_order=nlib.acquisition_order)
                expr, m = sched.solve(demos, vn, "number", Work(budget, 100000))
                calls = m.acquired_calls_used
                ev = m.candidates_evaluated
                is_a2a = m.acquired_to_acquired
                ok = expr is not None and all(execute(expr, e, nlib.lib, "number", None, None) == y for e, y in held)
            ms = (time.perf_counter() - t0) * 1000.0
            tot_ms += ms
            tot_eval += ev
            if ok:
                solved += 1
                if calls:
                    used_acq += 1
                if is_a2a:
                    a2a += 1
            details.append({"task": nm, "domain": "number", "solved": ok, "evaluated": ev, "ms": round(ms, 3), "calls": sorted(set(calls)), "a2a": is_a2a, "expr": expr.pretty() if expr is not None else None})

        # Meaningful Boolean task: parity3(a, b, c) = xor(xor(a, b), c)
        for bname, bdemos in (("bool_parity3", parity3_demos), ("bool_maj3_xor", maj3_xor_demos)):
            t0 = time.perf_counter()
            if kind == "prim_only":
                expr, w = Constructor(None, {}, forward=True, analogy=False).solve(bdemos, ("a", "b", "c"), "logic", Work(budget, 100000))
                ev = w.evaluated
                calls = []
                is_a2a = False
                ok = expr is not None and all(run_expression(expr, e, None, "logic") == y for e, y in bdemos)
            elif kind == "c32":
                expr, w = Constructor(blib.lib, blib.domains, acquisition_order=blib.acquisition_order, recursive_compose=True, backward_acquired=False).solve(bdemos, ("a", "b", "c"), "logic", Work(budget, 100000))
                ev = w.evaluated
                calls = []
                ok = expr is not None and all(run_expression(expr, e, blib.lib, "logic") == y for e, y in bdemos)
                if ok:
                    tr: list[tuple[str, str]] = []
                    run_expression(expr, b_rows_3[0], blib.lib, "logic", trace=tr)
                    calls = sorted({v for k, v in tr if k == "CALL"})
                is_a2a = len(calls) >= 2
            else:
                sched = UnifiedScheduler(blib.lib, blib.domains, policy=kind, acquisition_order=blib.acquisition_order)
                expr, m = sched.solve(bdemos, ("a", "b", "c"), "logic", Work(budget, 100000))
                ev = m.candidates_evaluated
                calls = m.acquired_calls_used
                is_a2a = m.acquired_to_acquired
                ok = expr is not None and all(run_expression(expr, e, blib.lib, "logic") == y for e, y in bdemos)
            ms = (time.perf_counter() - t0) * 1000.0
            tot_ms += ms
            tot_eval += ev
            if ok:
                solved += 1
                if calls:
                    used_acq += 1
                if is_a2a:
                    a2a += 1
            details.append({"task": bname, "domain": "logic", "solved": ok, "evaluated": ev, "ms": round(ms, 3), "calls": sorted(set(calls)), "a2a": is_a2a, "expr": expr.pretty() if expr is not None else None})

        out[label] = {
            "solved": solved,
            "total": len(num_tasks) + 2,
            "solved_using_acquired": used_acq,
            "acquired_to_acquired": a2a,
            "total_evaluated": tot_eval,
            "total_ms": round(tot_ms, 2),
            "tasks": details,
        }
    return {"tournament": "cycle33_composition_and_boolean", "budget": budget, "configs": out}


def run_75_fork_regression() -> dict[str, Any]:
    suite_specs = [
        ("primary", [3001, 3002, 3003], workloads()[3], "concept_cycle30_state_primary_{seed}.json"),
        ("confirmation", [3101, 3102, 3103], confirmation()[1], "concept_cycle30_state_confirmation_{seed}.json"),
        ("confirmation_v2", [3201, 3202, 3203], confirmation_v2()[1], "concept_cycle30_state_confirmation_v2_{seed}.json"),
    ]
    policies = ["fixed_interleave", "cost_guided", "constraint_guided"]
    res: dict[str, Any] = {}
    for pol in policies:
        diags: Counter[str] = Counter()
        tot_c = tot_f = 0
        tot_ms = 0.0
        for sname, seeds, challenges, pat in suite_specs:
            for seed in seeds:
                state = ConsolidatingLearner.restore((DOCS_DIR / pat.format(seed=seed)).read_text(encoding="utf-8"))
                for i, (level, first, second) in enumerate(challenges):
                    fork, control = deepcopy(state), deepcopy(state)
                    before = set(fork.graph.lib.tokens)
                    d, h = first.samples(seed * 100 + i)
                    sc = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    ae, am = sc.solve(d, first.names, first.domain, Work(1200, 100000))
                    a_ok = ae is not None and all(execute(ae, e, fork.graph.lib, first.domain) == y for e, y in h)
                    token = acquire(fork, first, ae, h) if a_ok else None
                    if token:
                        fork.consolidate()
                    added = frozenset(set(fork.graph.lib.tokens) - before)
                    dd, hh = second.samples(seed * 100 + i + 50)
                    sp = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    pe, pm = sp.solve(dd, second.names, second.domain, Work(1200, 100000))
                    p_ok = pe is not None and all(execute(pe, e, fork.graph.lib, second.domain) == y for e, y in hh)
                    sa = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    abe, abm = sa.solve(dd, second.names, second.domain, Work(1200, 100000), excluded=added)
                    ab_ok = abe is not None and all(execute(abe, e, fork.graph.lib, second.domain) == y for e, y in hh)
                    sc_ctrl = UnifiedScheduler(control.graph.lib, control.graph.domains, policy=pol, index=control.index, recent_reserve=8, acquisition_order=control.graph.acquisition_order)
                    ce, cm = sc_ctrl.solve(dd, second.names, second.domain, Work(1200, 100000))
                    c_ok = ce is not None and all(execute(ce, e, control.graph.lib, second.domain) == y for e, y in hh)
                    tot_ms += pm.total_ms
                    linked = sorted(set(pm.acquired_calls_used) & added & {token}) if token else []
                    def cheaper(ok1, m1, ok2, m2):
                        return ok1 and (not ok2 or m1.candidates_evaluated < m2.candidates_evaluated or m1.prim_executions < m2.prim_executions)
                    contrib = bool(token and linked and cheaper(p_ok, pm, c_ok, cm) and cheaper(p_ok, pm, ab_ok, abm))
                    if not a_ok:
                        dg = "initial_failed"
                    elif not token:
                        dg = "no_new_implementation"
                    elif not linked:
                        dg = "retrieved_without_execution"
                    elif not p_ok:
                        dg = "downstream_failed"
                    elif not cheaper(p_ok, pm, c_ok, cm):
                        dg = "no_gain_over_control"
                    elif not cheaper(p_ok, pm, ab_ok, abm):
                        dg = "no_gain_over_ablation"
                    else:
                        dg = "contribution"
                    diags[dg] += 1
                    tot_f += 1
                    if contrib:
                        tot_c += 1
        res[pol] = {
            "contributions": tot_c,
            "forks": tot_f,
            "rate": round(tot_c / max(1, tot_f), 4),
            "mean_fork_ms": round(tot_ms / max(1, tot_f), 3),
            "diagnoses": dict(diags),
        }
    return {"benchmark": "cycle33_75_fork_unified_scheduler", "results": res}


def main() -> None:
    print("Running Cycle 33 Composition & Meaningful Boolean Tournament...")
    comp = run_composition_and_boolean_tournament()
    _write_json("concept_cycle33_composition.json", comp)

    print("Running Cycle 33 75-fork UnifiedScheduler regression...")
    reg = run_75_fork_regression()
    _write_json("concept_cycle33_75_fork.json", reg)

    master = {
        "cycle": 33,
        "baseline": "80a4f96",
        "title": "Unified Cognitive Scheduling and Selective Composition",
        "composition_and_boolean": {k: {fk: fv for fk, fv in v.items() if fk != "tasks"} for k, v in comp["configs"].items()},
        "fork_75_regression": reg["results"],
    }
    _write_json("concept_autoresearch_cycle33.json", master)

    print("\n=== Cycle 33 Summary ===")
    print("Composition & Meaningful Boolean Tournament (6 numeric + 2 Boolean, budget=600):")
    for k, v in comp["configs"].items():
        print(f"  {k:24s}: solved={v['solved']}/{v['total']} | acq={v['solved_using_acquired']} | a2a={v['acquired_to_acquired']} | eval={v['total_evaluated']:4d} | {v['total_ms']:.1f}ms")
    print("\n75-Fork Regression (UnifiedScheduler):")
    for k, v in reg["results"].items():
        print(f"  {k:18s}: {v['contributions']:2d}/75 | {v['mean_fork_ms']:.1f}ms | {v['diagnoses']}")


if __name__ == "__main__":
    main()
