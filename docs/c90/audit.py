import json,gzip,statistics as st,random
from collections import Counter,defaultdict
from trial import make,oracle,arms
D=defaultdict(dict)
m=st.median
def cost(r):
    return r['ns']/1e6+sum(len(t['evidence']) for t in r['rows'])
def task(t):
    return t['ns']/1e6+len(t['evidence'])
def plain(x):
    return json.loads(json.dumps(x))
for line in gzip.open('raw.gz'):
    r=json.loads(line)
    jobs,laws=make(r['seed'])
    assert len(r['rows'])==len(jobs)
    for t,j,law in zip(r['rows'],jobs,laws):
        f,k,alphabet,budget,init,ask,audit=j
        ev=t['evidence']
        assert len(init)<=len(ev)<=len(init)+1 and t['work']<=budget
        assert [x for x,y in ev[:len(init)]]==plain(init)
        for x,y in ev:
            assert all(0<=a<len(alphabet) if len(alphabet)>1 else a==2 for a in x)
            assert plain(ask(tuple(x)))==y
        live=[c for c in (k,0) if all(plain(oracle(f,c,tuple(x)))==y for x,y in ev)]
        assert t['live']==live,(f,k,law,ev,live,t['live'])
        if len(ev)>len(init):
            x=tuple(ev[-1][0])
            assert x not in init and oracle(f,k,x)!=oracle(f,0,x)
        if len(live)==1:
            assert t['valid'] and live==[law] and t['pred']==plain([ask(x) for x in audit])
        else:
            assert not t['valid'] and not t['pred']
    D[r['arm']][r['seed']]=r
for a in arms:
    assert len(D[a])==32
    R=list(D[a].values())
    print(a,sum(t['valid'] for r in R for t in r['rows']),
          *[round(m(v),5) for v in ([r['ns']/1e6 for r in R],
          [sum(len(t['evidence']) for t in r['rows']) for r in R],list(map(cost,R)))],
          Counter(t['status'] for r in R for t in r['rows'] if not t['valid']))
    if a in ('linear','linear_only','continual','disabled','irrelevant','drop0','drop1','drop2','drop3'):
        z=[1-cost(r)/cost(D[a][s]) for s,r in D['full'].items()]
        rng=random.Random(90)
        b=sorted(m(rng.choices(z,k=32)) for _ in range(5000))
        print('saving',m(z),b[125],b[4874],'stage ms saved',
              [round(m(task(D[a][s]['rows'][i])-task(r['rows'][i]) for s,r in D['full'].items()),5)
               for i in (2,3,4)])
for i in range(11):
    rows=[r['rows'][i] for r in D['full'].values()]
    print(i,Counter(t['source'] for t in rows),*[m(t[k] for t in rows) for k in ('work','generate','execute','size')],m(t['rows'][i]['work'] for t in D['fresh'].values()))
