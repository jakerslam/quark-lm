# Cycle 119 independent adversarial review

I reviewed the experimental search and wrote a separate generator, reachability oracle and witness checker in the same workspace. This was an AI review with access to the implementation. The seeds are public and exploratory. There was no external replication or blinded holdout.

## Verdict

I found no wrong objective time, decision label or emitted path in **12,144 full searches** over **2,024 distinct worlds**. I did find a defect in the original replay checker. It accepted a forged half-tick wait from 0 to 1 when the resource grows by 2 per integer tick. No legal plan achieves that goal. The corrected checker rejects the example below. Run with assertions enabled. Replay verifies feasibility under the supplied problem and witness conventions. Optimality needs the separate search check.

The result justifies skipping an interval with no legal action and no goal before its endpoint. Skipping an interval of *unchanging* action availability is unsound. I see evidence that the algorithm eliminates work on sparse inputs, but no evidence that the knowledge layer makes it cheaper to acquire or execute than a conventional integer implementation.

## A strict interior counterexample

I generated 24 worlds with deadline and release time `r` in {8, 11}, reset duration `d` in {0, 1, 2}, and required post-reset idle time `o` in {1, 2, 3, 4}. Starting from x = 0 and y = 3r, idle adds 2 to x and subtracts 3 from y. A single reset is available at every start time from 0 through r − d. It sets x to 2r + 1 and marks the reset complete. The instantaneous finish action opens only at r, requires that mark, and tests x = 2r + 1 + 2o.

No guard changes on the original idle trajectory before release. In particular, x can never reach that odd target by waiting from zero. After a reset starting at s, x at release is 2r + 1 + 2(r − s − d). Hence **only s = r − d − o works**, strictly inside the interval of reset availability. Neither endpoint works, even with a zero-duration reset. Every arm emitted exactly the required start and end times.

## Checks and boundaries

- All three arithmetic paths matched 2,634 integer preimages, including both signs, zero slopes, a nonzero lower endpoint, nearby values around 2^80 and candidate waiting times around 2^100. A nonintegral equality must yield an empty interval. For descending slopes the inequality reverses.
- I compared the earliest legal goal or action against direct ticking in 8,096 probes across the three arithmetic modes and separate integer control. 5,106 probes had an immediate opportunity, 485 a later one, and 2,505 none. Some probe inputs repeat at time zero. These counts are independent of the number of distinct worlds.
- The 2,000 seeded random worlds plus the 24 interior cases produced 4,571 concrete static action completions. My reference enumerates every optional subset and closes zero-time transitions within each time bucket. The outcomes were 1,072 infeasible, 902 optimal, 43 unknown, and 7 feasible with unresolved optimum. Independently replaying both compact and expanded paths found no gaps or illegal steps. A separate missing measurement returned unknown across all six arms.
- I ran 12,144 additional direct and conventional searches with shared budgets of 0, 1 and 3 expansions. None exceeded the cap. Of these, 6,388 exhausted without a plan and 324 retained a verified plan with an unfinished optimality check. The test permits conservative exhaustion.
- I also ran `python -B prior.py`, which passed the 940 archived expectations. This tests the unchanged cumulative model. The experimental functions expect already validated active-idle inputs, with the wait identifier reserved. They are not a compatible replacement for public validation or the original free-wait witness format.

### Why the skip is safe

Until the first legal decision, idle is the only possible transition. Its signed affine trajectory is monotone in each coordinate. Independent interval bounds therefore hold between valid endpoints. The action calculation checks time windows, guards and end-state bounds, including writes with constant post-state and increments retaining their slope. At an immediate opportunity, search retains both available actions and unit waiting. When no reachable decision exists along the legal idle prefix, even the earliest next step toward a non-idle solution is absent. These arguments assume integer durations, simultaneous signed idle increments, and no such increments during actions.

