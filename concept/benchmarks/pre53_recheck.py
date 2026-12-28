"""Exploratory controls pinned to 15800c9. Run python3 -m concept.benchmarks.pre53_recheck."""
from dataclasses import replace
from fractions import Fraction as F
import gc
import json
from random import Random
from time import perf_counter_ns as clock
import tracemalloc

from concept.benchmarks import autoresearch_cycle52 as c
from concept.tokens.requirements import OrgStrategyStore

X = c.E("VAR", ("x",))
MODES = ["broad", "full", "no_org", "no_direct", "no_complement", "no_dedupe",
         "no_gate", "broad_direct", "no_requests"]
STREAM = [lambda x:x*x+2*x,lambda x:x*x-2*x,lambda x:(x+1)**2,lambda x:x*x-1,
          lambda x:x**3+x,lambda x:2*x*x+3,lambda x:x*x+3*x,lambda x:x*x-3*x+1,
          lambda x:x**4+x*x,lambda x:(x**3+x)**2,lambda x:3*x+1,lambda x:F(1,x+2)]


def integrity():
    # Two individually valid token-only namespaces. Neither master carries stale square evidence.
    incoming = c.ConsolidatingLearner(incremental=True)
    child = incoming.promote("square",c.E("MUL",(X,X)),("x",),c._samples_1d(lambda x:x*x)[5:])
    parent = incoming.promote("plus",c.E("ADD",(c.E("CALL",(child,X)),1)),("x",),
                              c._samples_1d(lambda x:x*x+1)[5:])
    slim,_ = c.extract_specialist(incoming,[parent],include_evidence=True)
    out = dict(token_only=dict(tokens=len(slim.graph.lib.tokens),sources=len(slim.graph.sources),
                               events=len(slim.events),count=slim.graph.lib.tokens[parent].validation_count))
    for collision in (True,False):
        base = c.ConsolidatingLearner(incremental=True)
        expr = c.E("ADD" if collision else "MUL",(X,X))
        fn = (lambda x:x+x) if collision else (lambda x:x*x)
        original = base.promote("local",expr,("x",),c._samples_1d(fn)[5:])
        master = c.ConsolidatingLearner(incremental=True)
        local = child if collision else "tok:other-square"
        master.graph.lib.register(replace(base.graph.lib.tokens[original],immutable_id=local))
        master.graph.domains[local] = "number"
        master.graph.record_acquisition(local)
        master = c.ConsolidatingLearner.restore(master.serialize(),incremental=True)
        assert not master.graph.lib.validate_integrity()
        def evaluate(lr,tid,x):
            return c.eval_math_expr(c.E("CALL",(tid,X)),{"x":F(x)},lr.graph.lib)
        assert all(evaluate(master,local,x)==fn(x) and evaluate(incoming,parent,x)==x*x+1 for x in (6,8,10))
        merged,info = c.merge_specialist(master,incoming)
        out[str(collision)] = dict(report=info,issues=merged.graph.lib.validate_integrity(),
            outputs=[str(evaluate(merged,parent,x)) for x in (6,8,10)] if parent in merged.graph.lib.tokens else None)
    full,_ = c.extract_specialist(incoming,[parent],target_sources=["plus"])
    out["shared_validation_env"] = (full.graph.sources["plus"].validation[0][0] is
                                    incoming.graph.sources["plus"].validation[0][0])
    return out


