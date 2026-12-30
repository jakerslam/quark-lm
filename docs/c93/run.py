import random,json,gzip,pickle,time
from pathlib import Path
from statistics import median
clock=time.process_time_ns
arms='neutral global goal context local cache mtf mean uniform positive explore identity irrelevant fresh'.split()

def stream(seed,k):
    rng=random.Random(seed)
    winners=rng.sample(range(k),4)
    base=list(range(k))
    rng.shuffle(base)
    for phase in range(5):
        for t in range(32):
            goal=t%2
            ctx=t//2%2
            key=2*goal+ctx
            best=winners[(key+(phase>=2))%4]
            roles=base.copy()
            if phase>=1: rng.shuffle(roles)
            if phase==3:
                roles.append(k)
                if ctx: best=k
            if phase==4: best=rng.choice(roles)
            instance=0 if phase==0 else 32*phase+t
            # Shared prerequisite then two independent subgoals, joined with unit cost.
            # Public immediate costs mislead: cheap entrants often cost more downstream.
            bonds=[(r,1+(r%2), 3-(r%2) if r==best else 5+r%7) for r in roles]
            yield phase,t,goal,ctx,instance,bonds

def trial(seed,k,arm,budget):
    weights={}
    preferred={}
    rng=random.Random(seed)
    rows=[]
    for phase,t,g,c,uid,paths in stream(seed,k):
        start=clock()
        context=() if arm=='global' else (g,) if arm=='goal' else (g,c)
        if arm in ('identity','cache'): context+=(uid,)
        if arm=='fresh': weights.clear()
        # Role access is a normal posting derived from executable structure.
        posting={p[0]:i for i,p in enumerate(paths)}
        built=clock()
        order=range(len(paths))
        inspections=0
        if arm in ('cache','mtf'):
            first=posting.get(preferred.get(context))
            inspections=1
            if first is not None:
                order=iter([first]+[i for i in order if i!=first])
                inspections+=len(paths)
        elif arm not in ('neutral','fresh'):
            offset=1 if arm=='irrelevant' else 0
            order=sorted(order,key=lambda i:-weights.get((context,(paths[i][0]+offset)%(k+1)),(0,0))[0])
            inspections=len(paths)
            if arm=='explore' and rng.random()<.1:
                order.insert(0,order.pop(rng.randrange(len(order))))
        sorted_at=clock()
        cost=10**6
        tested=[]
        for i in order:
            role,left,right=paths[i]
            total=2+left+right
            tested.append((role,left,total))
            if total<cost: cost,winner=total,role
            if total==6 or len(tested)==budget: break
        search_end=clock()
        # Replay the selected proof with separate fact IDs.
        role,left,right=paths[posting[winner]]
        facts={'input'}
        for pre,out in [({'input'},'shared'),({'shared'},('left',role)),({'shared'},('right',role)),
                        ({('left',role),('right',role)},'goal')]:
            assert pre<=facts
            facts.add(out)
        assert cost==sum([1,left,right,1])
        verified=clock()
        if arm in ('cache','mtf'):
            preferred[context]=winner
        elif arm not in ('neutral','fresh'):
            for role,left,total in tested:
                old,n=weights.get((context,role),(0,0))
                reward=1 if total==6 else -1
                if arm=='local': reward=2-left
                if arm=='uniform': reward=1
                if arm=='positive' and reward<0: continue
                step=1/(n+1) if arm=='mean' else .5
                weights[context,role]=(old+step*(reward-old),n+1)
        size=len(pickle.dumps((weights,preferred)))
        end=clock()
        expected=min(l+r for _,l,r in paths)+2
        assert budget or expected==cost
        rows.append([phase,t,len(paths),inspections,len(tested),cost,expected,end-start,size,built-start,
                     sorted_at-built,search_end-sorted_at,verified-search_end,end-verified,winner])
    return rows

if __name__=='__main__':
    with gzip.open('raw.gz','wt') as f:
        for j,s in enumerate(json.load(open('seeds.json'))):
            for k in [16,128]:
                for budget in [0,4]:
                    for arm in arms[j:]+arms[:j]:
                        print(json.dumps([s,k,budget,arm,trial(s,k,arm,budget)]),file=f)
