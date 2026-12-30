import gzip,json,random,statistics as st
from collections import Counter,defaultdict
D=defaultdict(dict)
for line in gzip.open('raw.jsonl.gz'):
    r=json.loads(line)
    D[r['arm']][r['seed']]=r
def cost(r):
    return r['ns']/1e6+sum(len(x['evidence']) for x in r['rows'])
for a,data in D.items():
    rows=list(data.values())
    print(a,Counter(x['status'] for r in rows for x in r['rows'][:-1]),
          Counter(r['rows'][-1]['status'] for r in rows),
          *[round(st.median(v),3) for v in [[r['ns']/1e6 for r in rows],
          [sum(len(x['evidence']) for x in r['rows']) for r in rows],list(map(cost,rows))]])
    print('stages',*[round(st.median(r['rows'][i]['ns']/1e6+len(r['rows'][i]['evidence']) for r in rows),3) for i in range(4)])
    if a in ('greedy','priced','no_policy'):
        s=[1-cost(D['full'][k])/cost(r) for k,r in data.items()]
        rng=random.Random(89)
        b=sorted(st.median(rng.choices(s,k=len(s))) for _ in range(5000))
        print('paired',st.median(s),b[125],b[4874])
for i in range(11):
    print(i,Counter(r['rows'][i]['status'] for r in D['full'].values()))
