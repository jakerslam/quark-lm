"""Exploratory only. Test scope by restricting discovery to a closed forward cone."""
from study import fixture, tree, discover, certify, translate
from trial import oracle
import json
from collections import Counter
summary=Counter()
for j,seed in enumerate(json.load(open("seeds.json"))):
    if j%4!=2:continue
    graphs,_=fixture(seed,"partial",[32,128,512][(j//4)%3])
    for epoch,G in enumerate(graphs):
        root=next((i for i in range(len(G)) if not all(tree(G,i))),None)
        if root is None:continue
        domain=[i for i,v in enumerate(tree(G,root)) if v is not None]
        idx={v:i for i,v in enumerate(domain)}
        H=[tuple(idx[w] if w!=-1 else -1 for w in G[i]) for i in domain]
        _,maps,attempts=discover(H,"auto")
        rep,tr=certify(H,maps)
        summary[epoch,"closed"]+=1
        summary[epoch,"nontrivial"]+=bool(maps)
        pairs=[(i,j) for i in range(len(H)) for j in range(len(H))]
        expected=oracle(G,[(domain[x],domain[y]) for x,y in pairs])
        assert expected==oracle(H,[(rep[x],translate(tr,x,y)) for x,y in pairs])
        print(seed,epoch,len(G),len(H),len(maps),attempts,len(set(rep)),len(pairs))
        summary[epoch,"checked"]+=len(pairs)
print(summary)
