"""Deterministic typed transitions. A failed probe is scoped to a version."""
import random,json,pickle,time,tracemalloc
from collections import Counter
clock=time.process_time_ns
P=257

def episode(seed,mode,k,depth):
    rng=random.Random(seed)
    policy=random.Random(seed+700)
    law={(j,c):rng.randrange(k) for j in range(depth) for c in range(2)}
    hints={}
    rejected=set()
    scores=Counter()
    pairs=Counter()
    chunks={}
    stream=[]
    for t in range(80):
        c=rng.randrange(2)
        x=rng.randrange(P)
        start=x
        tick=clock()
        wall=time.perf_counter_ns()
        if t==48:
            law[0,0]=(law[0,0]+1)%k
            rejected.clear()
            chunks.clear()
            pairs.clear()
        j=events=probes=failed=macros=ops=0
        trace=[]
        while j<depth:
            key=j,c
            if key in chunks:
                a,b,r,s=chunks[key]
                x=(a*x+b)%P
                trace.extend((r,s))
                j+=2
                events+=1
                macros+=1
                ops+=1
                continue
            if mode in ('sparse','both','replay'):
                hint=hints.get(key)
                order=range(k) if hint is None else [hint]+[i for i in range(k) if i!=hint]
            elif mode=='weight':
                order=sorted(range(k),key=lambda i:-scores[key,i])
            elif mode=='sample':
                order=sorted(range(k),key=lambda i:policy.expovariate(1+scores[key,i]))
            else:
                order=range(k)
            for r in order:
                if (key,r) in rejected: continue
                probes+=1
                events+=1
                if r==law[key]: break
                failed+=1
                if mode in ('exclude','both'): rejected.add((key,r))
            else:
                raise AssertionError('exhausted')
            x=((r+1)*x+j+1)%P
            trace.append(r)
            ops+=1
            j+=1
        v=clock()
        expected=start
        for i,r in enumerate(trace):
            assert r==law[i,c]
            expected=(expected+expected*r+i+1)%P
        assert expected==x
        update=clock()
        for i,r in enumerate(trace):
            key=i,c
            if mode in ('sparse','both','replay'): hints[key]=r
            if mode in ('weight','sample'): scores[key,r]+=1
            if mode in ('chunk','both','replay') and i+1<depth:
                s=trace[i+1]
                pairs[key,r,s]+=1
                if pairs[key,r,s]==2 and mode!='replay':
                    a=(r+1)*(s+1)%P
                    b=((i+1)*(s+1)+i+2)%P
                    assert all((a*z+b)%P==(((r+1)*z+i+1)*(s+1)+i+2)%P for z in range(P))
                    chunks[key]=a,b,r,s
        size=len(pickle.dumps((hints,rejected,scores,pairs,chunks)))
        end=clock()
        stream.append([t,c,start,x,events,probes,failed,ops,macros,v-tick,update-v,end-update,end-tick,
                       time.perf_counter_ns()-wall,size,trace])
    return stream

if __name__=='__main__':
    with open('flow.jsonl','w') as out:
        for k,d in [(8,4),(8,16),(64,16),(64,32)]:
            for seed in range(8):
                for mode in ('scan','sparse','weight','sample','exclude','chunk','replay','both'):
                    rows=episode(seed,mode,k,d)
                    print(json.dumps([k,d,seed,mode,rows]),file=out)
    tracemalloc.start()
    episode(0,'both',64,32)
    print(tracemalloc.get_traced_memory())
