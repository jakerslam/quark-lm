import json,gzip,random
from statistics import median as m
D={(s,k,b,a):r for s,k,b,a,r in map(json.loads,gzip.open('raw.gz'))}
seeds=json.load(open('seeds.json'))
def priced(x):return x[7]/1000+x[4]
for k in [16,128]:
 for a in sorted({key[-1] for key in D}):
    r=[D[s,k,0,a] for s in seeds]
    print(k,a,'phase evals',*[round(m(sum(x[4] for x in z[p*32:p*32+32])/32 for z in r),1) for p in range(5)],
          'transfer inspections',m(sum(x[3]+x[4] for x in z[32:64])/32 for z in r),
          'priced ms',round(m(sum(map(priced,z))/1000 for z in r),3),
          'bounded optimal',sum(x[5]==x[6] for s in seeds for x in D[s,k,4,a]))
 for rival in ['neutral','mtf','mean','cache']:
    savings=[1-sum(map(priced,D[s,k,0,'context']))/sum(map(priced,D[s,k,0,rival])) for s in seeds]
    rng=random.Random(93)
    boot=sorted(m(rng.choices(savings,k=8)) for _ in range(5000))
    print('paired',k,rival,m(savings),boot[125],boot[4874])
