# Cycle 117 · Time-dependent cognition

**The existing guarded planner now respects release times, closing times and completion deadlines.** A vehicle arriving at time 4 can wait until a charger opens at time 8, charge through time 10, and reach its goal at time 11. If the same two-second charge must finish by time 5, the planner rejects it. Every timed witness reports when each action starts and finishes.

[Operational interface](../synthetic/cumulative/README.md) · [Charge](charging-example.json) · [Schedule](scheduling-example.json) · [Access](access-example.json) · [Independent review](independent-review.md)

## Baseline and minimum extension

Verified parent a0624b56cfd106f3d408c15a0aa2ef954b991f92 on astra/cycle116. The unchanged operational planner rejects time-window fields. Deleting those fields admits a seven-second route that charges after closing. The pre-implementation explicit-time oracle recorded the intended outcomes for eleven fixed cases. [Preserved baseline output](expected.txt)

Foundations 105 already used a release-aware earliest departure and finish check for grounded actions. Cycle 116 preserves bounded dynamic effects and a keyed priority agenda, without imposing the earlier historical grounding representation. Dynamic binding from Cycle 107, route alternatives from Cycle 108 and factored formulations in 109–110 supplied useful controls. No old planner or second temporal engine is imported. The extension reads three optional fields, evaluates one earliest-departure bound per candidate, and records timestamps when a request has temporal fields.

All times start at zero and are nonnegative integers. The exact contract is:

|Field|Meaning|
|---|---|
|earliest|Inclusive lower bound on action start, default zero.|
|latest_start|Inclusive upper bound on action start, otherwise no local bound.|
|latest_finish|Inclusive upper bound on completion, otherwise only the global deadline.|
|duration|Nonnegative action duration. Effects are atomic at completion.|
|enabled|Known true, known false or optional static availability. It does not encode uncertainty in a time field.|

Empty windows are legal inputs and make an action unavailable. Non-integer bounds, negative times, unknown time-field values and unsupported timing fields are rejected. Zero-duration actions may start and end at either inclusive boundary. Time gaps in a witness are waits. Waiting is always allowed, costs only elapsed time and changes no modeled or hidden state. The solver supports no automatic events, wait costs, periodic windows, time-varying effects, concurrency or uncertain clock bounds.

In a timed request the witness contains `[action_id, start, finish]` entries. All untimed requests keep their original string action IDs. Each request retains its typed facts, original output wrapper, compact/full response contract and dependency-closure export.

## Dominance and epistemic correctness

At equal full non-clock state an earlier arrival can sit idle until the later time, then execute exactly the same suffix. For each candidate, the earliest allowed start is the maximum of current time and its release. If that start or completion exceeds an upper bound, later starts cannot help. An earlier legal action finish can reproduce any later finish state by waiting, since action effects and waiting have no side effects on that state. This justifies least-time deduplication by physical state. Strict improvement and finite bounded states terminate even with zero-duration cycles.

The competing-arrivals control removes waiting in the reference. The faster arrival cannot charge, the later arrival can, and least-time deduplication without waiting loses the feasible result. The integrated solver retains earliest arrival only because the declared waiting rule reinstates the lost suffix. Wake-up timing is compressed by computing a legal start directly, including a tested wait of 10^12 time units with one agenda expansion.

Optional actions remain static for the whole investigation. The set of known transitions is a subset of every completion; the all-enabled set is a superset. Free waiting exists in both, so the same sandwich applies to minimum elapsed time. Known witnesses are certified optimal only if both optima agree. A possible-only result is unknown. A known witness with uncertain optimality is feasible. Exhaustion remains separate, including feasible_exhausted when the optimistic check consumes the remaining shared cap. Nothing in this proof authorizes extrapolation to correlated temporal measurements or changing hidden state.

## Verification

|Panel|Optimal|Feasible|Unknown|Infeasible|
|---|---:|---:|---:|---:|
|Charging, 64|27|3|15|19|
|Scheduling and replenishment, 64|20|0|0|44|
|Conditional access, 64|19|0|8|37|
|Fixed adversarial controls, 11|6|1|1|3|
|Total|72|4|24|103|

All 203 requests are distinct worlds and match the independent explicit-time oracle. Feasible plans replay with timestamps, original state updates, waiting, and deadlines. The oracle enumerates integer waits and closes zero-duration transitions at each time, without using earlier-arrival dominance. Restoration of the minimal exported pack, parent-pointer and full-history execution, invalid schemas and expansion-cap controls also passed. The separate reviewer tested 3,000 random worlds with 9,892 explicit optional-action completions and 4,096 fully observed boundary cases. This is controlled engineering evaluation and AI review in the same workspace, without external replication.

The Cycle 114–115 suite preserved all 344 archived outputs and retained diagnostic traces where available. All 193 additional Cycle 116 guarded-plan result records matched exactly, including their untimed witness format. [Prior planning checks](prior.txt) · [Raw temporal corpus](results.jsonl)

## Intelligence-density scorecard

|Measure|Cycle 116|Cycle 117|Cost or gain|
|---|---:|---:|---|
|Executable definitions|35|35|One existing guarded-plan record expanded; no new ID or host operator|
|Canonical JSON bytes|22,340|23,606|+1,266 bytes of temporal scope and validation fixture|
|Runtime Python source bytes|24,152|25,084|+932 bytes|
|External dependencies|Standard library|Standard library|Unchanged|
|Fixed 344-case batch CPU|40.91 ms|40.67 ms|Comparable in five paired process rounds|
|Fixed batch wall|41.05 ms|40.84 ms|No general speedup claim|
|Fixed batch peak Python allocation|557,192 B|558,072 B|+880 B|
|Retained loaded model allocation|86,203 B|89,166 B|+2,963 B|
|Model load CPU|2.15 ms|2.18 ms|Repeated in-process construction|
|New workload|Temporal inputs rejected|203 oracle matches|About 54 µs median compact solve for the small exploratory corpus|

Batch time, wall and memory compare identical full outputs. The new workload timing excludes offline reference replay, which is charged in the separate algorithm tournament. Python allocation accounting is separate from process RSS. [Paired raw profiles](paired.jsonl) · [Focused scaling comparison](../f117/README.md)

The next boundary is **waiting that changes the state**, for example idle energy use or a pending automatic release. A future increment should first formalize those effects in the same guarded state before attempting dominance across arrival times. The current free-wait implementation is deliberately narrower.

## Replay

From docs/c117, use Python 3.12 and assertions enabled.

```sh
python run.py > results.txt
python prior.py > prior.txt
python legacy.py
python paired.py /path/to/cycle116/docs/synthetic/cumulative
python tournament.py > scaling.txt
python ../synthetic/cumulative/model.py solve charging-example.json --compact
```

The operational timed checkpoint is 2af3060. Production and prior branches are preserved.
