"""Exploratory subtraction on learned wrappers and adaptive construction."""
from run import *
from statistics import median

def study(seed,n):
    programs,wrappers,queries=fixture(seed,n)
    evidence=list(map(eval_seq,wrappers))
    g=Graph()
    roots=[g.encode(p) for p in programs]
    for mode in ('raw_tables','acquired','reacquire','lazy_raw'):
        tick=clock()
        postings=create(g,roots) if mode!='lazy_raw' else [None]*16
        boundaries={}
        counts=[]
        for scope,x,y in queries:
            if mode=='reacquire' or scope not in boundaries:
                pair=evidence[2*scope:2*scope+2]
                if mode in ('acquired','reacquire'):
                    objects=[g.encode(learn(obs)[0]) for obs in pair]
                    pair=[[g.execute(node,v) for v in DOMAIN] for node in objects]
                left,right=pair
                boundaries[scope]=left,preimages(right)
            left,right=boundaries[scope]
            if mode=='lazy_raw':
                # Demand-driven, exact coordinate postings deriving only used views.
                for u in {left[v] for v in x}:
                    if postings[u] is None:
                        postings[u]=[set() for _ in DOMAIN]
                        for j,root in enumerate(roots):
                            postings[u][g.execute(root,u)].add(j)
            found,_,_=joint(postings,left,right,x,y)
            assert all(observe(wrappers[2*scope],programs[i],wrappers[2*scope+1],x)==y for i in found)
            counts.append(found)
        blob=pickle.dumps((postings,boundaries))
        elapsed=clock()-tick
        if mode=='raw_tables':
            reference=counts
        assert reference==counts
        yield dict(seed=seed,n=n,mode=mode,cpu=elapsed,index_bytes=len(blob),
                   coordinates=sum(p is not None for p in postings))

for seed in json.loads((HERE/'seeds.json').read_text())[:8]:
    for r in study(seed,1000):print(json.dumps(r))
