"""Exploratory static index for positive reachability, all source IDs retained."""
from run import *
from statistics import median
from collections import defaultdict

def test(s,n):
    g,c,goal,ids,plan=make(s,16,n)
    start=cpu()
    produced={r.consequence_primitive for r in g.rules.values() if r.status==TruthStatus.TRUE}
    index=defaultdict(lambda:defaultdict(list))
    for u,r in g.rules.items():
        if r.status==TruthStatus.TRUE:
            pre=frozenset(r.required_primitives)
            index[r.consequence_primitive,pre-produced][pre].append(u)
    build=cpu()-start
    records=[]
    for ctx in [{c},set()]:
        start=cpu()
        known=g.concepts['q'].primitive_ids|ctx
        keys=[frozenset()]
        for p in known-produced:
            keys += [k|{p} for k in keys]
        seen=set()
        pending=[goal]
        candidates=[]
        while pending:
            x=pending.pop()
            if x in seen or x in known:
                continue
            seen.add(x)
            for k in keys:
                for pre,aliases in index.get((x,k),{}).items():
                    candidates.append(aliases[0])
                    pending.extend(pre)
        selection=cpu()-start
        row=solve(g,ctx,goal,candidates,plan,'indexed')
        assert verify(g,ctx,goal,row,bool(ctx))
        records.append([selection,row['cpu'],selection+row['cpu'],len(candidates)])
    return [n,s,build,len(index),records]
data=[]
for n in sizes:
    group=[test(s,max(16,n)) for s in json.loads((here/'seeds.json').read_text())]
    data.extend(group)
    print(n,median(x[2] for x in group),[median(x[4][0][i] for x in group) for i in range(4)])
(here/'grouped.json').write_text(json.dumps(data))
