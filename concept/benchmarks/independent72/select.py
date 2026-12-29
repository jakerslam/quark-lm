"""Same-scope applicability, with and without the verified group."""
from .noise import family,add,timed,median
from .ladder import c,r,Random,draw,json


def run():
    goal,helper,_,noise = family()
    rng = Random(72951)
    for _ in range(10000):
        ns,e = draw(rng,6)
        if r.eval_rel_expr(goal,{"R":e},ns):
            k = sum(r.eval_rel_expr(t,{"R":e},ns) for t in noise[:32])
            if 6<=k<=26:
                break
    else:
        raise RuntimeError("no split witness")
    print(json.dumps(dict(split=sorted(e))),flush=True)
    for n in (8,32,128,512,1024):
        lr = c.ConsolidatingLearner(incremental=True)
        lr.resolve({})
        for i,p in enumerate(noise[:n]+[helper]):
            add(lr,str(i),p,goal)
        idx = r.get_cached_prereq_index(lr)
        assert len(idx["semantic_groups"])==1
        for label,edges in [("reject",{(0,1)}),("split",e),("pass",{(0,0),(0,1),(1,0)})]:
            req = dict(target_var="R",target_edges=edges,nodes=ns,env={})
            def query(arm):
                if arm=="shared":
                    memo = {}
                    return sorted(k for k,t in lr.graph.lib.tokens.items()
                        if lr.graph.lib.authorized(k) and r._eval_rel(t.template,{"R":edges},ns,memo,None))
                return lr.resolve(dict(req,use_guards=arm=="guard"))["applicable"]
            truth = sorted(k for k,t in lr.graph.lib.tokens.items()
                           if r.eval_rel_expr(t.template,{"R":edges},ns))
            modes = ["guard","off","shared"]
            times = {a:[] for a in modes}
            for j in range(3):
                for arm in modes[j:]+modes[:j]:
                    elapsed,got = timed(lambda:query(arm))
                    assert truth==got
                    times[arm].append(elapsed)
            print(json.dumps(dict(n=n,case=label,hits=len(truth),ms=times,
                                  median={a:median(v) for a,v in times.items()})),flush=True)


if __name__=="__main__":
    run()
