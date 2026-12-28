"""Quark Concept AutoResearch Cycle 51: Minimum Sufficient Activation & Organizational Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle51
"""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from concept.benchmarks.autoresearch_cycle50 import (
    _samples_1d,
    distill_rewrite_sources,
    extract_shared_subtrees,
)
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.property_index import HierarchicalPropertyIndex, fit_poly_hypothesis
from concept.tokens.recursive_library import references
from concept.tokens.unified_scheduler import UnifiedScheduler


def _goal_select(pi: HierarchicalPropertyIndex, demos, limit: int = 2) -> list[str]:
    poly = fit_poly_hypothesis(demos, "x")
    degree = len(poly) - 1 if poly else 2
    found = (pi.by_poly.get(poly, []) or pi.by_degree.get(degree, []))[:limit]
    return sorted(found)


def _run_task(lr: ConsolidatingLearner, pi: HierarchicalPropertyIndex, rows, mode: str, *,
              static_ids: list[str] = (), oracle_ids: list[str] = (),
              budget_evals: int = 400, budget_ops: int = 100000) -> dict:
    t0 = perf_counter()
    g = lr.graph
    demos = rows[:5]
    held = rows[5:]
    all_ids = sorted(pi.by_arity[1])

    if mode == "A_all_active":
        active = set(all_ids)
        deact = frozenset()
        resumable = False
    elif mode == "B_static_filter":
        active = set(static_ids)
        deact = frozenset(set(all_ids) - active)
        resumable = False
    elif mode == "C_goal_no_expand":
        active = set(_goal_select(pi, demos, limit=2))
        deact = frozenset(set(all_ids) - active)
        resumable = False
    elif mode == "E_resumable_expand":
        active = set(_goal_select(pi, demos, limit=2))
        deact = frozenset(set(all_ids) - active)
        resumable = True
    elif mode == "F_oracle":
        active = set(oracle_ids)
        deact = frozenset(set(all_ids) - active)
        resumable = False
    elif mode == "D_restart_expand":
        # Two-wave restart (Astra pre-51 baseline): loses bank/seen/frontier on expansion
        rem_evals, rem_ops = budget_evals, budget_ops
        expr = None
        m_last = None
        waves = []
        for wave in range(2):
            cur_active = set(_goal_select(pi, demos, limit=2)) if wave == 0 else set(all_ids)
            cur_deact = frozenset(set(all_ids) - cur_active)
            w = Work(min(80, rem_evals) if wave == 0 else rem_evals,
                     min(20000, rem_ops) if wave == 0 else rem_ops)
            sc = UnifiedScheduler(
                g.lib, g.domains, index=None, recent_reserve=0,
                diversity_activation=True, residual_join=True, memoize_calls=True,
                goal_directed_complement=bool(cur_active), retrieval_rounds=1,
                property_index=pi,
            )
            expr, m_last = sc.solve(demos, ("x",), work=w, deactivated=cur_deact)
            waves.append({"wave": wave, "active": sorted(cur_active), "evals": w.evaluated, "ops": w.spent()})
            rem_evals -= w.evaluated
            rem_ops -= w.spent()
            if expr is not None or rem_evals <= 0 or rem_ops <= 0:
                break
        calls: list[str] = []
        ok = expr is not None and all(eval_math_expr(expr, e, g.lib, _on_call=calls.append) == y for e, y in held)
        return {
            "ok": ok,
            "program": expr.pretty() if expr is not None else None,
            "evals": budget_evals - rem_evals,
            "ops": budget_ops - rem_ops,
            "ms": round((perf_counter() - t0) * 1000.0, 4),
            "calls": sorted(set(calls)),
            "expansions": len(waves) - 1,
            "preserved_seen_exprs": 0,
            "waves": waves,
        }
    else:
        raise ValueError(mode)

    w = Work(budget_evals, budget_ops)
    sc = UnifiedScheduler(
        g.lib, g.domains, index=None, recent_reserve=0,
        diversity_activation=True, residual_join=True, memoize_calls=True,
        goal_directed_complement=bool(active or resumable), retrieval_rounds=1,
        property_index=pi,
    )
    expr, m = sc.solve(
        demos, ("x",), work=w, deactivated=deact,
        resumable_activation=resumable, expand_after_evals=80, expand_after_ops=20000,
    )
    calls = []
    ok = expr is not None and all(eval_math_expr(expr, e, g.lib, _on_call=calls.append) == y for e, y in held)
    astats = m.activation_stats or {}
    return {
        "ok": ok,
        "program": expr.pretty() if expr is not None else None,
        "evals": w.evaluated,
        "ops": w.spent(),
        "ms": round((perf_counter() - t0) * 1000.0, 4),
        "calls": sorted(set(calls)),
        "expansions": astats.get("expansions", 0),
        "preserved_seen_exprs": astats.get("preserved_seen_exprs", 0),
        "later_activated": astats.get("later_activated", 0),
    }


