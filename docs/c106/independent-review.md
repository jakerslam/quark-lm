# Independent implementation review of Foundations 106

**Finding.** A conventional lifted join reproduced every measured operation count of the demand arm on the published panel. There is strong evidence for avoiding eager enumeration on the sparse workload. No acquired knowledge is necessary for this result. The comparison supports the conventional explanation for this mechanism, leaving the broader compounding hypothesis open.

I reviewed commit `990fc10` separately from the implementation in the same workspace. This is an exploratory replication on known cases. It is neither a held-out test nor external validation. I did not change the baseline.

## Conventional challenge

I replaced movement generation with a separately written join. It indexes edges by source, optionally restricts destination rooms by a reverse fixed point, and memoizes scalar expressions by name and arguments. It uses the same supplied library, fixed actions, priority queue, state interface, horizon, 10,000 expansion cap and witness validator. It receives no oracle output for reasoning. It does not need the original partial-binding machinery or full movement-row cache for these cases, which always supply the four movement bindings. Missing clearance is still an unresolved guard.

All 120 cases matched the raw-fact oracle for status and optimum. Both arms produced identical witnesses, expansion counts, action inspections, candidate bindings, action constructions and top-level scalar executions for each case. The counts below are per query. CPU includes index construction, search, verification and packet serialization. Both arms use a validated warm model. Case generation and oracle enumeration are excluded.

|Published panel|Demand ms|Conventional ms|Bindings|Movement actions|Scalar calls|
|---|---:|---:|---:|---:|---:|
|Sparse|3.779|3.499|682.9|202.45|37.5|
|Dense|0.856|0.851|130|130|5.7|
|Normal|1.796|1.676|250.9|114.45|32.4|
|Coupled|0.740|0.697|42.4|21.15|14.4|
|Small impossible|0.060|0.053|0|0|0|
|Missing clearance|0.495|0.462|32.35|25|16.1|

CPU values are means of 20 case medians over six order-balanced runs per case using Python 3.12.14. The control takes a simpler path when the graph restriction is disabled. Small timing differences cannot establish superiority. Since both arms use the same planner, this tests grounding independently of planner choice.

## Cross-checks and threats to inference

- **Reproduction.** All 600 published arm outcomes agreed with separate raw-fact enumeration. The campaign replay in [replay-study.txt](replay-study.txt) also reproduces the sparse count gap of 15,720.6 versus 202.45 actions. Its sparse warm eager and demand times are 356.95 and 4.976 ms, compared with 321.26 and 4.447 ms originally. The coupled timing order reverses. Demand and lifted moved from 0.909 and 0.841 ms to 0.895 and 0.911 ms. One run per arm per seed cannot establish a small speed difference. The six panels reuse the same 20 seed labels. Repeated timings and related panels do not constitute independent histories.
- **Selection.** Sparse adds 40 identical objects excluded from final delivery and 32 disconnected parallel arcs. Dense allows one deliverable object and a one-hop goal. Coupled plants a viable route. The room filter removed zero edges everywhere except small impossible, where it removed all 40 edges across 20 cases. The large sparse win comes from binding at visited states and scalar caching. Inspection disables the room filter on that panel. Room 5 is a supplied domain constant.
- **Fairness.** Warm eager reloads no library but rebuilds every action on every case. All modes pay for a backwards graph closure even when ignored. The lifecycle four-key index still scans movement rows in ordinary postings to discard them. Lifted serializes retained rows while demand omits them. The snapshot omits some search state and has no demonstrated resumption guarantee. These measurements do not predict steady-state costs for persistent eager indexes.
- **Accounting.** The main experiment excludes oracle evaluation, whereas the lifecycle query timer includes it. Revision timing starts after rebuilding the planner and ends before replay. Reusable movement keys describe state bindings, which can map to no valid action. The main execution counter covers movement calls, excluding nested expression calls, fixed-action compilation and witness reconstruction. Serialized packet length excludes resident memory. No common end-to-end saving follows from combining these timings.
- **Revision.** All 48 selectively revised answers agreed with rebuilding and the raw oracle. Of 3,938 retained keys, 3,476 were requested by the fresh search. Reuse saved 6,846 movement candidate inspections. The edit discarded 288 keys and changed status or finish time in only two cases. All edits narrowed the first edge and kept scalar definitions fixed. The source-based rule assumes immutable object attributes and definitions, and rebuilds the search frontier. Evidence does not extend to version changes, object edits or arbitrary graph revisions.
- **Oracle and cross-domain semantics.** The direct oracle separately enumerates clock states using raw movement facts. It treats an otherwise feasible unknown edge as grounds to abstain when no known solution exists. This does not imply a proof of feasibility under a completion. Phase II feeds the oracle already filtered edges and eligible objects. I recovered 29 full, 35 object-relaxed, 37 geometry-relaxed, 29 resource-relaxed and 29 time-relaxed solves. The geometry adapter applies a worst-case height test over every object and both orientations. An oversized ineligible object can exclude an edge that would fit the chosen object. Eligibility and geometry changes establish effects under this supplied policy only. The oracle cannot independently validate the intended policy. The additional fuel and time filters have no demonstrated incremental coverage benefit.
- **Inference.** To attribute a future gain to acquired knowledge, both systems need the same lawful projections, answer-cache policy, proof requirements, persistent storage obligations and revision opportunities. Charge derivation, validation, invalidation and rebuilding. Use independent held-out histories, report censored outcomes and separate exact-ID lookup from semantic selection. Two differently named arms with identical code establish parity by construction. They cannot alone establish performance against a strong independent implementation.

