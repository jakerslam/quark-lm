# Independent Cycle 116 review

I reviewed commit `f1dd6cd` in the same workspace as the implementer. These are exploratory checks by a separate AI reviewer. I independently specified the capacity-limited cycle and the noncommuting zero-time probe. The former also appears in the development corpus. External validation remains open.

## Findings

- **2,000 additional finite systems** agreed with an exact-time enumerator across 6,608 concrete availability assignments. I observed 926 optimal, 984 infeasible, 85 unknown and 5 feasible with unresolved optimality. I replayed each returned witness from its initial values and verified intermediate bounds, the goal, elapsed time and final state. Full-history and parent-pointer searches agreed. Expansion limits 0, 1 and 3 were separately enforced across both search passes.
- **Two ordering checks** show why current state matters. At charge four out of five, a two-unit charge would overflow. Spending one unit on a detour and returning allows that charge and the five-unit exit. The later return with less stored energy is essential. In another world, the operations that set a register to one and add two each execute once at zero cost. Only setting before adding achieves three. The search correctly preserved both orders.
- **193 published rows** replayed against the same independent enumerator. At the first checkpoint the 64 access rows represented only nine different problems, so those 193 rows contained 138 distinct worlds. Scheduling and charging each used 64 unique inputs. Count repetitions separately from breadth.
- **Previous-model control.** With the actual Cycle 115 checkout at `e7eb285`, I externally enumerated the bounded state vectors and inserted action vertices to preserve their identities. The old shortest-route operation reproduced every status and minimum elapsed time after this manual reformulation. I emitted 29,507 graph arcs over the 193 initial rows, including terminal and action vertices and extra completion graphs. The old operation did not derive those inputs. The new operation accepts the guarded actions directly.

## Soundness and boundaries

A strictly earlier arrival at an identical full vector can reproduce every suffix under time-independent action semantics and a deadline. This argument does not compare different resource vectors. Rejecting equal-time repeats gives termination even for zero-cost cycles. A requested release time or changing price would require encoding enough state or a different argument. An early prototype ignored unknown action fields. The reviewed compiler rejects these, preventing silent disregard of unsupported restrictions.

The two availability extremes work here because every transition under a known action has unchanged effects and cost when optional actions are added. A known witness remains valid in all completions. The all-enabled optimum supplies a lower bound. Matching times certify minimum elapsed time regardless of tie order. If the optimistic search exhausts its allowance, `feasible_exhausted` preserves a known witness without assuming optimality. The stronger conclusions do not extend automatically to uncertain effects, mutually exclusive optional actions or changing costs.

Any missing initial value currently yields unknown. In my zero-duration test the first selected action overwrites an unknown register before its value matters. Returning unknown is conservative even there. Limited search, missing data and proven infeasibility must stay distinct.

The implementation and supplied eager verifier both use priority queues and the same completion argument. My independent checker instead enumerates each assignment of optional actions, keeps separate states at each elapsed time and computes the full zero-duration closure. It does not compare resource histories or assume earlier-time dominance. The schema is supplied. This establishes conventional finite planning capability without demonstrating autonomous action discovery or computational superiority.

## Replay

Run the first block from the Cycle 116 directory `docs/synthetic/cumulative` with Python and assertions enabled. It loads a JSON-restored dependency closure and reads the benchmark without rewriting it.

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
            for a in p['actions']:
                if a['id'] not in allowed:continue
                end=t+a['duration']
                if end>cap:continue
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
            for k in out[2]:
                assert k in observed
                a=ops[k]
                t+=a['duration']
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

rng=Random(116057)
totals=Counter()
completions=0
for i in range(2000):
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
    p=dict(bounds={k:[0,2] for k in keys},initial={k:rng.randrange(3) for k in keys},
           deadline=rng.randrange(7),actions=actions,goal=guards(rng.randint(1,3)))
    tag,worlds=check(p)
    totals[tag]+=1
    completions+=worlds
print(completions,totals)

def op(name,guards,effects,dt=1):
    return dict(id=name,duration=dt,guards=guards,effects=effects)
cycle=dict(bounds={'at':[0,2],'charge':[0,5]},initial={'at':0,'charge':4},goal=[('at','eq',2)],deadline=4,
           actions=[op('detour',[('at','eq',0)],[('at','set',1),('charge','add',-1)]),
                    op('return',[('at','eq',1)],[('at','set',0)]),
                    op('recharge',[('at','eq',0)],[('charge','add',2)]),
                    op('exit',[('at','eq',0)],[('at','set',2),('charge','add',-5)])])
ordered=dict(bounds={'A':[0,1],'B':[0,1],'gain':[0,3]},initial={'A':0,'B':0,'gain':0},
             goal=[('gain','eq',3),('A','eq',1),('B','eq',1)],deadline=0,
             actions=[op('boost',[('B','eq',0)],[('gain','add',2),('B','set',1)],0),
                      op('prime',[('A','eq',0)],[('gain','set',1),('A','set',1)],0)])
for p in (cycle,ordered):
    check(p)
    print(m.call('algorithms.guarded_plan',p,100))
assert m.call('algorithms.guarded_plan',dict(cycle,deadline=3),100)[0]=='infeasible'
assert m.call('algorithms.guarded_plan',dict(ordered,initial={'A':0,'B':0,'gain':None}),100)[0]=='unknown'

from pathlib import Path
logs=Path('../../c116/results.jsonl').read_text().splitlines()
distinct={}
summary=Counter()
for row in logs:
    family,req,answer,cpu,stats=json.loads(row)
    p=req['facts']['world'][1]
    distinct.setdefault(family,set()).add(json.dumps(p,sort_keys=True))
    tag,_=check(p)
    assert tag==answer[0] and m.solve(req,trace=False)['values']['solution']==answer
    summary[family,tag]+=1
print({k:len(v) for k,v in distinct.items()},summary)
```

Run the following independent before-control from a separate checkout of Cycle 115 at `e7eb285`, also under `docs/synthetic/cumulative`. Pass the absolute path of the Cycle 116 `results.jsonl` file as the first argument to Python after the script name.

```python
from pathlib import Path
from model import load
from itertools import product
import json,sys
m=load()
assert 'algorithms.guarded_plan' not in m.records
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


def baseline(p,optimistic):
    graph=[]
    slots=sorted(p['bounds'])
    def at(state):
        return repr(('vector',tuple(state[k] for k in slots)))
    for vec in product(*(range(p['bounds'][k][0],p['bounds'][k][1]+1) for k in slots)):
        state=dict(zip(slots,vec))
        if holds(state,p['goal']):graph.append((at(state),'sink',0))
        for a in p['actions']:
            enabled=a.get('enabled',True)
            if enabled is False or (enabled is None and not optimistic):continue
            nxt=change(p,state,a)
            if nxt is None:continue
            bridge=repr(('operation',vec,a['id']))
            graph.extend([(at(state),bridge,a['duration']),(bridge,at(nxt),0)])
    route=m.call('algorithms.shortest_route',graph,at(p['initial']),'sink')
    return (route[0] if route and route[0]<=p['deadline'] else None),len(graph)
total=0
rows=Path(sys.argv[1]).read_text().splitlines()
for line in rows:
    _,req,answer,_,_=json.loads(line)
    p=req['facts']['world'][1]
    known,n=baseline(p,False)
    possible,k=(baseline(p,True) if any(a.get('enabled',True) is None for a in p['actions']) else (known,0))
    total+=n+k
    status=('infeasible' if possible is None else 'unknown' if known is None else
            'optimal' if known==possible else 'feasible')
    assert answer[0]==status
    if known is not None:assert known==answer[1]
print(len(rows),total)
```
