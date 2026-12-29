"""Quark Concept — AutoResearch Cycle 39: Canonical DAG Execution & Incremental Intellectual Compounding.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Full Persistent Depth-2, 4, 8, 16, 32 Acquisition Chains across 3 families
     ((2,3), (3,1), (2,1)) with opt-in context-safe CALL memoization
     (`memoize_calls=True`) and incremental canonical promotion (`incremental=True`),
     including full schema v32 serialize -> restore -> held-out verification of ALL
     stages -> continued learning!
  2. Incremental vs Full Promotion Profiling (depths 8, 16, 20) isolating the
     elimination of O(2^depth) tree expansion in `promote()` / `add_source()`.
  3. Memoization Differential Verification (`_memo={}` vs `_memo=None`) across
     arithmetic, fractions, nested calls, errors, scopes, and depth limits.
  4. Cycle 38 Diversity Regression Check (library sizes 10..1000).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import signal
import time
from typing import Any

from concept.benchmarks.autoresearch_cycle36 import _make_chain, _verify_exec
from concept.benchmarks.cycle29_tasks import X, op
from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.canonical_dag import SCHEMA_VERSION
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"
FAMILIES = ((2, 3), (3, 1), (2, 1))


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _timeout_handler(_signum: int, _frame: Any) -> None:
    raise TimeoutError("stage_timeout")


# ---------------------------------------------------------------------------
# 1. Full Persistent Depth-2, 4, 8, 16, 32 Acquisition Chains
# ---------------------------------------------------------------------------

def _run_persistent_chain(
    a: int,
    b: int,
    target_depth: int,
    *,
    memoize_calls: bool = True,
    incremental: bool = True,
    eval_max_depth: int = 128,
    budget: int = 400,
    op_cap: int = 100_000,
    stage_timeout_s: int = 10,
    recent_first: bool = False,
) -> dict[str, Any]:
    learner = ConsolidatingLearner()
    graph = learner.graph
    rows = []
    tokens: list[str] = []
    seq_reuse = 0
    total_evals = 0
    total_ops = 0
    total_search_ms = 0.0
    total_promo_ms = 0.0
    total_ms = 0.0

    # Generate target_depth stages (+1 extra if testing post-restore continued learning at 32)
    stages = list(_make_chain(a, b, target_depth))
    old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
    try:
        for i, (name, fn) in enumerate(stages):
            examples = [({"x": Fraction(x)}, Fraction(fn({"x": x}))) for x in range(-1, 5)]
            held = examples[4:]
            sc = UnifiedScheduler(
                graph.lib,
                graph.domains,
                index=learner.index,
                recent_reserve=8,
                acquisition_order=graph.acquisition_order,
                residual_join=True,
                diversity_activation=True,
                memoize_calls=memoize_calls,
                eval_max_depth=eval_max_depth,
            )
            if recent_first and tokens:
                latest = tokens[-1]
                sc._select_diverse_unary = (
                    lambda items, limit=12, _lat=latest: sorted(
                        items, key=lambda item: (item[0] != _lat, item[1], item[0])
                    )[:limit]
                )
            work = Work(budget, op_cap)
            t0 = time.perf_counter()
            signal.alarm(stage_timeout_s)
            try:
                try:
                    expr, _metrics = sc.solve(examples[:4], ("x",), "number", work)
                except Exhausted:
                    expr = None
                search_ms = (time.perf_counter() - t0) * 1000.0
                if expr is None:
                    rows.append({
                        "stage": i,
                        "status": "search_failed",
                        "evals": work.evaluated,
                        "ops": work.spent(),
                        "search_ms": round(search_ms, 2),
                    })
                    break
                # Check if expr calls previous stage
                ok_held = all(
                    eval_math_expr(
                        expr,
                        e,
                        graph.lib,
                        _max_depth=eval_max_depth,
                        _memo={} if memoize_calls else None,
                    ) == y
                    for e, y in held
                )
                if not ok_held:
                    rows.append({
                        "stage": i,
                        "status": "held_failed",
                        "evals": work.evaluated,
                        "ops": work.spent(),
                        "search_ms": round(search_ms, 2),
                    })
                    break
                t_p = time.perf_counter()
                tid = learner.promote(
                    f"f{a}_{b}_{name}",
                    expr,
                    ("x",),
                    held,
                    domain="number",
                    incremental=incremental,
                    eval_max_depth=eval_max_depth,
                    memoize=memoize_calls,
                )
                promo_ms = (time.perf_counter() - t_p) * 1000.0
            except TimeoutError:
                rows.append({
                    "stage": i,
                    "status": "timeout",
                    "evals": work.evaluated,
                    "ops": work.spent(),
                    "search_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                })
                break
            finally:
                signal.alarm(0)

            stage_ms = (time.perf_counter() - t0) * 1000.0
            if tid is None:
                rows.append({
                    "stage": i,
                    "status": "promotion_failed",
                    "evals": work.evaluated,
                    "ops": work.spent(),
                    "search_ms": round(search_ms, 2),
                    "promo_ms": round(promo_ms, 2),
                })
                break

            used_prev = False
            if tokens:
                prev_tok = tokens[-1]
                # Check direct CALL reference inside registered body
                tok_obj = graph.lib.tokens[tid]
                def _has_call(node: Any) -> bool:
                    if isinstance(node, E):
                        if node.op == "CALL" and node.args and node.args[0] == prev_tok:
                            return True
                        return any(_has_call(arg) for arg in node.args)
                    return False
                used_prev = _has_call(tok_obj.template)
                if used_prev:
                    seq_reuse += 1

            tokens.append(tid)
            total_evals += work.evaluated
            total_ops += work.spent()
            total_search_ms += search_ms
            total_promo_ms += promo_ms
            total_ms += stage_ms
            rows.append({
                "stage": i,
                "token": tid,
                "status": "registered",
                "used_prev": used_prev,
                "evals": work.evaluated,
                "ops": work.spent(),
                "search_ms": round(search_ms, 2),
                "promo_ms": round(promo_ms, 2),
                "stage_ms": round(stage_ms, 2),
                "memo_entries": len(sc._memo) if sc._memo is not None else 0,
            })
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)

    completed = len(tokens) == target_depth
    # Full schema v32 serialize -> restore -> verify ALL acquired stages on unseen inputs!
    restored_ok = False
    restored_verified = 0
    schema_v = None
    raw_bytes = 0
    continued_ok = False
    if completed:
        raw_json = learner.serialize()
        raw_bytes = len(raw_json.encode("utf-8"))
        schema_v = json.loads(raw_json).get("v")
        restored = ConsolidatingLearner.restore(raw_json, incremental=incremental, eval_max_depth=eval_max_depth)
        all_ok = True
        for i, (name, fn) in enumerate(stages):
            tid = tokens[i]
            extra_x = Fraction(5)
            got = eval_math_expr(
                E("CALL", (tid, extra_x)),
                {},
                restored.graph.lib,
                _max_depth=eval_max_depth,
                _memo={} if memoize_calls else None,
            )
            want = Fraction(fn({"x": 5}))
            if got == want:
                restored_verified += 1
            else:
                all_ok = False
                break
        restored_ok = all_ok and (schema_v == SCHEMA_VERSION)

        # Continued learning check on restored learner (one extra stage!)
        extra_stages = list(_make_chain(a, b, target_depth + 1))
        next_name, next_fn = extra_stages[-1]
        next_ex = [({"x": Fraction(x)}, Fraction(next_fn({"x": x}))) for x in range(-1, 5)]
        sc_next = UnifiedScheduler(
            restored.graph.lib,
            restored.graph.domains,
            index=restored.index,
            recent_reserve=8,
            acquisition_order=restored.graph.acquisition_order,
            residual_join=True,
            diversity_activation=True,
            memoize_calls=memoize_calls,
            eval_max_depth=eval_max_depth,
        )
        if recent_first and tokens:
            latest = tokens[-1]
            sc_next._select_diverse_unary = (
                lambda items, limit=12, _lat=latest: sorted(
                    items, key=lambda item: (item[0] != _lat, item[1], item[0])
                )[:limit]
            )
        try:
            expr_n, _ = sc_next.solve(next_ex[:4], ("x",), "number", Work(budget, op_cap))
            if expr_n is not None:
                tid_n = restored.promote(
                    f"f{a}_{b}_{next_name}",
                    expr_n,
                    ("x",),
                    next_ex[4:],
                    domain="number",
                    incremental=incremental,
                    eval_max_depth=eval_max_depth,
                    memoize=memoize_calls,
                )
                if tid_n is not None:
                    continued_ok = (
                        eval_math_expr(
                            E("CALL", (tid_n, Fraction(5))),
                            {},
                            restored.graph.lib,
                            _max_depth=eval_max_depth,
                            _memo={} if memoize_calls else None,
                        )
                        == Fraction(next_fn({"x": 5}))
                    )
        except Exhausted:
            continued_ok = False

    return {
        "family": [a, b],
        "target_depth": target_depth,
        "memoize_calls": memoize_calls,
        "incremental": incremental,
        "recent_first": recent_first,
        "eval_max_depth": eval_max_depth,
        "stages_registered": len(tokens),
        "completed": completed,
        "seq_reuse_links": seq_reuse,
        "total_evals": total_evals,
        "total_ops": total_ops,
        "total_search_ms": round(total_search_ms, 2),
        "total_promo_ms": round(total_promo_ms, 2),
        "total_ms": round(total_ms, 2),
        "schema_version": schema_v,
        "serialized_bytes": raw_bytes,
        "restored_verified": restored_verified,
        "restored_ok": restored_ok,
        "continued_learning_ok": continued_ok,
        "last_status": rows[-1]["status"] if rows else "empty",
        "rows": rows,
    }


def run_depth_scaling() -> dict[str, Any]:
    depths = (2, 4, 8, 16, 32)
    configs = [
        ("diversity_memo_inc", True, True, False),
        ("recent_first_memo_inc", True, True, True),
    ]
    summary = []
    details = []
    for label, memo, inc, recent in configs:
        for d in depths:
            fam_runs = [
                _run_persistent_chain(
                    a, b, d,
                    memoize_calls=memo,
                    incremental=inc,
                    eval_max_depth=128,
                    recent_first=recent,
                )
                for a, b in FAMILIES
            ]
            details.extend({**r, "config": label} for r in fam_runs)
            summary.append({
                "config": label,
                "depth": d,
                "completed": f"{sum(1 for r in fam_runs if r['completed'])}/{len(fam_runs)}",
                "mean_stages": round(sum(r["stages_registered"] for r in fam_runs) / len(fam_runs), 2),
                "seq_reuse_links": sum(r["seq_reuse_links"] for r in fam_runs),
                "total_evals": sum(r["total_evals"] for r in fam_runs),
                "total_ops": sum(r["total_ops"] for r in fam_runs),
                "total_search_ms": round(sum(r["total_search_ms"] for r in fam_runs), 2),
                "total_promo_ms": round(sum(r["total_promo_ms"] for r in fam_runs), 2),
                "total_ms": round(sum(r["total_ms"] for r in fam_runs), 2),
                "mean_serialized_bytes": round(sum(r["serialized_bytes"] for r in fam_runs) / len(fam_runs), 1),
                "restored_all_ok": all(r["restored_ok"] for r in fam_runs) if all(r["completed"] for r in fam_runs) else False,
                "continued_ok": f"{sum(1 for r in fam_runs if r['continued_learning_ok'])}/{len(fam_runs)}",
                "statuses": [r["last_status"] for r in fam_runs],
            })
    return {
        "experiment": "cycle39_persistent_depth_scaling",
        "families": [list(f) for f in FAMILIES],
        "depths": list(depths),
        "budget_per_stage": 400,
        "op_cap_per_stage": 100_000,
        "eval_max_depth": 128,
        "summary": summary,
        "details": [
            {k: v for k, v in d.items() if k != "rows"} for d in details
        ],
    }


# ---------------------------------------------------------------------------
# 2. Incremental vs Full Promotion Profiling (depths 8, 16, 20)
# ---------------------------------------------------------------------------

def run_promotion_profile() -> dict[str, Any]:
    rows = []
    for d in (8, 16, 20):
        for inc in (False, True):
            r = _run_persistent_chain(
                2, 3, d,
                memoize_calls=True,
                incremental=inc,
                eval_max_depth=128,
                stage_timeout_s=5,
                recent_first=True,
            )
            rows.append({
                "depth": d,
                "incremental": inc,
                "stages_registered": r["stages_registered"],
                "completed": r["completed"],
                "last_status": r["last_status"],
                "total_promo_ms": r["total_promo_ms"],
                "total_search_ms": r["total_search_ms"],
                "total_ms": r["total_ms"],
                "serialized_bytes": r["serialized_bytes"],
                "restored_ok": r["restored_ok"],
            })
    return {
        "experiment": "cycle39_promotion_profile",
        "family": [2, 3],
        "stage_timeout_s": 5,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# 3. Memoization Differential Verification
# ---------------------------------------------------------------------------

def run_memo_differential() -> dict[str, Any]:
    learner = ConsolidatingLearner()
    graph = learner.graph
    # Register a mix of tokens: linear, quadratic, rational division, nested calls
    t_lin = graph.intern(scope_math(op("ADD", op("MUL", X, 2), 3)))
    t_div = graph.intern(scope_math(op("DIV", op("ADD", X, 1), op("SUB", X, 2))))
    t_sq = graph.intern(scope_math(op("MUL", E("CALL", ("tok:lin", X)), E("CALL", ("tok:lin", X)))))
    for tid, body in (("tok:lin", t_lin), ("tok:div", t_div), ("tok:sq", t_sq)):
        graph.lib.register(CognitiveToken(tid, body, ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=2))
        graph.domains[tid] = "number"

    exprs = [
        ("lin", E("CALL", ("tok:lin", X))),
        ("sq_nested", E("CALL", ("tok:sq", E("CALL", ("tok:lin", X))))),
        ("dup_branch", E("ADD", (E("CALL", ("tok:sq", X)), E("CALL", ("tok:sq", X))))),
        ("div_ok_and_zero", E("CALL", ("tok:div", X))),
        ("frac_add", E("ADD", (E("CALL", ("tok:lin", X)), Fraction(1, 3)))),
        ("mixed_scope", E("MUL", (E("CALL", ("tok:lin", P("x", "number"))), E("CALL", ("tok:lin", P("y", "number")))))),
    ]
    envs = [
        {"x": Fraction(-3), "y": Fraction(1)},
        {"x": Fraction(0), "y": Fraction(5, 2)},
        {"x": Fraction(2), "y": Fraction(-1, 3)},   # triggers division by zero on tok:div!
        {"x": Fraction(7, 4), "y": Fraction(3)},
    ]

    checks = 0
    mismatches = 0
    error_cases = 0
    shared_memo: dict[Any, Any] = {}
    for label, expr in exprs:
        for env in envs:
            for max_d in (1, 4, 16):
                ref = eval_math_expr(expr, env, graph.lib, _max_depth=max_d, _memo=None)
                got = eval_math_expr(expr, env, graph.lib, _max_depth=max_d, _memo=shared_memo)
                checks += 1
                if isinstance(ref, MathError):
                    error_cases += 1
                    if not isinstance(got, MathError) or got.reason != ref.reason:
                        mismatches += 1
                elif got != ref:
                    mismatches += 1

    # Verify fresh-memo isolation across a mutation (never share memo across mutation!)
    expr_mut = E("CALL", ("tok:lin", X))
    env_mut = {"x": Fraction(4)}
    before = eval_math_expr(expr_mut, env_mut, graph.lib, _memo=shared_memo)
    # Mutate library in a separate test instance
    graph.lib.tokens["tok:lin"] = CognitiveToken(
        "tok:lin", graph.intern(scope_math(op("ADD", op("MUL", X, 5), 1))),
        ("x",), "mutated", dependencies=(), epistemic_status="validated", validation_count=2,
    )
    stale_if_reused = eval_math_expr(expr_mut, env_mut, graph.lib, _memo=shared_memo)
    fresh_after = eval_math_expr(expr_mut, env_mut, graph.lib, _memo={})
    # Cycle 63-64 authorization/template-snapshot memo key prevents stale reads even on a reused memo!
    isolation_verified = (before == Fraction(11)) and (stale_if_reused == Fraction(21)) and (fresh_after == Fraction(21))

    return {
        "experiment": "cycle39_memo_differential",
        "checks": checks,
        "error_cases": error_cases,
        "mismatches": mismatches,
        "memo_entries_populated": len(shared_memo),
        "fresh_memo_isolation_verified": isolation_verified,
        "ok": (mismatches == 0) and isolation_verified,
    }


# ---------------------------------------------------------------------------
# 4. Cycle 38 Diversity Regression Check (10..1000 capabilities)
# ---------------------------------------------------------------------------

def run_diversity_regression() -> dict[str, Any]:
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
        sc = UnifiedScheduler(
            lr.graph.lib, lr.graph.domains, index=lr.index, recent_reserve=8,
            acquisition_order=lr.graph.acquisition_order, residual_join=True,
            diversity_activation=True, memoize_calls=True,
        )
        w = Work(400, 100_000)
        expr, m = sc.solve(demos, ("x",), "number", w)
        ok, calls = _verify_exec(expr, held, lr.graph.lib, "number") if expr is not None else (False, [])
        rows.append({
            "library_size": n,
            "solved": ok,
            "evals": w.evaluated,
            "ops": w.spent(),
            "ms": round(m.total_ms, 2),
            "used_target": "tok:rel_sq_aff" in calls,
        })
    return {
        "experiment": "cycle39_diversity_regression",
        "rows": rows,
        "all_ok": all(r["solved"] and r["used_target"] for r in rows),
    }


def main() -> None:
    print("=== Cycle 39 Experiment 1: Persistent Depth 2..32 Scaling ===")
    depth_res = run_depth_scaling()
    _write_json("concept_cycle39_depth32.json", depth_res)
    for row in depth_res["summary"]:
        print(
            f"  {row['config']:22s} d={row['depth']:2d} | {row['completed']} | "
            f"reuse={row['seq_reuse_links']:2d} | evals={row['total_evals']:4d} | "
            f"ops={row['total_ops']:6d} | search={row['total_search_ms']:7.1f}ms | "
            f"promo={row['total_promo_ms']:6.1f}ms | restore={row['restored_all_ok']} | "
            f"cont={row['continued_ok']} | {row['statuses']}"
        )

    print("\n=== Cycle 39 Experiment 2: Incremental vs Full Promotion Profiling ===")
    promo_res = run_promotion_profile()
    _write_json("concept_cycle39_promotion_profile.json", promo_res)
    for r in promo_res["rows"]:
        print(
            f"  d={r['depth']:2d} inc={str(r['incremental']):5s} | "
            f"stages={r['stages_registered']:2d} | {r['last_status']:16s} | "
            f"promo={r['total_promo_ms']:7.1f}ms | total={r['total_ms']:7.1f}ms | "
            f"bytes={r['serialized_bytes']}"
        )

    print("\n=== Cycle 39 Experiment 3: Memoization Differential Verification ===")
    memo_res = run_memo_differential()
    _write_json("concept_cycle39_memo_diff.json", memo_res)
    print(f"  checks={memo_res['checks']} errors={memo_res['error_cases']} mismatches={memo_res['mismatches']} isolation={memo_res['fresh_memo_isolation_verified']} ok={memo_res['ok']}")

    print("\n=== Cycle 39 Experiment 4: Cycle 38 Diversity Regression (10..1000) ===")
    div_res = run_diversity_regression()
    for r in div_res["rows"]:
        print(f"  n={r['library_size']:4d} | solved={r['solved']} | evals={r['evals']} | ops={r['ops']} | ms={r['ms']} | used={r['used_target']}")

    combined = {
        "cycle": 39,
        "depth_scaling_summary": depth_res["summary"],
        "promotion_profile": promo_res["rows"],
        "memo_differential": memo_res,
        "diversity_regression": div_res,
    }
    _write_json("concept_autoresearch_cycle39.json", combined)
    print("\nSaved Cycle 39 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
