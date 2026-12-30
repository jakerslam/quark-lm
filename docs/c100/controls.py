"""Exploratory adversarial controls on new catalog objectives."""
from experiment import *
for seed in json.loads((HERE/'seeds.json').read_text()):
    P,req,_=fixture(seed,1000,False)
    index=View(P.__getitem__,range(len(P)))
    candidates,_=route(index,req,0,'forward')
    behaviors={i:eval_seq(P[i]) for i in candidates}
    counts=defaultdict(int)
    for v in behaviors.values():counts[v]+=1
    last=next(i for i in reversed(candidates) if counts[behaviors[i]]==1)
    goal=behaviors[last]
    hit,trace=verify_order(candidates[:16],P.__getitem__,req,goal)
    assert hit is None
    hit,trace=verify_order(candidates,P.__getitem__,req,goal)
    assert hit==last
    # Goal change invalidates preference, while negative evidence is scoped
    # to the exact observed goal. Interleaving leaves no candidate inaccessible.
    alternative=next(i for i in candidates if behaviors[i]!=goal)
    shifted=behaviors[alternative]
    rng=random.Random(seed)
    context={}
    forbidden=defaultdict(set)
    for step,objective in enumerate([goal,goal,shifted,shifted,goal]):
        for mode in ['first','hint','negative','sample']:
            start=clock()
            key=mode,objective
            preferred=context.get(mode)
            pool=candidates.copy()
            if mode=='sample':rng.shuffle(pool)
            if mode in ('hint','negative') and preferred in pool:
                pool.remove(preferred)
                pool.insert(0,preferred)
            if mode=='negative':
                pool=[i for i in pool if i not in forbidden[key]]
            result,tried=verify_order(pool,P.__getitem__,req,objective)
            assert result is not None
            context[mode]=result
            forbidden[key].update(tried[:-1])
            print(json.dumps([seed,step,mode,len(tried),clock()-start,len(candidates)]))
    obs=goal[0]
    assert len({v for v in behaviors.values() if v[0]==obs})>1
    assert verify_order(candidates,P.__getitem__,req,(-1,)*16)[0] is None
