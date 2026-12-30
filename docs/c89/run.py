import random, json, sys, gzip, itertools
from learner import session

def truth(law, x):
    if len(law)==3:
        i,j,op = law
        n = len(x)
        def out(r,c):
            values = x[r][c],x[r][(c+1)%n],x[(r+1)%n][c]
            k = values[i]+values[j]
            return int({'&':k==2,'|':k>0,'^':k==1}[op])
        return tuple(tuple(out(r,c) for c in range(n)) for r in range(n))
    def read(a):
        count = sum(z==1 for z in x)
        if a=='last':
            return int(x[-1:] == (1,))
        if a=='count':
            return count
        if a.isdecimal():
            return count%int(a)
        q = ()
        for z in x:
            if z==2:
                q=q[1:]
            elif len(a)==1 or len(q)<int(a[1:]):
                q=q+(z+1,) if a.startswith('F') else (z+1,)+q
        return next(iter(q),0)
    return sum(map(read,law))


def tasks(seed):
    r = random.Random(seed)
    a,b = r.sample(['2','3','4','last','count','L','F'],2)
    c = r.choice(sorted({'2','3','4','last','count','L','F'}-{a,b}))
    laws = [(a,), (a,b), (b,c), (a,c), ('last',), ('3',), ('count',),
            ('L',), ('F3',), (*sorted(r.sample(range(3),2)),r.choice('&|^')), ('F4',)]
    jobs = []
    for i,m in enumerate(laws):
        def word(n):
            return tuple(r.choices(range(3),k=n))
        def grid(n):
            return tuple(tuple(r.choices(range(2),k=n)) for _ in range(n))
        if len(m)==3:
            menu = [grid(3) for _ in range(12)]
            audit = [grid(7) for _ in range(12)]
        else:
            menu = [x for n in range(1,4) for x in itertools.product(range(3),repeat=n)]
            if i!=8:
                menu += [word(4+j%8) for j in range(28)]
            audit = [word(n) for n in [16,32,128]*4]+[(0,0,0,1,2,2,2),(0,0,0,0,1,2,2,2,2)]
        jobs.append((r.sample(range(100000),2 if i==9 else 3),menu,
                     lambda x,m=m:truth(m,x),audit))
    return jobs,laws


if __name__=='__main__':
    arms = 'full no_prior no_policy no_exec irrelevant fresh greedy priced'.split()
    with gzip.open('raw.jsonl.gz','wt') as f:
        for i,seed in enumerate(json.load(open('seeds.json'))):
            jobs,laws = tasks(seed)
            for arm in arms[i%len(arms):]+arms[:i%len(arms)]:
                rows,ns = session(arm,jobs)
                for row,job,law in zip(rows,jobs,laws):
                    row['law']=law
                    row['ports']=job[0]
                    row['status']='abstain' if not row['model'] else (
                        'pass' if row['pred']==[truth(law,x) for x in job[-1]] else 'wrong')
                print(json.dumps(dict(seed=seed,arm=arm,ns=ns,rows=rows)),file=f)
