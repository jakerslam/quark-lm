import gzip,random,json
from learn import run,ONE,compile_anf


def truth(e,x):
    if type(e)==int:
        return int(e==5 or bool(x & (1<<e)))
    op,l,r=e
    u,v=truth(l,x),truth(r,x)
    return int({'^':u!=v,'&':u and v,'|':u or v}[op])


def laws(seed):
    r=random.Random(seed)
    p,q,h,j,k=r.sample(range(5),5)
    a,b,c=r.sample('^|&',3)
    first=(a,p,q)
    second=(b,first,(c,h,j))
    third=(c,second,(a,k,h))
    fourth=(a,third,(b,k,p))
    return [first,second,third,fourth]


def fixture(seed,shuffle):
    r=random.Random(seed+91)
    order=list(range(4))
    if shuffle:
        r.shuffle(order)
    # Independent of presentation order.
    circuits=laws(seed)
    names=random.Random(seed+123).sample(range(100000),5)
    jobs=[]
    answers=[]
    for i in order+[0]*4:
        law=circuits[i]
        n=len(jobs)
        def sensor(law,bad):
            calls=0
            def ask(x):
                nonlocal calls
                calls+=1
                return truth(law,x)^int(bad and calls==33)
            return ask
        panel=random.Random(seed*7+i)
        inputs=[panel.getrandbits(16) for _ in range(5)]
        stream=[panel.randrange(16) for _ in range(64)]
        board=[panel.randrange(2) for _ in range(49)]
        cells=[[board[((z//7+u)%7)*7+(z%7+v)%7] for u,v in
                ((0,0),(1,0),(-1,0),(0,1),(0,-1))] for z in range(49)]
        def deploy(e,ev,i=i,inputs=inputs,stream=stream,cells=cells):
            if i==0:
                return ev(e,inputs,65535)
            if i==1:
                state=0
                out=[]
                for x in stream:
                    state=ev(e,[state]+[x>>s&1 for s in range(4)],1)
                    out.append(state)
                return out
            return [ev(e,cell,1) for cell in cells]
        if i==0:
            expect=sum(truth(law,sum(((v>>b)&1)<<s for s,v in enumerate(inputs)))<<b
                       for b in range(16))
        elif i==1:
            expect=[]
            for x in stream:
                expect.append(truth(law,2*x+(expect[-1] if expect else 0)))
        else:
            expect=[truth(law,sum(v<<s for s,v in enumerate(cell))) for cell in cells]
        jobs.append((sensor(law,n==6),65535 if n==5 else ONE,
                     4 if n==4 else 33,0 if n==7 else 3000,deploy,names))
        answers.append((i,law,expect))
    return jobs,answers


arms='full roots compiler drop0 drop1 drop2 latest examples irrelevant fresh'.split()


def check(rows,answers):
    for j,(row,(i,law,expect)) in enumerate(zip(rows,answers)):
        row['id']=i
        if j>=4:
            assert row['status']==['observations','restricted','conflict','budget'][j-4]
        if row['proc'] is not None:
            assert all(truth(row['proc'],x)==truth(law,x) for x in range(32))
            assert row['pred']==expect


if __name__=='__main__':
    seeds=json.load(open('seeds.json'))
    with gzip.open('raw.gz','wt') as f:
        for z,seed in enumerate(seeds):
            for shuffle in (False,True):
                shift=(z+shuffle)%len(arms)
                for arm in arms[shift:]+arms[:shift]:
                    jobs,answers=fixture(seed,shuffle)
                    rows,ns=run(jobs,arm)
                    assert ns<10**10
                    check(rows,answers)
                    print(json.dumps(dict(seed=seed,mixed=shuffle,arm=arm,rows=rows,ns=ns)),file=f)
    r=random.Random(91)
    noise={x:compile_anf(x,{})[0] for x in r.sample(range(2**32),1000)}
    with open('pressure.jsonl','w') as f:
        for seed in seeds:
            for n in (0,10,100,1000):
                jobs,answers=fixture(seed,False)
                rows,ns=run(jobs,'full',list(noise.items())[:n])
                check(rows,answers)
                print(json.dumps([seed,n,ns,sum(t['activate'] for t in rows),
                                  sum(t['work'] for t in rows),sum(t['proc'] is not None for t in rows)]),file=f)
