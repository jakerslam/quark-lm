import json,gzip,random
from inquiry import run


def oracle(f,limit,x):
    if limit==-1:
        return 99
    if f=='grid':
        n=int(len(x)**.5)
        return tuple(int(x[i*n+j]!=x[((i+bool(limit))%n)*n+(j+(not limit))%n])
                     for i in range(n) for j in range(n))
    if f=='register':
        return x.count(0) % limit if limit else x.count(0)
    items=[]
    for a in x:
        if a!=2:
            if limit==0 or len(items)<limit:
                items.append(a+1)
        elif items:
            items.pop(0)
    return (items or [0])[0]+(3*x.count(1) if f=='joint' else 0)


def make(seed):
    r=random.Random(seed)
    base=r.choice([2,3])
    specs=[('fifo',base+j,3,100000) for j in range(5)]
    specs += [('register',r.randrange(3,10),2,100000),('joint',2,3,100000),
              ('fifo',8,1,100000),('joint',9,3,2),('grid',1,2,100000),
              ('fifo',4,3,100000)]
    jobs=[]
    laws=[]
    for i,(f,k,n,budget) in enumerate(specs):
        law=-1 if i==10 else r.choice([0,k])
        alphabet=r.sample(range(10**6),n)
        actions=list(range(n)) if n>1 else [2]
        initial=[()]+[(a,) for a in actions]
        audit=[tuple(r.choices(actions,k=j)) for j in [16,32,64]*3]
        if f=='grid':
            initial=[(0,)*4,(1,)*4]
            audit=[tuple(r.choices(actions,k=25)) for _ in range(9)]
        elif n>1:
            audit.append((0,)*(k+1)+((2,)*k if n==3 else ()))
        jobs.append((f,k,alphabet,budget,initial,lambda x,f=f,c=law:oracle(f,c,x),audit))
        laws.append(law)
    return jobs,laws


arms='fresh continual full disabled irrelevant replay linear linear_only drop0 drop1 drop2 drop3'.split()
if __name__=='__main__':
    with gzip.open('raw.gz','wt') as out:
        for i,seed in enumerate(json.load(open('seeds.json'))):
            jobs,laws=make(seed)
            j=i%len(arms)
            for arm in arms[j:]+arms[:j]:
                rows,ns=run(arm,jobs)
                assert ns<10**10
                for row,law,job in zip(rows,laws,jobs):
                    row['law']=law
                    row['valid']=row['live']==[law] and row['pred']==[job[-2](x) for x in job[-1]]
                print(json.dumps(dict(seed=seed,arm=arm,rows=rows,ns=ns)),file=out)
