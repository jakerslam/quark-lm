# Cycle 118 · Resource-dependent temporal cognition

**Concept now plans when idling changes bounded resources.** In the fixed transport problem, arrivals at times 2 and 5 have the same four energy units. The gate releases at time 6 and needs three units. The early route requires four idle ticks and cannot cross. The late route needs one idle tick and crosses at time 7. Advancing the gate release to time 3 makes the early route optimal at time 4. The planner preserves both arrivals under the resource-changing contract.

[Operational model](../synthetic/cumulative/README.md) · [Transport request](transport-example.json) · [Wait-to-goal request](wait-goal-example.json) · [Independent review](independent-review.md) · [Cost analysis](../f118/README.md)

## The change

The parent is 550b2ce1ef3f790cc6a077d377d3018967165c3c on astra/cycle117. Its runtime rejects `idle`, as required by the original contract. Removing that field admits an invalid early-route witness because the old solver assumes waits preserve energy. The independent oracle proved the late path feasible before the operational change. Its tied witness happens to wait before departing rather than after arriving. The public result preserves every action and idle tick. [Before-and-after control](counterexample.txt)

One optional `idle` object in the existing state problem maps known slots to signed integer changes per time unit. Omitted slots have zero change. Missing, empty and all-zero idle specifications preserve Cycle 117 free waiting and output formats. When at least one delta is nonzero:

- The model inserts one voluntary unit-duration action named `$idle`, reserved only within this mode. Existing simultaneous increment and bounds checking implement all its effects. There is no separate simulation clock or resource store.
- Each idle tick changes all listed slots simultaneously at the end of that tick. Waiting is legal only if the entire resulting state satisfies bounds. The solver may stop waiting after any legal tick. Idle can make an action legal or illegal, and may itself satisfy the objective.
- Other actions do not receive idle deltas while in progress. Their supplied effects occur at completion, including zero-duration actions. Only action guards and the declared start/finish windows determine their applicability before those effects.
- Ordinary actions in a nonzero-idle plan start at the actual current time. There are no implicit gaps. Every idle step is visible as a timed witness entry. Invalid slot names, Boolean/fractional deltas, an invalid idle object or conflicting reserved action identity are rejected.

Time remains bounded integer time. The model introduces no automatic events, parallel actions, stochastic updates, duration-dependent idle during other actions or correlated uncertainty. The author supplies world laws and recipes. No domain controller or additional executable definition was needed.

## Correctness and pruning

With free waiting, the Cycle 117 proof still holds. An earlier arrival in an identical complete state can reproduce the later state by waiting. With changing idle that equivalence fails. A real early arrival can only reproduce a later state if the intervening sequence of idle updates is legal and produces that exact state. The deployed planner applies no such cross-time equivalence test. It keeps the exact pair of time and full state. Duplicate pairs have identical futures, costs, and available outcomes. Bounds and a deadline make the space finite, and exact duplicate elimination covers zero-duration cycles. A priority agenda finds minimum elapsed time. The expansion cap still covers both epistemic searches and does not prove infeasibility.

Known static actions form a subgraph of every admissible completion and all optional actions form a supergraph. The deterministic idle transition is the same in both graphs. Thus the Cycle 117 sandwich remains valid. A known path with an improved optimistic optimum is feasible with unresolved optimality. A positive result only in the optimistic graph is unknown. When the optimistic check is exhausted but a known witness exists, the status is feasible_exhausted. An initial missing resource returns unknown conservatively. Independent replay checks each idle tick, intermediate bounds, each action's actual temporal window and final resource values. The reference explicitly enumerates time with zero-duration closure.

## Verified work

|Family|Optimal|Feasible|Unknown|Infeasible|
|---|---:|---:|---:|---:|
|Transportation|37|0|3|24|
|Scheduling|17|0|5|42|
|Conditional access|7|0|4|53|
|Adversarial controls|5|1|1|1|
|Total|66|1|13|120|

All 200 requests are distinct worlds. All matched the explicit-time oracle. Every positive witness replayed, and a portable restored closure returned identical solution values. All three families use the same action/search mechanism. Transportation changes route and available battery. Scheduling changes readiness and fuel. Conditional access changes authorization under two independent idle resource limits. Fixtures use one-time authorization and preparation flags. Refill actions remain repeatable. A positive-duration ordinary action can legally shield resources from idle effects under the stated semantics.

The controls include the earlier/later reversal, a blocked wait, a missing measurement, an optional shortcut, a zero-duration reset between waits, a goal reached by idle alone, and idle suspended during an ordinary action. Low budgets, invalid schemas, reserved IDs and all-zero compatibility are checked separately. An independent reviewer additionally tested 3,000 worlds and 10,179 concrete optional-action completions. An externally supplied clock-slot transformation made Cycle 117 express the same task. Cycle 118 integrates that kind of distinction without requiring authors to add a clock slot and rewrite every action.

All 740 prior expectations pass. This includes outputs and exposed diagnostic traces across 344 earlier requests, plus exact solution/witness parity in both response modes for 193 Cycle 116 and 203 Cycle 117 requests. [Historical guard replay](prior.txt) · [Raw new corpus](results.jsonl)

## Intelligence-density scorecard

|Measure|Cycle 117|Cycle 118|Change|
|---|---:|---:|---|
|Executable definitions|35|35|One existing record extended|
|Canonical JSON packs|23,606 B|24,475 B|+869 B of scope and evidence|
|Runtime Python source|25,084 B|25,962 B|+878 B|
|External dependencies|Standard library|Standard library|Unchanged|
|Legacy 344-request CPU|42.51 ms|41.74 ms|Comparable under paired runs|
|Legacy 344-request wall|42.62 ms|42.60 ms|Comparable|
|Legacy batch peak allocated|558,072 B|558,312 B|+240 B|
|Loaded model retained allocated|89,107 B|91,486 B|+2,379 B|
|Loaded model peak allocated|125,247 B|128,970 B|+3,723 B|
|Model construction CPU|2.39 ms|2.51 ms|Repeated loads in running processes|
|New capability|External state compilation|200 matched worlds|About 115 µs median compact model evaluation on this corpus|

Profiles use five shuffled process rounds, ten timed legacy batches per process, and separate allocation runs. The new-case figure excludes offline replay. The tournament includes replay for all arms. Allocation is Python tracemalloc scope, not RSS. [Paired raw data](paired.jsonl)

The scaling bottleneck is elapsed-time enumeration when idle changes state. An experimental release jump reduced expansions from 2,049 to 3 on an isolated long release, yet did not help once an early action was available. The canonical implementation keeps exact time-state enumeration. The next useful increment is to prove useful jump intervals when idle changes action guards or can itself reach an objective. [Foundations 118](../f118/README.md)

## Reproduce

From docs/c118 use Python 3.12 with assertions enabled.

```sh
python baseline.py /path/to/cycle117/docs/synthetic/cumulative
python run.py > results.txt
python run.py prior > prior.txt
python legacy.py
python paired.py /path/to/cycle117/docs/synthetic/cumulative > paired.txt
python tournament.py > scaling.txt
python ../synthetic/cumulative/model.py solve transport-example.json --compact
```

The first operational checkpoint is 5ec921b. Its optional-shortcut fixture shared a mutable dictionary with a missing-measurement fixture. The final corpus fixes the alias and retains both controls separately. All results are engineering evaluation with same-workspace adversarial review. Production and historical branches were preserved.
