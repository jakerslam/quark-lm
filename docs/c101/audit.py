"""Separate all-solution reference and statistic calculation."""
import json,gzip,random
from statistics import median
from collections import defaultdict
from run import HERE,fixture,PRIMS

def table(p):
    # Independent of Graph, eval_seq, learned wrappers and query index.
    result=list(range(16))
    for op in p:
        result=list(map(PRIMS[op],result))
    return result

def reference(seed,n):
    programs,wrappers,queries=fixture(seed,n)
    M=list(map(table,programs))
    W=list(map(table,wrappers))
    result=[]
    for scope,x,y in queries:
        left,right=W[2*scope:2*scope+2]
        u,v,w=(left[i] for i in x)
        a,b,c=y
        result.append([i for i,p in enumerate(M) if right[p[u]]==a and right[p[v]]==b and right[p[w]]==c])
    return result

D=defaultdict(dict)
with gzip.open(HERE/'raw.gz','rt') as stream:
    for line in stream:
        row=json.loads(line)
        D[row['n'],row['seed']][row['arm']]=row
queries=0
for (n,seed),arms in D.items():
    expected=reference(seed,n)
    for arm,r in arms.items():
        assert [e['found'] for e in r['rows']]==expected
        if arm=='join':assert all(e['checks']==len(e['found']) for e in r['rows'])
        queries+=32
print('all-solution verified queries',queries)
def cost(r,price,horizon=32):
    return (r['setup']+sum(e['cpu']+price*1e6*e['checks'] for e in r['rows'][:horizon])+r['final_serial'])/1e6

for n in sorted({n for n,_ in D}):
    groups=[v for (size,_),v in D.items() if size==n]
    for arm in groups[0]:
        runs=[v[arm] for v in groups]
        print(n,arm,'median lifecycle',*[round(median(cost(r,p) for r in runs),3) for p in [0,.01,.1]],
              'setup',round(median(r['setup'] for r in runs)/1e6,3),
              'prep',round(median(sum(e['prep'] for e in r['rows']) for r in runs)/1e6,3),
              'query',round(median(sum(e['cpu']-e['prep'] for e in r['rows']) for r in runs)/32/1e3,3),
              'reads',round(median(sum(e['reads'] for e in r['rows'])/32 for r in runs),3),
              'checks',round(median(sum(e['checks'] for e in r['rows'])/32 for r in runs),3),
              'bytes',median(r['final_bytes'] for r in runs))
    pairs=[(v['scan'],v['join']) for v in groups]
    print(n,'first amortization by CPU vs scan',
          [next((h for h in range(1,33) if cost(b,0,h)<cost(a,0,h)),None) for a,b in pairs])
    for price in (0,.01):
        d=[1-cost(b,price)/cost(a,price) for a,b in pairs]
        rng=random.Random(101)
        stat=sorted(median(rng.choices(d,k=len(d))) for _ in range(5000))
        print(n,'paired vs scan',price,median(d),stat[125],stat[4874])
