"""Exploratory indexing, positive exact fragment only."""
from run import *
from collections import defaultdict
from concept.operators.sets import ConceptualSetEngine
from statistics import median


def select(index,goal,known,filter_dead):
    pending=[goal]
    seen=set()
    selected=[]
    examined=0
    while pending:
        x=pending.pop()
        if x in seen or x in known:
            continue
        seen.add(x)
        for rule in index.get(x,()):
            examined+=1
            if filter_dead and any(p not in known and p not in index for p in rule.required_primitives):
                continue
            selected.append(rule.uid)
            pending.extend(rule.required_primitives)
    return selected,examined


def measure(seed,n):
    start=cpu()
    g,c,goal,ids,plan=make(seed,16,n)
    setup=cpu()-start
    start=cpu()
    index=defaultdict(list)
    for rule in g.rules.values():
        if rule.status==TruthStatus.TRUE:
            index[rule.consequence_primitive].append(rule)
    index_ns=cpu()-start
    records=[]
    for ctx in [{c},set()]:
        for prune in [True,False]:
            start=cpu()
            candidates,k=select(index,goal,g.concepts['q'].primitive_ids|ctx,prune)
            select_ns=cpu()-start
            row=solve(g,ctx,goal,candidates,plan,'indexed')
            assert verify(g,ctx,goal,row,bool(ctx))
            records.append(dict(prune=prune,positive=bool(ctx),select=select_ns,examined=k,
                                relevant=len(set(ids)&set(candidates)),active=len(candidates),
                                evaluate=row['cpu'],total=select_ns+row['cpu']))
    return dict(n=n,seed=seed,setup=setup,index=index_ns,records=records)


def objects(seed,n):
    r=random.Random(seed)
    g=ConceptRegistry()
    p=sorted(t.uid for t in g.primitives.all_primitives())
    r.shuffle(p)
    a,b,c=p[:3]
    start=cpu()
    for i in range(n):
        props=set(r.sample(p[3:],5))
        props.update(({a,b,c},{a,b},{b,c},{a,c},set())[0 if i==0 else 1+i%4])
        g.add_concept(ConceptEntry(str(i),'','1',SemanticClass.ENTITY,primitive_ids=props))
    setup=cpu()-start
    start=cpu()
    idx=defaultdict(set)
    for u,obj in g.concepts.items():
        for x in obj.primitive_ids:
            idx[x].add(u)
    build=cpu()-start
    eng=ConceptualSetEngine(g)
    start=cpu()
    hit=eng.intersection(a,b,c)
    scan=cpu()-start
    start=cpu()
    result=idx[a]&idx[b]&idx[c]
    query=cpu()-start
    assert result==hit=={'0'}
    return dict(n=n,seed=seed,setup=setup,build=build,scan=scan,query=query)


if __name__=='__main__':
    seeds=json.loads((here/'seeds.json').read_text())
    data=[]
    for n in sizes:
        for s in seeds:
            data.append([measure(s,max(n,16)),objects(s,n)])
        group=data[-len(seeds):]
        print(n,*[median(v)/1000 for v in [[x['index'] for x,y in group],
            *[[x['records'][i][key] for x,y in group] for i in [1,0] for key in ['select','total']],
            *[[y[key] for x,y in group] for key in ['scan','build','query']]]],
            group[0][0]['records'][0],flush=True)
    (here/'follow.json').write_text(json.dumps(data))
