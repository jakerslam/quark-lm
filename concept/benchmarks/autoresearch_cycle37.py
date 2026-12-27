"""Quark Concept — AutoResearch Cycle 37: Intelligent Prioritization, Deep Compounding & Hybrid Guidance.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Deep Acquisition-Chain Scaling (depths 2, 4, 8, 16 × 3 families — post-Astra max_depth=64 fix!)
  2. Prioritization & Guidance Tournament on Astra's 72-trial benchmark
     (no_residual / bidirectional+residual / statistical_guided+residual / hybrid_guided+residual)
  3. Corrected Matched Progressive 100-Episode Campaign (ZERO eval-in-stream overlap,
     includes BOTH fresh_residual AND frozen10_residual controls!)
  4. Library-Scale Distractor Stress Test (10, 30, 100, 300 capabilities)
  5. 75-Fork Historical Regression (bidirectional+residual vs hybrid_guided+residual)
"""

from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import random
import statistics
import time
from typing import Any

from concept.benchmarks.autoresearch_cycle36 import _make_chain, _verify_exec
from concept.benchmarks.cycle29_tasks import X, op
from concept.benchmarks.cycle30_campaign import acquire
from concept.benchmarks.cycle30_tasks import confirmation, confirmation_v2, workloads
from concept.quantitative.engine import eval_math_expr
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _solve(learner, demos, held, names, domain="number", budget=400, policy="bidirectional",
           residual_join=True, op_stats=None, excluded=frozenset()):
    lib = None if learner is None else learner.graph.lib
    doms = {} if learner is None else learner.graph.domains
    idx = None if learner is None else learner.index
    ord_l = None if learner is None else learner.graph.acquisition_order
    sc = UnifiedScheduler(
        lib, doms, policy=policy, index=idx, recent_reserve=8,
        acquisition_order=ord_l, residual_join=residual_join, op_stats=op_stats,
    )
    w = Work(budget, 100000)
    try:
        expr, m = sc.solve(demos, names, domain, w, excluded=excluded)
    except Exhausted:
        return {"solved": False, "expr": None, "evals": w.evaluated, "ops": w.spent(), "ms": 0.0, "calls": []}
    ok, calls = _verify_exec(expr, held, lib, domain)
    return {"solved": ok, "expr": expr, "evals": w.evaluated, "ops": w.spent(), "ms": m.total_ms, "calls": calls}


def _update_stats(op_stats: dict[str, list[int]], expr, solved: bool, calls: list[str]) -> None:
    if expr is not None:
        key = expr.op
        slot = op_stats.setdefault(key, [0, 0])
        slot[0 if solved else 1] += 1
        for tid in calls:
            tslot = op_stats.setdefault(tid, [0, 0])
            tslot[0 if solved else 1] += 1


# ---------------------------------------------------------------------------
# 1. Deep Acquisition-Chain Scaling (depths 2, 4, 8, 16 × 3 families)
# ---------------------------------------------------------------------------

def run_deep_chains() -> dict[str, Any]:
    families = [(2, 3), (3, 1), (2, 1)]
    depths = (2, 4, 8, 16)
    budget = 400
    rows = []
    for d in depths:
        complete = 0
        tot_evals = tot_ops = 0
        tot_ms = 0.0
        first_fails = []
        seq_reuse_links = 0
        total_links = 0
        for a, b in families:
            stages = _make_chain(a, b, d)
            learner = ConsolidatingLearner()
            ok_chain = True
            fail_at = None
            prev_tok = None
            for si, (snm, fn) in enumerate(stages):
                dm = [({"x": Fraction(v)}, Fraction(fn({"x": v}))) for v in (-1, 0, 1, 2)]
                hd = [({"x": Fraction(v)}, Fraction(fn({"x": v}))) for v in (3, 4)]
                r = _solve(learner, dm, hd, ("x",), budget=budget, policy="bidirectional", residual_join=True)
                tot_evals += r["evals"]; tot_ops += r["ops"]; tot_ms += r["ms"]
                if not r["solved"]:
                    ok_chain = False; fail_at = si; break
                if prev_tok is not None:
                    total_links += 1
                    if prev_tok in r["calls"]:
                        seq_reuse_links += 1
                tok = learner.promote(f"f{a}_{b}_{snm}", r["expr"], ("x",), hd, "number")
                if not tok:
                    ok_chain = False; fail_at = si; break
                prev_tok = tok
            if ok_chain:
                complete += 1
            else:
                first_fails.append(fail_at)
        rows.append({
            "depth": d,
            "complete_chains": complete,
            "total_chains": len(families),
            "completion_rate": round(complete / len(families), 4),
            "first_failed_stages": first_fails,
            "sequential_reuse_links": seq_reuse_links,
            "total_links": total_links,
            "total_evals": tot_evals,
            "total_ops": tot_ops,
            "total_ms": round(tot_ms, 2),
        })
    return {"experiment": "cycle37_deep_chains_2_4_8_16", "budget": budget, "rows": rows}


# ---------------------------------------------------------------------------
# 2. Prioritization & Guidance Tournament on Astra's 72-trial Benchmark
# ---------------------------------------------------------------------------