def run(mode,suite,org, *, aligned=False, reverse=False):
    start = clock()
    lr = c.ConsolidatingLearner(incremental=True)
    stream = suite == "stream"
    if not stream:
        for k in range(41,73):
            lr.promote(f"r_{k}",c.E("DIV",(1,c.E("ADD",(X,k)))),("x",),
                       c._samples_1d(lambda x:F(1,x+k))[5:])
    g = lr.graph
    pi = c.HierarchicalPropertyIndex(g.lib,g.domains)
    bp = c.BehavioralPostingIndex(coords=(-5,0,2)) if aligned else c.BehavioralPostingIndex()
    bp.build(g.lib,g.domains)
    use = mode != "broad"
    gated = mode not in ("broad","no_gate","broad_direct")
    if mode not in ("broad","no_org","broad_direct"):
        lr.org_store = OrgStrategyStore() if stream else OrgStrategyStore.from_dict(json.loads(org))
    tasks = STREAM if stream else [
        (lambda x,f=f,k=k:f(x,k)) for f in (
            lambda x,k:x*x-F(1,x+k), lambda x,k:x*x+F(1,x+k),
            lambda x,k:x*x+x,lambda x,k:F(1,x+k)) for k in (41,72)]
    if reverse:
        tasks.reverse()
    xs = (-3,-1,1,3,7,9,13) if suite=="recip" else (-5,0,2,5,8,11,14)
    setup = clock()-start
    records = []
    for i,fn in enumerate(tasks):
        rows = c._samples_1d(fn) if stream else c._samples_1d(fn,xs=xs)
        if mode == "frozen":
            lr.org_store = OrgStrategyStore.from_dict(json.loads(org))
        t = clock()
        off = frozenset(set(pi.by_arity[1])-set(c._goal_select(pi,rows[:5]))) if gated else frozenset()
        w = c.Work(400,100000)
        sc = c.UnifiedScheduler(g.lib,g.domains,recent_reserve=0,diversity_activation=True,
            residual_join=True,memoize_calls=True,goal_directed_complement=bool(pi.by_arity[1]) and mode!="no_complement",
            property_index=pi,posting_index=bp if use else None,direct_probe=use and mode!="no_direct",
            req_driven_retrieval=use and mode not in ("no_requests","broad_direct"),
            dedupe_inverse=use and mode not in ("no_dedupe","broad_direct"),org_store=lr.org_store)
        expr,m = sc.solve(rows[:5],("x",),work=w,deactivated=off,resumable_activation=gated)
        v = c.Work(400,100000)
        ok = expr is not None and all(c.eval_math_expr(expr,e,g.lib,_on_op=v.operation)==y for e,y in rows[5:])
        if lr.org_store:
            lr.org_store.commit_observation(m.activation_stats.get("pending_org_observation"),verified=ok,ops_spent=w.spent())
        tid = None
        if stream and ok:
            tid = lr.promote(f"s{i//4}_{i%4}",expr,("x",),rows[5:])
            if tid and tid not in pi.by_arity[1]:
                pi.add_token(tid,g.lib.tokens[tid],g.lib,"number")
                bp.add_token(tid,g.lib.tokens[tid],g.lib,"number")
        records.append(dict(ok=ok,tid=tid,ops=w.spent(),evals=w.evaluated,verify=v.spent(),
                            calls=w.calls,ns=clock()-t,expr=expr.pretty() if expr else None))
    elapsed = clock()-start
    raw = lr.serialize()
    restored = c.ConsolidatingLearner.restore(raw,incremental=True)
    retained = sum(all(c.eval_math_expr(c.E("CALL",(r["tid"],X)),{"x":F(x)},restored.graph.lib)==fn(x)
                       for x in (10,13,17)) for fn,r in zip(tasks,records) if r["tid"])
    return dict(setup=setup,ns=elapsed,through_restore_ns=clock()-start,bytes=len(raw.encode()),
                retained=retained,posting_ops=bp.build_ops,records=records)


def main():
    master,meta = c.build_master_intelligence()
    org = json.dumps(master.org_store.to_dict())
    assert master.org_store.strategies
    out = dict(integrity=integrity(),org=json.loads(org),runs={})
    rng = Random(53)
    for suite in ("stream","recip","shift"):
        out["runs"][suite] = {}
        for trial in range(5):
            for mode in rng.sample(MODES,len(MODES)):
                gc.collect()
                if trial == 4:
                    tracemalloc.start()
                r = run(mode,suite,org)
                if trial == 4:
                    r["peak_python_bytes"] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                out["runs"][suite].setdefault(mode,[]).append(r)
    out["paired"] = {}
    for label,suite,aligned,reverse in [("aligned","shift",True,False),("reverse","recip",False,True)]:
        out["paired"][label] = {m:run(m,suite,org,aligned=aligned,reverse=reverse)
                                for m in ("full","no_org","broad","frozen")}
    return out


if __name__ == "__main__":
    print(json.dumps(main(),separators=(",",":")))