def run_activation_tournament() -> dict:
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    rare = lambda v: Fraction(1, v + 17)
    sq = lr.promote("square", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    dbl = lr.promote("double", E("ADD", (x, x)), ("x",), _samples_1d(lambda v: v + v)[5:])
    rat = lr.promote("reciprocal", E("DIV", (1, E("ADD", (x, 17)))), ("x",), _samples_1d(rare)[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)

    tasks = [
        ("cubic", lambda v: v**3 + v, [sq]),
        ("sixth", lambda v: (v**3 + v)**2, [sq]),
        ("quadratic", lambda v: 2 * v * v + 3, [sq]),
        ("mixed", lambda v: v * v + 3 * v, [sq, dbl]),
        ("linear", lambda v: 3 * v - 1, [dbl]),
        ("rational", lambda v: Fraction(1, v + 2), []),
        ("rare_shift_recovery", lambda v: rare(v) + 1, [rat]),
    ]
    modes = ["A_all_active", "B_static_filter", "C_goal_no_expand", "D_restart_expand", "E_resumable_expand", "F_oracle"]
    summary = {}
    detail = {}
    for mode in modes:
        per_task = {}
        for name, fn, oracle in tasks:
            rows = _samples_1d(fn)
            per_task[name] = _run_task(lr, pi, rows, mode, static_ids=[sq], oracle_ids=oracle)
        detail[mode] = per_task
        summary[mode] = {
            "verified": sum(1 for r in per_task.values() if r["ok"]),
            "total": len(tasks),
            "total_evals": sum(r["evals"] for r in per_task.values()),
            "total_ops": sum(r["ops"] for r in per_task.values()),
            "median_ms": round(median(r["ms"] for r in per_task.values()), 3),
            "expansions": sum(r["expansions"] for r in per_task.values()),
            "preserved_seen_exprs": sum(r["preserved_seen_exprs"] for r in per_task.values()),
            "rare_shift_ok": per_task["rare_shift_recovery"]["ok"],
            "rare_shift_ops": per_task["rare_shift_recovery"]["ops"],
        }
    return {"ids": {"sq": sq, "dbl": dbl, "rat": rat}, "summary": summary, "detail": detail}


def run_exclusion_separation_audit() -> dict:
    """Verify 3-way separation: hard `excluded` (transitive) vs search `deactivated` (non-transitive)."""
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    child = lr.promote("child", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    parent = lr.promote("parent", E("ADD", (E("CALL", (child, x)), 1)), ("x",), _samples_1d(lambda v: v * v + 1)[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    rows = _samples_1d(lambda v: v * v + 1)
    demos, held = rows[:5], rows[5:]

    def _probe(excluded=frozenset(), deactivated=frozenset()):
        sc = UnifiedScheduler(
            lr.graph.lib, lr.graph.domains, index=None, recent_reserve=0,
            diversity_activation=True, residual_join=True, memoize_calls=True,
            goal_directed_complement=True, property_index=pi,
        )
        w = Work(400, 100000)
        expr, m = sc.solve(demos, ("x",), work=w, excluded=excluded, deactivated=deactivated)
        calls: list[str] = []
        ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib, _on_call=calls.append) == y for e, y in held)
        return {
            "ok": ok,
            "program": expr.pretty() if expr is not None else None,
            "calls_executed": sorted(set(calls)),
            "retrieved_ids": w.retrieved_ids,
            "ops": w.spent(),
        }

    hard_excl = _probe(excluded=frozenset({child}))
    search_deact = _probe(deactivated=frozenset({child}))
    return {
        "parent": parent,
        "child": child,
        "hard_excluded_child": hard_excl,
        "search_deactivated_child": search_deact,
        "parent_blocked_on_hard_exclude": parent not in hard_excl["calls_executed"],
        "parent_used_and_child_executed_when_deactivated": (
            search_deact["ok"]
            and parent in search_deact["calls_executed"]
            and child in search_deact["calls_executed"]
            and child not in search_deact["retrieved_ids"]
        ),
    }


def run_alias_persistence_audit() -> dict:
    """Confirm rewritten executable deduplication keys survive native serialize/restore."""
    def _assign(g, tid, body):
        tok = g.lib.tokens[tid]
        g.validate_tree(body, "number", set(tok.param_names))
        tok.template = g.intern(body)
        tok.dependencies = references(body)

    out = {}
    for family in ("exact", "parameterized"):
        lr = ConsolidatingLearner(incremental=True)
        ids = {}
        x = E("VAR", ("x",))
        if family == "exact":
            tasks = [lambda v: v*v + 2*v, lambda v: v*v - 2*v, lambda v: (v + 1)**2, lambda v: v*v - 1]
            for i, fn in enumerate(tasks):
                rows = _samples_1d(fn)
                w = Work(400, 100000)
                sc = UnifiedScheduler(lr.graph.lib, lr.graph.domains, index=lr.index, memoize_calls=True)
                expr, _ = sc.solve(rows[:5], ("x",), work=w)
                assert expr is not None
                ids[f"p{i}"] = lr.promote(f"p{i}", expr, ("x",), rows[5:])
            for c in extract_shared_subtrees(lr.graph, min_support=2, min_nodes=3)[:2]:
                old = {sid: s.body for sid, s in lr.graph.sources.items()}
                rw = distill_rewrite_sources(lr.graph, c["expr"], c["var_name"])
                assert rw["ok"]
                lr.graph.journal.append({"token": rw["token"], "before": {s: old[s] for s in rw["rewritten_sources"]}})
        else:
            for k in range(2, 8):
                rows = _samples_1d(lambda v, k=k: (v + k)**2 + v)
                a = E("ADD", (x, E("CONST", (k,))))
                expr = E("ADD", (E("MUL", (a, a)), x))
                ids[f"p{k}"] = lr.promote(f"p{k}", expr, ("x",), rows[5:])
            assert lr.graph.factor(max_new=1)["promoted"]

        for sid, tid in ids.items():
            src = lr.graph.sources[sid]
            assert lr.graph.expand(src.original) == lr.graph.expand(src.body)
            _assign(lr.graph, tid, src.body)
        for j in lr.graph.journal:
            _assign(lr.graph, j["token"], lr.graph.lib.tokens[j["token"]].template)
        assert not lr.graph.lib.validate_integrity()
        lr.refresh()
        lr.rebuild_implementations(incremental=True)
        restored = ConsolidatingLearner.restore(lr.serialize())
        missing = []
        for sid, tid in ids.items():
            orig = restored.graph.sources[sid].original
            key = restored._canonical_dag_key(orig, ("x",), "number")
            if restored.implementations.get(key) != tid:
                missing.append(sid)
        out[family] = {"total_roots": len(ids), "native_missing_after_restore": missing, "ok": len(missing) == 0}
    return out


def run_scaling_probe() -> dict:
    """Measure exact hit query ops/time across n=10, 100, 1000 offsets (and incremental maintenance)."""
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    pi = HierarchicalPropertyIndex()
    logs = {}
    t_batch = perf_counter()
    for k in range(1, 1001):
        tid = lr.promote(f"off_{k}", E("ADD", (x, k)), ("x",), _samples_1d(lambda v, k=k: v + k)[5:])
        pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
        if k in (10, 100, 1000):
            batch_ms = round((perf_counter() - t_batch) * 1000.0, 2)
            rows = _samples_1d(lambda v: v + 9)
            probe_res = [_run_task(lr, pi, rows, "E_resumable_expand") for _ in range(5)]
            logs[str(k)] = {
                "batch_build_ms": batch_ms,
                "count": len(pi.by_arity[1]),
                "ok": all(r["ok"] for r in probe_res),
                "ops": int(median(r["ops"] for r in probe_res)),
                "evals": int(median(r["evals"] for r in probe_res)),
                "median_ms": round(median(r["ms"] for r in probe_res), 3),
                "expansions": sum(r["expansions"] for r in probe_res),
            }
            t_batch = perf_counter()
    return logs


def run_snowball_stream_check() -> dict:
    """3 blocks of 4 tasks comparing all_active vs resumable_expand (no periodic bloat)."""
    batches = [
        [lambda x: x*x + 2*x, lambda x: x*x - 2*x, lambda x: (x + 1)**2, lambda x: x*x - 1],
        [lambda x: x**3 + x, lambda x: 2*x*x + 3, lambda x: x*x + 3*x, lambda x: x*x - 3*x + 1],
        [lambda x: x**4 + x*x, lambda x: (x**3 + x)**2, lambda x: 3*x + 1, lambda x: Fraction(1, x + 2)],
    ]
    out = {}
    for mode in ("A_all_active", "E_resumable_expand"):
        t0 = perf_counter()
        lr = ConsolidatingLearner(incremental=True)
        pi = HierarchicalPropertyIndex()
        block_ops = []
        block_ok = []
        for bi, batch in enumerate(batches):
            b_ops = 0
            b_ok = 0
            for ji, fn in enumerate(batch):
                rows = _samples_1d(fn)
                r = _run_task(lr, pi, rows, mode)
                b_ops += r["ops"]
                if r["ok"]:
                    b_ok += 1
                    w = Work(400, 100000)
                    sc = UnifiedScheduler(lr.graph.lib, lr.graph.domains, index=None, recent_reserve=0,
                                          diversity_activation=True, residual_join=True, memoize_calls=True,
                                          goal_directed_complement=bool(pi.by_arity[1]), property_index=pi)
                    expr, _ = sc.solve(rows[:5], ("x",), work=w,
                                       deactivated=frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5], 2))) if mode == "E_resumable_expand" else frozenset(),
                                       resumable_activation=(mode == "E_resumable_expand"))
                    if expr is not None:
                        tid = lr.promote(f"b{bi}_{ji}", expr, ("x",), rows[5:])
                        if tid and tid not in pi.by_arity[1]:
                            pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
            block_ops.append(b_ops)
            block_ok.append(b_ok)
        out[mode] = {
            "block_verified": block_ok,
            "total_verified": sum(block_ok),
            "block_ops": block_ops,
            "total_ops": sum(block_ops),
            "lifecycle_ms": round((perf_counter() - t0) * 1000.0, 2),
        }
    return out


