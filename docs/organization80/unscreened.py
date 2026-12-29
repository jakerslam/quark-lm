"""Warm control with matching tokens, compound masks, ordering and queries."""
from experiment import *
from experiment import _make_learner, _add_rel

cases=diverse(10000)
queries=probes(cases)
l=_make_learner()
last=0
for n in [100,1000,10000]:
    for i in range(last,n):
        _add_rel(l,f'tok:z:{i:06}',pair(*cases[i]))
    last=n
    out={}
    for name,q in queries.items():
        req0=dict(q,use_implication_pruning=False,use_prereq_screening=False)
        if name=='dense':
            l.resolve(req0)
        times=[]
        for _ in range(3):
            start=ms()
            a=l.resolve(req0)
            times.append(ms()-start)
            assert a['org_cache_hit']
        out[name]=dict(ms=times,answer=a['combined_expr'],evaluated=a['atoms_evaluated_on_pos'])
        print(n,name,median(times),file=sys.stderr)
    print(json.dumps(dict(n=n,queries=out)),flush=True)
