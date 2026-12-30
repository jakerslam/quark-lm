"""Exploratory proof counterexamples and revision controls."""
from run import *

def probe():
    # Restrict the output to its low bits using a C94 Boolean mask.
    # Scoped to this separate control, not added to the core primitive inventory.
    mids=[(i,j) for i in range(8) for j in range(8)]
    g=Graph()
    roots=[g.encode(p) for p in mids]
    cache=create(g,roots)
    a=(0,4)
    left=[scalar(a,x) for x in DOMAIN]
    coords=(0,2,7)
    old=(1,3)
    new=(7,5)
    counts={}
    for title,suffix in [('old',old),('new',new)]:
        right=[scalar(suffix,x)&3 for x in DOMAIN]
        cost=0
        stale_misses=0
        unsafe_misses=0
        empty=0
        for program in mids:
            target=tuple(right[scalar(program,left[x])] for x in coords)
            want=[i for i,p in enumerate(mids)
                  if tuple(scalar(suffix,scalar(p,scalar(a,x)))&3 for x in coords)==target]
            cand,reads,_=joint(cache,left,preimages(right),coords,target)
            assert want==cand
            unique=[v[:1] for v in preimages(right)]
            bad,_,_=joint(cache,left,unique,coords,target)
            unsafe_misses+=len(set(want)-set(bad))
            empty+=not bad
            cost+=reads
            if title=='new':
                stale,_,_=joint(cache,left,preimages([scalar(old,x)&3 for x in DOMAIN]),coords,target)
                stale_misses+=len(set(want)-set(stale))
        assert joint(cache,left,preimages(right),coords,(15,15,15))[0]==[]
        counts[title]=dict(tasks=len(mids),reads=cost,single_predecessor_false_exclusions=unsafe_misses,
                           single_predecessor_empty=empty,stale_false_exclusions=stale_misses)
    # Misleading empirical invariant. A single observation fits both maps.
    p=(2,2)
    q=(4,4)
    equal=[x for x in DOMAIN if scalar(p,x)==scalar(q,x)]
    # Find a stronger incidental agreement by exhaustive search without assuming it exists.
    best=max(((sum(a==b for a,b in zip(eval_seq(p),eval_seq(q))),p,q)
              for p in mids for q in mids if eval_seq(p)!=eval_seq(q)))
    counts['empirical']=dict(agreement=best[0],left=best[1],right=best[2],
                             counterexamples=[x for x in DOMAIN if scalar(best[1],x)!=scalar(best[2],x)])
    return counts

if __name__=='__main__':print(json.dumps(probe(),indent=2))
