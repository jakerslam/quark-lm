# Cycle 116 · State-dependent cognition

**Concept can now plan actions that change later eligibility.** In the preserved charging example, a vehicle must leave and return to a station to make room for a fixed-size charge. The static route operation reports infeasible. The new operator verifies `out → back → charge → exit` in three seconds and returns final energy and location. The same operator solves replenishment with prerequisites and conditional access with a consumable key.

[Operational model](../synthetic/cumulative/README.md) · [Charging request](charging-example.json) · [Scheduling request](schedule-example.json) · [Independent review](independent-review.md) · [Foundations 116](../f116/README.md)

## Operational contract

One executable record, `algorithms.guarded_plan`, invokes finite uniform-cost search. A problem supplies named bounded integer slots, their initial values, a conjunctive objective, action records and a deadline. Each action carries a unique ID, a nonnegative duration, optional fixed availability, conjunctive equality or inequality guards, and simultaneous constant assignments or integer increments. Effects outside bounds are illegal. Unknown fields such as per-action start windows are rejected instead of ignored. All commands verify through the ordinary typed recipe interface and the same portable record export.

The compact witness is a list of action IDs, elapsed time and final slot values. Ordinary and compact model responses preserve existing behavior. The operator does not persist planner state or store external history. Location, charge and any other future-relevant fields form the state tuple. Current time is held in the queue and per-state cost table. A state reached earlier can simulate a later arrival with the same full tuple because all transition costs and guards are time independent and the only time restriction is an upper deadline. Different charge levels or gate states never dominate each other merely because their location matches. Nonnegative costs and strict improvements over finitely many bounded states terminate even with zero-duration cycles. An explicit expansion cap applies across both searches.

The action list is supplied. Charging, scheduling and access use separate formulations and no domain-specific controller. No schema automatically derives effects from Ohm's law or vice versa. Do not use this implementation for changing station hours, deadlines on intermediate events, saturating charge, uncertain effects, persistent observations with correlations, or unmodeled history. These require explicit state and supported updates. A repeatable charging increment is simply a guarded transition subject to capacity. The access control illustrates noncommutativity. Entering before unlocking is illegal, and unlocking consumes the key.

## Evidence

|Panel|Optimal|Feasible, optimum unresolved|Unknown|Infeasible|
|---|---:|---:|---:|---:|
|Charging|19|2|1|42|
|Required cyclic return|1|0|0|0|
|Scheduling and replenishment|13|0|1|50|
|Conditional access|17|0|5|42|

The 193 rows represent 138 distinct worlds. The access task varies mainly deadline and observed availability and contains only nine distinct worlds. These are engineering fixtures, not a representative performance distribution. Every returned path replayed using raw guards and simultaneous effects. A separate eager explicit-state exact reference checked objective values and scoped negatives. All 193 requests also replayed through a restored portable closure. Additional controls tested invalid initial charge, unknown initial measurements, exhausted search, and a known witness whose verification of optimality exhausted the remaining cap. The independent reviewer ran 2,000 generated worlds and 6,608 explicit availability completions with full witness replay and budget controls.

### Epistemic boundaries

Only static optional action availability has two-completion semantics. Known actions are executable in every admissible interpretation. Including all optional actions is a sound relaxation of the same graph. If no plan exists in that relaxation, infeasibility follows. A known witness is optimal when the optimistic elapsed optimum agrees with it. A known witness is feasible when some optional action could improve it. An optimistic witness alone leaves applicability unknown. A missing initial slot yields unknown conservatively, without trying to synthesize a robust plan. If a cap interrupts the search without a witness, the solver returns exhausted. When a known witness exists but the optimistic search runs out of budget, the status is feasible_exhausted. Elapsed time is the only objective. Ties need not return the same path across algorithms. Invalid and unsupported inputs raise errors.

## Baseline and density comparison

The parent is e7eb285a203b6274974c3319d26db60e62768184 on astra/cycle115. Cycle 115's resource router correctly rejects the projected static example with a four-joule budget. Its proof assumes additive consumption and fixed edge eligibility. The independent reviewer manually expanded full states and action identities into ordinary edges and ran the unchanged parent shortest-route operation. It matched all 193 statuses and objective times across 29,507 emitted arcs. This is an interface and execution-cost gain, not a new class of computable problems.

|Dimension|Cycle 115|Cycle 116|Practical change|
|---|---:|---:|---|
|Executable definitions|34|35|One guarded-plan operator|
|Canonical pack bytes|20,087|22,340|+2,253 bytes including examples and scope|
|Operational Python source|16,604 bytes|24,152 bytes|+7,548 bytes including finite validation and state search|
|External dependencies|Standard library|Standard library|No new package|
|Full-trace legacy batch CPU|41.95 ms|41.99 ms|Comparable in five paired process rounds|
|Full-trace legacy batch wall|43.70 ms|41.99 ms|Variable wall timing, no speedup claim|
|Legacy batch allocated peak|556,408 bytes|557,448 bytes|About 1 KiB change|
|Loaded model retained allocation|76,688 bytes|86,262 bytes|About 9.4 KiB additional|
|Model construction CPU|1.97 ms|2.23 ms|Additional shape and evidence validation|
|Regression coverage|344 requests|344 exact expected outputs|Traces matched where the archived experiment retained them|
|New workload|External reformulation|193 oracle-checked requests|Observed warm median about 85 µs with compact response|

Resource counts come from same corpus, five alternating process rounds, ten batches per process, and separate tracemalloc probes. Memory is Python allocation in the measured scope, not RSS. One pre-expansion checkpoint and first integrated checkpoint were retained. No regression inference relies solely on their non-paired timings. [Paired profiles](paired.jsonl) · [New requests and traces](results.jsonl)

The architecture retains the typed model, author-supplied recipes, request-local caching and portable exports. Foundations 105 provided the historical guarded-planning pattern of indexed candidates, priority agenda, exact-state deduplication and predecessor witnesses. Its original constant writes would require grounding an increment for each starting value. Cycle 107 evaluated dynamic guards, while 108–110 studied regression and factored lowering. The minimal integration reuses the concepts and conventional algorithmic pattern, without importing a historical planner or adding a second knowledge store. Arithmetic comparisons and increments are ordinary internal primitives. Integration did not require an autonomous acquisition experiment.

## Reproduction

Use Python 3.12 and assertions enabled from docs/c116.

```sh
python run.py > results.txt
python tournament.py > scaling.txt
python legacy.py
python paired.py /path/to/cycle115/docs/synthetic/cumulative
python ../synthetic/cumulative/model.py solve charging-example.json --compact
```

The next capability gap is **time-dependent eligibility**, such as a station that closes or a task that can only start after a release. Test explicit clock-dependent conditions and independently derive any waiting or dominance rule. An earlier arrival is safely interchangeable here because such guards are absent. Keep the current simple rule for its declared scope. The operational checkpoint is f1dd6cd. Production and historical branches are preserved.
