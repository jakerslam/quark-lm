"""Post-panel fairness controls, distinct from frozen measurements."""
import json,random,time
from run import HERE,fixture,scalar,solve

def forward_scan(T,x,y,cap):
    # Same outer scheduling as the goal join. No lookup. Every suffix tested.
    n=len(T)
    work=0
    for a,A in enumerate(T):
        v=tuple(A[t] for t in x)
        for b,B in enumerate(T):
            work+=1
            if tuple(B[t] for t in v)==y:return (a,b),work
            if work==cap:return None,work
        work+=1
        if v==y:return (a,),work
        if work==cap:return None,work
        for p,P in enumerate(T):
            z=tuple(P[t] for t in v)
            for b,B in enumerate(T):
                work+=1
                if tuple(B[t] for t in z)==y:return (a,p,b),work
                if work==cap:return None,work
    return None,work

for seed in json.loads((HERE/'seeds.json').read_text()):
    for n in (16,64,256):
        library,tasks=fixture(seed,n)
        start=time.process_time_ns()
        maps=[bytes(scalar(p,x) for x in range(16)) for p in library]
        setup=time.process_time_ns()-start
        previous=None
        for step,(xs,y,full,w) in enumerate(tasks):
            for arm in ('raw_hybrid','interleaved_scan'):
                start=time.process_time_ns()
                if arm=='raw_hybrid':
                    r=solve(maps,xs,y,'hybrid',[],previous,random.Random(seed))
                    words,work=r['found'],r['work']
                    if words:previous=words
                else:
                    words,work=forward_scan(maps,xs,y,20000)
                cpu=time.process_time_ns()-start
                if words:
                    seq=tuple(op for i in words for op in library[i])
                    assert tuple(scalar(seq,x) for x in xs)==y
                print(json.dumps([seed,n,step,arm,words,work,cpu,setup]))
