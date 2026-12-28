"""Experiment B. Isolated v32 learner snapshots, no engine edits."""
import json
from time import perf_counter_ns as now

from concept.benchmarks.autoresearch_cycle50 import (
    ConsolidatingLearner as Learner, E, Work, _samples_1d, _solve_raw,
    distill_rewrite_sources, eval_math_expr, extract_shared_subtrees,
)
from concept.tokens.recursive_library import references


def fixture(family):
    lr, ids = Learner(incremental=True), {}
    tasks = [lambda x: x*x+2*x, lambda x: x*x-2*x, lambda x: (x+1)**2, lambda x: x*x-1]
    for k in (range(2, 8) if family else range(4)):
        sid = f"p{k}"
        if family:
            rows = _samples_1d(lambda v: (v+k)**2+v)
            x = E("VAR", ("x",))
            a = E("ADD", (x, E("CONST", (k,))))
            expr = E("ADD", (E("MUL", (a, a)), x))
        else:
            rows = _samples_1d(tasks[k])
            ok, expr, _, _ = _solve_raw(lr, rows)
            assert ok
        ids[sid] = lr.promote(sid, expr, ("x",), rows[5:])
        assert ids[sid]
    # Persist the ID map as evidence in every arm; do not depend on process state.
    lr.events.append({"kind": "root_map", "ids": ids})
    return lr.serialize()


def roots(lr):
    return next(ev["ids"] for ev in lr.events if ev["kind"] == "root_map")


def assign(g, tid, body):
    token = g.lib.tokens[tid]
    g.validate_tree(body, "number", set(token.param_names))
    token.template = g.intern(body)
    token.dependencies = references(body)


def restructure(lr, family, arm):
    g = lr.graph
    if arm == "original":
        return
    if family:
        assert g.factor(max_new=1)["promoted"]
    else:
        for c in extract_shared_subtrees(g, min_support=2, min_nodes=3)[:2]:
            old = {sid: s.body for sid, s in g.sources.items()}
            r = distill_rewrite_sources(g, c["expr"], c["var_name"])
            assert r["ok"]
            if arm == "executable":
                g.journal.append({"token": r["token"],
                                  "before": {s: old[s] for s in r["rewritten_sources"]}})
    if arm == "executable":
        for sid, tid in roots(lr).items():
            src = g.sources[sid]
            assert g.lib.tokens[tid].template == src.original
            assert g.expand(src.original) == g.expand(src.body)
            assign(g, tid, src.body)
        for j in g.journal:
            assign(g, j["token"], g.lib.tokens[j["token"]].template)
        assert not g.lib.validate_integrity()
    lr.refresh()
    lr.rebuild_implementations(incremental=True)


def restore(raw):
    lr = Learner.restore(raw)
    missing = []
    for sid, tid in roots(lr).items():
        original = lr.graph.sources[sid].original
        key = lr._canonical_dag_key(original, ("x",), "number")
        if lr.implementations.get(key) != tid:
            missing.append(sid)
            assert lr.graph.expand(original) == lr.graph.expand(lr.graph.lib.tokens[tid].template)
            lr.implementations[key] = tid
    return lr, missing


def measure(base, family, arm):
    lr = Learner.restore(base)
    t = now()
    restructure(lr, family, arm)
    rewrite_ns = now()-t
    raw = lr.serialize()
    timings, executions = [], []
    before = Learner.restore(base)
    for rep in range(6):
        t = now()
        lr, missing = restore(raw)
        elapsed = now()-t
        g = lr.graph
        work, calls = Work(400, 100000), []
        cases = []
        for sid, tid in roots(lr).items():
            s = g.sources[sid]
            assert (s.original, s.validation, s.provenance) == (
                before.graph.sources[sid].original, before.graph.sources[sid].validation,
                before.graph.sources[sid].provenance)
            assert g.expand(g.lib.tokens[tid].template) == before.graph.expand(s.original)
            for n in (-8, 0, 5, 11, 13):
                expected = eval_math_expr(s.original, {"x": n}, before.graph.lib)
                cases.append((E("CALL", (tid, n)), expected))
        t = now()
        for expr, expected in cases:
            y = eval_math_expr(expr, {}, g.lib, _max_depth=64, _on_call=calls.append,
                               _on_op=work.operation)
            assert y == expected
        if rep:
            executions.append(now()-t)
            timings.append(elapsed)
    helpers = sorted(set(g.lib.tokens)-set(roots(lr).values()))
    hits = [tid for tid in calls if tid in helpers]
    assert bool(hits) == (arm == "executable")
    if arm == "executable":
        rollback, _ = restore(raw)
        rg = rollback.graph
        while rg.journal:
            for sid, old in rg.journal[-1]["before"].items():
                assign(rg, roots(rollback)[sid], old)
            assert rg.undo()
        assert not rg.lib.validate_integrity()
        assert set(rg.lib.tokens) == set(before.graph.lib.tokens)
        for sid, tid in roots(rollback).items():
            assert rg.sources[sid].body == rg.lib.tokens[tid].template == rg.sources[sid].original
    acquisition = []
    for rep in range(4):
        lr, _ = restore(raw)
        rows = _samples_1d(lambda x: x**3+x)
        t = now()
        ok, expr, count, cost = _solve_raw(lr, rows)
        tid = lr.promote("probe", expr, ("x",), rows[5:]) if ok else None
        elapsed = now()-t
        if rep:
            acquisition.append(elapsed)
    return dict(bytes=len(raw.encode()), nodes=len(json.loads(raw)["n"]), rewrite_ns=rewrite_ns,
                restore_ns=timings, execution_ns=executions, primitives=work.primitives,
                calls=work.calls, helper_hits=len(hits), ids=roots(lr), native_missing=missing,
                helpers={h:g.lib.tokens[h].template.pretty() for h in helpers},
                rollback_checked=arm == "executable", acquisition_ns=acquisition,
                new_token=tid, evaluated=count, search_ops=cost, program=expr.pretty() if expr else None)


if __name__ == "__main__":
    results = {}
    for family in (False, True):
        base = fixture(family)
        results["parameterized" if family else "exact"] = {
            arm:measure(base, family, arm) for arm in ("original", "source_only", "executable")}
    print(json.dumps(results, indent=2))