def main() -> None:
    report = {
        "cycle": 51,
        "alias_persistence": run_alias_persistence_audit(),
        "exclusion_separation": run_exclusion_separation_audit(),
        "activation_tournament": run_activation_tournament(),
        "scaling_probe": run_scaling_probe(),
        "snowball_stream": run_snowball_stream_check(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle51.json").write_text(json.dumps(report, indent=2) + "\n")
    print("=== ALIAS PERSISTENCE ===")
    for k, v in report["alias_persistence"].items():
        print(f"  {k}: ok={v['ok']} missing={v['native_missing_after_restore']}")
    print("=== EXCLUSION SEPARATION ===")
    ex = report["exclusion_separation"]
    print(f"  hard_excluded_child_blocks_parent={ex['parent_blocked_on_hard_exclude']}")
    print(f"  search_deactivated_allows_dep_exec={ex['parent_used_and_child_executed_when_deactivated']}")
    print("=== ACTIVATION TOURNAMENT ===")
    for m, s in report["activation_tournament"]["summary"].items():
        print(f"  {m:20s} | {s['verified']}/{s['total']} | evals={s['total_evals']:4d} | ops={s['total_ops']:6d} | exp={s['expansions']} | preserved={s['preserved_seen_exprs']:3d} | rare={s['rare_shift_ok']} ({s['rare_shift_ops']} ops)")
    print("=== SCALING PROBE (exact hit) ===")
    for k, v in report["scaling_probe"].items():
        print(f"  n={k:4s} | ok={v['ok']} | ops={v['ops']:4d} | evals={v['evals']:2d} | ms={v['median_ms']:6.3f} | build_ms={v['batch_build_ms']}")
    print("=== SNOWBALL STREAM (3x4) ===")
    for m, v in report["snowball_stream"].items():
        print(f"  {m:20s} | ok={v['total_verified']}/12 {v['block_verified']} | ops={v['block_ops']} (sum={v['total_ops']}) | ms={v['lifecycle_ms']}")


if __name__ == "__main__":
    main()
