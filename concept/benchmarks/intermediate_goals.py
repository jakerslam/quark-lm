"""Paired fixed-budget comparison on three existing frozen suites."""
import json
from concept.benchmarks.cycle30_tasks import workloads, confirmation, confirmation_v2
from concept.quantitative.engine import eval_math_expr
from concept.tokens.constructive_reasoner import Work, Exhausted
from concept.tokens.unified_scheduler import UnifiedScheduler


def run():
    rows = []
    for suite, tasks in enumerate((workloads()[2], confirmation()[0], confirmation_v2()[0])):
        for seed in (3601, 3602, 3603):
            for i, task in enumerate(tasks):
                demos, held = task.samples(seed * 100 + i)
                for mode in ("baseline", "join", "matched"):
                    enabled = mode != "baseline"
                    work = Work(*limits) if mode == "matched" else Work(400, 100000)
                    solver = UnifiedScheduler(residual_join=enabled)
                    import time
                    start = time.perf_counter()
                    try:
                        expr, metrics = solver.solve(demos, task.names, "number", work)
                        trace = metrics.trace
                    except Exhausted:
                        expr, trace = None, [{"kind":"exhausted"}]
                    elapsed = (time.perf_counter()-start)*1000
                    if not enabled:
                        limits = work.evaluated, work.spent()
                    assert work.evaluated <= work.limit and work.spent() <= work.primitive_limit
                    ok = expr is not None and all(eval_math_expr(expr, env) == y for env, y in held)
                    rows.append(dict(task=task.name, suite=suite, seed=seed, mode=mode,
                                     correct=ok, candidates=work.evaluated, operations=work.spent(),
                                     inverse=work.inverse_ops, ms=elapsed,
                                     expression=expr.pretty() if expr else None, trace=trace))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
