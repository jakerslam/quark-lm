"""Experimental proposal source. Retain Cycle 82 scoring, proving and promotion."""
from collections import Counter
from economy import projection
from transfer import *


def run(label,l,gs):
    warm(l,gs)
    start=ms()
    known={canon(t.template) for t in l.graph.lib.tokens.values()}
    # This control is limited to SUBSET(R, rhs) premises.
    counts=Counter()
    for p,choices in projection(l,'').items():
        if p.op=='SUBSET' and p.args[0]==R:
            counts.update(choices-known)
    candidates=sorted([g for g,n in counts.items() if n>=2],key=lambda e:e.pretty())
    panel=random.Random(8310).sample(gs,64)
    a=b._autonomous_select_and_verify(l,candidates,panel,promote_winner=True)
    a['cpu']=ms()-start
    print(json.dumps(dict(label=label,result=a)),flush=True)


if __name__=='__main__':
    for kind in ['++','+-','-+','--','+++']:
        l,d,gs=setup(kind,8211)
        run(kind,l,gs)
    l,d,gs,_=b._setup_acquired_15(b._all_3node_graphs())
    run('original',l,gs)
