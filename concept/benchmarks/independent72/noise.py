"""Distinct unary competitors with the same variable, consequence, status and scope."""
from .ladder import *
from statistics import median


def family():
    rng = Random(7293)
    graphs = c._all_3node_graphs()+[draw(rng,n) for n in [4,5,6] for _ in range(400)]
    pool = {}
    for k in range(2,6):
        for w in product("ab",repeat=k):
            m = sum(1<<i for i,(_,es) in enumerate(graphs) if matches(w,es))
            if m.bit_count()<len(graphs):
                pool.setdefault(m,atom(w))
    keys = sorted(pool,key=lambda x:pool[x].pretty(),reverse=True)
    # A common anchor and a two-term helper. The third term extends the helper.
    for i,j,k in combinations(range(12),3):
        a,b,d = keys[i],keys[j],keys[k]
        target = a&b&d
        if any(x==target for x in (a&b,b&d,a&d)):
            continue
        noise = {}
        for rest in combinations(keys,3):
            m = reduce(and_,rest,a)
            if a not in rest and target & ~m and m!=a and m!=a&b:
                noise.setdefault(m,rest)
        if len(noise)>=1024:
            parts = list(noise.values())
            rng.shuffle(parts)
            return (rule([pool[a]]),rule([pool[a],pool[b]]),
                    rule([pool[a],pool[b],pool[d]]),
                    [rule([pool[a],*(pool[x] for x in t)]) for t in parts[:1024]])
    raise RuntimeError("insufficient distinct competitors")


def add(lr,key,p,g):
    lr.graph.lib.register(c.CognitiveToken(key,p,("R",),"generated stress fixture",
                                           epistemic_status="validated",validation_count=1))
    lr.graph.domains[key]="relation"
    lr.dep_ledger.register(key,"valid")
    if g:
        proof = projection(p,g)
        assert lr.dep_ledger.record_proof_cert(key,g,proof,r.verify_proof)


def timed(fn):
    start = now()
    result = fn()
    return (now()-start)/1e6,result


def probe(lr,target,goal,mode):
    start = now()
    add(lr,"new",target,None)
    counts = Counter()
    original = r.derive_implication_proof
    def count(p,g):
        pf = original(p,g)
        counts["calls"] += 1
        counts["failures"] += int(not pf)
        return pf
    with patch.object(r,"derive_implication_proof",count):
        z = lr.resolve(dict(mode="discover_prerequisites",candidate_goals=[goal],
                           max_proof_attempts=1,use_retained_composition=mode!="direct"))
    ms = (now()-start)/1e6
    assert z["verified_certs"]==1 and z["proof_attempts"]==1
    return dict(ms=ms,helper=z["composition_links"],outer=z["proof_attempts"],**counts)


def main():
    start = now()
    goal,helper,target,noise = family()
    print(json.dumps(dict(goal=goal.pretty(),helper=helper.pretty(),target=target.pretty(),
                          fixture_ms=(now()-start)/1e6)),flush=True)
    for n in (8,32,128,512,1024):
        start = now()
        lr = c.ConsolidatingLearner(incremental=True)
        lr.resolve({})
        for i,p in enumerate(noise[:n]):
            add(lr,str(i),p,goal)
        add(lr,"help",helper,goal)
        build = (now()-start)/1e6
        serialize,raw = timed(lr.serialize)
        restore,lr = timed(lambda:c.ConsolidatingLearner.restore(raw))
        assert len(lr.dep_ledger.proof_certs)==n+1
        queries = []
        for e in ({(0,1)},set(),{(0,0),(0,1),(1,0)}):
            nodes = set(range(5))
            request = dict(target_var="R",nodes=nodes,target_edges=e,env={},goal=goal)
            first,out = timed(lambda:lr.resolve(request))
            truth = sorted(tid for tid,t in lr.graph.lib.tokens.items()
                           if r.eval_rel_expr(t.template,{"R":e},nodes))
            assert truth==out["applicable"]==out["relevant"]
            times = [timed(lambda:lr.resolve(request))[0] for _ in range(7)]
            queries.append(dict(first=first,warm=median(times),hits=len(truth),
                                excluded=out["semantic_excluded_count"]))
        probes = {}
        if n<=128:
            for mode in ("direct","first","last"):
                fork = c.ConsolidatingLearner.restore(raw)
                if mode=="first":
                    fork.dep_ledger.proof_certs.reverse()
                probes[mode] = probe(fork,target,goal,mode)
        print(json.dumps(dict(n=n,build=build,serialize=serialize,restore=restore,
                              bytes=len(raw),queries=queries,probes=probes)),flush=True)


if __name__=="__main__":
    main()
