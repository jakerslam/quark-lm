import json,gzip,random
from statistics import median
from collections import defaultdict
from experiment import HERE,fixture
from substrate import PRIMS

def ref(program):
    result=[]
    for x in range(16):
        for op in program:x=PRIMS[op](x)
        result.append(x)
    return tuple(result)

D=defaultdict(list)
archives={}
with gzip.open(HERE/'raw.gz','rt') as stream:
    for line in stream:
        r=json.loads(line)
        key=r['seed'],r['n'],r['fixed']
        if key not in archives:
            programs,required,target=fixture(*key)
            features=[set(zip(p,p[1:])) for p in programs]
            observed=list(map(ref,programs))
            truth={i for i,v in enumerate(observed) if v==target and features[i]>=required}
            a,b=sorted(required)
            eligible={
                'hub':[i for i,F in enumerate(features) if a in F],
                'output':[i for i,v in enumerate(observed) if v[0]==target[0]],
                'forward':[i for i,F in enumerate(features) if F>=required],
                'joint':[i for i,F in enumerate(features) if F>=required and observed[i][0]==target[0]],
                'overlap':sorted((i for i,F in enumerate(features) if F&required),
                                 key=lambda i:(-len(features[i]&required),i)),
            }
            archives[key]=(eligible,truth)
        eligible,truth=archives[key]
        for mode,data in r['rows'].items():
            order=eligible[mode]
            expected=next(i for i in order if i in truth)
            assert data['hit']==expected
            assert data['trace']==order[:order.index(expected)+1]
            assert data['eligible']==len(order)
        D[r['n'],r['fixed'],r['layout']].append(r)
print('verified query-mode rows',sum(len(r['rows']) for group in D.values() for r in group))
for key,group in D.items():
    print(key, len(group),*[round(median(r[k] for r in group),2) for k in ('build','index','serial','edit','rebuild','bytes')])
    for mode in ('hub','overlap','output','forward','joint'):
        rows=[r['rows'][mode] for r in group]
        print(mode,*[round(median(v),2) for v in (
            [len(r['trace']) for r in rows],[r['examined'] for r in rows],[r['eligible'] for r in rows],
            [median(t[0] for t in r['times']) for r in rows],[median(t[1] for t in r['times']) for r in rows])])
def price(row):
    r=row['rows']['joint']
    return row['build']+row['index']+row['serial']+row['edit']+row['rebuild']+median(t[1] for t in r['times'])+10000*len(r['trace'])
graph=D[10000,False,'graph']
flat={r['seed']:r for r in D[10000,False,'flat']}
values=[1-price(r)/price(flat[r['seed']]) for r in graph]
rng=random.Random(100)
interval=sorted(median(rng.choices(values,k=len(values))) for _ in range(5000))
print('H savings',median(values),interval[125],interval[4874])
