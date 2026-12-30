"""Different scalar implementation and paired service accounting."""
import gzip,json,random
from collections import defaultdict
from statistics import median
from run import HERE,fixture,PRIMS,CAP

D=defaultdict(dict)
fixtures={}
count=0
for line in gzip.open(HERE/'raw.gz','rt'):
    r=json.loads(line)
    key=r['seed'],r['n']
    if key not in fixtures:
        fixtures[key]=fixture(*key)
    programs,tasks=fixtures[key]
    for row,(xs,y,full,witness) in zip(r['rows'],tasks):
        assert tuple(row['x'])==xs and tuple(row['y'])==y
        assert row['work']<=CAP
        if row['found']:
            assert 1<=len(row['found'])<=3
            pred=[]
            for x in range(16):
                for element in row['found']:
                    for op in programs[element]:
                        x=PRIMS[op](x)
                pred.append(x)
            assert tuple(pred[x] for x in xs)==y
            assert row['full_match']==(tuple(pred)==full)
        count+=1
    D[key][r['arm']]=r
print('verified rows',count)
def cost(r,p,h=8):
    return (r['setup']+r['serialize']+sum(t['cpu']+p*1e6*t['work'] for t in r['rows'][:h]))/1e6
for n in sorted({n for _,n in D}):
    G=[v for (_,size),v in D.items() if size==n]
    for arm in sorted(G[0]):
        R=[g[arm] for g in G]
        print(n,arm,'coverage',sum(bool(t['found']) for r in R for t in r['rows']),
              'full',sum(t.get('full_match',False) for r in R for t in r['rows']),
              'work first/last',*[median(sum(t['work'] for t in r['rows'][i:i+4]) for r in R) for i in (0,4)],
              'pairs',median(sum(t['pairs'] for t in r['rows'])/8 for r in R),
              'cost',*[round(median(cost(r,p) for r in R),3) for p in (0,.001,.01)],
              'bytes',median(r['bytes'] for r in R))
    for other in ('scan','raw'):
        equal=[g for g in G if all(bool(x['found'])==bool(y['found'])
                                  for x,y in zip(g['hybrid']['rows'],g[other]['rows']))]
        if not equal:continue
        v=[1-cost(g['hybrid'],.001)/cost(g[other],.001) for g in equal]
        r=random.Random(102)
        bootstrap=sorted(median(r.choices(v,k=len(v))) for _ in range(5000))
        print(n,'matched paired savings vs',other,len(equal),median(v),bootstrap[125],bootstrap[4874])
