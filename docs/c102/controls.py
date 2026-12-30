"""Exploratory finite ambiguity, paid evidence and deduplication controls."""
import itertools,json,time
from run import HERE,fixture,scalar,solve,graph_view
import random

def controls(seed):
    library,tasks=fixture(seed,16)
    _,_,maps=graph_view(library)
    costs=[]
    for arr in [maps,list(dict.fromkeys(maps))]:
        tick=time.process_time_ns()
        for x,y,_,_ in tasks:
            row=solve(arr,x,y,'raw',[],None,random.Random(seed))
            assert row['found']
            costs.append([len(arr),row['work'],time.process_time_ns()-tick])
            tick=time.process_time_ns()
    programs={}
    for size in range(1,4):
        for words in itertools.product(range(16),repeat=size):
            table=tuple(scalar(tuple(op for i in words for op in library[i]),x) for x in range(16))
            programs.setdefault(table,words)
    first=[]
    for xs,y,truth,witness in tasks:
        survivor={p for p in programs if tuple(p[x] for x in xs)==y}
        assert truth in survivor
        before=len(survivor)
        paid=[]
        while len(survivor)>1:
            coordinate=max(range(16),key=lambda x:len({p[x] for p in survivor}))
            before_probe=len(survivor)
            survivor={p for p in survivor if p[coordinate]==truth[coordinate]}
            assert len(survivor)<before_probe
            paid.append([coordinate,before_probe,len(survivor)])
        first.append([before,paid])
    assert all(p[0]!=16 for p in programs)
    # Valid preimages for a noninjective readout: singleton inversion loses witnesses.
    image=[x&3 for x in range(16)]
    options={x for x,v in enumerate(image) if v==2}
    assert options=={2,6,10,14}
    return dict(seed=seed,distinct_behaviors=len(programs),ambiguity=first,dedup=costs,
                noninjective=sorted(options))

for seed in json.loads((HERE/'seeds.json').read_text()):
    print(json.dumps(controls(seed)))
