# Cycle 108 · Compositional mechanics

**The shared planner handled three and four movable components, including two independent assemblies, with one new portable moment definition.** Six exact planning arms matched the raw-fact oracle across 64 fresh cases. Thirty-one cases had shortest plans and 33 were impossible within the model and horizon. No planner or portable interpreter code changed.

[Foundations 108 · Intermediate objectives](../f108/README.md) · [Protocol](protocol.md) · [Manifest](manifest.json) · [Independent review](independent-review.md) · [Results](results.txt) · [Raw traces](heldout.gz)

## Physical model and representation

Each component holds a stable ID, assembly membership, positive point-force magnitude in newtons and permitted positions in decimeters. Every assembly has a movable fulcrum. The sign convention assigns each downward force a signed contribution F × (x − p). The assembly constraint requires a zero sum; the passage constraint requires every position inside the declared symmetric clearance. Beams are rigid, supported externally, massless and independent. Tracks permit simultaneous occupancy of the same coordinate, with free repositioning between tested positions in one time unit. These are declarative equilibrium checks, with no collision, energy model, static stability guarantee or dynamics. The bypass is a distinct preparation-and-passage relationship.

[mechanics.signed_moment](mechanics.json) calls existing multiplication and subtraction kernels with new signed scopes. The adapter groups component relationships by assembly and folds scalar contributions into each condition. Stable component references map to dense slots only at the existing planner interface. The binder adds generic signed addition and ordering dispatch for intermediates beyond prior portable scopes. It does not implement variable-arity collection operations in the portable expression evaluator. The signed law was round-tripped into an independent library and checked across all 60 authorized arguments. Prior packs and definitions are preserved.

|Family, 16 each|Shortest plans|Impossible|Longest witness|
|---|---:|---:|---:|
|Three components|7|9|3 actions|
|Four components|4|12|4 actions|
|Two independent assemblies|4|12|5 actions|
|Two assemblies with bypass|16|0|2 actions|

The pilot used two components. A separate pre-evaluation portability probe used a three-component bypass schema, so that family was not wholly unseen during development. The three- and four-component locked panels use constrained asymmetric tracks rather than universally allowing all parts to move to zero. Seeds were drawn after implementation and analysis choices were staged. A whitespace check blocked the intended lock commit, so the seeds and staged code landed in the same commit, 1a669c7. This is controlled exploratory evidence with separate methodological review and fresh cases. It is not an externally confirmed or independently timestamped preregistration.

## Controls and economics

The raw verifier enumerates physical states and replays witnesses. The constraint comparator independently minimizes changed positions and pivots using weighted position sums, then combines independent assemblies. It has the same knowledge and covers both passage routes. Every arm's positive result was replayed against original physics. The physics ablations weaken one guard while preserving all remaining laws. Removing equilibrium yielded 29 physically invalid witnesses and removing clearance yielded 24. The bypass remained a legitimate alternative. These interventions establish necessary content for certain pathways, without establishing a unique representation advantage.

|Family|Dynamic forward CPU ms|Static forward|Explicit regression|Assembly constraint solver|
|---|---:|---:|---:|---:|
|Three|2.77|5.04|4.28|0.05|
|Four|6.04|11.01|9.59|0.05|
|Split|17.85|32.49|29.56|0.04|
|Alternate|2.74|8.83|7.90|0.05|

One CPU run per arm and case includes construction, search, internal replay and measurement serialization. Validation load shared across cases and raw enumeration for expected labels are outside the timer. Resume persistence cost is included in the search interval and reported separately within it. Search caps are 10,000 expansions. Snapshot lengths include different arm state and are not RSS. This does not measure complete process lifecycle or sustained amortization over external revisions. The strong domain-specific solver exploits independence that the generic planner has not inferred. Its performance restricts economic conclusions.

On 16 force edits to split assemblies, all rebuilt answers agreed with raw physics. One optimum or status changed. Two of four prior successful witnesses lost validity even when the objective could still be achieved. Caches are rebuilt across the edit. No retained cross-version witness is trusted without replay. [Revision traces](revision.jsonl)

## Complexity and cumulative knowledge ledger

|Layer|Added or reused|
|---|---|
|Supplied knowledge|One portable signed moment expression, four candidate track templates, force and location facts, beam membership, one passage constraint and one optional bypass|
|Reused|Cycle 107 slot-based rule binder and projected guards, prior portable registry, Cycle 105/Foundations 105 finite planner and scalar kernels|
|Generic host dispatch|Two signed scalar cases for addition and ordering. No mechanics-specific host operation|
|Domain adapter|Stable component IDs to dense slots, per-assembly fold, clearance and passage rows. No route selection or supplied plan|
|Offline controls|One raw BFS and one algebraic constraint solver|
|Reasoning machinery|Separate experimental regression agenda described in Foundations 108. Shared forward planner unchanged|
|Autonomously acquired law|None|

The experiment demonstrates that adding component instances and groups does not require changing the planning engine. It does require a domain adapter to declare the grouping, arithmetic and action semantics. Independence makes the current constraint model tractable. A subsequent panel should make a payload span two assemblies or share a component across constraints so the oracle cannot solve each assembly independently.

## Reproduce

From docs/c108 use Python 3.12 with assertions enabled. The scripts regenerate traces and timings.

```sh
python run.py pilot
python run.py heldout
python summarize.py > results.txt
python requirements.py > requirements.txt
```

Replayed Cycle 107 separately and recovered all 744 recorded arms with identical deterministic fields after excluding CPU. The remote parent was ce1606ab1a7c8e8a1e0f1140a01b3c6840c19f47. Previous reports and production are preserved.
