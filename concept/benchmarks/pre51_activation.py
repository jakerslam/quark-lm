"""Pre-51 exploratory numeric unary fixture. Run python3 -m concept.benchmarks.pre51_activation."""
from fractions import Fraction
import json
from time import perf_counter_ns as now

from concept.benchmarks.autoresearch_cycle50 import (
    ConsolidatingLearner, E, Exhausted, HierarchicalPropertyIndex, UnifiedScheduler,
    Work, _samples_1d, eval_math_expr, extract_shared_subtrees, distill_rewrite_sources,
)
from concept.tokens.property_index import fit_poly_hypothesis


class Roots:
    def __init__(self, ids):
        self.ids = ids

    def retrieve(self, demos, arity, limit, **kwargs):
        found = self.ids[:limit] if arity == 1 else []
        return found, {"visited": len(found)}


def query(lr, pi, rows, mode, static=()):
    start = now()
    g = lr.graph
    demos = rows[:5]
    stages = []
    remaining, ops = 400, 100000
    for wave in range(2 if mode == "expand" else 1):
        t = now()
        if wave or mode == "all":
            ids = list(pi.by_arity[1])
        elif mode == "static":
            ids = list(static)
        else:
            poly = fit_poly_hypothesis(demos, "x")
            degree = len(poly)-1 if poly else 2
            ids = (pi.by_poly.get(poly, []) or pi.by_degree.get(degree, []))[:2]
        ids = sorted(ids)
        local = HierarchicalPropertyIndex()
        for tid in ids:
            local.add_token(tid, g.lib.tokens[tid], g.lib, g.domains[tid])
        routing = now()-t
        narrow = mode == "expand" and not wave
        w = Work(min(80, remaining) if narrow else remaining, min(20000, ops) if narrow else ops)
        sc = UnifiedScheduler(g.lib, g.domains, index=Roots(ids), recent_reserve=0,
            diversity_activation=True, residual_join=True, memoize_calls=True,
            goal_directed_complement=bool(ids), retrieval_rounds=1, property_index=local)
        try:
            expr, _ = sc.solve(demos, ("x",), work=w)
        except Exhausted:
            expr = None
        stages.append(dict(roots=ids, routing_ns=routing, visited=w.retrieved,
                           ops=w.spent(), evals=w.evaluated, ns=now()-t))
        remaining -= w.evaluated
        ops -= w.spent()
        if expr is not None or remaining <= 0 or ops <= 0:
            break
    calls = []
    ok = expr is not None and all(eval_math_expr(expr, env, g.lib, _on_call=calls.append) == y
                                  for env,y in rows[5:])
    return expr, dict(ok=ok, calls=sorted(set(calls)), stages=stages, ns=now()-start,
                      ops=100000-ops, evals=400-remaining, program=expr.pretty() if expr else None)


def tournament():
    start = now()
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    rare = lambda v: Fraction(1, v+17)
    sq = lr.promote("square", E("MUL",(x,x)), ("x",), _samples_1d(lambda v:v*v)[5:])
    dbl = lr.promote("double", E("ADD",(x,x)), ("x",), _samples_1d(lambda v:v+v)[5:])
    rat = lr.promote("reciprocal", E("DIV",(1,E("ADD",(x,17)))), ("x",), _samples_1d(rare)[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    setup = now()-start
    tasks = dict(cubic=lambda v:v**3+v, sixth=lambda v:(v**3+v)**2,
                 quadratic=lambda v:2*v*v+3, mixed=lambda v:v*v+3*v,
                 linear=lambda v:3*v-1, rational=lambda v:Fraction(1,v+2),
                 rare_shift=lambda v:rare(v)+1)
    trials = []
    for i in range(5):
        modes = ["all","static","goal","expand"]
        trials.append({m:{name:query(lr, pi, _samples_1d(fn), m, [sq])[1]
                          for name,fn in tasks.items()} for m in modes[i%4:]+modes[:i%4]})
    return dict(setup_ns=setup, ids=[sq,dbl,rat], warmup=trials[0], trials=trials[1:])


def stream(mode, periodic):
    start = now()
    lr = ConsolidatingLearner(incremental=True)
    pi = HierarchicalPropertyIndex()
    batches = [
        [lambda x:x*x+2*x, lambda x:x*x-2*x, lambda x:(x+1)**2, lambda x:x*x-1],
        [lambda x:x**3+x, lambda x:2*x*x+3, lambda x:x*x+3*x, lambda x:x*x-3*x+1],
        [lambda x:x**4+x*x, lambda x:(x**3+x)**2, lambda x:3*x+1, lambda x:Fraction(1,x+2)]]
    logs = []
    for i, batch in enumerate(batches):
        t = now()
        events = []
        for j, fn in enumerate(batch):
            rows = _samples_1d(fn)
            expr, record = query(lr, pi, rows, mode)
            if record["ok"]:
                tid = lr.promote(f"p{i}_{j}",expr,("x",),rows[5:])
                record["promoted"] = tid
                if tid and tid not in pi.by_arity[1]:
                    pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
            events.append(record)
        before = now()
        changes = []
        if periodic and i < len(batches)-1:
            for c in extract_shared_subtrees(lr.graph, min_support=2, min_nodes=3)[:2]:
                rw = distill_rewrite_sources(lr.graph,c["expr"],c["var_name"])
                changes.append([c["pretty"],rw["ok"]])
            lr.refresh()
            pi = HierarchicalPropertyIndex(lr.graph.lib,lr.graph.domains)
        maintenance = now()-before
        size = len(lr.serialize().encode())
        logs.append(dict(events=events, maintenance_ns=maintenance, changes=changes,
                         bytes=size, ns=now()-t))
    return dict(batches=logs, ns=now()-start)


def dependency_probe():
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    child = lr.promote("child", E("MUL",(x,x)), ("x",), _samples_1d(lambda v:v*v)[5:])
    parent = lr.promote("parent", E("ADD",(E("CALL",(child,x)),1)), ("x",),
                        _samples_1d(lambda v:v*v+1)[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib,lr.graph.domains)
    rows = _samples_1d(lambda v:v*v+1)
    _, r = query(lr,pi,rows,"goal")
    return dict(parent=parent, child=child, result=r)


def scale():
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    pi = HierarchicalPropertyIndex()
    logs = {}
    t = now()
    for k in range(1, 1001):
        tid = lr.promote(str(k), E("ADD",(x,k)), ("x",), _samples_1d(lambda v:v+k)[5:])
        pi.add_token(tid,lr.graph.lib.tokens[tid],lr.graph.lib,"number")
        if k in (10,100,1000):
            elapsed = now()-t
            rows = _samples_1d(lambda v:v+9)
            logs[k] = dict(batch_build_ns=elapsed, count=len(pi.by_arity[1]),
                           probes=[query(lr,pi,rows,"goal")[1] for _ in range(12)])
            t = now()
    return logs


if __name__ == "__main__":
    print(json.dumps(dict(dependency=dependency_probe(), scale=scale(), A=tournament(), C=[{m+str(p):stream(m,p) for m in ("all","expand")
                                             for p in (False,True)} for _ in range(4)]),indent=2))
