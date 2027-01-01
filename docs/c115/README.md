# Cycle 115 · Capability expansion and intelligence density

**The cumulative model can now find the quickest certified route within separate time, energy and clearance constraints.** It preserves alternative resource histories at a merge and leaves optimality unresolved when missing observations could improve a verified route. The same operation solves fixed-order scheduling with alternative duration and energy modes.

[Operational model](../synthetic/cumulative/README.md) · [Example request](route-example.json) · [Independent review](independent-review.md) · [Foundations 115](../f115/README.md)

## Before and after

The verified parent is Cycle 114 at 930c15568fd8a53b9bd99a46f1a0190ff960938e. Its built-in shortest-path recipe could optimize time or energy separately. On the preserved gap example, the fastest route costs 16 J on a 7 J budget and the cheapest-energy path takes eight seconds against a five-second deadline. A four-second, six-joule alternative is feasible. A second control reaches the same vertex with three cost histories. Only the middle arrival allows the final leg, which the shipped model finds in eight seconds using five joules.

The independent reviewer also reformulated every routing case for the unchanged Cycle 114 shortest-path operation. It expanded vertices by energy spent, added edge identity nodes, and handled unknown observations outside the model. All 136 statuses and objective pairs matched. The reformulation generated 10,501 arcs from 2,071 input arcs. The capability gain is direct availability through the typed model interface. The algorithm is conventional.

|Dimension|Before|After|Practical change|
|---|---|---|---|
|Verified evaluation corpus|144 prior requests|144 exact regression replays + 136 constrained routes + 64 schedules|Two new input families with scoped oracle checks|
|Problem-solving depth|Optimize one additive route cost and check constraints afterward|Jointly search feasible time/energy histories with edge clearance|Retains non-dominated arrivals and emits an edge-ID witness|
|Operational records|32|34|One route operator and one signed deadline offset|
|Canonical pack bytes|17,982|20,087|+2,105 bytes across two existing packs|
|Runtime source bytes|11,732|16,604|+4,872 bytes including the conventional route kernel, typed boundary and trace toggle|
|Fixed-workload median CPU|18.70 ms|19.17 ms with trace|Small measured increase over 144 requests. Compact mode 17.30 ms with a reduced diagnostic output|
|Fixed-workload wall|18.72 ms|19.10 ms with trace|Five blocked-order process repetitions|
|Loaded model retained allocation|83.72 KiB|90.20 KiB|Canonical validation now loads two more records|
|Fixed-workload batch peak allocation|513.47 KiB|518.52 KiB with trace, 279.90 KiB compact|Compact preserves witnesses and counters while omitting intermediate trace values|
|Model construction CPU|1.74 ms|2.03 ms full-trace environment|Median over repeated loads in running Python processes|
|External dependencies|Standard library|Standard library|No optimization framework, new planner or persistent cache|
|Operational reliability|Typed evaluated, blocked and unknown outputs|Existing outputs/traces reproduced and four explicit route statuses tested|Incomplete route observations cannot certify a false optimum|

CPU and memory figures use medians across five process rounds with arm order shuffled per round. Each process times 15 batches and 20 model loads. Batch allocations include returned results. Peak allocation is tracemalloc scope, not process RSS. Byte counts are checked-in Python source and JSON pack bytes. Model loading excludes interpreter startup. Compact execution requests a smaller response, so its figures are reported separately. [Raw matched profiles](matched-profiles.jsonl)

## What was added and reused

The ordinary model solves a recipe using `temporal.remaining`, prior `objects.width` and `algorithms.resource_route`. Remaining time is the deadline minus the supplied release time. The route operation accepts a typed edge relation and output witness. It connects the existing graph, object identity, time and joule boundaries without moving delivery logic into the host algorithm. It returns path status, total elapsed time, consumed energy and unique edge IDs. The existing request-local memo and export/restore functions are unchanged in purpose.

|Addition|Operational benefit|Reuse and maintenance|
|---|---|---|
|Resource route record plus one host procedure|Feasible alternatives, scoped optimum, exact witness and explicit uncertainty|Same host operation handles spatial transport and sequential scheduling. No model-specific controller.|
|Deadline offset|Relative time budget derived from absolute deadline and release|Existing subtraction with time-typed inputs. A past deadline yields scoped infeasibility.|
|Compact response option|Preserves answers, route witnesses and call counts with less retained diagnostic data|Full trace remains the default. No second authoritative data store.|
|Ordered label frontier|Reduces repeated linear dominance scans|Conventional data structure. No added API or persistent state.|

Scheduling reuses the operator by binding each stage to a vertex and each process mode to an edge. A product-enumeration reference found 38 exact feasible schedules and 26 scoped failures. Fixed job order and the stage-graph formulation are supplied. This does not solve general scheduling, resource replenishment, concurrency or automatic formulation. [Scheduling outcomes](scheduling.txt)

## Correctness and scope

Each parallel edge has a unique identity. Travel time and energy have nonnegative integer increments. Clearance is a fixed parcel-width requirement. At a vertex, any arrival with no more time and no more energy can substitute for a dominated arrival because all future transitions depend only on the vertex and fixed request facts. Unit tags distinguish joules, seconds and metres. A time-then-energy priority queue minimizes those quantities in that order. Zero-cost cycles and identical endpoints are covered.

- **Optimal.** A fully observed feasible witness has the same time and energy as the optimistic lower bound.
- **Feasible.** The fully observed witness is valid, while an incompletely observed route could beat it.
- **Unknown.** A route exists under optimistic completion and none can be verified from present observations.
- **Infeasible.** Even the optimistic completion cannot satisfy the constraints.

Unknown time and energy optimistically take zero. Unknown aperture is optimistically sufficient and its nonnegative lower bound already suffices at zero required width. The controls reject negative weights, exclude known narrow edges and validate all claimed witnesses. The assumptions exclude state-dependent resource recovery, time windows along a route, negative costs and globally coupled observation constraints. For these conditions the algorithm needs a different state model.

Across 136 published routing requests there were 31 optimal, two feasible with unresolved optimality, eight unknown and 95 infeasible. The independent reviewer checked 5,002 additional graph cases and reproduced all public routing and scheduling outcomes. Portable restored dependency closures produced the same outputs. Scope dispatch does not assert a solution when inputs are missing. [Routing trace corpus](route-results.jsonl)

## Subtraction and next gap

The real bottlenecks were the linear search through non-dominated labels on highly competitive routes and the retention of full intermediate values in large batches. Replacing linear frontier scanning and making tracing optional improved those measurements without a new inference system. We did not add synthesis, a persistent cache, general goal formulation, or legacy pack integration. The old exact-state route reformulation is a legitimate control.

The next capability gap is **history-dependent availability**, such as charging a vehicle at a station before a deadline. The current dominance proof assumes all suffixes are available at the same vertex regardless of the incoming history. Test whether the existing guarded planner can represent station state and permitted recharge before adding any new engine mechanism.

## Replay

Use Python 3.12 from docs/c115 with assertions enabled.

```sh
python routing.py > route-results.txt
python scheduling.py > scheduling.txt
python stress.py > stress.txt
python measure.py > after.json
python measure.py --compact > compact.json
python paired.py /path/to/cycle114/docs/synthetic/cumulative
python ../synthetic/cumulative/model.py solve route-example.json --compact
```

The baseline gap script runs against Cycle 114 and is preserved at the pre-expansion checkpoint 9fd22a1. The first working route checkpoint is 7c55f11. Evidence is a controlled engineering evaluation with independent review inside the same workspace. Production and historical research branches are unchanged.
