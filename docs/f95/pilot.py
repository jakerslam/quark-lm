"""Exploratory online, verified first solution. No globally optimal claim."""
import json, random, pickle, time
from collections import Counter
from statistics import median
clock=time.process_time_ns

def trial(seed,n,k,mode):
    rng=random.Random(seed)
    start=clock()
    index={i:[i] for i in range(4,n+4)}
    for i in range(4):
        index[i]=list(range(k))
        rng.shuffle(index[i])
    setup=clock()-start
    # Exogenous environment with an unknown mapping per context and stage.
    correct=[[rng.randrange(k) for _ in range(4)] for _ in range(3)]
    last={}
    hits=Counter()
    joint={}
    rows=[]
    for t in range(96):
        x=rng.randrange(10000)
        if t==64:
            correct=[[((r+1)%k) for r in layer] for layer in correct]
        before=clock()
        value=x
        trace=[]
        tests=scans=0
        for stage in range(3):
            cue=value%4
            key=stage,cue
            choices=index[cue]
            if mode=='global':
                key=stage
            if mode=='prob':
                scans+=k
                choices=sorted(choices,key=lambda r:-hits[key,r])
            hint=last.get(key) if mode in ('last','global','joint') else None
            if mode=='joint' and trace:
                hint=joint.get((stage,trace[-1],cue),hint)
            if mode=='static':
                hint=last.get((stage,x%4))
            if mode=='reverse':
                choices=index[(cue+1)%4]
            for r in ([hint] if hint is not None else [])+choices:
                tests+=1
                if r==correct[stage][cue]:
                    value=2*value+r+stage
                    trace.append(r)
                    break
            scans+=len(choices) # list copy
            if mode=='single': break
        solved=len(trace)==3
        check=x
        for j,r in enumerate(trace):
            assert correct[j][check%4]==r
            check=check+check+j+r
        assert value==check
        mid=clock()
        if solved:
            v=x
            for j,r in enumerate(trace):
                key=j if mode=='global' else (j,v%4)
                if mode=='prob':
                    hits[key,r]+=1
                elif mode in ('last','joint','static','global'):
                    last[key]=r
                if mode=='joint' and j:
                    joint[j,trace[j-1],v%4]=r
                v=v+v+j+r
        size=len(pickle.dumps((last,hits,joint)))
        rows.append([tests,scans,solved,mid-before,clock()-mid,size,len(joint),trace,x])
    return [setup,len(pickle.dumps(index)),rows]

if __name__=='__main__':
    with open('raw.jsonl','w') as out:
        for n,k in [(100,8),(10000,8),(10000,128)]:
            for mode in ('scan','single','reverse','global','static','last','prob','joint'):
                runs=[trial(s,n,k,mode) for s in range(8)]
                for s,r in enumerate(runs):
                    print(json.dumps([n,k,mode,s,r]),file=out)
                print(n,k,mode,*[round(median(sum(t[0] for t in rows[i:i+32])/32 for _,_,rows in runs),2) for i in (0,32,64)],
                      round(median((a+sum(x[3]+x[4] for x in rows))/1e6 for a,_,rows in runs),3),
                      median(rows[-1][5] for _,_,rows in runs))