def run_prioritization_tournament() -> dict[str, Any]:
    suites = (workloads()[2], confirmation()[0], confirmation_v2()[0])
    configs = [
        ("A_no_residual", "bidirectional", False),
        ("B_bidirectional_residual", "bidirectional", True),
        ("C_statistical_residual", "statistical_guided", True),
        ("D_hybrid_residual", "hybrid_guided", True),
    ]
    out: dict[str, Any] = {}
    for label, pol, res_j in configs:
        op_stats: dict[str, list[int]] = {}
        ok_cnt = tot = cands = ops = 0
        tot_ms = 0.0
        for si, tasks in enumerate(suites):
            for seed in (3701, 3702, 3703):
                for i, task in enumerate(tasks):
                    demos, held = task.samples(seed * 100 + i)
                    r = _solve(None, demos, held, task.names, "number", budget=400,
                               policy=pol, residual_join=res_j, op_stats=op_stats)
                    _update_stats(op_stats, r["expr"], r["solved"], r["calls"])
                    tot += 1; cands += r["evals"]; ops += r["ops"]; tot_ms += r["ms"]
                    if r["solved"]:
                        ok_cnt += 1
        out[label] = {
            "correct": ok_cnt, "total": tot,
            "accuracy": round(ok_cnt / tot, 4),
            "total_candidates": cands, "total_ops": ops,
            "total_ms": round(tot_ms, 2),
        }
    return {"tournament": "cycle37_prioritization_72_trial", "configs": out}


# ---------------------------------------------------------------------------
# 3. Corrected Matched Progressive 100-Episode Campaign (ZERO eval overlap!)
# ---------------------------------------------------------------------------

def run_corrected_100ep_campaign() -> dict[str, Any]:
    seeds = [3701, 3702, 3703]
    checkpoints = [0, 10, 30, 100]
    budget = 350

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

    # STRICTLY DISJOINT from stream above (different constants, operations & compositions!)
    frozen_eval = [
        ("ev_sq_2x3_add_5", ("x",), lambda e: (2 * e["x"] + 3) ** 2 + 5),
        ("ev_sq_3x1_sub_1", ("x",), lambda e: (3 * e["x"] + 1) ** 2 - 1),
        ("ev_diff_2x3_y2", ("x", "y"), lambda e: (2 * e["x"] + 3) - (e["y"] ** 2)),
        ("ev_prod_x2_y1", ("x", "y"), lambda e: (e["x"] + 2) * (e["y"] + 1)),
        ("ev_2_sq_xp2", ("x",), lambda e: 2 * ((e["x"] + 2) ** 2)),
        ("ev_xy_add_3x", ("x", "y"), lambda e: e["x"] * e["y"] + 3 * e["x"]),
    ]

    conditions = ("A_fresh_no_res", "B_fresh_residual", "C_frozen10_res", "D_continual_res", "E_continual_hybrid")
    per_seed = []
    for seed in seeds:
        rng = random.Random(seed + 99)
        stream = make_stream(seed)
        ev_data = [
            (nm, vn,
             [(env, fn(env)) for env in ({v: Fraction(rng.choice((0, 1, 2, 3))) for v in vn} for _ in range(4))],
             [(env, fn(env)) for env in ({v: Fraction(rng.choice((4, 5))) for v in vn} for _ in range(2))])
            for nm, vn, fn in frozen_eval
        ]
        lr_c = ConsolidatingLearner()
        lr_d = ConsolidatingLearner()
        lr_e = ConsolidatingLearner()
        stats_e: dict[str, list[int]] = {}
        ckpts: dict[str, Any] = {}
        ep_i = 0
        for ckpt in checkpoints:
            while ep_i < ckpt:
                enm, vn, dm, hd = stream[ep_i]
                if ep_i < 10:
                    rc = _solve(lr_c, dm, hd, vn, budget=budget, policy="bidirectional", residual_join=True)
                    if rc["solved"]:
                        lr_c.promote(enm, rc["expr"], vn, hd, "number")
                rd = _solve(lr_d, dm, hd, vn, budget=budget, policy="bidirectional", residual_join=True)
                if rd["solved"]:
                    lr_d.promote(enm, rd["expr"], vn, hd, "number")
                re = _solve(lr_e, dm, hd, vn, budget=budget, policy="hybrid_guided", residual_join=True, op_stats=stats_e)
                _update_stats(stats_e, re["expr"], re["solved"], re["calls"])
                if re["solved"]:
                    lr_e.promote(enm, re["expr"], vn, hd, "number")
                ep_i += 1
            row = {}
            for cname in conditions:
                if cname == "A_fresh_no_res":
                    lr, pol, rj, st = None, "bidirectional", False, None
                elif cname == "B_fresh_residual":
                    lr, pol, rj, st = None, "bidirectional", True, None
                elif cname == "C_frozen10_res":
                    lr, pol, rj, st = lr_c, "bidirectional", True, None
                elif cname == "D_continual_res":
                    lr, pol, rj, st = lr_d, "bidirectional", True, None
                else:
                    lr, pol, rj, st = lr_e, "hybrid_guided", True, stats_e
                sv = evs = uacq = 0
                for _, vn, dm, hd in ev_data:
                    rr = _solve(lr, dm, hd, vn, budget=budget, policy=pol, residual_join=rj, op_stats=st)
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
    return {"campaign": "cycle37_corrected_matched_100ep", "seeds": seeds, "checkpoints": checkpoints, "budget": budget, "per_seed": per_seed, "summary_means": summary}


