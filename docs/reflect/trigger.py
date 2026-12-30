"""Same held-out libraries. Diagnose production initiation and proposal selection."""
import sys
from run import *
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.tokens.constructive_reasoner import ConsolidatingLearner

for seed in range(851,856):
    ps=[p for n in (3,4,5) for p in make(8,n,seed+n)]
    g=choose(ps)
    gs=[(set(range(9)),{(i,j) for i,v in enumerate(rows) for j in range(9) if v>>j&1})
        for rows in list(graphs(seed))[:16]]
    for arm in ('default','enabled','supplied'):
        l=ConsolidatingLearner(incremental=True)
        l.resolve({})
        for i,p in enumerate(ps):
            _add_rel(l,str(i),p)
        start=clock()
        triggers=[]
        seen=[]
        for i,(ns,es) in enumerate(gs,1):
            seen.append((ns,es))
            q=dict(mode='select_applicable',target_edges=es,env={'R':es},target_var='R',nodes=ns)
            if arm!='default':
                q.update(auto_discover_on_cost=True,include_rel_lhs=True,
                         promote_discovered_goals=True,observed_graphs=seen)
            if arm=='supplied':
                q['auto_discover_on_cost']=False
            res=l.resolve(q)
            if res.get('auto_discovery_triggered'):
                triggers.append(i)
            if i==7 and arm=='supplied':
                limits={} if '--defaults' in sys.argv else dict(
                    max_goals=16,max_proof_attempts=24,max_internal_prover_calls=24)
                l.resolve(dict(mode='discover_prerequisites',candidate_goals=[g],
                               counterexample_graphs=seen,promote_discovered_goals=True,**limits))
        print(json.dumps(dict(seed=seed,arm=arm,triggers=triggers,cpu=clock()-start,
            certs=len(l.dep_ledger.proof_certs),target=sum(r.decode(c['goal'])==g for c in l.dep_ledger.proof_certs),
            promoted=any(t.template==g for t in l.graph.lib.tokens.values()))),flush=True)
