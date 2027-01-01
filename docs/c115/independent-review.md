# Independent review of constrained routing

I reviewed the cumulative runtime and benchmarks separately from the implementer, in the same workspace. This is an exploratory AI review with reproducible checks. It is not blind confirmation or external peer review.

## Findings

1. I checked the final sorted-frontier implementation on **5,000** independently generated multigraphs and two targeted problems against unrestricted simple-path enumeration under two completions. The restored model agreed on every status, objective pair and returned witness. The panel included zero costs, cycles, parallel arcs, unreachable goals, exhausted time budgets, unknown attributes and identical endpoints. Results were 1,237 optimal, 27 feasible with unresolved optimality, 224 unknown and 3,514 infeasible.
2. I replayed the **136** routing records separately. The counts were 31 optimal, two feasible, eight unknown and 95 infeasible. The 64 sequential scheduling requests gave 38 optimal and 26 infeasible. Scheduling here selects among duration and energy modes in a fixed job order. It tests manual reformulation using the same operation.
3. All **144** Cycle 114 delivery and equipment records retained their original answers and traces. I recomputed the fixed-workload CPU and wall medians from their trial vectors. I also checked compact mode on all 144 legacy and 136 routing cases. It preserved every output except the trace, which it deliberately omits. Compare it separately from matched full-trace execution. Batch retention includes the returned results. Startup measurement covers repeated model construction in a running process. These figures do not measure cold interpreter startup or peak process memory.

## Why the dominance check is sound here

For a fixed parcel width, the available suffixes from a vertex are independent of the incoming edges. Replacing a prefix by one that costs no more time or energy preserves any feasible suffix. The retained frontier can be ordered by increasing energy with strictly decreasing time. The last lower-energy entry has the best time among those entries. An equal-energy entry still needs a separate check. Higher-energy entries dominated by a new arrival form one contiguous interval. Binary search can locate that interval, although inserting into the list may still move many elements.

All increments are nonnegative. Returning the first live target from the time-then-energy queue is sound. Deleting cycles never worsens the objective, so exhaustive simple-path enumeration suffices for the reviewer check. Negative energy, replenishment dependent on state, path-specific restrictions or changing apertures would require revisiting this reasoning. The trade-off control reaches a merge with costs (4,9), (6,3) and (9,1). Only the middle arrival permits the final (2,2) leg within 9 seconds and 7 joules.

## Missing measurements

In the optimistic completion, unknown costs vanish and unknown apertures just fit. In the pessimistic completion, each missing cost exceeds the corresponding cap and each missing aperture is zero. These are feasible extrema under independent nonnegative observations with no tighter bounds. A route in the pessimistic completion supplies a robust witness. Equality of the two optimal cost pairs certifies its optimality throughout. When only the optimistic world admits a feasible route, the correct answer is unknown. A better optimistic pair than the robust pair leaves the latter feasible without establishing optimality.

The initial implementation and its first oracle both treated a missing aperture as uncertain even at required width zero. The counterexample was a single otherwise known edge with costs (1,1), matching caps and zero required width. Every admissible aperture fits. I verified the correction through the operational interface.

## Before and after

The Cycle 114 control correctly exhibits a gap in the policy that chooses a fastest or least-energy path and checks the other constraint afterward. I also ran an independently supplied reformulation on the actual 32-record checkout at `930c155`. Expanding each vertex by energy spent allows the existing shortest-route operation to optimize time first, using integer cost `time * (budget + 1) + energy`. Intermediate edge vertices preserve parallel arc identity. The old operation reproduced all **136** statuses and cost pairs with this external transformation and two-completion reasoning. The transformation emitted **10,501** arcs in total over 2,071 input arcs, including sinks, edge identity vertices and both completions where needed.

That transformation was written by the reviewer. Cycle 114 did not derive it. Cycle 115 adds a practical reusable typed operation that directly accepts these histories. The experiment establishes a capability gain at the interface. It does not establish a new algorithm or a performance advantage over ordinary resource-state search. The stress test is a scaling diagnostic. Any timing comparison must account for input validation, witness construction, limits and replay under equivalent outputs.

## Reproduce

Run the following Python block in `docs/synthetic/cumulative` with assertions enabled. It reads checked-in data and does not modify it.

