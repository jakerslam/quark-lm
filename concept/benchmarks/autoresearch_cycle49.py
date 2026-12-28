"""Quark Concept — Cycle 49: Intellectual Compounding Tournament & Autonomous Structural Discovery.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Controlled Reuse Verification (fixes Cycle 48.1's rep_outer_1 vs rep_outer_2 confound):
     Tests rep_outer_2 (2x^2 - 2x) from the EXACT same checkpoint with vs without rep_outer_1!
  2. Non-Collapsing Rational Autonomous Acquisition (Sections 7-10):
     Attempts autonomous discovery of rational foundations 1/(x+c) and non-collapsing
     compositions (r1(a1(x)), r2(a1(x)), r1(x)+r2(x), r2(x)+r3(x)) with auto_abstract=True
     AND use_higher_order=True — reporting exact autonomy levels honestly!
  3. Multi-Checkpoint Intellectual Compounding Tournament (0, 6, 12, 18 episodes x 3 seeds):
     Compares A_fresh, B_frozen_6, C_continual_first_order, D_continual_structural
     on a fixed diagnostic suite + full v32 persistence & post-restore learning check!
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from random import Random
import statistics
from time import perf_counter
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-1, 1, 2, 4, 6, 8, 10)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _has_nested_call(expr: Any) -> bool:
    if not isinstance(expr, E):
        return False
    if expr.op == "CALL" and any(isinstance(a, E) and a.op == "CALL" for a in expr.args[1:]):
        return True
    return any(_has_nested_call(a) for a in expr.args)


def _solve_and_eval(lr: ConsolidatingLearner | None, demos, held, *, budget=400, op_cap=100000, use_ho=False, excluded=frozenset()):
    lib = None if lr is None else lr.graph.lib
    doms = {} if lr is None else lr.graph.domains
    idx = None if lr is None else lr.index
    pi = None if lr is None else HierarchicalPropertyIndex(lib, doms)
    w = Work(budget, op_cap)
    sc = UnifiedScheduler(
        lib, doms, index=idx, recent_reserve=0,
        diversity_activation=(lr is not None), residual_join=True,
        memoize_calls=(lr is not None), goal_directed_complement=(lr is not None),
        retrieval_rounds=2 if lr is not None else 1,
        use_higher_order=use_ho, property_index=pi,
    )
    t0 = perf_counter()
    try:
        expr, m = sc.solve(demos, ("x",), work=w, excluded=excluded)
        ho_used = any(t.get("kind") == "higher_order_bound" for t in m.trace)
    except Exhausted:
        expr = None
        ho_used = False
    dt_ms = (perf_counter() - t0) * 1000.0
    calls: list[str] = []
    ok = expr is not None and all(
        eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y
        for e, y in held
    )
    return {
        "ok": ok, "expr": expr, "program": expr.pretty() if expr else None,
        "nested": _has_nested_call(expr) if expr else False,
        "evals": w.evaluated, "ops": w.spent(), "calls": sorted(set(calls)),
        "retrieved": len(w.retrieved_ids), "ho_used": ho_used, "ms": round(dt_ms, 2),
    }


# ---------------------------------------------------------------------------
# 1. Controlled Reuse Verification (rep_outer_2 with vs without rep_outer_1)
# ---------------------------------------------------------------------------

def run_controlled_reuse() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    for nm, fn in (("a1", lambda v: 2 * v + 3), ("a2", lambda v: 3 * v + 1), ("a3", lambda v: 2 * v - 5), ("sq", lambda v: v * v)):
        rows = _samples_1d(fn)
        r = _solve_and_eval(lr, rows[:5], rows[5:])
        assert r["ok"], nm
        lr.promote(nm, r["expr"], ("x",), rows[5:])
    rows_r1 = _samples_1d(lambda v: 3 * v * v - 3 * v)
    r1 = _solve_and_eval(lr, rows_r1[:5], rows_r1[5:], use_ho=True)
    assert r1["ok"]
    tid_r1 = lr.promote("rep_outer_1", r1["expr"], ("x",), rows_r1[5:], auto_abstract=True)
    snap = lr.serialize()

    rows_r2 = _samples_1d(lambda v: 2 * v * v - 2 * v)
    out = {}
    for arm, excl in (("with_rep_outer_1", frozenset()), ("without_rep_outer_1", frozenset({tid_r1}))):
        s_lr = ConsolidatingLearner.restore(snap, incremental=True, eval_max_depth=64)
        res = _solve_and_eval(s_lr, rows_r2[:5], rows_r2[5:], use_ho=True, excluded=excl)
        res.pop("expr", None)
        res["used_rep_outer_1"] = tid_r1 in res["calls"]
        out[arm] = res
    return {"experiment": "cycle49_controlled_reuse", "rep_outer_1_token": tid_r1, "results": out}


# ---------------------------------------------------------------------------
# 2. Non-Collapsing Rational Autonomous Acquisition (NO supplied expressions!)
# ---------------------------------------------------------------------------

def run_rational_autonomous_bootstrap() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    foundations = [
        ("r1", lambda v: Fraction(1, v + 2)),
        ("r2", lambda v: Fraction(1, v + 3)),
        ("r3", lambda v: Fraction(1, v + 5)),
        ("a1", lambda v: Fraction(2 * v + 1)),
    ]
    f_log = {}
    for nm, fn in foundations:
        rows = _samples_1d(fn)
        r = _solve_and_eval(lr, rows[:5], rows[5:], budget=800, op_cap=150000, use_ho=True)
        tid = lr.promote(nm, r["expr"], ("x",), rows[5:], auto_abstract=True) if r["ok"] else None
        r.pop("expr", None)
        r["promoted"] = tid is not None
        f_log[nm] = r

    compositions = [
        ("r1_a1", lambda v: Fraction(1, (2 * v + 1) + 2)),
        ("r2_a1", lambda v: Fraction(1, (2 * v + 1) + 3)),
        ("r1_plus_r2", lambda v: Fraction(1, v + 2) + Fraction(1, v + 3)),
        ("r2_plus_r3", lambda v: Fraction(1, v + 3) + Fraction(1, v + 5)),
    ]
    c_log = {}
    for nm, fn in compositions:
        rows = _samples_1d(fn)
        r = _solve_and_eval(lr, rows[:5], rows[5:], budget=1200, op_cap=200000, use_ho=True)
        tid = lr.promote(nm, r["expr"], ("x",), rows[5:], auto_abstract=True) if r["ok"] else None
        r.pop("expr", None)
        r["promoted"] = tid is not None
        c_log[nm] = r

    ho_tokens = sorted(t for t in lr.graph.lib.tokens if t.startswith("tok:ho:"))
    return {
        "experiment": "cycle49_rational_autonomous_bootstrap",
        "foundations": f_log,
        "compositions": c_log,
        "foundations_solved": sum(1 for v in f_log.values() if v["ok"]),
        "compositions_solved": sum(1 for v in c_log.values() if v["ok"]),
        "nested_discovered": sum(1 for v in c_log.values() if v["nested"]),
        "ho_tokens_emerged": ho_tokens,
    }


# ---------------------------------------------------------------------------
# 3. Multi-Checkpoint Intellectual Compounding Tournament (0, 6, 12, 18 x 3 seeds)
# ---------------------------------------------------------------------------

def run_compounding_tournament() -> dict[str, Any]:
    eval_suite = [
        ("ev_poly_sum", lambda v: Fraction((v + 1) ** 2 + (v + 3) ** 2)),
        ("ev_poly_diff", lambda v: Fraction((v + 1) ** 2 - (v + 2) ** 2)),
        ("ev_poly_w", lambda v: Fraction(2 * (v + 1) ** 2 + (v + 3) ** 2)),
        ("ev_rat", lambda v: Fraction(1, v + 2) + Fraction(1, v + 3)),
        ("ev_aff_mix", lambda v: Fraction((2 * v + 3) + (v + 1) ** 2)),
        ("ev_comp_neg", lambda v: Fraction(3 * v - 7)),
    ]
    checkpoints = (0, 6, 12, 18)
    conditions = ("A_fresh", "B_frozen_6", "C_continual_fo", "D_continual_structural")
    summary = []
    for cond in conditions:
        per_cp = {cp: {"accs": [], "evals": [], "ops": [], "acq": [], "ho": []} for cp in checkpoints}
        for seed in (1, 2, 3):
            rng = Random(seed)
            lr = ConsolidatingLearner(incremental=True)
            frozen_6 = None
            stream = [
                lambda v: Fraction((v + 1) ** 2),
                lambda v: Fraction((v + 2) ** 2),
                lambda v: Fraction((v + 3) ** 2),
                lambda v: Fraction(2 * v + 3),
                lambda v: Fraction(1, v + 2),
                lambda v: Fraction(1, v + 3),
                # Gen-2 / Gen-3 + unrelated distractors
                lambda v: Fraction((v + 4) ** 2),
                lambda v: Fraction((v + 5) ** 2),
                lambda v: Fraction(3 * v + 2),
                lambda v: Fraction((v + 1) ** 2 + (v + 2) ** 2),
                lambda v: Fraction((v + 2) ** 2 + (v + 3) ** 2),
                lambda v: Fraction((v + 6) ** 2),
                lambda v: Fraction((v + 7) ** 2),
                lambda v: Fraction((v + 8) ** 2),
                lambda v: Fraction(4 * v - 1),
                lambda v: Fraction((v + 9) ** 2),
                lambda v: Fraction((v + 10) ** 2),
                lambda v: Fraction((v + 11) ** 2),
            ]
            # Shuffle within each 6-episode block (keeps curriculum progression fair)
            for start in (0, 6, 12):
                blk = stream[start:start + 6]
                rng.shuffle(blk)
                stream[start:start + 6] = blk

            acq_ok = 0
            for ep in range(max(checkpoints) + 1):
                if ep in checkpoints:
                    ev_lr = (
                        None if cond == "A_fresh"
                        else ConsolidatingLearner.restore(frozen_6, incremental=True) if (cond == "B_frozen_6" and frozen_6 is not None)
                        else lr
                    )
                    solved = 0
                    ev_s = 0
                    op_s = 0
                    for _, fn in eval_suite:
                        rows = _samples_1d(fn)
                        r = _solve_and_eval(ev_lr, rows[:5], rows[5:], use_ho=(cond == "D_continual_structural"))
                        solved += int(r["ok"])
                        ev_s += r["evals"]
                        op_s += r["ops"]
                    per_cp[ep]["accs"].append(solved / len(eval_suite))
                    per_cp[ep]["evals"].append(ev_s)
                    per_cp[ep]["ops"].append(op_s)
                    per_cp[ep]["acq"].append(acq_ok)
                    per_cp[ep]["ho"].append(sum(1 for t in (ev_lr.graph.lib.tokens if ev_lr else ()) if t.startswith("tok:ho:")))
                    if ep == 6 and cond == "B_frozen_6" and frozen_6 is None:
                        frozen_6 = lr.serialize()

                if ep == max(checkpoints) or cond == "A_fresh" or (cond == "B_frozen_6" and ep >= 6):
                    continue
                rows = _samples_1d(stream[ep])
                r = _solve_and_eval(lr, rows[:5], rows[5:], use_ho=(cond == "D_continual_structural"))
                if r["ok"]:
                    tid = lr.promote(f"ep_{ep}", r["expr"], ("x",), rows[5:], auto_abstract=(cond == "D_continual_structural"))
                    if tid is not None:
                        acq_ok += 1

        for cp in checkpoints:
            d = per_cp[cp]
            summary.append({
                "condition": cond, "episodes": cp,
                "mean_acc": round(statistics.mean(d["accs"]), 4),
                "mean_evals": round(statistics.mean(d["evals"]), 1),
                "mean_ops": round(statistics.mean(d["ops"]), 1),
                "mean_acq": round(statistics.mean(d["acq"]), 1),
                "mean_ho": round(statistics.mean(d["ho"]), 1),
            })

    # Gate 9: Deep persistence check (restore & continue learning on an unseen task)
    lr_p = ConsolidatingLearner(incremental=True)
    for nm, fn in (("p1", lambda v: Fraction((v + 1) ** 2)), ("p2", lambda v: Fraction((v + 3) ** 2))):
        rows = _samples_1d(fn)
        r = _solve_and_eval(lr_p, rows[:5], rows[5:])
        lr_p.promote(nm, r["expr"], ("x",), rows[5:], auto_abstract=True)
    raw_p = lr_p.serialize()
    rest_p = ConsolidatingLearner.restore(raw_p, incremental=True, eval_max_depth=64)
    rows_new = _samples_1d(lambda v: Fraction((v + 1) ** 2 + (v + 3) ** 2))
    r_after = _solve_and_eval(rest_p, rows_new[:5], rows_new[5:], use_ho=True)
    persisted_cont_ok = r_after["ok"] and (rest_p.promote("p_after", r_after["expr"], ("x",), rows_new[5:]) is not None)

    return {
        "experiment": "cycle49_compounding_tournament",
        "checkpoints": list(checkpoints),
        "seeds": [1, 2, 3],
        "summary": summary,
        "persistence_continued_learning_ok": persisted_cont_ok,
    }


def main() -> None:
    print("=== Cycle 49.1: Controlled Reuse Verification (rep_outer_2) ===")
    r1 = run_controlled_reuse()
    _write_json("concept_cycle49_controlled_reuse.json", r1)
    for arm, v in r1["results"].items():
        print(f"  {arm:22s} | ok={v['ok']} | ev={v['evals']:3d} | ops={v['ops']:5d} | used_r1={v['used_rep_outer_1']} | {v['ms']}ms")

    print("\n=== Cycle 49.2: Non-Collapsing Rational Autonomous Bootstrap ===")
    r2 = run_rational_autonomous_bootstrap()
    _write_json("concept_cycle49_rational_bootstrap.json", r2)
    print(f"  foundations={r2['foundations_solved']}/4 | compositions={r2['compositions_solved']}/4 | nested={r2['nested_discovered']} | ho={len(r2['ho_tokens_emerged'])}")
    for nm, v in {**r2["foundations"], **r2["compositions"]}.items():
        print(f"  {nm:12s} | ok={str(v['ok']):5s} | nested={str(v['nested']):5s} | ev={v['evals']:4d} | ops={v['ops']:6d} | {v['program']}")

    print("\n=== Cycle 49.3: Multi-Checkpoint Intellectual Compounding Tournament ===")
    r3 = run_compounding_tournament()
    _write_json("concept_cycle49_compounding.json", r3)
    for row in r3["summary"]:
        print(f"  {row['condition']:24s} ep={row['episodes']:2d} | acc={row['mean_acc']:.4f} | acq={row['mean_acq']:4.1f} | ho={row['mean_ho']:3.1f} | ev={row['mean_evals']:6.1f} | ops={row['mean_ops']:8.1f}")
    print(f"  persistence_continued_learning_ok={r3['persistence_continued_learning_ok']}")

    _write_json("concept_autoresearch_cycle49.json", {
        "cycle": 49,
        "controlled_reuse": r1,
        "rational_bootstrap": r2,
        "compounding_tournament": r3,
    })
    print("\nSaved Cycle 49 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
