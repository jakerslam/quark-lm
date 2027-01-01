# Independent adversarial review of Cycle 118

A separate AI reviewer in the same workspace wrote the checker below, including a fresh generator and a reformulation for the unmodified Cycle 117 engine. I saw the proposed semantics and implementation. This is an exploratory adversarial check with disclosed seeds. It offers no blinded holdout or external human replication.

## Verdict

I found no incorrect decision, objective time or returned witness in the checked finite worlds. An earlier version of the fixture collector mutated a yielded problem, so the optional shortcut became a second missing measurement. The corrected archive has **200 distinct inputs**, including one feasible shortcut with unresolved optimality and a separate unknown initial measurement. I independently reproduced 120 infeasible, 66 optimal, 13 unknown and 1 feasible. These are syntactically distinct requests from a small number of templates.

The native interface now handles an idle law that invalidates the free-wait shortcut. The same answers were achievable on the prior engine after a hand-written transformation. This supports an interface and search correction. It provides no evidence that the model learned when to perform this transformation or discovered a new planning algorithm.

## Independent tests

I generated 3,000 bounded three-slot worlds with signed deltas, mixed durations, windows, optional availability, guard combinations and simultaneous effects. I computed minimum time by enumerating time buckets including zero-duration closure and all 10,179 static action completions. I checked the public exported concept against these minima, replayed witnesses independently without implicit gaps, compared parent pointers to full histories, and repeated searches at shared expansion limits 0, 1 and 3. The checker accepts conservative exhaustion on small budgets and checks the cap and any returned witness. It does not require maximum possible progress under a cap.

| Decision | Worlds |
|---|---:|
| Infeasible | 1,504 |
| Optimal | 1,418 |
| Unknown | 68 |
| Feasible with unresolved optimum | 10 |

Six additional cases cover reaching the goal on idle alone at time 3, a zero-time reset between two waits leading to success at 4, the same reset missing deadline 3, a duration-2 action protecting a slot from idle decay, loss of certainty when that action becomes optional, and a release beyond the last legal idle tick. Several of these cases are also represented in the final author suite following reviewer feedback. Counts are kept separate. Malformed idle maps and conflicting wait identifiers were rejected. Missing initial measurements returned unknown. Zero idle preserved the previous identifier and response semantics. I also replayed 740 archived requests, including both trace settings on the 193 + 203 previous guarded cases.

## Why the merge rule matters

The same state vector reached earlier can lose resources by the time an action opens. A later arrival can also miss a deadline. With active idle effects the safe identity is exact time and complete state, since they determine every legal continuation under the fixed laws. Suppressing exact duplicates terminates zero-duration cycles. Finite box bounds and a finite deadline bound the possible labels by the product of the slot cardinalities times the number of time points. This can still be expensive.

Adding an optional static action leaves all previously legal plans available, even with signed waits. Thus the all-disabled and all-enabled completions bound the optimum when availability flags vary independently. This argument would need rechecking under forced actions, linked alternatives or uncertain transition laws. The timing convention itself is consequential. A state-preserving action can shelter an agent from depletion, and repeated refills may consume time productively. The tests assume changes occur only on voluntary idle ticks.

## Controls

For the prior engine at `550b2ce`, I added an ordinary bounded clock slot to each request, compiled time windows into guards, advanced the clock explicitly and represented simultaneous idle effects as a one-unit action. Removing native windows prevents free waiting. Retaining the clock in the vector prevents merging different times. All 3,000 fresh worlds and six challenge cases passed again, including recovery and replay of timestamped witnesses. This is a representability control without a timing claim.

I checked the experimental release jump on 1,000 further bounded worlds. The direct heap controls returned the same witnesses and matched my oracle on time or infeasibility. The jump reduced expansions in 646. Its safety depends on an unchanged goal truth value along the skipped prefix, no possible action before the minimum release, and constant signed changes within independent interval bounds. Each coordinate is monotone during the wait, so valid endpoints imply valid intermediate ticks. If the endpoint is invalid, that forced prefix cannot reach the release. Waiting can itself meet a goal in other worlds. The implementation correctly falls back when the goal mentions a changing coordinate.