```python
import json
from random import Random
from collections import Counter
from model import load, Model
m=Model(json.loads(json.dumps(load().export())))
rng=Random(115977)
counts=Counter()
def audit(edges,source,target,budget,deadline,width):
    # Enumerate all simple edge paths in two completed worlds.
    def enumerate_paths(u,visited,hi,t=0,e=0,ids=()):
        if t>deadline or e>budget:return
        if u==target:
            yield t,e,ids
            return
        for k,a,b,c,j,w in edges:
            if a!=u or b in visited:continue
            if w is None:w=0 if hi else width
            if w<width:continue
            if c is None:c=deadline+1 if hi else 0
            if j is None:j=budget+1 if hi else 0
            yield from enumerate_paths(b,visited|{b},hi,t+c,e+j,ids+(k,))
    pessimistic=list(enumerate_paths(source,{source},True))
    optimistic=list(enumerate_paths(source,{source},False))
    if not optimistic:tag='infeasible'
    elif not pessimistic:tag='unknown'
    elif min(pessimistic)[:2]==min(optimistic)[:2]:tag='optimal'
    else:tag='feasible'
    out=m.call('algorithms.resource_route',edges,source,target,budget,deadline,width)
    assert out[0]==tag,(edges,source,target,budget,deadline,width,out,tag)
    if pessimistic:
        assert out[1:3]==min(pessimistic)[:2] and out[1:] in pessimistic
    counts[tag]+=1

audit([('fast','s','m',4,9,1),('middle','s','m',6,3,1),
       ('frugal','s','m',9,1,1),('end','m','t',2,2,1)],'s','t',7,9,1)
audit([('x','a','b',1,1,None)],'a','b',1,1,0)
for i in range(5000):
    nodes='abcdef'
    def draw(n):
        return None if i%2 and rng.randrange(5)==0 else rng.randrange(n)
    edges=[(str(k),rng.choice(nodes),rng.choice(nodes),draw(5),draw(5),draw(4))
           for k in range(rng.randrange(21))]
    audit(edges,'a',rng.choice(nodes),rng.randrange(12),rng.randrange(-1,12),rng.randrange(4))
print(counts)

from pathlib import Path
from statistics import median
base=Path('../../c115')
totals=Counter()
for name,problem,logged,cpu,verify in map(json.loads,(base/'route-results.jsonl').read_text().splitlines()):
    f={k:v[1] for k,v in problem['facts'].items()}
    audit(f['graph'],f['source'],f['target'],f['budget'],f['deadline']-f['release'],f['objects'][0][1])
    assert json.loads(json.dumps(m.solve(problem)))==logged
    assert json.loads(json.dumps(m.solve(problem,trace=False)))=={**logged,'trace':[]}
    totals[logged['values']['route'][0]]+=1
print(totals)
for snapshot in ('before','after-route','before-paired','after','compact'):
    profile=json.loads((base/(snapshot+'.json')).read_text())
    assert profile['cases']==144
    for j,k in enumerate(('cpu','wall')):
        assert median(pair[j] for pair in profile['trial_ns'])==profile[k+'_median_ns']
last=[json.loads(row) for row in (base.parent/'c114'/'cases.jsonl').read_text().splitlines()]
legacy=[(r[2],r[4]) for r in last if r[1]]
legacy.extend((t,a) for i,t,a in map(json.loads,(base.parent/'c114'/'hoist.jsonl').read_text().splitlines()))
for t,a in legacy:
    assert json.loads(json.dumps(m.solve(t)))==a
    assert json.loads(json.dumps(m.solve(t,trace=False)))=={**a,'trace':[]}
print(len(legacy),'legacy records')
for seed,p,a,_ in map(json.loads,(base/'scheduling.jsonl').read_text().splitlines()):
    f={k:v[1] for k,v in p['facts'].items()}
    audit(f['graph'],f['source'],f['target'],f['budget'],f['deadline']-f['release'],0)
    assert m.solve(p)['values']['route']==a
print('Including routing log and schedule checks:',counts)
```

Run the second block in a separate process from the Cycle 114 cumulative directory at `930c155`, passing the absolute path of the Cycle 115 `docs/c115` directory as the first argument.

```python
import json,sys
from pathlib import Path
from model import load
base=Path(sys.argv[1])
m=load()
assert len(m.records)==32
def old_policy(rows,start,end,B,D,W):
    # Encode energy in the vertex. Time has higher priority than all spent-energy values.
    def expand(pessimistic):
        graph=[]
        steps={}
        for k,u,v,t,j,w in rows:
            if w is None:w=0 if pessimistic else W
            if w<W:continue
            if t is None:t=max(0,D+1) if pessimistic else 0
            if j is None:j=B+1 if pessimistic else 0
            for spent in range(B-j+1):
                mid=repr(('edge',k,spent))
                steps[mid]=(u,v,t,j)
                graph.append((repr(('place',u,spent)),mid,t*(B+1)+j))
                graph.append((mid,repr(('place',v,spent+j)),0))
        for spent in range(B+1):
            graph.append((repr(('place',end,spent)),'sink',0))
        result=m.call('algorithms.shortest_route',graph,repr(('place',start,0)),'sink')
        if result is None:return None,len(graph)
        t,j=divmod(result[0],B+1)
        at,cost,energy=start,0,0
        for node in result[1][1:-1:2]:
            u,v,dt,dj=steps[node]
            assert at==u
            at,cost,energy=v,cost+dt,energy+dj
        assert (at,cost,energy)==(end,t,j)
        return ((t,j) if t<=D else None),len(graph)
    worst,n=expand(True)
    best,k=expand(False) if any(None in edge for edge in rows) else (worst,0)
    if best is None:return ('infeasible',),n+k
    if worst is None:return ('unknown',),n+k
    return (('optimal' if best==worst else 'feasible'),*worst),n+k

new_edges=inputs=0
for name,p,result,_,_ in map(json.loads,(base/'route-results.jsonl').read_text().splitlines()):
    f={k:v[1] for k,v in p['facts'].items()}
    check,count=old_policy(f['graph'],f['source'],f['target'],f['budget'],f['deadline']-f['release'],f['objects'][0][1])
    assert list(check)==result['values']['route'][:3]
    new_edges+=count
    inputs+=len(f['graph'])
print(inputs,new_edges)
```
