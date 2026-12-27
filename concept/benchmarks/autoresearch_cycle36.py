"""Quark Concept — AutoResearch Cycle 36: Constraint-Directed Intelligence & Combinatorial Reduction.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Astra 72-trial `intermediate_goals` reproduction (baseline / join / matched)
  2. Independent Acquisition-Chain Scaling (depths 2, 4, 8 across 3 distinct families)
  3. MANDATORY Progressive 100-Episode Cumulative Learning Campaign (3 seeds × 0/10/30/100)
  4. Autonomous Boolean Compounding w/ Generalized Residual Join (budgets 400/800/1500)
  5. 75-Fork Historical Regression (residual_join=False vs True)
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

from concept.benchmarks.cycle30_campaign import acquire, execute
from concept.benchmarks.cycle30_tasks import confirmation, confirmation_v2, workloads
from concept.benchmarks.intermediate_goals import run as run_intermediate_goals
from concept.quantitative.engine import eval_math_expr
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work, Exhausted
from concept.tokens.recursive_library import run_expression
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _verify_exec(expr, held, lib, domain="number") -> tuple[bool, list[str]]:
    if expr is None:
        return False, []
    calls: list[str] = []
    try:
        if domain == "number":
            for env, y in held:
                if eval_math_expr(expr, env, lib, _max_depth=64, _on_call=calls.append) != y:
                    return False, list(dict.fromkeys(calls))
        else:
            for env, y in held:
                tr: list[tuple[str, str]] = []
                r = run_expression(expr, env, lib, "logic", trace=tr)
                calls.extend(v for k, v in tr if k == "CALL")
                if r != y:
                    return False, list(dict.fromkeys(calls))
    except Exception:
        return False, list(dict.fromkeys(calls))
    return True, list(dict.fromkeys(calls))


def _solve(learner, demos, held, names, domain="number", budget=400, residual_join=False, excluded=frozenset()):
    lib = None if learner is None else learner.graph.lib
    doms = {} if learner is None else learner.graph.domains
    idx = None if learner is None else learner.index
    ord_l = None if learner is None else learner.graph.acquisition_order
    sc = UnifiedScheduler(lib, doms, policy="bidirectional", index=idx, recent_reserve=8,
                          acquisition_order=ord_l, residual_join=residual_join)
    w = Work(budget, 100000)
    try:
        expr, m = sc.solve(demos, names, domain, w, excluded=excluded)
    except Exhausted:
        return {"solved": False, "expr": None, "evals": w.evaluated, "ops": w.spent(), "ms": 0.0, "calls": [], "mim": 0}
    ok, calls = _verify_exec(expr, held, lib, domain)
    return {"solved": ok, "expr": expr, "evals": w.evaluated, "ops": w.spent(), "ms": m.total_ms, "calls": calls, "mim": m.meet_in_middle_hits}


def summarize_intermediate_goals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for mode in ("baseline", "join", "matched"):
        sub = [r for r in rows if r["mode"] == mode]
        out[mode] = {
            "correct": sum(1 for r in sub if r["correct"]),
            "total": len(sub),
            "total_candidates": sum(r["candidates"] for r in sub),
            "total_operations": sum(r["operations"] for r in sub),
            "total_ms": round(sum(r["ms"] for r in sub), 2),
        }
    return out


# ---------------------------------------------------------------------------
# 2. Independent Acquisition-Chain Scaling (depths 2, 4, 8 × 3 families)
# ---------------------------------------------------------------------------

def _make_chain(a: int, b: int, depth: int):
    """Build a depth-N compounding chain starting from f0(x) = a*x + b."""
    stages = []
    cur = lambda e, _a=a, _b=b: _a * e["x"] + _b
    stages.append(("s0_affine", cur))
    for k in range(1, depth):
        prev = cur
        if k % 3 == 1:
            cur = lambda e, _p=prev: _p(e) ** 2
            stages.append((f"s{k}_sq", cur))
        elif k % 3 == 2:
            cur = lambda e, _p=prev, _c=(k % 3) + 1: _p(e) + _c
            stages.append((f"s{k}_add", cur))
        else:
            cur = lambda e, _p=prev: _p(e) * 2
            stages.append((f"s{k}_dbl", cur))
    return stages


def run_acquisition_chains() -> dict[str, Any]:
    families = [(2, 3), (3, 1), (2, 1)]
    depths = (2, 4, 8)
    budget = 400
    rows = []
    for d in depths:
        for mode_label, res_j in (("no_residual", False), ("residual_join", True)):
            complete = 0
            tot_evals = tot_ops = 0
            tot_ms = 0.0
            first_fails = []
            for a, b in families:
                stages = _make_chain(a, b, d)
                learner = ConsolidatingLearner()
                ok_chain = True
                fail_at = None
                for si, (snm, fn) in enumerate(stages):
                    dm = [({"x": Fraction(v)}, Fraction(fn({"x": v}))) for v in (-1, 0, 1, 2)]
                    hd = [({"x": Fraction(v)}, Fraction(fn({"x": v}))) for v in (3, 4)]
                    r = _solve(learner, dm, hd, ("x",), budget=budget, residual_join=res_j)
                    tot_evals += r["evals"]; tot_ops += r["ops"]; tot_ms += r["ms"]
                    if not r["solved"]:
                        ok_chain = False; fail_at = si; break
                    learner.promote(f"f{a}_{b}_{snm}", r["expr"], ("x",), hd, "number")
                if ok_chain:
                    complete += 1
                else:
                    first_fails.append(fail_at)
            rows.append({
                "depth": d, "mode": mode_label,
                "complete_chains": complete, "total_chains": len(families),
                "completion_rate": round(complete / len(families), 4),
                "first_failed_stages": first_fails,
                "total_evals": tot_evals, "total_ops": tot_ops, "total_ms": round(tot_ms, 2),
            })
    return {"experiment": "cycle36_acquisition_chain_scaling", "budget": budget, "rows": rows}


# ---------------------------------------------------------------------------
# 3. MANDATORY Progressive 100-Episode Cumulative Campaign (3 seeds × 0/10/30/100)
# ---------------------------------------------------------------------------

def run_progressive_100ep_campaign() -> dict[str, Any]:
    seeds = [3601, 3602, 3603]
    checkpoints = [0, 10, 30, 100]
    budget = 350

    # Progressive non-saturated stream (distinct affine params + compositions!)
    def make_stream(seed: int):
        rng = random.Random(seed)
        eps = []
        for k in range(100):
            if k < 20:
                a = 2 + (k % 3); b = 1 + (k % 4)
                fn = lambda e, _a=a, _b=b: _a * e["x"] + _b
                vn = ("x",)
            elif k < 50:
                a = 2 + (k % 3); b = 1 + (k % 3)
                fn = lambda e, _a=a, _b=b: (_a * e["x"] + _b) ** 2
                vn = ("x",)
            elif k < 80:
                a = 2 + (k % 2); b = 1 + (k % 3)
                fn = lambda e, _a=a, _b=b: (_a * e["x"] + _b) ** 2 + (k % 3 + 1)
                vn = ("x",)
            else:
                a = 2 + (k % 2); b = 1 + (k % 3)
                fn = lambda e, _a=a, _b=b: (_a * e["x"] + _b) + e["y"] * (1 + (k % 2))
                vn = ("x", "y")
            dm = [(env, fn(env)) for env in ({v: Fraction(rng.choice((-1, 0, 1, 2, 3))) for v in vn} for _ in range(4))]
            hd = [(env, fn(env)) for env in ({v: Fraction(rng.choice((4, 5))) for v in vn} for _ in range(2))]
            eps.append((f"ep_{k}", vn, dm, hd))
        return eps

    frozen_eval = [
        ("ev_sq_2x3_p3", ("x",), lambda e: (2 * e["x"] + 3) ** 2 + 3),
        ("ev_sq_3x1_p2", ("x",), lambda e: (3 * e["x"] + 1) ** 2 + 2),
        ("ev_diff_2x3", ("x", "y"), lambda e: (2 * e["x"] + 3) - (e["y"] ** 2)),
        ("ev_prod_x2_y1", ("x", "y"), lambda e: (e["x"] + 2) * (e["y"] + 1)),
        ("ev_2_sq_xp2", ("x",), lambda e: 2 * ((e["x"] + 2) ** 2)),
        ("ev_xy_add_2x", ("x", "y"), lambda e: e["x"] * e["y"] + 2 * e["x"]),
    ]

    conditions = ("A_fresh", "B_continual_no_res", "C_continual_residual")
    per_seed = []
    for seed in seeds:
        rng = random.Random(seed + 77)
        stream = make_stream(seed)
        ev_data = [
            (nm, vn,
             [(env, fn(env)) for env in ({v: Fraction(rng.choice((0, 1, 2, 3))) for v in vn} for _ in range(4))],
             [(env, fn(env)) for env in ({v: Fraction(rng.choice((4, 5))) for v in vn} for _ in range(2))])
            for nm, vn, fn in frozen_eval
        ]
        learners = {"B_continual_no_res": ConsolidatingLearner(), "C_continual_residual": ConsolidatingLearner()}
        ckpts: dict[str, Any] = {}
        ep_i = 0
        for ckpt in checkpoints:
            while ep_i < ckpt:
                enm, vn, dm, hd = stream[ep_i]
                for cname, res_j in (("B_continual_no_res", False), ("C_continual_residual", True)):
                    r = _solve(learners[cname], dm, hd, vn, budget=budget, residual_join=res_j)
                    if r["solved"]:
                        learners[cname].promote(enm, r["expr"], vn, hd, "number")
                ep_i += 1
            row = {}
            for cname in conditions:
                lr = None if cname == "A_fresh" else learners[cname]
                res_j = cname == "C_continual_residual"
                sv = evs = uacq = 0
                for _, vn, dm, hd in ev_data:
                    rr = _solve(lr, dm, hd, vn, budget=budget, residual_join=res_j)
                    evs += rr["evals"]
                    if rr["solved"]:
                        sv += 1
                        if rr["calls"]:
                            uacq += 1
                row[cname] = {
                    "accuracy": round(sv / len(ev_data), 4),
                    "evaluated": evs,
                    "used_acquired": uacq,
                    "tokens": 0 if lr is None else len(lr.graph.lib.tokens),
                }
            ckpts[str(ckpt)] = row
        per_seed.append({"seed": seed, "checkpoints": ckpts})

    summary = {
        str(ckpt): {
            c: {
                "mean_accuracy": round(statistics.mean(r["checkpoints"][str(ckpt)][c]["accuracy"] for r in per_seed), 4),
                "mean_evaluated": round(statistics.mean(r["checkpoints"][str(ckpt)][c]["evaluated"] for r in per_seed), 1),
                "mean_used_acquired": round(statistics.mean(r["checkpoints"][str(ckpt)][c]["used_acquired"] for r in per_seed), 2),
                "mean_tokens": round(statistics.mean(r["checkpoints"][str(ckpt)][c]["tokens"] for r in per_seed), 1),
            }
            for c in conditions
        }
        for ckpt in checkpoints
    }
    return {"campaign": "cycle36_progressive_100ep", "seeds": seeds, "checkpoints": checkpoints, "budget": budget, "per_seed": per_seed, "summary_means": summary}


# ---------------------------------------------------------------------------
# 4. Boolean Compounding w/ Generalized Residual Join
# ---------------------------------------------------------------------------

def run_boolean_residual_compounding() -> dict[str, Any]:
    b2 = [{"a": a, "b": b} for a in (False, True) for b in (False, True)]
    xor_d = [(e, e["a"] ^ e["b"]) for e in b2]
    b3 = [{"a": a, "b": b, "c": c} for a in (False, True) for b in (False, True) for c in (False, True)]
    t_and_not = [(e, (e["a"] ^ e["b"]) and (not e["c"])) for e in b3]
    t_parity3 = [(e, (e["a"] ^ e["b"]) ^ e["c"]) for e in b3]

    rows = []
    for res_j in (False, True):
        learner = ConsolidatingLearner()
        rx = _solve(learner, xor_d, xor_d, ("a", "b"), domain="logic", budget=400, residual_join=res_j)
        tid = learner.promote("bool_xor", rx["expr"], ("a", "b"), xor_d, "logic") if rx["solved"] else None
        for bud in (400, 800, 1500):
            rw = _solve(learner, t_and_not, t_and_not, ("a", "b", "c"), domain="logic", budget=bud, residual_join=res_j)
            pw = _solve(learner, t_parity3, t_parity3, ("a", "b", "c"), domain="logic", budget=bud, residual_join=res_j)
            rows.append({
                "residual_join": res_j, "budget": bud, "xor_ok": rx["solved"],
                "and_not_solved": rw["solved"], "and_not_evals": rw["evals"], "and_not_calls": rw["calls"],
                "parity3_solved": pw["solved"], "parity3_evals": pw["evals"], "parity3_calls": pw["calls"],
            })
    return {"experiment": "cycle36_boolean_residual", "rows": rows}


# ---------------------------------------------------------------------------
# 5. 75-Fork Regression (residual_join=False vs True)
# ---------------------------------------------------------------------------

def run_75_fork() -> dict[str, Any]:
    suite_specs = [
        ("primary", [3001, 3002, 3003], workloads()[3], "concept_cycle30_state_primary_{seed}.json"),
        ("confirmation", [3101, 3102, 3103], confirmation()[1], "concept_cycle30_state_confirmation_{seed}.json"),
        ("confirmation_v2", [3201, 3202, 3203], confirmation_v2()[1], "concept_cycle30_state_confirmation_v2_{seed}.json"),
    ]
    res: dict[str, Any] = {}
    for label, res_j in (("no_residual", False), ("residual_join", True)):
        diags: Counter[str] = Counter()
        tot_c = tot_f = 0; tot_ms = 0.0
        for sname, seeds, challenges, pat in suite_specs:
            for seed in seeds:
                state = ConsolidatingLearner.restore((DOCS_DIR / pat.format(seed=seed)).read_text(encoding="utf-8"))
                for i, (level, first, second) in enumerate(challenges):
                    fork, control = deepcopy(state), deepcopy(state)
                    before = set(fork.graph.lib.tokens)
                    d, h = first.samples(seed * 100 + i)
                    a = _solve(fork, d, h, first.names, first.domain, budget=1200, residual_join=res_j)
                    token = acquire(fork, first, a["expr"], h) if a["solved"] else None
                    if token: fork.consolidate()
                    added = frozenset(set(fork.graph.lib.tokens) - before)
                    dd, hh = second.samples(seed * 100 + i + 50)
                    p = _solve(fork, dd, hh, second.names, second.domain, budget=1200, residual_join=res_j)
                    ab = _solve(fork, dd, hh, second.names, second.domain, budget=1200, residual_join=res_j, excluded=added)
                    co = _solve(control, dd, hh, second.names, second.domain, budget=1200, residual_join=res_j)
                    tot_ms += p["ms"]
                    linked = sorted(set(p["calls"]) & added & {token}) if token else []
                    def cheaper(x, y):
                        return x["solved"] and (not y["solved"] or x["evals"] < y["evals"] or x["ops"] < y["ops"])
                    contrib = bool(token and linked and cheaper(p, co) and cheaper(p, ab))
                    dg = "contribution" if contrib else ("initial_failed" if not a["solved"] else ("no_new_impl" if not token else ("rwe" if not linked else "no_gain")))
                    diags[dg] += 1; tot_f += 1
                    if contrib: tot_c += 1
        res[label] = {"contributions": tot_c, "forks": tot_f, "mean_ms": round(tot_ms / max(1, tot_f), 2), "diagnoses": dict(diags)}
    return {"benchmark": "cycle36_75_fork", "results": res}


def main() -> None:
    print("Reproducing Astra 72-trial intermediate_goals benchmark...")
    ig_rows = run_intermediate_goals()
    ig_sum = summarize_intermediate_goals(ig_rows)
    _write_json("concept_cycle36_intermediate_goals.json", {"summary": ig_sum})

    print("Running Independent Acquisition-Chain Scaling (depths 2, 4, 8)...")
    chains = run_acquisition_chains()
    _write_json("concept_cycle36_acquisition_chains.json", chains)

    print("Running MANDATORY Progressive 100-Episode Cumulative Campaign (3 seeds × 0/10/30/100)...")
    cum = run_progressive_100ep_campaign()
    _write_json("concept_cycle36_cumulative_100ep.json", cum)

    print("Running Boolean Compounding w/ Generalized Residual Join...")
    bool_r = run_boolean_residual_compounding()
    _write_json("concept_cycle36_boolean_residual.json", bool_r)

    print("Running 75-Fork Historical Regression...")
    reg = run_75_fork()
    _write_json("concept_cycle36_75_fork.json", reg)

    master = {
        "cycle": 36,
        "baseline": "f59fb9d",
        "title": "Constraint-Directed Intelligence and Combinatorial Search Reduction",
        "intermediate_goals_72": ig_sum,
        "acquisition_chains": chains["rows"],
        "cumulative_100ep_summary_100": cum["summary_means"]["100"],
        "boolean_residual": bool_r["rows"],
        "fork_75_regression": reg["results"],
    }
    _write_json("concept_autoresearch_cycle36.json", master)

    print("\n=== Cycle 36 Summary ===")
    print("Astra 72-trial intermediate_goals (with Cycle 36 generalized residual join):")
    for m, s in ig_sum.items():
        print(f"  {m:10s}: {s['correct']:2d}/{s['total']} | cands={s['total_candidates']:5d} | ops={s['total_operations']:6d} | {s['total_ms']:.1f}ms")
    print("\nAcquisition-Chain Scaling (depths 2, 4, 8 × 3 families):")
    for r in chains["rows"]:
        print(f"  depth={r['depth']} {r['mode']:14s}: {r['complete_chains']}/{r['total_chains']} | evals={r['total_evals']:5d} | ops={r['total_ops']:6d} | {r['total_ms']:.1f}ms | fail_at={r['first_failed_stages']}")
    print("\nProgressive 100-Ep Campaign @ 100 (3 seeds):")
    for k, v in cum["summary_means"]["100"].items():
        print(f"  {k:22s}: acc={v['mean_accuracy']:.4f} | eval={v['mean_evaluated']:.1f} | used_acq={v['mean_used_acquired']:.2f} | toks={v['mean_tokens']:.1f}")
    print("\n75-Fork Regression:")
    for k, v in reg["results"].items():
        print(f"  {k:14s}: {v['contributions']:2d}/75 | {v['mean_ms']:.1f}ms | {v['diagnoses']}")


if __name__ == "__main__":
    main()