The scaling controls cover fully observed availability. They bypass the integrated request validation, and insertion order can put a tied idle successor before the goal. The extra expansion in the conventional release runs is consistent with that ordering. The event variant retains linear cost to emit and replay individual waits despite bounded search expansions on the release series. An early harmless action can eliminate the jump benefit entirely. These timings do not establish a general speed advantage.

## Reproduction

Use Python 3 from `docs/synthetic/cumulative`. To run the prior control, use a checkout of `550b2ce` with the current review file available at `$review`. Both modes run the same seeded generator.

```sh
review="$(realpath ../../c118/independent-review.md)"
sed -n '/^```python$/,/^```$/p' "$review" | sed '1d;$d' | python -B -
# From the older checkout's docs/synthetic/cumulative in the same shell
sed -n '/^```python$/,/^```$/p' "$review" | sed '1d;$d' | python -B - --old
```

```python
from model import load,Model
from state_search import plan
from itertools import product
from random import Random
from collections import Counter
import json
m=Model(json.loads(json.dumps(load().export(['algorithms.guarded_plan']))))

from copy import deepcopy
def lower(src):
    p=deepcopy(src)
    idle=p.pop('idle')
    clock='_review_clock_'
    tick='_review_tick_'
    assert clock not in p['bounds'] and all(a['id']!=tick for a in p['actions'])
    p['initial'][clock]=0
    p['bounds'][clock]=[0,p['deadline']]
    for a in p['actions']:
        dt=a['duration']
        for field,rel,shift in [('earliest','ge',0),('latest_start','le',0),('latest_finish','le',dt)]:
            if field in a:a['guards'].append([clock,rel,a.pop(field)-shift])
        a['effects'].append([clock,'add',dt])
    p['actions'].append(dict(id=tick,duration=1,guards=[],
                             effects=[[clock,'add',1]]+[[k,'add',v] for k,v in idle.items()]))
    return p

import sys
previous='--old' in sys.argv
def recover(p,answer):
    if not previous or len(answer)==1:return answer
    by_id={a['id']:a['duration'] for a in p['actions']}
    t=0
    steps=[]
    for name in answer[2]:
        key='$idle' if name=='_review_tick_' else name
        dt=1 if key=='$idle' else by_id[key]
        steps.append((key,t,t+dt))
        t+=dt
    state=dict(answer[3])
    assert state.pop('_review_clock_')==t
    return (answer[0],answer[1],tuple(steps),tuple(sorted(state.items())))

def holds(s,guards):
    for k,op,v in guards:
        actual=s[k]
        if op=='eq' and actual!=v:return False
        if op=='le' and actual>v:return False
        if op=='ge' and actual<v:return False
    return True

def change(p,s,a):
    if not holds(s,a['guards']):return
    new=s.copy()
    for k,op,v in a['effects']:
        new[k]=v if op=='set' else s[k]+v
    if all(lo<=new[k]<=hi for k,(lo,hi) in p['bounds'].items()):return new

def step_idle(p,s):
    out={k:v+p['idle'].get(k,0) for k,v in s.items()}
    if all(lo<=out[k]<=hi for k,(lo,hi) in p['bounds'].items()):return out

def optimum(p,allowed):
    # Exact times separately, including all zero-time successors at each time.
    cap=p['deadline']
    buckets=[set() for _ in range(cap+1)]
    buckets[0].add(tuple(sorted(p['initial'].items())))
    for t,pending in enumerate(buckets):
        done=set()
        while pending:
            row=pending.pop()
            if row in done:continue
            done.add(row)
            s=dict(row)
            if holds(s,p['goal']):return t
            if t<cap:
                waiting=step_idle(p,s)
                if waiting is not None:buckets[t+1].add(tuple(sorted(waiting.items())))
            for a in p['actions']:
                if a['id'] not in allowed:continue
                end=t+a['duration']
                if t<a.get("earliest",0) or t>a.get("latest_start",cap):continue
                if end>cap or end>a.get("latest_finish",cap):continue
                nxt=change(p,s,a)
                if nxt is not None:buckets[end].add(tuple(sorted(nxt.items())))
    return None

def check(p):
    ops={a['id']:a for a in p['actions']}
    observed={k for k,a in ops.items() if a.get('enabled',True) is True}
    missing=[k for k,a in ops.items() if a.get('enabled',True) is None]
    times=[]
    for bits in product([0,1],repeat=len(missing)):
        times.append(optimum(p,observed|{k for k,b in zip(missing,bits) if b}))
    expected=('infeasible' if all(t is None for t in times) else
              'unknown' if None in times else 'optimal' if len(set(times))==1 else 'feasible')
    def replay(out):
        if out[0] in ('feasible','optimal','feasible_exhausted'):
            s=p['initial'].copy()
            t=0
            for item in out[2]:
                k,start,end=item
                assert t==start and end<=p['deadline']
                if k=='$idle':
                    assert end==start+1
                    s=step_idle(p,s)
                else:
                    assert k in observed
                    a=ops[k]
                    assert t>=a.get('earliest',0) and t<=a.get('latest_start',p['deadline'])
                    assert end==start+a['duration'] and end<=a.get('latest_finish',p['deadline'])
                    s=change(p,s,a)
                t=end
                assert s is not None and t<=p['deadline']
            assert out[1]==t and dict(out[3])==s and holds(s,p['goal'])
    request=lower(p) if previous else p
    answer=recover(p,m.call('algorithms.guarded_plan',request,1000))
    assert answer[0]==expected,(p,answer,times)
    replay(answer)
    if expected in ('optimal','feasible'):assert answer[1]==times[0]
    assert recover(p,plan(request,1000,histories=True))==answer
    for cap in [0,1,3]:
        logs=[]
        out=recover(p,plan(request,cap,logs))
        assert sum(entry['expanded'] for entry in logs)<=cap
        replay(out)
        assert out[0]=='exhausted' or out==answer or (out[0]=='feasible_exhausted' and out[1:]==answer[1:])
    return expected,len(times)

rng=Random(118714)
totals=Counter()
completions=0
for i in range(3000):
    keys='xyz'
    def guards(n):
        return [(k,rng.choice(['le','eq','ge']),rng.randrange(3)) for k in rng.sample(keys,n)]
    actions=[]
    for j in range(rng.randint(4,9)):
        fx=[]
        for k in rng.sample(keys,rng.randrange(4)):
            op=rng.choice(['set','add'])
            fx.append((k,op,rng.randint(-2 if op=='add' else 0,2)))
        actions.append(dict(id=str(j),enabled=(rng.choice([True,None]) if j<3 else rng.choice([True,True,True,False])),
                            duration=rng.randrange(4),guards=guards(rng.randrange(3)),effects=fx))
        for field in ('earliest','latest_start','latest_finish'):
            if rng.choice([True,False]):actions[-1][field]=rng.randrange(9)
    p=dict(bounds={k:[0,2] for k in keys},initial={k:rng.randrange(3) for k in keys},
           deadline=rng.randrange(10),actions=actions,goal=guards(rng.randint(1,3)))
    p['idle']={'x':rng.choice([-1,1]),'y':rng.randint(-1,1)}
    tag,worlds=check(p)
    totals[tag]+=1
    completions+=worlds
print(completions,totals)

def world(goal,d,actions):
    return dict(bounds={'x':[0,3],'y':[0,3],'flag':[0,1]},initial={'x':0,'y':3,'flag':0},
                deadline=d,goal=goal,idle={'x':1,'y':-1},actions=actions)
def event(name,dt,guards,effects,start,**fields):
    return dict(id=name,duration=dt,guards=guards,effects=effects,
                earliest=start,latest_start=start,**fields)
levels=[('x','eq',2),('y','eq',1)]
complete=[('flag','eq',1)]
restart=event('reset',0,levels,[('x','set',0),('y','set',3),('flag','set',1)],2)
hold=event('hold',2,[],[],0)
release=event('release',0,[('y','eq',3)],[('flag','set',1)],2)
worlds=[
    (world([('x','eq',3),('y','eq',0)],3,[]),'optimal',3),
    (world(complete+levels,4,[restart]),'optimal',4),
    (world(complete+levels,3,[restart]),'infeasible',None),
    (world(complete,2,[hold,release]),'optimal',2),
    (world(complete,2,[dict(hold,enabled=None),release]),'unknown',None),
    (world(complete,4,[event('late',0,[],[('flag','set',1)],4)]),'infeasible',None)]
for p,expected,t in worlds:
    assert check(p)[0]==expected
    result=m.call('algorithms.guarded_plan',lower(p) if previous else p,100)
    assert (result[1] if len(result)>1 else None)==t
print('Reviewer fixtures:',len(worlds))

if not previous:
    from pathlib import Path
    sys.path.insert(0,'../../c118')
    from legacy import corpus
    lib=load()
    cases=0
    for task,expected in corpus():
        actual=json.loads(json.dumps(lib.solve(task)))
        assert all(actual[k]==v for k,v in expected.items())
        cases+=1
    for cycle in ('c116','c117'):
        for line in Path('../../'+cycle+'/results.jsonl').read_text().splitlines():
            row=json.loads(line)
            i=1 if cycle=='c116' else 2
            for trace in (False,True):
                assert lib.solve(row[i],trace=trace)['values']['solution']==row[i+1]
            cases+=1
    print('prior requests',cases)
    p=world(complete,2,[hold,release])
    for invalid in [None,True,{'none':1},{'x':False},{'y':0.5},{'x':None}]:
        try:m.call('algorithms.guarded_plan',dict(p,idle=invalid),100)
        except ValueError:continue
        raise AssertionError(invalid)
    q=dict(p,actions=[dict(hold,id='$idle'),release])
    try:m.call('algorithms.guarded_plan',q,100)
    except ValueError:pass
    else:raise AssertionError('conflicting action identity')
    q['idle']={'x':0}
    explicit=m.call('algorithms.guarded_plan',q,100)
    del q['idle']
    assert m.call('algorithms.guarded_plan',q,100)==explicit
    p['initial']['y']=None
    assert m.call('algorithms.guarded_plan',p,100)==('unknown',)
    groups=Counter()
    seen=set()
    for line in Path('../../c118/results.jsonl').read_text().splitlines():
        family,label,req,ans,*_=json.loads(line)
        problem=req['facts']['world'][1]
        seen.add(json.dumps(problem,sort_keys=True))
        assert m.solve(req)['values']['solution']==ans
        if None in problem['initial'].values():assert ans==['unknown']
        else:assert check(problem)[0]==ans[0]
        groups[ans[0]]+=1
    print(len(seen),groups)
    from tournament import conventional
    rng=Random(118717)
    changed=0
    for _ in range(1000):
        r=rng.randrange(2,7)
        p=world(complete,7,[event('start',rng.randrange(3),[('y','ge',rng.randrange(4))],
                                  [('flag','set',1)],r)])
        p['idle']={'x':rng.choice([0,1]),'y':rng.choice([-1,0])}
        if not any(p['idle'].values()):p['idle']['y']=-1
        if rng.randrange(2):p['goal']=[('y','eq',2)]
        n=optimum(p,{'start'})
        stats,base={},{}
        a=conventional(p,stats,True)
        b=conventional(p,base,False)
        assert a==b and (a[1] if len(a)>1 else None)==n
        changed+=stats['expanded']<base['expanded']
    print('release jump reduced expansions',changed)
```
