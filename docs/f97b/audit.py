import json,random,statistics as st
from collections import defaultdict
from navigation import build
m=st.median
D=defaultdict(list)
for line in open('navigation.jsonl'):
    r=json.loads(line)
    D[r['mode']].append(r)
for seed in range(8):
    assert list(build('matched',seed).degree())==list(build('learned',seed).degree())
for name,rows in D.items():
    print(name,*[round(m(r[key] for r in rows),3) for key in ('hops','diam90','weighted','clustering','modularity','concentration','hub_loss')],
          *[round(st.mean(x[i] for r in rows for x in r['records']),3) for i in range(5)])
F=defaultdict(list)
for line in open('flow.jsonl'):
    k,d,s,mode,rows=json.loads(line)
    rng=random.Random(s)
    law=[[rng.randrange(k),rng.randrange(k)] for _ in range(d)]
    for t,c,x,y,events,probes,failed,ops,macros,*rest in rows:
        if t==48:law[0][0]=(law[0][0]+1)%k
        assert rest[-1]==[r[c] for r in law]
        for j,r in enumerate(law):
            x=(x*(1+r[c])+j+1)%257
        assert x==y and ops+macros==d and events==probes+macros
    F[k,d,mode].append(rows)
for key,streams in F.items():
    print(key,*[round(m(sum(t[i] for t in rows) for rows in streams)/scale,3)
                for i,scale in [(4,1),(6,1),(7,1),(9,1e6),(10,1e6),(11,1e6),(12,1e6)]],
          *[m(t[4] for rows in streams for t in rows[a:b]) for a,b in [(0,1),(32,48),(48,50),(64,80)]],
          m(rows[-1][14] for rows in streams))
