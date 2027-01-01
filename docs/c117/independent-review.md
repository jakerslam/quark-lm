# Independent temporal review

I reviewed the timed guard implementation at `2af3060` and the associated operational benchmark in the same workspace. I specified timing and optional-action challenges before seeing the temporal code. My checker extends my Cycle 116 exact-time checker. It does not import the benchmark oracle, the host transition evaluator or the priority-queue logic. This is a separate AI review. External replication remains open.

## Results

- **3,000 additional worlds** matched the exact-time reference across 9,892 assignments of optional availability. I found 1,270 optimal, 1,656 infeasible, 68 unknown and six feasible with unresolved optimality. The checker runs each world with expansion limits 0, 1 and 3 as well as a sufficient limit. It verifies the aggregate budget across both passes and replays every returned witness.
- **4,096 combinations** varied arrival, earliest start, latest start, latest finish, duration and global deadline independently from 0 through 3. There were 303 feasible optima and 3,793 infeasible cases. All agreed. This exercises equalities, empty intervals and zero-duration transitions.
- **203 distinct published requests** agreed with the independent model on status and minimum guaranteed finish when applicable. I reproduced 72 optimal, 103 infeasible, 24 unknown and four feasible outcomes. Ordinary and compact requests yielded the same solutions. All 193 earlier Cycle 116 answers preserved their witness shape and values. The 344 legacy requests matched their recorded expectations.
- The reviewer's boundary challenge reaches the first stage at 2, waits to 5, performs a zero-duration update and finishes at 8. Latest start 5 permits the three-unit final action, while latest finish 7 prevents it. An optional direct action finishing at 8 preserves optimality. Moving its opening one unit earlier leaves the known plan feasible without a guaranteed optimum. A zero-duration event at time 10¹² needs one expansion. This last case uses an arithmetic check outside the enumerated horizon.

## Soundness

A legal start is at or after `earliest` and at or before `latest_start`. Its finish must meet both `latest_finish` and the global deadline inclusively. For identical complete states at times t and u with t ≤ u, the earlier arrival may wait until u and then copy the later schedule exactly. This argument needs free waiting, fixed observations, no spontaneous state changes and guards unaffected by idle time. For the same reasons, executing each chosen action at its earliest legal instant can only leave more time before the next action. Zero-duration transitions to genuinely new states remain admissible at the horizon. Suppressing repeated copies of the same state at equal time is safe.

The competing-arrivals control shows why those assumptions matter. Without waiting, the earlier identical arrival cannot reproduce the later departure. In this altered model an exact-time search succeeds and earliest-arrival pruning misses the solution. The experiment does not test battery drain, dynamic releases dependent on earlier actions, duration uncertainty or exclusive endpoints.

A static optional action adds transitions when enabled without changing the cost or availability of existing ones. Thus the fully observed subset provides a robust witness, and enabling all options bounds the best possible finish. The reviewer enumerated individual assignments instead of assuming those extremes. Missing initial data remain conservatively unresolved. Search exhaustion never authorizes an infeasibility claim. Unsupported temporal fields, non-integer bounds and missing timing values must be rejected.

## Fairness and scope

The corridor comparison charges construction, search and witness replay. Model invocation additionally validates the request. Conventional search scans all actions and carries histories, and matches the exact-state reduction on the measured, fully observed corridors. The eager and exact controls explore explicit waiting. The exact implementation counts only the current time layer's queue as frontier, whereas a heap spans times. Treat those counts separately. The synthetic corridor increases both size and waiting gaps together. A few repetitions on this designed workload do not establish general speed superiority. The three application families demonstrate reuse of one search mechanism over supplied action schemas. They do not demonstrate autonomous formulation.

## Reproduction

From `docs/synthetic/cumulative`, run the following Python block with assertions enabled. It reads persisted records without changing them.