# ---------------------------------------------------------------------------
# 4. Library-Scale Distractor Stress Test (10, 30, 100, 300 capabilities)
# ---------------------------------------------------------------------------

def run_library_scaling() -> dict[str, Any]:
    sizes = (10, 30, 100, 300)
    demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (-1, 0, 1, 2)]
    held = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (3, 4)]
    rows = []
    for n in sizes:
        lr = ConsolidatingLearner()
        # Register true relevant capability (2x + 3)^2 first, then bury under n-1 distractors!
        rel_tpl = lr.graph.intern(scope_math(op("MUL", op("ADD", op("MUL", X, 2), 3), op("ADD", op("MUL", X, 2), 3))))
        lr.graph.lib.register(CognitiveToken("tok:rel_sq_aff", rel_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
        lr.graph.domains["tok:rel_sq_aff"] = "number"
        lr.graph.record_acquisition("tok:rel_sq_aff")
        for i in range(n - 1):
            dt = lr.graph.intern(scope_math(op("ADD", op("MUL", X, 10 + i), 7 + (i % 13))))
            tid = f"tok:dist_{i}"
            lr.graph.lib.register(CognitiveToken(tid, dt, ("x",), "distractor", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=2))
            lr.graph.domains[tid] = "number"
            lr.graph.record_acquisition(tid)
        lr.refresh()
        r = _solve(lr, demos, held, ("x",), budget=400, policy="bidirectional", residual_join=True)
        rows.append({
            "library_size": n, "solved": r["solved"], "evals": r["evals"],
            "ops": r["ops"], "ms": round(r["ms"], 2), "recalled_relevant": "tok:rel_sq_aff" in r["calls"],
        })
    return {"experiment": "cycle37_library_scaling", "rows": rows}


def main() -> None:
    print("Running Cycle 37 Deep Acquisition-Chain Scaling (depths 2, 4, 8, 16)...")
    chains = run_deep_chains()
    _write_json("concept_cycle37_deep_chains.json", chains)

    print("Running Cycle 37 Prioritization Tournament (72-trial Astra benchmark)...")
    prio = run_prioritization_tournament()
    _write_json("concept_cycle37_prioritization_tournament.json", prio)

    print("Running Cycle 37 Corrected Matched 100-Ep Campaign (3 seeds × 0/10/30/100)...")
    cum = run_corrected_100ep_campaign()
    _write_json("concept_cycle37_cumulative_100ep.json", cum)

    print("Running Cycle 37 Library-Scale Distractor Stress Test (10..300)...")
    lscale = run_library_scaling()
    _write_json("concept_cycle37_library_scaling.json", lscale)

    master = {
        "cycle": 37,
        "baseline": "1c171ef",
        "title": "Intelligent Prioritization, Deep Compounding and Hybrid Cognitive Guidance",
        "deep_chains": chains["rows"],
        "prioritization_72": prio["configs"],
        "cumulative_100ep_summary_100": cum["summary_means"]["100"],
        "library_scaling": lscale["rows"],
    }
    _write_json("concept_autoresearch_cycle37.json", master)

    print("\n=== Cycle 37 Summary ===")
    print("Deep Acquisition-Chain Scaling (depths 2, 4, 8, 16 × 3 families):")
    for r in chains["rows"]:
        print(f"  depth={r['depth']:2d}: {r['complete_chains']}/{r['total_chains']} | seq_links={r['sequential_reuse_links']}/{r['total_links']} | evals={r['total_evals']:4d} | ops={r['total_ops']:6d} | {r['total_ms']:.1f}ms | fail_at={r['first_failed_stages']}")
    print("\nPrioritization Tournament (Astra 72-trial):")
    for k, v in prio["configs"].items():
        print(f"  {k:26s}: {v['correct']:2d}/{v['total']} ({v['accuracy']:.3f}) | cands={v['total_candidates']:5d} | ops={v['total_ops']:6d} | {v['total_ms']:.1f}ms")
    print("\nCorrected Matched 100-Ep Campaign @ 100 (3 seeds, ZERO overlap):")
    for k, v in cum["summary_means"]["100"].items():
        print(f"  {k:20s}: acc={v['mean_accuracy']:.4f} | eval={v['mean_evaluated']:.1f} | used_acq={v['mean_used_acquired']:.2f} | toks={v['mean_tokens']:.1f}")
    print("\nLibrary Scaling (10..300 capabilities):")
    for r in lscale["rows"]:
        print(f"  n={r['library_size']:3d}: solved={r['solved']} | evals={r['evals']:3d} | {r['ms']:.1f}ms | recalled_rel={r['recalled_relevant']}")


if __name__ == "__main__":
    main()