## Reproduce the conventional challenge

Run the following Python block in `docs/f106` using `python -B`. The two timing columns are followed by expansions, inspections, bindings, constructions and top-level calls. The script reads the baseline without regenerating any artifacts.

```python
from study import cases, library_for, build, oracle, reproduce
from activation import Activated, Action, compile_case
from collections import defaultdict, Counter
from dataclasses import replace
from statistics import mean, median
from time import process_time_ns as clock
import pickle

class Join:
    def __init__(self, c, lib):
        self.c, self.lib = c, lib
        self.calls, self.cache = {}, {}
        self.edges, self.counts = defaultdict(list), Counter()
        uncertain = any(e[3] is None for e in c.edges)
        keep = {5}
        if not (uncertain or c.inspect):
            while True:
                new = {u for _,u,v,*_ in c.edges if v in keep} - keep
                if not new:
                    break
                keep.update(new)
        for e in c.edges:
            if uncertain or c.inspect or e[2] in keep:
                self.edges[e[1]].append(e)

    def scalar(self, name, *args):
        k = name, args
        if k not in self.calls:
            self.counts['expression_executions'] += 1
            self.calls[k] = self.lib.call(name, *args)
        return self.calls[k]

    def at(self, state):
        i,u,r,f = state[:4]
        if i == -1:
            return
        for j,_,v,w,dt,fee,t,z in self.edges.get(u, ()):
            self.counts['candidate_bindings'] += 1
            if f < fee:
                continue
            if w is not None and not self.scalar('spatial.fit', *self.c.objects[i], r, w):
                continue
            after = self.scalar('math.sub', f, fee) if fee else f
            self.counts['constructed'] += 1
            pre = ((1,u),(0,i),(2,r),(3,f))
            yield Action(f'edge {j} {i} {r} {f}',pre if w is not None else pre+((6,1),),
                         ((1,v),(3,after)),dt,t,z)

def run(c, lib, arm, truth):
    start = clock()
    if arm:
        m = Join(c, lib)
        p = compile_case(replace(c, edges=()), lib)
        if any(e[3] is None for e in c.edges):
            p = replace(p, initial=p.initial[:-1]+(None,))
        s = Activated(p, m)
    else:
        s,m = build(c, lib, 'demand')
    result = s.run(12)
    if result[0] == 'budget':
        result = s.run(10000-s.expansions)
    assert result[:2] == truth
    if result[0] == 'solved':
        assert reproduce(s,c,lib,result[2]) == result[1]
    packet = pickle.dumps((s.problem,m.edges,m.cache,m.calls,s.best,s.parent,s.queue))
    ms = (clock()-start)/1e6
    return ms,(result,s.expansions,s.inspections,
               *(m.counts[k] for k in ('candidate_bindings','constructed','expression_executions')))

lib = library_for('resource')
times = defaultdict(list)
work = defaultdict(list)
for panel,seed,c in cases():
    truth = oracle(c)
    pairs = []
    for j in range(6):
        row = {a:run(c,lib,a,truth) for a in [(seed+j)%2,1-(seed+j)%2]}
        assert row[0][1] == row[1][1]
        pairs.append([row[a][0] for a in (0,1)])
    times[panel].append(tuple(map(median,zip(*pairs))))
    work[panel].append(row[0][1][1:])
for p in sorted(times):
    print(p, *(round(mean(x),3) for table in [times[p],work[p]] for x in zip(*table)))
```

## Reproduce the stored-result and revision checks

Run separately in the same directory. The original Phase II definitions must already be present, as in the published checkout.

```python
from activation import build
from domain import generate,library_for
from domain_oracle import oracle
from dataclasses import replace
from collections import Counter
from phase2 import integrate
from library import load_model
from study import cases
import json,gzip
counts=Counter()
lib=load_model('phase2')
for seed in range(10800,10848):
    c=generate("resource",seed)
    a,*b=c.edges
    revised=replace(c,edges=((*a[:3],1,*a[4:]),*b))
    before,old=build(c,lib,'lifted')
    before.run(10000)
    after,new=build(revised,lib,'lifted')
    new.cache={k:v for k,v in old.cache.items() if k[1]!=a[1]}
    kept=set(new.cache)
    new.calls=old.calls.copy()
    result=after.run(10000)
    fresh,f=build(revised,lib,'lifted')
    assert result[:2]==fresh.run(10000)[:2]==oracle(revised)
    counts['changed status or time'] += result[:2]!=before.result[:2]
    counts['retained'] += len(kept)
    counts['read again'] += len(kept & f.cache.keys())
    counts['dropped'] += len(old.cache)-len(kept)
    counts['moved candidate calls saved']+=f.counts['candidate_bindings']-new.counts['candidate_bindings']
print(counts)
data=json.loads
rows=[data(line) for line in gzip.open('raw.gz')]
for name,seed,c in cases():
    _,m=build(c,lib,'demand')
    counts[name,'removed edges']+=len(c.edges)-m.counts['edges_indexed']
    for row in rows:
        if row[:2]==[name,seed]:
            assert tuple(row[3][:2])==oracle(c)
print(counts)
for seed in range(10700,10780):
    for variant in (None,'objects','geometry','resource','time'):
        c=integrate(lib,seed,variant)
        res=oracle(c)
        counts[variant,res[0]]+=1
print(counts)
```
