import gzip,json,random,statistics as st
from collections import Counter
from trial import fixture,check,arms,truth
m=st.median
D={}
for l in gzip.open('raw.gz'):
    r=json.loads(l)
    s,h,a=r['seed'],r['mixed'],r['arm']
    jobs,answers=fixture(s,h)
    rows=r['rows']
    check(rows,answers)
    for t,j in zip(rows,jobs):
        assert all(j[0](x)==y for x,y in t['seen'])
        assert t['work']+t['rebuilt']<=3000
    D[s,h,a]=r
seeds=json.load(open('seeds.json'))
def cost(r):
    return r['ns']/1e6+.01*sum(len(t['seen']) for t in r['rows'])
def exact(t):
    return t['status']=='exact'
def row(s,h,a,i):
    return D[s,h,a]['rows'][i]
for a in arms:
    print(a,*[sum(exact(row(s,h,a,i)) for s in seeds for i in range(4)) for h in [0,1]],
          *[round(m(sum(fn(D[s,h,a]) for h in [0,1]) for s in seeds),4)
            for fn in [lambda r:r['ns']/1e6,cost]])
for h in [0,1]:
    def necessary(s,i,j):
        u=row(s,h,'full',j)
        return exact(u) and i in u['parents'] and not exact(row(s,h,'drop'+str(i),j))
    print('mixed',h)
    for i in range(4):
        print(i,[(a,sum(exact(row(s,h,a,i)) for s in seeds)) for a in ['full','fresh','examples','latest']],
              'needed',[sum(necessary(s,j,i) for s in seeds) for j in range(i)])
    print('chains',sum(any(necessary(s,i,j) and necessary(s,j,k)
           for i,j,k in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)]) for s in seeds))
    print('parents',Counter(tuple(row(s,h,'full',i)['parents']) for s in seeds for i in range(4)))
z=[1-sum(cost(D[s,h,'full']) for h in [0,1])/sum(cost(D[s,h,'compiler']) for h in [0,1]) for s in seeds]
r=random.Random(91)
b=sorted(m(r.choices(z,k=len(z))) for _ in range(5000))
print('savings',m(z),b[125],b[4874])
pressure=list(map(json.loads,open('pressure.jsonl')))
for n in [0,10,100,1000]:
    group=[x for x in pressure if x[1]==n]
    print('pressure',n,*[m(x[i] for x in group) for i in (2,3,4)],sum(x[-1] for x in group))
for a in ['full','compiler','examples']:
    print(a,[(k,m(sum(t[k] for h in [0,1] for t in D[s,h,a]['rows']) for s in seeds)) for k in
          ['observe','activate','search','verify','execute','maintain','work','rebuilt']])
