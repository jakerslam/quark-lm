from activation import build,reproduce
from domain import generate, interaction, library_for
from domain_oracle import oracle
from dataclasses import replace
from collections import defaultdict,Counter
import gzip,json,random,statistics,pickle,time

MODES=("eager","eager-warm","lazy","lifted","demand")
clock=time.process_time_ns

def cases():
    for seed in range(10600,10620):
        base=generate("resource",seed)
        yield "normal",seed,base
        yield "sparse",seed,replace(base,objects=base.objects+((5,5),)*40,
            edges=base.edges+tuple((100+i,8,9,6,1,1,0,None) for i in range(32)))
        dense=tuple((i,a,b,6,1,0,0,None) for i,(a,b) in enumerate((a,b) for a in range(6) for b in range(6) if a!=b))
        yield "dense",seed,replace(base,edges=dense,allowed=(0,),inspect=False)
        yield "unknown",seed,generate("unknown",seed)
        yield "coupled",seed,interaction(seed)
        yield "cold-small",seed,replace(base,edges=base.edges[:2],objects=base.objects[:1],allowed=(0,),inspect=False)

def run():
    start=clock()
    lib=library_for("resource")
    print("load and verify model CPU ms",(clock()-start)/1e6)
    with gzip.open("raw.gz","xt") as f:
        for name,seed,case in cases():
            truth=oracle(case)
            for mode in random.Random(seed).sample(MODES,len(MODES)):
                start=clock()
                model=library_for("resource") if mode=="eager" else lib
                loaded=clock()
                search,moves=build(case,model,mode)
                ready=clock()
                first=search.run(12)
                result=search.run(10000-search.expansions) if first[0]=="budget" else first
                done=clock()
                assert result[:2]==truth,(name,seed,mode,result,truth)
                if result[0]=="solved":
                    assert reproduce(search,case,model,result[2])==result[1]
                verified=clock()
                payload=pickle.dumps((search.problem,moves.edges,moves.cache,moves.calls,search.best,search.parent,search.queue))
                end=clock()
                print(json.dumps([name,seed,mode,result,dict(moves.counts),search.expansions,search.inspections,len(payload),[loaded-start,ready-loaded,done-ready,verified-done,end-verified]]),file=f)

def report():
    groups=defaultdict(list)
    for row in map(json.loads,gzip.open("raw.gz")):
        groups[row[0],row[2]].append(row)
    assert len(groups)==30 and all(len(r)==20 for r in groups.values())
    for (name,mode),r in sorted(groups.items()):
        print(name,mode,dict(Counter(x[3][0] for x in r)),*[round(statistics.mean(col),3) for col in zip(*[(x[4].get("candidate_bindings",0),x[4].get("constructed",0),x[4].get("expression_executions",0),x[5],x[7],*(n/1e6 for n in x[8]),sum(x[8])/1e6) for x in r])])

if __name__=="__main__":
    run()
    print("panel mode outcome binding attempts records executions expansions packet bytes load prepare search verify save total (ms)")
    report()
