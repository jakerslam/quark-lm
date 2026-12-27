"""Quark Concept — AutoResearch Cycle 34: Unified Bidirectional Reasoning & Cumulative Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Composition & Meaningful Boolean Tournament (C32 vs C33 vs C34 bidirectional)
  2. Autonomous Boolean Acquisition, Persistence (v32) & Reuse w/ Ablation
  3. 75-Fork Historical Regression (C33 constraint_guided vs C34 bidirectional)
  4. MANDATORY Independent Cumulative Learning Campaign (3 seeds × 0/10/30/100 episodes)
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


def run_composition_tournament() -> dict[str, Any]:
    add = lambda a, b: op("ADD", a, b)
    sub = lambda a, b: op("SUB", a, b)
    mul = lambda a, b: op("MUL", a, b)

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

    budget = 600
    configs = [
        ("A_prim_only", "prim_only"),
        ("B_C32_fwd_bwd", "c32"),
        ("C_C33_constraint_guided", "constraint_guided"),
        ("D_C34_bidirectional", "bidirectional"),
    ]
    out: dict[str, Any] = {}
    for label, kind in configs:
        solved = used_acq = a2a = tot_eval = mim_tot = pruned_tot = 0
        tot_ms = 0.0
        tasks_out = []
        for nm, vn, fn in num_tasks:
            demos = [(e, fn(e)) for e in (s1 if len(vn) == 1 else s2)]
            held = [(e, fn(e)) for e in (h1 if len(vn) == 1 else h2)]
            t0 = time.perf_counter()
            if kind == "prim_only":
                expr, w = Constructor(None, {}, forward=True, analogy=False).solve(demos, vn, "number", Work(budget, 100000))
                ev = w.evaluated; calls = []; is_a2a = False; mim = 0; cp = 0
                ok = expr is not None and all(execute(expr, e, None, "number") == y for e, y in held)
            elif kind == "c32":
                expr, w = Constructor(nlib.lib, nlib.domains, acquisition_order=nlib.acquisition_order, recursive_compose=True, backward_acquired=True).solve(demos, vn, "number", Work(budget, 100000))
                ev = w.evaluated; calls = []; mim = 0; cp = 0
                ok = expr is not None and all(execute(expr, e, nlib.lib, "number", None, calls) == y for e, y in held)
                calls = sorted(set(calls))
                is_a2a = len(calls) >= 2
            else:
                sched = UnifiedScheduler(nlib.lib, nlib.domains, policy=kind, acquisition_order=nlib.acquisition_order)
                expr, m = sched.solve(demos, vn, "number", Work(budget, 100000))
                ev = m.candidates_evaluated; calls = m.acquired_calls_used; is_a2a = m.acquired_to_acquired
                mim = m.meet_in_middle_hits; cp = m.constraints_pruned
                ok = expr is not None and all(execute(expr, e, nlib.lib, "number") == y for e, y in held)
            ms = (time.perf_counter() - t0) * 1000.0
            tot_ms += ms; tot_eval += ev; mim_tot += mim; pruned_tot += cp
            if ok:
                solved += 1
                if calls: used_acq += 1
                if is_a2a: a2a += 1
            tasks_out.append({"task": nm, "solved": ok, "evaluated": ev, "ms": round(ms, 3), "calls": calls, "a2a": is_a2a, "mim": mim, "expr": expr.pretty() if expr is not None else None})
        out[label] = {
            "solved": solved, "total": len(num_tasks), "using_acquired": used_acq, "a2a": a2a,
            "total_evaluated": tot_eval, "mim_hits": mim_tot, "constraints_pruned": pruned_tot,
            "total_ms": round(tot_ms, 2), "tasks": tasks_out,
        }
    return {"tournament": "cycle34_composition", "budget": budget, "configs": out}


def run_autonomous_boolean_learning() -> dict[str, Any]:
    """Section 26: Discover XOR from truth table, promote, persist v32, restore & reuse w/ ablation."""
    b2 = [{"a": a, "b": b} for a in (False, True) for b in (False, True)]
    xor_demos = [(e, e["a"] ^ e["b"]) for e in b2]
    b3 = [{"a": a, "b": b, "c": c} for a in (False, True) for b in (False, True) for c in (False, True)]
    target_demos = [(e, (e["a"] ^ e["b"]) and (not e["c"])) for e in b3]

    learner = ConsolidatingLearner()
    # 1. Autonomous discovery of XOR from truth table
    x_expr, _ = UnifiedScheduler(learner.graph.lib, learner.graph.domains, policy="bidirectional").solve(xor_demos, ("a", "b"), "logic", Work(400, 50000))
    x_ok = x_expr is not None and all(run_expression(x_expr, e, learner.graph.lib, "logic") == y for e, y in xor_demos)
    tid = learner.promote("bool_xor", x_expr, ("a", "b"), xor_demos, "logic") if x_ok else None

    # 2. Save & restore via schema v32
    saved = learner.serialize()
    reloaded = ConsolidatingLearner.restore(saved)

    # 3. Downstream unfamiliar Boolean challenge: (a XOR b) AND NOT c (with vs without learned XOR!)
    s_with = UnifiedScheduler(reloaded.graph.lib, reloaded.graph.domains, policy="bidirectional", acquisition_order=reloaded.graph.acquisition_order)
    e_with, m_with = s_with.solve(target_demos, ("a", "b", "c"), "logic", Work(400, 50000))
    ok_with = e_with is not None and all(run_expression(e_with, e, reloaded.graph.lib, "logic") == y for e, y in target_demos)

    s_abl = UnifiedScheduler(reloaded.graph.lib, reloaded.graph.domains, policy="bidirectional", acquisition_order=reloaded.graph.acquisition_order)
    e_abl, m_abl = s_abl.solve(target_demos, ("a", "b", "c"), "logic", Work(400, 50000), excluded=frozenset({tid}) if tid else frozenset())
    ok_abl = e_abl is not None and all(run_expression(e_abl, e, reloaded.graph.lib, "logic") == y for e, y in target_demos)

    return {
        "discovered_xor": x_ok,
        "promoted_token": tid,
        "with_xor": {"solved": ok_with, "evaluated": m_with.candidates_evaluated, "calls": m_with.acquired_calls_used, "expr": e_with.pretty() if e_with else None},
        "ablated_without_xor": {"solved": ok_abl, "evaluated": m_abl.candidates_evaluated, "expr": e_abl.pretty() if e_abl else None},
        "passed": bool(tid and ok_with and tid in m_with.acquired_calls_used and (not ok_abl or m_with.candidates_evaluated < m_abl.candidates_evaluated)),
    }


def run_75_fork_regression() -> dict[str, Any]:
    suite_specs = [
        ("primary", [3001, 3002, 3003], workloads()[3], "concept_cycle30_state_primary_{seed}.json"),
        ("confirmation", [3101, 3102, 3103], confirmation()[1], "concept_cycle30_state_confirmation_{seed}.json"),
        ("confirmation_v2", [3201, 3202, 3203], confirmation_v2()[1], "concept_cycle30_state_confirmation_v2_{seed}.json"),
    ]
    res: dict[str, Any] = {}
    for pol in ("constraint_guided", "bidirectional"):
        diags: Counter[str] = Counter()
        tot_c = tot_f = tot_mim = 0
        tot_ms = 0.0
        for sname, seeds, challenges, pat in suite_specs:
            for seed in seeds:
                state = ConsolidatingLearner.restore((DOCS_DIR / pat.format(seed=seed)).read_text(encoding="utf-8"))
                for i, (level, first, second) in enumerate(challenges):
                    fork, control = deepcopy(state), deepcopy(state)
                    before = set(fork.graph.lib.tokens)
                    d, h = first.samples(seed * 100 + i)
                    sc = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    ae, _ = sc.solve(d, first.names, first.domain, Work(1200, 100000))
                    a_ok = ae is not None and all(execute(ae, e, fork.graph.lib, first.domain) == y for e, y in h)
                    token = acquire(fork, first, ae, h) if a_ok else None
                    if token: fork.consolidate()
                    added = frozenset(set(fork.graph.lib.tokens) - before)
                    dd, hh = second.samples(seed * 100 + i + 50)
                    sp = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    wp = Work(1200, 100000)
                    pe, pm = sp.solve(dd, second.names, second.domain, wp)
                    p_ok = pe is not None and all(execute(pe, e, fork.graph.lib, second.domain) == y for e, y in hh)
                    sa = UnifiedScheduler(fork.graph.lib, fork.graph.domains, policy=pol, index=fork.index, recent_reserve=8, acquisition_order=fork.graph.acquisition_order)
                    abe, abm = sa.solve(dd, second.names, second.domain, Work(1200, 100000), excluded=added)
                    ab_ok = abe is not None and all(execute(abe, e, fork.graph.lib, second.domain) == y for e, y in hh)
                    sc_ctrl = UnifiedScheduler(control.graph.lib, control.graph.domains, policy=pol, index=control.index, recent_reserve=8, acquisition_order=control.graph.acquisition_order)
                    ce, cm = sc_ctrl.solve(dd, second.names, second.domain, Work(1200, 100000))
                    c_ok = ce is not None and all(execute(ce, e, control.graph.lib, second.domain) == y for e, y in hh)
                    tot_ms += pm.total_ms
                    tot_mim += pm.meet_in_middle_hits
                    linked = sorted(set(pm.acquired_calls_used) & added & {token}) if token else []
                    def cheaper(ok1, m1, ok2, m2):
                        return ok1 and (not ok2 or m1.candidates_evaluated < m2.candidates_evaluated or m1.prim_executions < m2.prim_executions)
                    contrib = bool(token and linked and cheaper(p_ok, pm, c_ok, cm) and cheaper(p_ok, pm, ab_ok, abm))
                    if not a_ok: dg = "initial_failed"
                    elif not token: dg = "no_new_implementation"
                    elif not linked and not (set(wp.retrieved_ids) & added): dg = "new_definition_not_retrieved"
                    elif not linked: dg = "retrieved_without_execution"
                    elif not p_ok: dg = "downstream_failed"
                    elif not cheaper(p_ok, pm, c_ok, cm): dg = "no_gain_over_control"
                    elif not cheaper(p_ok, pm, ab_ok, abm): dg = "no_gain_over_ablation"
                    else: dg = "contribution"
                    diags[dg] += 1; tot_f += 1
                    if contrib: tot_c += 1
        res[pol] = {
            "contributions": tot_c, "forks": tot_f,
            "rate": round(tot_c / max(1, tot_f), 4),
            "mean_fork_ms": round(tot_ms / max(1, tot_f), 3),
            "meet_in_middle_hits": tot_mim,
            "diagnoses": dict(diags),
        }
    return {"benchmark": "cycle34_75_fork", "results": res}


def run_independent_cumulative_campaign() -> dict[str, Any]:
    """MANDATORY Part E: 3 seeds × checkpoints 0/10/30/100 on structurally independent eval suites!"""
    seeds = [3401, 3402, 3403]
    checkpoints = [0, 10, 30, 100]
    budget = 300

    # Acquisition stream pool (distinct from frozen eval suites below!)
    stream_pool = [
        ("aff_2_3", ("x",), lambda e: 2 * e["x"] + 3),
        ("aff_3_1", ("x",), lambda e: 3 * e["x"] + 1),
        ("aff_2_1", ("x",), lambda e: 2 * e["x"] + 1),
        ("sq_x", ("x",), lambda e: e["x"] * e["x"]),
        ("diff_xy", ("x", "y"), lambda e: e["x"] - e["y"]),
        ("prod_xy", ("x", "y"), lambda e: e["x"] * e["y"]),
        ("ratio_xy", ("x", "y"), lambda e: e["x"] / e["y"]),
        ("sh_p2", ("x",), lambda e: e["x"] + 2),
        ("sh_m1", ("x",), lambda e: e["x"] - 1),
        ("dbl_x", ("x",), lambda e: 2 * e["x"]),
    ]

    # Independent frozen primary + confirmation evaluation suites (zero algebraic match to stream_pool!)
    frozen_eval = [
        ("fe_sq_xp2", ("x",), lambda e: (e["x"] + 2) ** 2),
        ("fe_2x3_sq", ("x",), lambda e: (2 * e["x"] + 3) ** 2),
        ("fe_2_x2_p3", ("x",), lambda e: 2 * (e["x"] ** 2) + 3),
        ("fe_2_xp1_p3", ("x",), lambda e: 2 * (e["x"] + 1) + 3),
        ("fe_diff_sq", ("x", "y"), lambda e: (e["x"] - e["y"]) * e["x"]),
        ("fe_2xy_p3", ("x", "y"), lambda e: 2 * (e["x"] * e["y"]) + 3),
    ]

    def draw(fn, vnames, rng, n=4, pool=(1, 2, 3, 4, 5, 6)):
        out = []
        for _ in range(n):
            e = {v: Fraction(rng.choice(pool)) for v in vnames}
            out.append((e, fn(e)))
        return out

    conditions = ("A_fresh", "B_c34_frozen", "C_c34_continual")
    per_seed = []
    for seed in seeds:
        rng = random.Random(seed)
        # Pre-generate frozen eval data
        eval_data = [(nm, vn, draw(fn, vn, rng, 4, (1, 2, 3, 4)), draw(fn, vn, rng, 2, (5, 7))) for nm, vn, fn in frozen_eval]
        # Build 100-episode stream
        ep_list = []
        for k in range(100):
            nm, vn, fn = stream_pool[k % len(stream_pool)]
            ep_list.append((f"{nm}_{k}", vn, draw(fn, vn, rng, 4, (1, 2, 3, 4)), draw(fn, vn, rng, 2, (5, 7))))

        learner_c = ConsolidatingLearner()
        learner_b = ConsolidatingLearner()
        # Warmup frozen baseline B with 10 initial episodes (representing fixed initial knowledge)
        acq_c = 0
        ckpts: dict[str, Any] = {}
        ep_idx = 0
        for ckpt in checkpoints:
            while ep_idx < ckpt:
                enm, vn, dm, hd = ep_list[ep_idx]
                sc = UnifiedScheduler(learner_c.graph.lib, learner_c.graph.domains, policy="bidirectional", index=learner_c.index, recent_reserve=8, acquisition_order=learner_c.graph.acquisition_order)
                expr, _ = sc.solve(dm, vn, "number", Work(budget, 100000))
                if expr is not None and all(execute(expr, e, learner_c.graph.lib, "number") == y for e, y in hd):
                    tid = learner_c.promote(enm, expr, vn, hd, "number")
                    if tid:
                        acq_c += 1
                if ep_idx < 10:
                    sb = UnifiedScheduler(learner_b.graph.lib, learner_b.graph.domains, policy="bidirectional", index=learner_b.index, recent_reserve=8, acquisition_order=learner_b.graph.acquisition_order)
                    be, _ = sb.solve(dm, vn, "number", Work(budget, 100000))
                    if be is not None and all(execute(be, e, learner_b.graph.lib, "number") == y for e, y in hd):
                        learner_b.promote(enm, be, vn, hd, "number")
                ep_idx += 1

            row_c: dict[str, Any] = {}
            for cname in conditions:
                lib = None if cname == "A_fresh" else (learner_b.graph.lib if cname == "B_c34_frozen" else learner_c.graph.lib)
                doms = {} if cname == "A_fresh" else (learner_b.graph.domains if cname == "B_c34_frozen" else learner_c.graph.domains)
                idx = None if cname == "A_fresh" else (learner_b.index if cname == "B_c34_frozen" else learner_c.index)
                ord_l = None if cname == "A_fresh" else (learner_b.graph.acquisition_order if cname == "B_c34_frozen" else learner_c.graph.acquisition_order)
                solved = tot_ev = used_acq = 0
                for fnm, vn, dm, hd in eval_data:
                    ss = UnifiedScheduler(lib, doms, policy="bidirectional", index=idx, recent_reserve=8, acquisition_order=ord_l)
                    fe, fm = ss.solve(dm, vn, "number", Work(budget, 100000))
                    tot_ev += fm.candidates_evaluated
                    if fe is not None and all(execute(fe, e, lib, "number") == y for e, y in hd):
                        solved += 1
                        if fm.acquired_calls_used:
                            used_acq += 1
                row_c[cname] = {
                    "solved": solved, "total": len(eval_data),
                    "accuracy": round(solved / len(eval_data), 4),
                    "total_evaluated": tot_ev,
                    "used_acquired": used_acq,
                    "tokens_stored": 0 if lib is None else len(lib.tokens),
                }
            ckpts[str(ckpt)] = row_c
        per_seed.append({"seed": seed, "total_promoted_continual": acq_c, "checkpoints": ckpts})

    summary: dict[str, Any] = {}
    for ckpt in checkpoints:
        sk = str(ckpt)
        summary[sk] = {}
        for cname in conditions:
            summary[sk][cname] = {
                "mean_accuracy": round(statistics.mean(r["checkpoints"][sk][cname]["accuracy"] for r in per_seed), 4),
                "mean_evaluated": round(statistics.mean(r["checkpoints"][sk][cname]["total_evaluated"] for r in per_seed), 1),
                "mean_used_acquired": round(statistics.mean(r["checkpoints"][sk][cname]["used_acquired"] for r in per_seed), 2),
                "mean_tokens": round(statistics.mean(r["checkpoints"][sk][cname]["tokens_stored"] for r in per_seed), 1),
            }
    return {"campaign": "cycle34_independent_cumulative_0_10_30_100", "seeds": seeds, "checkpoints": checkpoints, "budget": budget, "per_seed": per_seed, "summary_means": summary}


def main() -> None:
    print("Running Cycle 34 Composition Tournament...")
    comp = run_composition_tournament()
    _write_json("concept_cycle34_composition.json", comp)

    print("Running Cycle 34 Autonomous Boolean Learning & Reuse...")
    bool_res = run_autonomous_boolean_learning()
    _write_json("concept_cycle34_boolean_learning.json", bool_res)

    print("Running Cycle 34 75-Fork Historical Regression...")
    reg = run_75_fork_regression()
    _write_json("concept_cycle34_75_fork.json", reg)

    print("Running Cycle 34 MANDATORY Independent Cumulative Campaign (3 seeds × 0/10/30/100)...")
    cum = run_independent_cumulative_campaign()
    _write_json("concept_cycle34_cumulative_campaign.json", cum)

    master = {
        "cycle": 34,
        "baseline": "76d6564",
        "title": "Unified Bidirectional Reasoning and Cumulative Intelligence",
        "composition": {k: {fk: fv for fk, fv in v.items() if fk != "tasks"} for k, v in comp["configs"].items()},
        "autonomous_boolean_learning": bool_res,
        "fork_75_regression": reg["results"],
        "cumulative_campaign_summary_100": cum["summary_means"]["100"],
    }
    _write_json("concept_autoresearch_cycle34.json", master)

    print("\n=== Cycle 34 Summary ===")
    print("Composition (6 numeric, budget=600):")
    for k, v in comp["configs"].items():
        print(f"  {k:24s}: solved={v['solved']}/{v['total']} | acq={v['using_acquired']} | mim={v['mim_hits']} | pruned={v['constraints_pruned']} | eval={v['total_evaluated']} | {v['total_ms']:.1f}ms")
    print(f"\nAutonomous Boolean Learning: passed={bool_res['passed']} | xor={bool_res['discovered_xor']} | with={bool_res['with_xor']['solved']} ({bool_res['with_xor']['evaluated']} ev) | abl={bool_res['ablated_without_xor']['solved']} ({bool_res['ablated_without_xor']['evaluated']} ev)")
    print("\n75-Fork Regression:")
    for k, v in reg["results"].items():
        print(f"  {k:18s}: {v['contributions']:2d}/75 | mim={v['meet_in_middle_hits']} | {v['mean_fork_ms']:.1f}ms | {v['diagnoses']}")
    print("\nIndependent Cumulative Campaign @ 100 episodes (3 seeds):")
    for k, v in cum["summary_means"]["100"].items():
        print(f"  {k:16s}: acc={v['mean_accuracy']:.4f} | eval={v['mean_evaluated']:.1f} | used_acq={v['mean_used_acquired']:.2f} | toks={v['mean_tokens']:.1f}")


if __name__ == "__main__":
    main()
