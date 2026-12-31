# Independent pre-lock review

I reviewed the component model, raw breadth-first oracle, regression, pilot runner and constraint control before any evaluation seeds were available to me. My executions covered only development seeds 0–7 and separately constructed checks. This is a second review in the same workspace. External validation remains open.

## What checked out

For 2,000 deterministic four-bit systems I compared regression with exact depth-by-depth enumeration. The systems included arbitrary subsets of initial values, joint goals, cyclic transitions, actions with multiple writes, destructive interference and empty conditions. I interrupted each investigation after one expansion and continued in blocks of three, sharing a regression cache across systems. All statuses and minimum lengths agreed and all returned witnesses replayed. On eight two-component development worlds, regression also matched the raw oracle, with five solves and three scoped impossibilities.

Within the declared fragment, a useful final action must achieve at least one pending literal, preserve all untouched literals, and avoid contradicting another requested effect. Regression adds its preconditions simultaneously to the untouched conjunction. Alternative achievers belong to separate branches. Unit costs, deterministic constant writes and time-independent guards let a breadth-first agenda discard a repeated conjunction reached at greater depth. This is conventional goal regression. Reusing a transformation keyed by the goal, preconditions and effects is exact syntactic reuse over planner slots. A cache hit alone proves neither discovery nor transfer under a new variable binding.

## Corrections and scope

- A development version collapsed contradictory untouched literals into one dictionary entry. From initial `(1,0)`, a sole action writing slot 1 to 1 incorrectly appeared to satisfy `((0,0),(0,1),(1,1))`. The corrected investigation reports contradiction. It rejects unknown initial values and actions with duration or timing outside the fragment. Call the public investigation on well-formed known actions. The lower-level transformation assumes a consistent input conjunction.
- The initial generator allowed every component to occupy the same zero coordinate, making a generic solution available whenever the deadline allowed. The revised larger fixtures use asymmetric tracks. Adding components changes the number of summed contributions and the size of the finite grounding. The adapter supplies assembly grouping, the signed sum and the clearance test explicitly.
- The physics is a static moment test on independent supported rigid beams. Positive vertical forces act at signed coordinates relative to their own pivot. Coordinates are in dm and moments in N·dm. Clearance applies to each component coordinate at passage. Coincident points and arbitrary repositioning are allowed, with no energetic or collision model. Under these assumptions, minimizing changed coordinates per assembly and summing their costs is an exact conventional control. It does not extend automatically to coupled motion.
- The raw oracle works directly on component records without the binder, executable pack or regression. It independently checks state transitions and witnesses. The algebraic control tests the same balance condition as weighted position sum equal to pivot times total force. All methods share the supplied idealizations.

## Unknown force checks

I constructed a single assembly with positions `(-2,)`, `(0,)`, `(0,1,2)`, forces unknown, 1 and 1 N, pivots −1, 0, 1, clearance 3, deadline 3 and no bypass. All four completions solve, with minimum lengths 2, 2, 3 and 3. No shared plan works. The unknown force would need zero lever arm to cancel from all four equations, but −2 is outside the pivot domain. The dynamic binder correctly abstained.

A single unknown force constrained to coordinate zero also produced an abstention, even though all four completions admit the same immediate pass at pivot zero. The current unknown propagation is conservative. Distinguish a missing observation from demonstrably necessary information. The raw numeric oracle must be run separately on concrete completions. Agreement that every completion is solvable does not authorize an arbitrary witness.

## Interpretation of the evaluation

The 10,000-expansion cap bounds agenda work. Full rule materialization and the separate algebraic enumeration use different units of work. Report their costs explicitly and count restoration once when nested in elapsed search time. The bypass supplies an independently sufficient alternative and can mask a failed mechanical route. Failure under forced commitment is a policy failure, not a proof that the original goal was impossible. Seed-matched families share random draws. They test changes in arrangement within one supplied transition grammar. Preserve disagreements and budget exhaustion separately from physical impossibility.

## Repeat the checks

Run this block with Python from `docs/c108` and assertions enabled.

```python
from model import Problem,make,library,compile,AggregatingBinder
from engine import Action
from oracle import evaluate
from regression import Investigation
from itertools import product
from dataclasses import replace
from random import Random
rng=Random(8)
def test(p):
 states={p.initial}
 for depth in range(p.deadline+1):
  if any(all(s[k]==v for k,v in p.goal) for s in states):return 'solved',depth
  nxt=set()
  for s in states:
   for a in p.actions:
    if all(s[k]==v for k,v in a.requires):
     t=list(s)
     for k,v in a.writes:t[k]=v
     nxt.add(tuple(t))
  states=nxt
 return 'impossible',None
def facts():
 return tuple((i,rng.randrange(2)) for i in range(4) if rng.randrange(2))
cache={}
for i in range(2000):
 p=Problem(tuple(rng.randrange(2) for k in range(4)),facts(),rng.randrange(6),
           tuple(Action(str(j),facts(),facts()) for j in range(10)))
 q=Investigation(p,reuse=cache)
 a=q.advance(1)
 while a[0]=='budget':a=q.advance(3)
 assert a[:2]==test(p)
 if a[0]=='solved':
  x=list(p.initial)
  for name in a[2]:
   op=p.actions[int(name)]
   assert all(x[k]==v for k,v in op.requires)
   for k,v in op.writes:x[k]=v
  assert all(x[k]==v for k,v in p.goal)
print('2000 independent systems checked')
lib=library()
for seed in range(8):
 w=make(seed,2)
 rules,domains,p=compile(w)
 binder=AggregatingBinder(rules,domains,lib,'static')
 p=replace(p,actions=tuple(binder.materialize()))
 out=Investigation(p).advance(10000)
 assert out[:2]==evaluate(w)
 if out[0]=='solved':assert out[1]==evaluate(w,out[2])
 print(seed,out[:2])
from model import World,Component,Dynamic
def make_unknown(places):
 return World(tuple(Component(str(i),'main',1 if i else None,x) for i,x in enumerate(places)),(-1,0,1),3,3,False)
def check(places):
 w=make_unknown(places)
 rules,domains,p=compile(w)
 b=AggregatingBinder(rules,domains,lib,'projected')
 print('missing',Dynamic(p,b).run(10000))
 rows=[]
 for f in range(1,5):
  row=replace(w,components=(replace(w.components[0],force=f),*w.components[1:]))
  rows.append(evaluate(row))
 print('resolved',rows)
check(((-2,),(0,),(0,1,2)))
check(((0,),))
p=Problem((1,0),((0,0),(0,1),(1,1)),1,(Action('do',(),((1,1),)),))
print('conflicting', Investigation(p).advance(3))
```

