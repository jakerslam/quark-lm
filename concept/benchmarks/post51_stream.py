"""Read-only ee343b9 probes. python3 -m concept.benchmarks.post51_stream"""
from collections import Counter
from fractions import Fraction
import json
from statistics import median
from time import perf_counter_ns as clock
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle51 as c51
from concept.benchmarks.autoresearch_cycle47 import _build_noncommuting_lib
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.unified_scheduler import UnifiedScheduler


def historical():
    original = UnifiedScheduler.solve
    calls = []

    def observe(self, *args, **kwargs):
        expr, metrics = original(self, *args, **kwargs)
        calls.append(dict(ops=kwargs["work"].spent(), evals=kwargs["work"].evaluated,
                          program=expr.pretty() if expr else None))
        return expr, metrics

    with patch.object(UnifiedScheduler, "solve", observe):
        old = c51.run_snowball_stream_check()
    assert len(calls) == 48
    for i, arm in enumerate(old.values()):
        runs = calls[24*i:24*(i+1)]
        assert all(a == b for a, b in zip(runs[::2], runs[1::2]))
        arm.update(solve_calls=len(runs), including_replay_ops=sum(r["ops"] for r in runs),
                   identical_replays=12)
    return old


def stream(selective):
    start = clock()
    batches = [
        [lambda x: x*x + 2*x, lambda x: x*x - 2*x, lambda x: (x + 1)**2, lambda x: x*x - 1],
        [lambda x: x**3 + x, lambda x: 2*x*x + 3, lambda x: x*x + 3*x, lambda x: x*x - 3*x + 1],
        [lambda x: x**4 + x*x, lambda x: (x**3 + x)**2, lambda x: 3*x + 1, lambda x: Fraction(1, x + 2)],
    ]
    lr = c51.ConsolidatingLearner(incremental=True)
    g = lr.graph
    pi = c51.HierarchicalPropertyIndex()
    records = []
    for bi, batch in enumerate(batches):
        for ji, fn in enumerate(batch):
            name = f"b{bi}_{ji}"
            rows = c51._samples_1d(fn)
            t0 = clock()
            all_ids = sorted(pi.by_arity[1])
            active = set(c51._goal_select(pi, rows[:5])) if selective else set(all_ids)
            inactive = frozenset(set(all_ids) - active)
            w = c51.Work(400, 100000)
            sc = UnifiedScheduler(g.lib, g.domains, index=None, recent_reserve=0,
                                  diversity_activation=True, residual_join=True, memoize_calls=True,
                                  goal_directed_complement=bool(active or selective),
                                  retrieval_rounds=1, property_index=pi)
            t1 = clock()
            expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=inactive,
                               resumable_activation=selective, expand_after_evals=80, expand_after_ops=20000)
            t2 = clock()
            verify = Counter()
            ok = expr is not None and all(c51.eval_math_expr(
                expr, env, g.lib, _on_op=lambda op, depth: verify.update([op])) == y
                for env, y in rows[5:])
            t3 = clock()
            before = Counter(lr.costs)
            build = lr.index_seconds
            tid = lr.promote(name, expr, ("x",), rows[5:]) if ok else None
            t4 = clock()
            if tid and tid not in pi.by_arity[1]:
                pi.add_token(tid, g.lib.tokens[tid], g.lib, "number")
            t5 = clock()
            records.append(dict(task=name, ok=ok, tid=tid, program=expr.pretty() if expr else None,
                                eligible=len(all_ids), initial=sorted(active), final=w.retrieved_ids,
                                stats=m.activation_stats, trace=m.trace, evals=w.evaluated,
                                constructed=w.constructed, ops=w.spent(), primitive=w.primitives,
                                inverse=w.inverse_ops, symbolic=w.symbolic_steps, calls=w.calls,
                                retrieval_counter=w.retrieved, verify=verify, promotion=Counter(lr.costs)-before,
                                ns=dict(select_init=t1-t0, solve=t2-t1, held=t3-t2,
                                        promotion=t4-t3, property_update=t5-t4),
                                behavior_rebuild_ns=round((lr.index_seconds-build)*1e9)))
    elapsed = clock()-start
    ser = clock()
    size = len(lr.serialize().encode())
    return dict(records=records, ns=elapsed, serialize_ns=clock()-ser, bytes=size)