The exact-time heap still distinguishes the same state reached at different times. Optional static actions only add possibilities, which supports the endpoint tests. This reasoning does not transfer automatically to forced actions, nonmonotone idle effects or dependencies among unknown action laws.

## Conventional comparison and accounting

I replaced only the scalar projection inside a private copy of the event routine with integer floor division and the identity ceil(a/b) = −floor(−a/b). There are no intermediate rational objects in that control. Seven shuffled warm batches of the 2,024 initial probes per arm returned identical event offsets. On one run median CPU took 5.85 ms for integer projection, 11.36 ms for conventional rational projection, 80.52 ms for interpreted composition and 11.77 ms for specialization. Shared-machine timings varied appreciably on reruns. The robust observation here is that **specialization recovered approximate rational parity while simpler integer arithmetic remained cheaper**. These are arithmetic and event derivation timings only, excluding loading, specialization, complete search and replay.

The interpreted arm genuinely invokes two existing definitions. The implementation author supplied the projection algorithm, intersection logic, safe skipping argument and lowering map. The lowering checks definition shapes against specific host kernels. It assumes the current kernels and validated integer arguments. It is not a general compiler proof. No controlled acquisition-effort comparison or reduction in verification obligations follows from these results.

In the end-to-end experiment the operational baseline pays for public dispatch, validation, tick-path construction and subsequent compaction. Experimental arms consume already formed problems and produce compact paths directly. They share search and transition code, while the checker below has independent transition logic. Arithmetic arms also incur per-expansion timing calls. Comparing those pipelines measures real implementation differences but cannot attribute all time saved to inference. The sparse scaling family has an isolated threshold and the dense family adds an early no-op. Broad scaling under many useful choices remains open.

## Reproduction

Run from `docs/c119` with Python assertions enabled.

```sh
sed -n '/^```python$/,/^```$/p' independent-review.md | sed '1d;$d' | PYTHONPATH=../synthetic/cumulative python -B -
python -B prior.py
```

