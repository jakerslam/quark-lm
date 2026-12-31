# Independent methods review of Cycle 107

I reviewed the prototype separately from its author in the same workspace. I sent initial guard and fixture feedback before evaluation and rechecked corrections during the run. My own executions were restricted to development cases and malformed synthetic rules. I did not inspect the held-out results. This review supports exploratory evaluation. It is not an externally replicated or blinded confirmation.

## Dynamic guard checks

All **288 development state configurations** across lever seeds 0–7 agreed on the exact set of applicable operations under independent arithmetic, static materialization, demand, projected cache, full-state cache and filtered join. All 32 dynamic planner runs agreed with the raw-fact oracle on status and optimal length. I checked all 96 valid input tuples of `mechanics.balance_at` via the equivalent centre-of-force equation. This model concerns opposing vertical point loads on a massless rigid lever. Forces are in N, coordinates in dm and the fulcrum lies strictly between the loads. The gate checks equilibrium when passed. Intermediate imbalances while adjusting the supported mechanism are permitted.

Three defects in the development binder admitted a one-step witness from unknown information or a non-Boolean quantity. A rule could omit a slot dependency, supply a literal missing value or use an integer-valued sum as a guard. The revised implementation rejected all three probes. Projected cache reuse requires complete read sets, unique identities, immutable definitions and a fresh binder for a changed world. Different state keys avoid stale hits. No evidence here establishes incremental maintenance across world edits.

An unresolved check is represented by a requirement on the unknown slot, which the pinned planner treats as grounds for abstention. This depends on the generated singleton sensor domain, a sensor that never changes and complete slot dependencies. Do not generalize that encoding to arbitrary missing values, mixed known and unknown alternatives in static tables, or delayed sensing without separate tests.

## Methodological limits

- The reference independently implements unit-time breadth-first search and witness replay from raw world facts. It consumes no generated schema or expression evaluation. It shares the same family conventions, geometry and interpretation of equilibrium. The oracle cannot adjudicate missing physical assumptions.
- The schema supplies all possible control settings, movement edges, explicit guard identities, the clearance rule at node 1 and equilibrium gating at terminal edges. It supplies no plan. The dynamic arms avoid precomputing all guard combinations. They still receive the operation templates and their relevance conditions.
- The full-state cache has little opportunity to hit after shortest-path deduplication. The filtered join is a more informative control, sharing the same evaluator and projected memoization. Treat any difference as a binding implementation effect. The oracle is independently implemented but does not establish a matched CPU comparison.
- Pilot execution excludes clearance and coupled families. Their topology and rule combinations were nevertheless specified by the researcher. They are implementation holdouts with a common room-reachability objective. Closed and unknown are sensor interventions. The same 24 seed labels across families are related samples. No evidence follows for blind task discovery or explicit intermediate-goal acquisition.
- The frozen guard removes sensitivity to pivot and load position. Losing a solution under freezing can demonstrate that recomputation matters. The static arm is an important positive control, since an exhaustive table also represents state dependence. Unit-action deadlines test path length, without modelling motion dynamics.
- Cost estimates include trace collection when the binder appends records. A serialized subset of the agenda is insufficient evidence of recovery or retained resident memory. Assertion failure before writing a row requires preserving the diagnostic separately.

## Independent reviewer challenge

I supplied this fixture before examining any evaluation output. It changes where a narrow bypass reconnects. Use the ordinary goal and all existing laws. Test the base, a four-step deadline, an unknown sensor, and an aperture edit widening the edge from 2 to 3 to width 3. The cases provide no prescribed intermediate goals.

```python
World("coupled", 1, 3,
      ((0,2,4,5), (2,1,4,4), (1,3,4,5), (2,3,2,5), (0,3,2,3)),
      5, True, 3, 4)
```

## Replay my development check

Run this block in `docs/c107` with assertions enabled.

```python
from engine import Binder,Dynamic,Problem,Search,Rule
from pack import load
from worlds import fixture,schema
from oracle import solve
from itertools import product
lib=load()
checks=reports=0
for f,p,e,x in product(range(1,5),(2,3),range(1,5),range(4,7)):
 assert lib.call('mechanics.balance_at',f,p,e,x) == ((f+e)*p == e*x)
for seed in range(8):
 w=fixture(seed,'lever')
 rules,start,domains,goal=schema(w)
 dynamic=Binder(rules,domains,lib,'demand')
 join=Binder(rules,domains,lib,'join')
 conventional=Binder(rules,domains,lib,'conventional')
 projected=Binder(rules,domains,lib,'projected')
 static=tuple(Binder(rules,domains,lib,'static').materialize())
 for state in product(*domains):
  row={a.name for a in static if all(state[k]==v for k,v in a.requires)}
  assert row=={a.name for a in dynamic.at(state)}=={a.name for a in projected.at(state)}
  p,x,u,_,sensor=state
  allowed=set()
  if u==0:
   allowed.update({'pivot/2','pivot/3','weight/4','weight/5','weight/6'})
  for j,(a,b,width,height) in enumerate(w.arcs):
   if a==u and w.width<=width and w.height<=height and (b!=2 or sensor and (w.weight+w.effort)*p==w.effort*x):
    allowed.add('move/'+str(j))
  assert allowed==row=={a.name for a in join.at(state)}=={a.name for a in conventional.at(state)}
  checks+=1
 for binder in (dynamic, projected, join, conventional):
  result=Dynamic(Problem(start,goal,w.deadline,()),binder).run(10000)
  assert result[:2]==solve(w)
  reports+=1
print(checks,reports)
for guards in [(("eq",("slot",0),1),), (("eq",None,1),), (("math.add",1,1),)]:
 try:
  invalid = Rule('open',(),guards,((1,1),))
  candidate = Binder([invalid],((None,),(0,1)),lib,'projected')
  Dynamic(Problem((None,0),((1,1),),3,()),candidate).run(20)
 except ValueError:
  continue
 raise AssertionError(guards)
```