def ho_probe():
    lr, _, ids = _build_noncommuting_lib()
    g = lr.graph
    x, f, h = P("arg_0", "number"), P("operation_0", "callable"), P("operation_1", "callable")
    template = E("ADD", (E("INVOKE", (f, E("INVOKE", (h, x)))),
                         E("INVOKE", (h, E("INVOKE", (f, x))))))
    tid = "tok:ho:recip"
    g.lib.register(CognitiveToken(tid, g.intern(template), ("arg_0", "operation_0", "operation_1"),
                                  "cycle47_fixture", dependencies=(), epistemic_status="validated",
                                  validation_count=3))
    g.domains[tid] = "number"
    rows = c51._samples_1d(lambda v: (2*v+3)**2+2*v*v+3)
    probes = {}
    for mode, inactive in [("template", [tid]), ("bindings", ids), ("both", [tid,*ids])]:
        sc = UnifiedScheduler(g.lib, g.domains, use_higher_order=True, memoize_calls=True,
                              property_index=c51.HierarchicalPropertyIndex(g.lib,g.domains))
        expr, metrics = sc.solve(rows[:5], ("x",), work=c51.Work(400,100000),
                                 deactivated=frozenset(inactive))
        calls = []
        ok = expr is not None and all(c51.eval_math_expr(expr, env, g.lib, _on_call=calls.append)==y
                                      for env,y in rows[5:])
        probes[mode] = dict(inactive=list(inactive), ok=ok, program=expr.pretty() if expr else None,
                            executed=sorted(set(calls)), expansion=metrics.activation_stats.get("expansions"))
    return probes


def replay_overlap():
    """Observe actual top-level evaluations, excluding leaf insertions and inverse charges."""
    original = UnifiedScheduler._eval_expr
    runs = {}

    def watch(self, expr, envs, domain, w):
        runs.setdefault(self, []).append(expr.pretty())
        return original(self, expr, envs, domain, w)

    with patch.object(UnifiedScheduler, "_eval_expr", watch):
        details = c51.run_activation_tournament()["detail"]
    # All seven tasks per mode execute at least one evaluator call in the frozen suite.
    groups = iter(runs.values())
    observed = {}
    for mode, tasks in details.items():
        for task, stats in tasks.items():
            waves = [Counter(next(groups)) for _ in range(1+stats["expansions"] if mode.startswith("D") else 1)]
            if len(waves) == 2:
                observed[task] = dict(repeated_top_level=sum((waves[0]&waves[1]).values()),
                                      restart_ops=stats["ops"])
            if mode.startswith("E") and task in observed:
                observed[task].update(resumed_ops=stats["ops"], preserved=stats["preserved_seen_exprs"])
    assert next(groups, None) is None
    return observed


def main():
    old = historical()
    results = {}
    for i in range(7):
        for mode in (list(old) if i%2 == 0 else reversed(old)):
            r = stream(mode.startswith("E"))
            if not i:
                continue
            a = results.setdefault(mode, dict(first=r, lifecycle_ns=[], serialize_ns=[]))
            a["lifecycle_ns"].append(r["ns"])
            a["serialize_ns"].append(r["serialize_ns"])
            assert sum(e["ops"] for e in r["records"]) == old[mode]["total_ops"]
    for arm in results.values():
        arm["median_ns"] = median(arm["lifecycle_ns"])
    print(json.dumps(dict(historical=old, corrected=results, ho=ho_probe(), overlap=replay_overlap()), indent=2))


if __name__ == "__main__":
    main()
