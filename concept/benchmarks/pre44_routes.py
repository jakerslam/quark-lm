"""Exploratory Cycle 43 T1 routing control. Run as python3 -m concept.benchmarks.pre44_routes."""
import json
from unittest.mock import patch

from concept.benchmarks.autoresearch_cycle43 import (
    ConsolidatingLearner, E, HierarchicalPropertyIndex, UnifiedScheduler, Work,
    _check_expr, _samples_1d, bind_higher_order_autonomously,
    run_end_to_end_autonomous_ho_pathway,
)


def run():
    # Capture the original benchmark's first restoration input without changing acquisition.
    snapshots = []
    restore = ConsolidatingLearner.restore

    def capture(raw, **kwargs):
        snapshots.append(raw)
        return restore(raw, **kwargs)

    with patch.object(ConsolidatingLearner, "restore", side_effect=capture):
        original = run_end_to_end_autonomous_ho_pathway()
    ids = set(original["ho_tokens_emerged"])
    assert ids
    rows = _samples_1d(lambda x: (x + 1)**2 + (x - 1)**2)
    demos = rows[:6]
    results = {}
    for route in ("scheduler_off", "scheduler_on", "direct_pair", "direct_binder"):
        lr = restore(snapshots[0], incremental=True, eval_max_depth=64)
        g = lr.graph
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            g.lib, g.domains, index=lr.index, recent_reserve=0,
            diversity_activation=True, residual_join=True, memoize_calls=True,
            goal_directed_complement=True, retrieval_rounds=2,
            use_higher_order=route == "scheduler_on", property_index=pi,
        )
        if route.startswith("scheduler"):
            excluded = frozenset(ids) if route == "scheduler_off" else frozenset()
            expr, _ = sc.solve(demos, ("x",), work=w, excluded=excluded)
        elif route == "direct_binder":
            expr, _ = bind_higher_order_autonomously(
                g.lib, g.domains, demos, ("x",), w, property_index=pi)
        else:
            (op, left, right), stats = pi.find_poly_pair(demos, "x", excluded=frozenset(ids))
            w.retrieved += stats["index_entries_examined"]
            expr = E(op, tuple(E("CALL", (tid, E("VAR", ("x",)))) for tid in (left, right)))
            w.constructed += 1
            w.evaluated += 1
            sc._memo = {}  # solve normally starts a fresh per-query cache
            values = sc._eval_expr(expr, [env for env, _ in demos], "number", w)
            if values != tuple(y for _, y in demos):
                raise ValueError("First-order pair failed demonstration verification")
        ok, calls = _check_expr(expr, rows[6:], g.lib)
        results[route] = dict(ok=ok, evaluated=w.evaluated, spent=w.spent(),
                              retrieved=w.retrieved, calls=w.calls,
                              expression=expr.pretty() if expr else None,
                              held_calls=calls, held_ho=sorted(ids.intersection(calls)))
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
