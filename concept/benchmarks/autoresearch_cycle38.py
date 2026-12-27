"""Quark Concept — AutoResearch Cycle 38: Hierarchical Intelligence Activation & Cognitive Utility.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Library-Scale Distractor Stress Test (10, 30, 100, 300, 1000 capabilities!)
     comparing original vs GENERAL `diversity_activation=True` (zero budget/width increase!)
  2. Acquisition Chronology Robustness (first / middle / last)
  3. Corrected Cycle 37 Statistical Guidance Verification (after [ok, fail] bug fix!)
  4. Deep Depth-16 Bit-Length & Execution Autopsy (exact cause of stage-14 100k-op limit)
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import random
import statistics
import time
from typing import Any

from concept.benchmarks.autoresearch_cycle36 import _make_chain, _verify_exec
from concept.benchmarks.cycle29_tasks import X, op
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


def _solve(learner, demos, held, names, *, budget=400, policy="bidirectional",
           residual_join=True, op_stats=None, diversity_activation=False):
    lib = None if learner is None else learner.graph.lib
    doms = {} if learner is None else learner.graph.domains
    idx = None if learner is None else learner.index
    ord_l = None if learner is None else learner.graph.acquisition_order
    sc = UnifiedScheduler(
        lib, doms, policy=policy, index=idx, recent_reserve=8,
        acquisition_order=ord_l, residual_join=residual_join,
        op_stats=op_stats, diversity_activation=diversity_activation,
    )
    w = Work(budget, 100000)
    try:
        expr, m = sc.solve(demos, names, "number", w)
    except Exhausted:
        return {"solved": False, "expr": None, "evals": w.evaluated, "ops": w.spent(), "ms": 0.0, "calls": [], "retrieved": []}
    ok, calls = _verify_exec(expr, held, lib, "number")
    return {"solved": ok, "expr": expr, "evals": w.evaluated, "ops": w.spent(), "ms": m.total_ms, "calls": calls, "retrieved": w.retrieved_ids}


def _update_stats(op_stats: dict[str, list[int]], expr, solved: bool, calls: list[str]) -> None:
    if expr is not None:
        slot = op_stats.setdefault(expr.op, [0, 0])
        slot[0 if solved else 1] += 1
        for tid in calls:
            tslot = op_stats.setdefault(tid, [0, 0])
            tslot[0 if solved else 1] += 1


# ---------------------------------------------------------------------------
# 1. Library-Scale Stress Test (10, 30, 100, 300, 1000 capabilities!)
# ---------------------------------------------------------------------------

def run_library_scaling_diversity() -> dict[str, Any]:
    sizes = (10, 30, 100, 300, 1000)
    demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (-1, 0, 1, 2)]
    held = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (3, 4)]
    rows = []
    for n in sizes:
        lr = ConsolidatingLearner()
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
        r_orig = _solve(lr, demos, held, ("x",), diversity_activation=False)
        r_div = _solve(lr, demos, held, ("x",), diversity_activation=True)
        rows.append({
            "library_size": n,
            "original": {"solved": r_orig["solved"], "evals": r_orig["evals"], "ops": r_orig["ops"], "ms": round(r_orig["ms"], 2), "recalled": "tok:rel_sq_aff" in r_orig["retrieved"], "used": "tok:rel_sq_aff" in r_orig["calls"]},
            "diversity": {"solved": r_div["solved"], "evals": r_div["evals"], "ops": r_div["ops"], "ms": round(r_div["ms"], 2), "recalled": "tok:rel_sq_aff" in r_div["retrieved"], "used": "tok:rel_sq_aff" in r_div["calls"]},
        })

    # Harder multi-nonlinear distractor fixture (300 total: 1 target + 5 competing quadratics + 294 affine!)
    lr_m = ConsolidatingLearner()
    rel_tpl = lr_m.graph.intern(scope_math(op("MUL", op("ADD", op("MUL", X, 2), 3), op("ADD", op("MUL", X, 2), 3))))
    lr_m.graph.lib.register(CognitiveToken("tok:rel_sq_aff", rel_tpl, ("x",), "acquired", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=3))
    lr_m.graph.domains["tok:rel_sq_aff"] = "number"
    lr_m.graph.record_acquisition("tok:rel_sq_aff")
    for j in range(5):
        nt = lr_m.graph.intern(scope_math(op("MUL", op("ADD", op("MUL", X, 4 + j), 1 + j), op("ADD", op("MUL", X, 4 + j), 1 + j))))
        tid = f"tok:quad_dist_{j}"
        lr_m.graph.lib.register(CognitiveToken(tid, nt, ("x",), "quad_distractor", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=2))
        lr_m.graph.domains[tid] = "number"
        lr_m.graph.record_acquisition(tid)
    for i in range(294):
        dt = lr_m.graph.intern(scope_math(op("ADD", op("MUL", X, 10 + i), 7 + (i % 13))))
        tid = f"tok:dist_{i}"
        lr_m.graph.lib.register(CognitiveToken(tid, dt, ("x",), "distractor", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=2))
        lr_m.graph.domains[tid] = "number"
        lr_m.graph.record_acquisition(tid)
    lr_m.refresh()
    rm_orig = _solve(lr_m, demos, held, ("x",), diversity_activation=False)
    rm_div = _solve(lr_m, demos, held, ("x",), diversity_activation=True)
    return {
        "experiment": "cycle38_library_scaling_diversity",
        "rows": rows,
        "multi_nonlinear_300": {
            "original": {"solved": rm_orig["solved"], "evals": rm_orig["evals"], "used": "tok:rel_sq_aff" in rm_orig["calls"]},
            "diversity": {"solved": rm_div["solved"], "evals": rm_div["evals"], "used": "tok:rel_sq_aff" in rm_div["calls"]},
        },
    }


# ---------------------------------------------------------------------------
# 2. Acquisition Chronology Robustness (first / middle / last @ n=300)
# ---------------------------------------------------------------------------

def run_chronology_robustness() -> dict[str, Any]:
    demos = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (-1, 0, 1, 2)]
    held = [({"x": Fraction(v)}, Fraction((2 * v + 3) ** 2 + 2)) for v in (3, 4)]
    out = {}
    for pos, idx_pos in (("first", 0), ("middle", 150), ("last", 299)):
        lr = ConsolidatingLearner()
        for i in range(300):
            if i == idx_pos:
                tpl = lr.graph.intern(scope_math(op("MUL", op("ADD", op("MUL", X, 2), 3), op("ADD", op("MUL", X, 2), 3))))
                tid = "tok:rel_sq_aff"
            else:
                tpl = lr.graph.intern(scope_math(op("ADD", op("MUL", X, 10 + i), 7 + (i % 13))))
                tid = f"tok:dist_{i}"
            lr.graph.lib.register(CognitiveToken(tid, tpl, ("x",), "test", dependencies=("prim:math.add", "prim:math.mul"), epistemic_status="validated", validation_count=2))
            lr.graph.domains[tid] = "number"
            lr.graph.record_acquisition(tid)
        lr.refresh()
        r = _solve(lr, demos, held, ("x",), diversity_activation=True)
        out[pos] = {"solved": r["solved"], "evals": r["evals"], "ms": round(r["ms"], 2), "used": "tok:rel_sq_aff" in r["calls"]}
    return {"experiment": "cycle38_chronology_robustness_300", "positions": out}


# ---------------------------------------------------------------------------
# 3. Corrected Statistical Guidance Verification (after [ok, fail] bug fix!)
# ---------------------------------------------------------------------------

def run_corrected_stat_72() -> dict[str, Any]:
    suites = (workloads()[2], confirmation()[0], confirmation_v2()[0])
    out = {}
    for label, pol in (("bidirectional", "bidirectional"), ("statistical_fixed", "statistical_guided"), ("hybrid_fixed", "hybrid_guided")):
        op_stats: dict[str, list[int]] = {}
        ok = tot = cands = ops = 0
        tot_ms = 0.0
        for tasks in suites:
            for seed in (3701, 3702, 3703):
                for i, task in enumerate(tasks):
                    demos, held = task.samples(seed * 100 + i)
                    r = _solve(None, demos, held, task.names, policy=pol, residual_join=True, op_stats=op_stats)
                    _update_stats(op_stats, r["expr"], r["solved"], r["calls"])
                    tot += 1; cands += r["evals"]; ops += r["ops"]; tot_ms += r["ms"]
                    if r["solved"]:
                        ok += 1
        out[label] = {"correct": ok, "total": tot, "cands": cands, "ops": ops, "ms": round(tot_ms, 2)}
    return {"experiment": "cycle38_corrected_stat_72_trial", "configs": out}


# ---------------------------------------------------------------------------
# 4. Deep Depth-16 Output Bit-Length & Execution Autopsy
# ---------------------------------------------------------------------------

def run_depth16_autopsy() -> dict[str, Any]:
    stages = _make_chain(2, 3, 16)
    rows = []
    for i, (snm, fn) in enumerate(stages):
        val = fn({"x": 4})
        bl = val.bit_length() if isinstance(val, int) else val.numerator.bit_length()
        rows.append({"stage": i, "name": snm, "value_at_4_bit_length": bl, "decimal_digits": len(str(val)) if bl < 5000 else int(bl * 0.30103)})
    return {"experiment": "cycle38_depth16_bitlength_autopsy", "stages": rows}


def main() -> None:
    print("Running Cycle 38 Library-Scale Diversity Test (10..1000)...")
    lsc = run_library_scaling_diversity()
    _write_json("concept_cycle38_library_scaling.json", lsc)

    print("Running Cycle 38 Chronology Robustness (@ 300)...")
    chr_r = run_chronology_robustness()
    _write_json("concept_cycle38_chronology.json", chr_r)

    print("Running Cycle 38 Corrected Statistical Guidance (72-trial)...")
    st72 = run_corrected_stat_72()
    _write_json("concept_cycle38_corrected_stat_72.json", st72)

    print("Running Cycle 38 Depth-16 Bit-Length Autopsy...")
    d16 = run_depth16_autopsy()
    _write_json("concept_cycle38_depth16_autopsy.json", d16)

    master = {
        "cycle": 38,
        "baseline": "2e31179",
        "title": "Hierarchical Intelligence Activation and Cognitive Utility",
        "library_scaling": lsc["rows"],
        "multi_nonlinear_300": lsc["multi_nonlinear_300"],
        "chronology_300": chr_r["positions"],
        "corrected_stat_72": st72["configs"],
    }
    _write_json("concept_autoresearch_cycle38.json", master)

    print("\n=== Cycle 38 Summary ===")
    print("Library Scaling (10..1000 capabilities, SAME limit=12 & [:12] width!):")
    for r in lsc["rows"]:
        o, d = r["original"], r["diversity"]
        print(f"  n={r['library_size']:4d} | orig={o['solved']}({o['evals']:3d} ev, rec={o['recalled']}) | DIV={d['solved']}({d['evals']:3d} ev, rec={d['recalled']}, used={d['used']}, {d['ms']:.1f}ms)")
    print(f"Multi-Nonlinear @ 300 (1 target + 5 quad + 294 affine): orig={lsc['multi_nonlinear_300']['original']} | DIV={lsc['multi_nonlinear_300']['diversity']}")
    print(f"Chronology Robustness @ 300: {chr_r['positions']}")
    print("Corrected Statistical 72-trial:")
    for k, v in st72["configs"].items():
        print(f"  {k:20s}: {v['correct']:2d}/{v['total']} | cands={v['cands']:5d} | ops={v['ops']:6d} | {v['ms']:.1f}ms")
    print(f"Depth-16 bit length at x=4: stage 8={d16['stages'][8]['value_at_4_bit_length']} bits | stage 14={d16['stages'][14]['value_at_4_bit_length']} bits")


if __name__ == "__main__":
    main()
