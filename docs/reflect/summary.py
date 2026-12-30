import json
from statistics import median

rows=list(map(json.loads,open('results.jsonl')))
assert len(rows)==30
for arm in ('dag','macro','native','empty','reflect','table'):
    aa=[x for x in rows if x['arm']==arm]
    print(arm,'total links, attempts, rejects',*(sum(x[k] for x in aa) for k in ('coverage','attempts','rejects')),
          'median fit, build, subsequent acquisition, totals 16/128/512',
          *(round(median(x[k] for x in aa),2) for k in ('fit','build')),
          round(median(x['build']-x['fit'] for x in aa),2),
          *(round(median(x['elapsed'][str(n)] for x in aa),2) for n in (16,128,512)))
for seed in range(851,856):
    a={x['arm']:x for x in rows if x['seed']==seed}
    assert len(a)==6
    print(seed,[(k,x['attempts'],round(x['elapsed']['512'],1)) for k,x in a.items()])
print('trigger')
for row in map(json.loads,open('equal.jsonl')):
    print(row['arm'],row['triggers'],row['target'],row['certs'],row['promoted'])