```python
from model import load,Model
from state_search import plan
from itertools import product
from random import Random
from collections import Counter
import json
m=Model(json.loads(json.dumps(load().export(['algorithms.guarded_plan']))))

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
            if t<cap:buckets[t+1].add(row)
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
                k=item if isinstance(item,str) else item[0]
                assert k in observed
                a=ops[k]
                limit=p['deadline']
                starts=[j for j in range(t,limit+1)
                        if a.get('earliest',0)<=j<=a.get('latest_start',limit)
                        and j+a['duration']<=a.get('latest_finish',limit)]
                assert starts
                t=starts[0]+a['duration']
                if not isinstance(item,str):
                    assert tuple(item)==(k,starts[0],t)
                s=change(p,s,a)
                assert s is not None and t<=p['deadline']
            assert out[1]==t and dict(out[3])==s and holds(s,p['goal'])
    answer=m.call('algorithms.guarded_plan',p,1000)
    assert answer[0]==expected,(p,answer,times)
    replay(answer)
    if expected in ('optimal','feasible'):assert answer[1]==times[0]
    assert plan(p,1000,histories=True)==answer
    for cap in [0,1,3]:
        logs=[]
        out=plan(p,cap,logs)
        assert sum(entry['expanded'] for entry in logs)<=cap
        replay(out)
        assert out[0]=='exhausted' or out==answer or (out[0]=='feasible_exhausted' and out[1:]==answer[1:])
    return expected,len(times)

rng=Random(117019)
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
    tag,worlds=check(p)
    totals[tag]+=1
    completions+=worlds
print(completions,totals)


from copy import deepcopy
def move(key,u,v,d,**args):
    return dict(id=key,duration=d,guards=[('x','eq',u)],effects=[('x','set',v)],**args)
def world(*actions,deadline=8):
    return dict(bounds={'x':[0,3]},initial={'x':0},goal=[('x','eq',3)],deadline=deadline,
                actions=list(actions))
a=move('enter',0,1,2)
b=move('prime',1,2,0,earliest=5,latest_start=5,latest_finish=5)
c=move('pass',2,3,3,latest_start=5,latest_finish=8)
d=move('unknown',0,3,1,enabled=None,earliest=7)
cases=[
    (world(a,b,c),'optimal',8),
    (world(a,b,dict(c,latest_finish=7)),'infeasible',None),
    (world(a,b,dict(c,latest_start=4)),'infeasible',None),
    (world(a,b,c,d),'optimal',8),
    (world(a,b,c,dict(d,earliest=6)),'feasible',8),
    (world(d),'unknown',None),
    (world(dict(d,earliest=8)),'infeasible',None),
    (world(dict(a,duration=5),b,c),'optimal',8),
    (world(a,dict(a,id='slow',duration=5),b,c),'optimal',8),
    (world(a,b,c,move('reverse',2,1,0),move('self',2,2,0)),'optimal',8),
    (world(move('release',0,3,0,earliest=8,latest_finish=8)),'optimal',8)]
for p,tag,t in cases:
    assert check(p)[0]==tag
    answer=m.call('algorithms.guarded_plan',p,100)
    assert (answer[1] if len(answer)>1 else None)==t

large=10**12
p=world(move('open',0,3,0,earliest=large),deadline=large)
assert m.call('algorithms.guarded_plan',p,1)[:2]==('optimal',large)
assert m.call('algorithms.guarded_plan',p,0)==('exhausted',)
assert m.call('algorithms.guarded_plan',world(a,b,c,d),3)[0]=='feasible_exhausted'
for invalid in [{'earliest':False},{'latest_start':None},{'latest_finish':-1},
                {'wait_cost':1},{'exclusive_end':True}]:
    try:m.call('algorithms.guarded_plan',world(dict(a,**invalid)),100)
    except ValueError:continue
    raise AssertionError(invalid)

bounds=Counter()
for arrival,release,start,finish,dt,deadline in product(range(4),repeat=6):
    p=world(dict(a,duration=arrival),move('last',1,3,dt,earliest=release,
              latest_start=start,latest_finish=finish),deadline=deadline)
    tag,_=check(p)
    bounds[tag]+=1
print('All 4^6 boundary choices:',bounds)
from pathlib import Path
old=Path('../../c116/results.jsonl').read_text().splitlines()
for row in old:
    family,req,answer,*_=json.loads(row)
    assert m.solve(req)['values']['solution']==answer
print('116 regression',len(old))

logs=Path('../../c117/results.jsonl').read_text().splitlines()
summary=Counter()
unique=set()
for row in logs:
    family,name,req,answer,*_=json.loads(row)
    p=req['facts']['world'][1]
    unique.add(json.dumps(p,sort_keys=True))
    assert m.solve(req,trace=False)['values']['solution']==answer
    assert m.solve(req)['values']['solution']==answer
    assert check(p)[0]==answer[0]
    summary[answer[0]]+=1
print('117 replay',len(unique),summary)
import sys
sys.path.insert(0,'../../c117')
from legacy import corpus
records=list(corpus())
assert len(records)==344
lib=load()
for task,expected in records:
    actual=json.loads(json.dumps(lib.solve(task)))
    assert all(actual[k]==v for k,v in expected.items())
print('legacy',len(records))
unknown=world(a,b,c)
unknown['initial']['x']=None
assert m.call('algorithms.guarded_plan',unknown,100)[0]=='unknown'
```
