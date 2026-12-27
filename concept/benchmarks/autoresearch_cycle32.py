"""Quark Concept — AutoResearch Cycle 32: Recursive Composition of Acquired Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. 75-fork causal composition campaign on real saved Cycle 30 ckpt-100 states
     comparing C30_baseline / C31_recency / C32_forward / C32_fwd_bwd
  2. Independent recursive composition suite (numeric g(f(x)), f(g(x)), h(f(x),g(y)),
     f(h(g(x),y)), backward-acquired linear inversion, AND Boolean recursive composition!)
  3. Part E Fortify checks (nonempty recursive factoring journal + undo + restore,
     prune_intern_pool accounting, autonomous discover->promote->save->restore->reuse,
     and stable acquisition chronology across serialization)
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import time
from typing import Any

from concept.benchmarks.cycle29_tasks import X, Y, op
from concept.benchmarks.cycle30_campaign import acquire, depth, execute
from concept.benchmarks.cycle30_tasks import Task, confirmation, confirmation_v2, workloads
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.canonical_dag import pack_recursive_library, verify_dag_roundtrip
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Constructor, Work
from concept.tokens.recursive_library import RecursiveLibrary, run_expression, scope_math

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _solve_cfg(state: ConsolidatingLearner, task: Task, demos, held, excluded, *,
               recent_reserve: int, recursive_compose: bool, backward_acquired: bool):
    t0 = time.perf_counter()
    planner = Constructor(
        state.graph.lib, state.graph.domains, index=state.index,
        recent_reserve=recent_reserve,
        acquisition_order=getattr(state.graph, "acquisition_order", None),
        recursive_compose=recursive_compose,
        backward_acquired=backward_acquired,
    )
    expr, w = planner.solve(demos, task.names, task.domain, Work(1200, 100000), excluded)
    calls: list[str] = []
    try:
        ok = expr is not None and all(execute(expr, e, state.graph.lib, task.domain, w, calls) == y for e, y in held)
    except Exception:
        ok = False
    return {
        "correct": ok,
        "calls": calls,
        "depth": depth(expr, state.graph.lib),
        "seconds": time.perf_counter() - t0,
        "work": {k: v for k, v in w.snapshot().items() if k != "trace"},
    }, expr


def run_75_fork_campaign() -> dict[str, Any]:
    suite_specs = [
        ("primary", [3001, 3002, 3003], workloads()[3], "concept_cycle30_state_primary_{seed}.json"),
        ("confirmation", [3101, 3102, 3103], confirmation()[1], "concept_cycle30_state_confirmation_{seed}.json"),
        ("confirmation_v2", [3201, 3202, 3203], confirmation_v2()[1], "concept_cycle30_state_confirmation_v2_{seed}.json"),
    ]
    configs = [
        ("C30_baseline", 0, False, False),
        ("C31_recency", 8, False, False),
        ("C32_forward", 8, True, False),
        ("C32_fwd_bwd", 8, True, True),
    ]
    results: dict[str, Any] = {}
    for label, res_n, rec_fwd, rec_bwd in configs:
        diags: Counter[str] = Counter()
        by_suite: dict[str, Any] = {}
        tot_contrib = tot_forks = 0
        tot_ms = 0.0
        for sname, seeds, challenges, pat in suite_specs:
            sc = 0
            sf = 0
            sd: Counter[str] = Counter()
            for seed in seeds:
                state = ConsolidatingLearner.restore((DOCS_DIR / pat.format(seed=seed)).read_text(encoding="utf-8"))
                for i, (level, first, second) in enumerate(challenges):
                    fork, control = deepcopy(state), deepcopy(state)
                    before = set(fork.graph.lib.tokens)
                    d, h = first.samples(seed * 100 + i)
                    a, ae = _solve_cfg(fork, first, d, h, frozenset(), recent_reserve=res_n, recursive_compose=rec_fwd, backward_acquired=rec_bwd)
                    token = acquire(fork, first, ae, h) if a["correct"] else None
                    if token:
                        fork.consolidate()
                    added = frozenset(set(fork.graph.lib.tokens) - before)
                    dd, hh = second.samples(seed * 100 + i + 50)
                    p, _ = _solve_cfg(fork, second, dd, hh, frozenset(), recent_reserve=res_n, recursive_compose=rec_fwd, backward_acquired=rec_bwd)
                    ab, _ = _solve_cfg(fork, second, dd, hh, added, recent_reserve=res_n, recursive_compose=rec_fwd, backward_acquired=rec_bwd)
                    co, _ = _solve_cfg(control, second, dd, hh, frozenset(), recent_reserve=res_n, recursive_compose=rec_fwd, backward_acquired=rec_bwd)
                    tot_ms += p["seconds"] * 1000.0
                    linked = sorted(set(p["calls"]) & added & {token}) if token else []
                    def cheaper(x, y):
                        return x["correct"] and (not y["correct"] or x["work"]["evaluated"] < y["work"]["evaluated"]
                                                 or x["work"]["primitives"] < y["work"]["primitives"])
                    contrib = bool(token and linked and cheaper(p, co) and cheaper(p, ab))
                    if not a["correct"]:
                        dg = "initial_verification_or_search_failed"
                    elif not token:
                        dg = "no_new_implementation"
                    elif not linked and not (set(p["work"]["retrieved_ids"]) & added):
                        dg = "new_definition_not_retrieved"
                    elif not linked:
                        dg = "retrieved_without_execution"
                    elif not p["correct"]:
                        dg = "downstream_verification_failed"
                    elif not cheaper(p, co):
                        dg = "no_measured_gain_over_control"
                    elif not cheaper(p, ab):
                        dg = "no_measured_gain_over_ablation"
                    else:
                        dg = "contribution"
                    sd[dg] += 1
                    diags[dg] += 1
                    sf += 1
                    tot_forks += 1
                    if contrib:
                        sc += 1
                        tot_contrib += 1
            by_suite[sname] = {"contributions": sc, "forks": sf, "diagnoses": dict(sd)}
        results[label] = {
            "contributions": tot_contrib,
            "forks": tot_forks,
            "rate": round(tot_contrib / max(1, tot_forks), 4),
            "mean_fork_ms": round(tot_ms / max(1, tot_forks), 3),
            "diagnoses": dict(diags),
            "by_suite": by_suite,
        }
    return {"campaign": "cycle32_75_fork_causal_campaign", "results": results}


def run_composition_suite() -> dict[str, Any]:
    """Direct test of recursive forward & backward composition across number AND logic domains."""
    add = lambda a, b: op("ADD", a, b)
    sub = lambda a, b: op("SUB", a, b)
    mul = lambda a, b: op("MUL", a, b)

    # Numeric library: f(x) = 2x + 3, g(x) = x^2, h(x, y) = x - y
    num_lib = RecursiveLibrary()
    f_tpl = num_lib.intern(scope_math(add(mul(X, 2), 3)))
    g_tpl = num_lib.intern(scope_math(mul(X, X)))
    h_tpl = num_lib.intern(scope_math(sub(X, Y)))
    num_lib.lib.register(CognitiveToken("tok:f", f_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
    num_lib.lib.register(CognitiveToken("tok:g", g_tpl, ("x",), "acquired", dependencies=("prim:math.mul",), epistemic_status="validated", validation_count=3))
    num_lib.lib.register(CognitiveToken("tok:h", h_tpl, ("x", "y"), "acquired", dependencies=("prim:math.sub",), epistemic_status="validated", validation_count=3))
    for tid in ("tok:f", "tok:g", "tok:h"):
        num_lib.domains[tid] = "number"
        num_lib.record_acquisition(tid)

    num_tasks = [
        ("g_of_f", ("x",), lambda e: (2 * e["x"] + 3) ** 2),
        ("f_of_g", ("x",), lambda e: 2 * (e["x"] ** 2) + 3),
        ("f_of_x_plus_y", ("x", "y"), lambda e: 2 * (e["x"] + e["y"]) + 3),
        ("f_of_x_mul_y_plus_1", ("x", "y"), lambda e: 2 * (e["x"] * e["y"] + 1) + 3),
        ("h_of_f_g", ("x", "y"), lambda e: (2 * e["x"] + 3) - (e["y"] ** 2)),
    ]
    sample_envs_1 = [{"x": Fraction(v)} for v in (1, 2, 3, 4)]
    held_envs_1 = [{"x": Fraction(v)} for v in (5, 7)]
    sample_envs_2 = [{"x": Fraction(a), "y": Fraction(b)} for a, b in ((2, 3), (4, 1), (3, 5), (6, 2))]
    held_envs_2 = [{"x": Fraction(a), "y": Fraction(b)} for a, b in ((7, 3), (5, 4))]

    # Logic library: tok:nand(a, b) = NOT(AND(a, b)), tok:not(a) = NOT(a)
    logic_lib = RecursiveLibrary()
    nand_tpl = logic_lib.intern(E("NOT", (E("AND", (P("a", "bool"), P("b", "bool"))),)))
    not_tpl = logic_lib.intern(E("NOT", (P("a", "bool"),)))
    logic_lib.lib.register(CognitiveToken("tok:nand", nand_tpl, ("a", "b"), "acquired", dependencies=(), epistemic_status="validated", validation_count=4))
    logic_lib.lib.register(CognitiveToken("tok:not", not_tpl, ("a",), "acquired", dependencies=(), epistemic_status="validated", validation_count=2))
    for tid in ("tok:nand", "tok:not"):
        logic_lib.domains[tid] = "logic"
        logic_lib.record_acquisition(tid)

    logic_demos = [({"a": a, "b": b}, not (not (a and b))) for a in (False, True) for b in (False, True)]

    modes = [
        ("C31_no_compose", False, False),
        ("C32_forward", True, False),
        ("C32_fwd_bwd", True, True),
    ]
    rows: dict[str, Any] = {}
    for mlabel, rec_f, rec_b in modes:
        mode_res = []
        solved_cnt = 0
        used_acq = 0
        for name, vnames, fn in num_tasks:
            s_envs = sample_envs_1 if len(vnames) == 1 else sample_envs_2
            h_envs = held_envs_1 if len(vnames) == 1 else held_envs_2
            demos = [(e, fn(e)) for e in s_envs]
            held = [(e, fn(e)) for e in h_envs]
            c = Constructor(num_lib.lib, num_lib.domains, acquisition_order=num_lib.acquisition_order,
                            recursive_compose=rec_f, backward_acquired=rec_b)
            expr, w = c.solve(demos, vnames, "number", Work(1200, 100000))
            calls: list[str] = []
            ok = expr is not None and all(execute(expr, e, num_lib.lib, "number", w, calls) == y for e, y in held)
            if ok:
                solved_cnt += 1
                if calls:
                    used_acq += 1
            mode_res.append({
                "task": name, "domain": "number", "solved": ok,
                "evaluated": w.evaluated, "calls_used": sorted(set(calls)),
                "expr": expr.pretty() if expr is not None else None,
            })
        # Boolean task: NOT(NAND(a, b)) = AND(a, b) via acquired tok:not(tok:nand(a, b))
        cl = Constructor(logic_lib.lib, logic_lib.domains, acquisition_order=logic_lib.acquisition_order,
                         recursive_compose=rec_f, backward_acquired=rec_b)
        lexpr, lw = cl.solve(logic_demos, ("a", "b"), "logic", Work(600, 50000))
        lcalls: list[str] = []
        lok = lexpr is not None and all(run_expression(lexpr, e, logic_lib.lib, "logic", trace=None) == y for e, y in logic_demos)
        if lexpr is not None:
            tr: list[tuple[str, str]] = []
            run_expression(lexpr, {"a": True, "b": False}, logic_lib.lib, "logic", trace=tr)
            lcalls = sorted({v for k, v in tr if k == "CALL"})
        if lok:
            solved_cnt += 1
            if lcalls:
                used_acq += 1
        mode_res.append({
            "task": "logic_not_nand", "domain": "logic", "solved": lok,
            "evaluated": lw.evaluated, "calls_used": lcalls,
            "expr": lexpr.pretty() if lexpr is not None else None,
        })
        rows[mlabel] = {
            "solved": solved_cnt, "total": len(num_tasks) + 1,
            "solved_using_acquired": used_acq, "tasks": mode_res,
        }
    return {"suite": "cycle32_composition_suite", "modes": rows}


def run_fortify_checks() -> dict[str, Any]:
    """Part E: nonempty factoring journal + undo + restore + pool pruning + autonomous discover->reuse."""
    g = RecursiveLibrary()
    add = lambda a, b: scope_math(op("ADD", a, b))
    mul = lambda a, b: scope_math(op("MUL", a, b))
    for i in range(6):
        k = 2 + i
        inner = mul(add(mul(X, 2), 3), add(mul(X, 2), 3))
        body = add(inner, k)
        val = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + k)) for v in (1, 2, 3)]
        g.add_source(f"s_{i}", body, "number", "src:fact", val)

    fact_res = g.factor(min_support=3, max_new=1)
    nonempty_journal = len(g.journal) >= 1
    rt_before = g.runtime_sharing_stats()

    # Save & restore with NONEMPTY journal & explicit acquisition_order!
    pkg = pack_recursive_library(g)
    vrt = verify_dag_roundtrip(g, pkg)
    order_before = list(g.acquisition_order)

    # Restore via unpack & undo() -> verify historical execution preserved!
    from concept.tokens.canonical_dag import unpack_recursive_library
    restored = unpack_recursive_library(pkg.payload)
    order_after = list(restored.acquisition_order)
    undo_ok = restored.undo()
    exec_after_undo = all(
        restored.execute(f"s_{i}", {"x": Fraction(5)}) == Fraction((2 * 5 + 3) ** 2 + (2 + i))
        for i in range(6)
    )
    pruned = restored.prune_intern_pool()

    # Autonomous discovery -> promote -> consolidate -> save -> restore -> reuse!
    learner = ConsolidatingLearner()
    target_demos = [({"x": Fraction(v)}, Fraction(3 * v + 4)) for v in (1, 2, 3, 4)]
    target_held = [({"x": Fraction(v)}, Fraction(3 * v + 4)) for v in (5, 7)]
    expr, _ = learner.solve(target_demos, ("x",), "number")
    promoted = learner.promote("auto_3x_p4", expr, ("x",), target_held, "number") if expr is not None else None
    saved_txt = learner.serialize()
    reloaded = ConsolidatingLearner.restore(saved_txt)
    auto_ok = (promoted is not None) and ("auto_3x_p4" in reloaded.graph.sources) and all(
        reloaded.graph.execute("auto_3x_p4", e) == y for e, y in target_held
    )

    return {
        "nonempty_journal_created": nonempty_journal,
        "factored_tokens": len(fact_res["promoted"]),
        "roundtrip_with_journal_ok": vrt["ok"],
        "acquisition_order_stable": order_before == order_after and len(order_before) >= 1,
        "undo_ok": undo_ok,
        "exec_after_undo_ok": exec_after_undo,
        "zero_dup_runtime_before_save": rt_before["duplicate_runtime_objects"] == 0,
        "pruned_unreachable_pool_entries": pruned,
        "autonomous_discover_promote_save_restore_reuse_ok": auto_ok,
        "passed": all((nonempty_journal, vrt["ok"], order_before == order_after, undo_ok, exec_after_undo, auto_ok)),
    }


def main() -> None:
    print("Running Cycle 32 75-fork causal campaign...")
    causal = run_75_fork_campaign()
    _write_json("concept_cycle32_causal_campaign.json", causal)

    print("Running Cycle 32 recursive composition suite (number + logic)...")
    comp = run_composition_suite()
    _write_json("concept_cycle32_composition_suite.json", comp)

    print("Running Cycle 32 Part E Fortify checks...")
    fort = run_fortify_checks()
    _write_json("concept_cycle32_fortify.json", fort)

    master = {
        "cycle": 32,
        "baseline": "9fcef2c",
        "title": "Recursive Composition of Acquired Intelligence",
        "causal_campaign_75_forks": causal["results"],
        "composition_suite": {k: {fk: fv for fk, fv in v.items() if fk != "tasks"} for k, v in comp["modes"].items()},
        "fortify_passed": fort["passed"],
    }
    _write_json("concept_autoresearch_cycle32.json", master)

    print("\n=== Cycle 32 Summary ===")
    print("75-Fork Causal Campaign (real Cycle 30 ckpt-100 states):")
    for k, v in causal["results"].items():
        print(f"  {k:14s}: {v['contributions']:2d}/75 | rwe={v['diagnoses'].get('retrieved_without_execution', 0):2d} | nret={v['diagnoses'].get('new_definition_not_retrieved', 0):2d} | {v['mean_fork_ms']:.1f}ms")
    print("\nComposition Suite (5 numeric + 1 Boolean):")
    for k, v in comp["modes"].items():
        print(f"  {k:15s}: solved={v['solved']}/{v['total']} | using_acquired={v['solved_using_acquired']}")
    print(f"\nPart E Fortify passed: {fort['passed']} | journal={fort['nonempty_journal_created']} | undo={fort['undo_ok']} | order_stable={fort['acquisition_order_stable']} | auto_reuse={fort['autonomous_discover_promote_save_restore_reuse_ok']}")


if __name__ == "__main__":
    main()
