"""End-to-end repeated workload, including discovery, maintenance and restore."""
from transfer import *


def relax(t):
    if t.op=='INTER':
        yield from t.args
    if t.op in ('INTER','COMP','CONV'):
        for i,a in enumerate(t.args):
            for x in relax(a):
                yield E(t.op,t.args[:i]+(x,)+t.args[i+1:])


def projection(l,scope):
    # Conventional single-conjunct deletion under monotone operators.
    return {t.template:{atom(x) for x in relax(t.template.args[1])}
            for tid,t in l.graph.lib.tokens.items() if t.template.op=='SUBSET' and t.template.args[0]==R and l.graph.lib.authorized(tid)
            and l.dep_ledger.scopes.get(tid,'')==scope}


def stream(goal,seed):
    # Sample symmetric positives with and without the common distinction.
    rng=random.Random(seed)
    ns=set(range(6))
    groups={True:[],False:[]}
    seen=set()
    while min(map(len,groups.values()))<384:
        p=rng.uniform(.1,.9)
        es=frozenset((x,y) for x in ns for y in ns if x<=y and rng.random()<p)
        if es in seen:
            continue
        seen.add(es)
        graph=(ns,set(es)|{(y,x) for x,y in es})
        groups[holds(goal,graph)].append(graph)
    neg=[g for g in b._panel(seed,6,1700) if not holds(atom(C),g)]
    for i in range(128):
        j=i//2*6
        yield dict(synthesize_conjunction=True,max_arity=2,use_witness_cache=False,
                   pos_graphs=groups[bool(i%2)][j:j+6],neg_graphs=neg[12*i:12*i+12])


def run(kind):
    seed=8241
    base,latent,graphs=setup(kind,seed)
    b._add_rel(base,'fixture:sym',atom(C))
    raw=base.serialize()
    queries=list(stream(latent,seed))
    results={}
    learners={}
    methods=['none','full','small','reuse','structural','ablated']
    for name in methods:
        l=clone(raw,graphs)
        a={}
        start=ms()
        if name in ('full','small','reuse','ablated'):
            a=invest(l,graphs,712 if name in ('full','ablated') else 64,seed,reuse=name=='reuse')
            if name=='ablated':
                assert not base.dep_ledger.proof_certs
                l.dep_ledger.proof_certs=[]
                l.dep_ledger._bump_rev()
        acquisition=ms()-start
        t=ms()
        state=l.serialize()
        l=Learner.restore(state)
        restart=ms()-t
        learners[name]=l
        results[name]=dict(invest_ms=acquisition,restart_ms=restart,bytes=len(state),info=a,
                           times=[],excluded=[],checks=[],atoms=[])
    rng=random.Random(seed)
    for i,q in enumerate(queries):
        rng.shuffle(methods)
        for name in methods:
            l=learners[name]
            start=ms()
            if name=='structural' and not i:
                with patch.object(r,'_extract_verified_implications',projection):
                    res=l.resolve(q)
            else:
                res=l.resolve(q)
            cost=ms()-start
            assert res['org_cache_hit']==bool(i)
            assert res['combined_expr']==atom(C).pretty(),(kind,name,res['combined_expr'])
            row=results[name]
            row['times'].append(cost)
            row['excluded'].append(res['atoms_excluded_by_prereq'])
            row['checks'].append(res['prereqs_evaluated'])
            row['atoms'].append(res['atoms_evaluated_on_pos'])
    for row in results.values():
        row['total']=row['invest_ms']+row['restart_ms']+sum(row['times'])
    print(json.dumps(dict(kind=kind,arms=results)),flush=True)


if __name__=='__main__':
    for kind in ('++','+-','-+','--'):
        run(kind)
