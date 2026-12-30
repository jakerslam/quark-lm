"""Independent set-based neighborhood check and archived first-match proof check."""
import gzip,json
from pathlib import Path
HERE=Path(__file__).parent
from experiment import trial,catalog,Network
import random
import sys
sys.path.insert(0,str(HERE.parent/'c98'))
from substrate import PRIMS

def behavior(p):
    out=[]
    for v in range(16):
        for op in p:v=PRIMS[op](v)
        out.append(v)
    return out
D={}
count=0
for line in gzip.open(HERE/'raw.gz'):
    r=json.loads(line)
    D.setdefault(r['seed'],[]).append(r)
for seed,rows in D.items():
    R=random.Random(seed)
    programs=catalog(R,128,5)
    B=list(map(behavior,programs))
    queries=[]
    for t in range(32):
        a=R.randrange(128)
        pairs=set(zip(programs[a],programs[a][1:]))
        eligible=[i for i,p in enumerate(programs) if i!=a and pairs&set(zip(p,p[1:]))]
        b=R.choice(eligible) if t%2==0 and eligible else R.randrange(128)
        queries.append((a,b))
    baseline=rows[0]['traces']
    for r in rows:
        assert r['traces']==baseline
        for (a,b),trace in zip(queries,r['traces']):
            assert a not in trace and len(trace)==len(set(trace))
            if B[trace[-1]]!=B[b]:
                assert b==a and len(trace)==127
                assert all(B[i]!=B[b] for i in trace)
            else:
                assert all(B[i]!=B[b] for i in trace[:-1])
            count+=1
    net=Network(programs,'selective')
    old=net.neighbors(0)
    net.insert(999,(0,1,2,3,4))
    for i in (0,17,999):
        p=net.programs[i]
        want={j for j,q in net.programs.items() if j!=i and set(zip(p,p[1:]))&set(zip(q,q[1:]))}
        assert set(net.neighbors(i))==want
    net.remove(999)
    assert net.neighbors(0)==old
print(json.dumps(dict(seeds=len(D),query_traces=count,mutation_parity=True)))