```python
from collections import Counter
from itertools import product
from random import Random
import operator as ops
import json
from model import load
from intervals import Arithmetic,Composed,specialize,restrict,first_event
lib=load()
methods=[Arithmetic(),Composed(lib),specialize(lib)]
cmp={'eq':ops.eq,'le':ops.le,'ge':ops.ge}
rounds=0
for slope,sign,large,target,base in product(range(-5,6),cmp,[0,2**80],range(-9,10),[0,2]):
    # Equal-sized nearby arguments above 2^53 test exact subtraction.
    exp=[k for k in range(base,10) if cmp[sign](large+k*slope,large+target)]
    for ar in methods:
        a,b=restrict((base,9),large,slope,sign,large+target,ar)
        assert list(range(a,b+1))==exp
    rounds+=1
for slope,sign,j in product([-7,3],cmp,range(-10,11)):
    k0=2**100
    target=k0*slope+j
    exp=[k for k in range(k0-9,k0+10) if cmp[sign](k*slope,target)]
    for ar in methods:
        a,b=restrict((k0-9,k0+9),0,slope,sign,target,ar)
        assert list(range(a,b+1))==exp
    rounds+=1
print('rounding',rounds)

def valid(p,s):
    return all(a<=s[k]<=b for k,(a,b) in p['bounds'].items())

def tick(p,s):
    v={k:x+p['idle'].get(k,0) for k,x in s.items()}
    return v if valid(p,v) else None

def meets(s,guards):
    return all(cmp[op](s[k],v) for k,op,v in guards)

def act(p,t,s,a):
    end=t+a['duration']
    if t<a.get('earliest',0) or t>a.get('latest_start',p['deadline']):return
    if end>p['deadline'] or end>a.get('latest_finish',p['deadline']):return
    if not meets(s,a['guards']):return
    v=s.copy()
    for k,op,z in a['effects']:v[k]=z if op=='set' else s[k]+z
    if valid(p,v):return end,v

def decision(p,s,t,permitted):
    for k in range(p['deadline']-t+1):
        if s is None:break
        if meets(s,p['goal']) or any(a['id'] in permitted and act(p,t+k,s,a)
                                    for a in p['actions']):return k
        s=tick(p,s)

def best(p,permitted):
    queue=[set() for _ in range(p['deadline']+1)]
    queue[0].add(tuple(sorted(p['initial'].items())))
    for t,layer in enumerate(queue):
        seen=set()
        while layer:
            row=layer.pop()
            if row in seen:continue
            seen.add(row)
            s=dict(row)
            if meets(s,p['goal']):return t
            if t<p['deadline'] and (v:=tick(p,s)) is not None:
                queue[t+1].add(tuple(sorted(v.items())))
            for a in p['actions']:
                if a['id'] in permitted and (nxt:=act(p,t,s,a)):
                    t1,v=nxt
                    queue[t1].add(tuple(sorted(v.items())))

def expectations(p):
    certain={a['id'] for a in p['actions'] if a.get('enabled',True) is True}
    extra=[a['id'] for a in p['actions'] if a.get('enabled',True) is None]
    times=[best(p,certain|{k for k,b in zip(extra,bits) if b})
           for bits in product([0,1],repeat=len(extra))]
    label=('infeasible' if all(v is None for v in times) else 'unknown' if None in times
           else 'optimal' if len(set(times))==1 else 'feasible')
    return (label,times[0]),len(times),certain,certain|set(extra)

def witness(p,result):
    permitted={a['id']:a for a in p['actions'] if a.get('enabled',True) is True}
    t,s=0,p['initial']
    for name,start,end in result[2]:
        assert start==t and t<=end<=p['deadline']
        if name=='$idle':
            assert end>t
            for _ in range(t,end):
                s=tick(p,s)
                assert s is not None
        else:
            found,s=act(p,t,s,permitted[name])
            assert end==found
        t=end
    assert result[1]==t and dict(result[3])==s and meets(s,p['goal'])

def latch(dt,release,offset):
    reset=dict(id='reset',duration=dt,guards=[('f','eq',0)],
               effects=[('x','set',2*release+1),('f','set',1)])
    finish=dict(id='finish',duration=0,earliest=release,latest_start=release,
                guards=[('f','eq',1),('x','eq',2*release+1+2*offset)],effects=[('f','set',2)])
    return dict(initial=dict(x=0,y=3*release,f=0),deadline=release,
                bounds=dict(x=[0,4*release+1],y=[0,3*release],f=[0,2]),
                actions=[reset,finish],goal=[('f','eq',2)],idle=dict(x=2,y=-3))

rng=Random(119271)
def create():
    def guards(n):
        return [(k,rng.choice(list(cmp)),rng.randrange(-4,5)) for k in rng.sample('xy',n)]
    p=dict(bounds={k:[-4,4] for k in 'xy'},initial={k:rng.randint(-4,4) for k in 'xy'},
           deadline=rng.randint(1,9),idle=dict(x=rng.choice([-3,-2,-1,1,2,3]),y=rng.randint(-3,3)),
           actions=[],goal=guards(rng.randint(1,2)))
    for i in range(rng.randint(2,6)):
        a=dict(id=str(i),duration=rng.randint(0,3),guards=guards(rng.randint(0,2)),
               effects=[(k,rng.choice(['add','set']),rng.randint(-5,5))
                        for k in rng.sample('xy',rng.randrange(3))],
               enabled=rng.choice([True,None]) if i<2 else rng.choice([True,True,False]))
        for field in ['earliest','latest_start','latest_finish']:
            if rng.randrange(3)==0:a[field]=rng.randrange(10)
        p['actions'].append(a)
    return p
cases=[create() for _ in range(2000)]
for d,r,o in product([0,1,2],[8,11],[1,2,3,4]):
    p=latch(d,r,o)
    assert expectations(p)[0]==('optimal',r)
    cases.append(p)
assert len({json.dumps(p,sort_keys=True) for p in cases})==len(cases)
counts=Counter()
completions=0
events=Counter()
rows=[]
for p in cases:
    answer,n,known,possible=expectations(p)
    rows.append((p,answer))
    counts[answer[0]]+=1
    completions+=n
    for t in [0,rng.randrange(p['deadline']+1)]:
        for flag,avail in [(False,known),(True,possible)]:
            delay=decision(p,p['initial'],t,avail)
            events['none' if delay is None else 'later' if delay else 'now']+=1
            from controls import earliest
            assert earliest(p,p['initial'],t,flag)==delay
            for ar in methods:assert first_event(p,p['initial'],t,flag,ar)==delay
print(len(cases),completions,counts,events)

from bench import execute,modes,apply,satisfied
from search import solve,replay,unroll
from controls import earliest
from state_search import plan
checks=0
small=Counter()
for p,truth in rows:
    for mode in modes:
        result,metrics,dispatch=execute(p,mode,lib,methods[2])
        assert (result[0],result[1] if len(result)>1 else None)==truth,(p,truth,result)
        if len(result)>1:
            witness(p,result)
            replay(p,result,apply,satisfied)
            witness(p,(*result[:2],unroll(result[2]),result[3]))
            if 'f' in p['initial']:
                dt=p['actions'][0]['duration']
                off=p['actions'][1]['guards'][1][2]//2-p['deadline']
                end=p['deadline']-off
                assert ('reset',end-dt,end) in result[2]
        checks+=1
    for limit in [0,1,3]:
        for mode in ['direct','conventional']:
            out,logs=solve(p,mode,methods[0],apply,satisfied,limit=limit)
            assert sum(l['expanded'] for l in logs)<=limit
            if out[0] not in ['exhausted','feasible_exhausted']:
                assert (out[0],out[1] if len(out)>1 else None)==truth
            if len(out)>1:
                witness(p,out)
                assert out[1]==truth[1]
            small[out[0]]+=1
print('full results',checks,'small budgets',small)
q=latch(0,8,2)
q['initial']['x']=None
for mode in modes:
    assert execute(q,mode,lib,methods[2])[0]==('unknown',)

fraud=dict(bounds={'x':[0,2]},initial={'x':0},actions=[],deadline=1,
            idle={'x':2},goal=[('x','eq',1)])
assert best(fraud,set()) is None
r=('optimal',0.5,[('$idle',0,0.5)],[('x',1)])
try:replay(fraud,r,apply,satisfied)
except (AssertionError,ValueError):print('fractional witness rejected')
else:raise AssertionError('fractional witness accepted')
# Replace only the scalar projection in a private copy of first_event.
from types import FunctionType
from statistics import median
from time import process_time_ns,perf_counter_ns

def plain(window,start,delta,op,target,arith):
    lo,hi=window
    if delta==0:return window if cmp[op](start,target) else (1,0)
    if op=='eq':return max(lo,-((start-target)//delta)),min(hi,(target-start)//delta)
    if (op=='ge')==(delta>0):return max(lo,-((start-target)//delta)),hi
    return lo,min(hi,(target-start)//delta)

direct=FunctionType(first_event.__code__,dict(first_event.__globals__,restrict=plain))
def batch(func,ar):
    return [func(p,p['initial'],0,False,ar) for p in cases]
ref=batch(first_event,methods[0])
bench=[(direct,None),*((first_event,item) for item in methods)]
samples=[[] for _ in bench]
for i in range(7):
    for ix in rng.sample(range(len(bench)),len(bench)):
        t=process_time_ns()
        w=perf_counter_ns()
        ans=batch(*bench[ix])
        samples[ix].append((process_time_ns()-t,perf_counter_ns()-w))
        assert ans==ref
for tag,sample in zip(['integer','direct rational','composed','lowered'],samples):
    print(tag,'cpu and wall ms',*[round(median(a)/1e6,2) for a in zip(*sample)])
```
