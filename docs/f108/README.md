# Foundations 108 · Intermediate objective formation

**The solver derived and investigated explicit intermediate conditions from the effects and guards of ordinary actions.** The conditions are conjunctions in the existing finite slot vocabulary. Backward search retains alternative conjunctions and their suspended suffixes. It found the same optima as forward search on the 64 mechanics cases. This is exact goal regression within a bounded fragment.

[Cycle 108 mechanics](../c108/README.md) · [Regression implementation](../c108/regression.py) · [Independent review](../c108/independent-review.md) · [Requirement transfer](../c108/requirements.txt)

## Representation and execution

An investigation stores a conjunction of slot values, a witness suffix and distance to the original goal. A writer index retrieves possible last actions. Regression drops goal literals the action guarantees, checks for conflicting writes, retains untouched literals and adds all preconditions simultaneously. Each qualifying predecessor is a separate local alternative. Goal recognition checks whether the initial state satisfies the entire conjunction. Prepending the derived supporting actions to the retained suffix produces a complete plan. Breadth-first regression minimizes the unit action count. Recognition and witness replay exclude malformed conflicting goals, non-unit timed actions and unknown-valued initial states in this exact arm.

Example. The final effect “passed” can follow either a configuration satisfying all assembly balances and clearance, or a prepared bypass. A conjunction from one approach need not hold on another. Forcing the mechanical route lost four of 16 alternate solves and returned longer plans in eight others. An independently verified probe can reach each of two facts separately but cannot reach their conjunction because the actions overwrite each other's result. Actual contradiction is handled separately. This is control of alternative and interacting requirements. The implementation does not extract universal landmarks. A globally necessary condition would require coverage of every viable solution, including any way the original goal is already true.

The resumable arm suspends after two regression expansions, serializes the complete investigation and resumes with the remaining expansion budget. It preserves the original objective through the pending suffix. The ordinary regression arm naturally retains all unexplored alternatives with no serialization. Both matched the exact optimum. The code has no nested executive and did not test independent metacognitive scheduling. The forward-to-backward meeting point is the current initial binding, including a progressed initial binding when starting from another state. There is no bidirectional frontier algorithm in this result.

## Missing facts

The dynamic arm preserves unknown inputs. In an independently proposed three-component fixture, it reported an unresolved force measurement on component a. Every concrete force completion is solvable, with optima 2, 2, 3 and 3, and none has a common executable plan. The missing field is named through the supplied stable identity. The extended probe documents conservative abstention when an unknown force has a zero moment arm and all completions admit a single solution. The implementation does not prove robust plans across completions or choose which observation is worth buying.

## Portable reuse and transfer

The prototype derives a single-precondition, single-effect Boolean preimage during compilation of the mechanical bypass, then exports a versioned JSON role template. A separate scheduling fixture imports it, checks its narrow applicability conditions and maps it onto different slot IDs. Verification checks 192 Boolean state/role combinations and 16 renamed scheduling objectives. The template replaced one local derivation for each imported case. Deletion reinstated ordinary derivation with identical verified plans. This is structural transfer of a small regression rule. The transfer still uses hand-supplied correspondence, single-step actions and a supplied template class. It establishes neither cross-domain semantic recognition nor a priced speedup. The artifact is stored next to the portable pack. It is not an executable entry in the existing scalar expression registry.

There is a separate cache of exact ground preimages. Across 64 cases it recorded 1,126 hits, without changing expansions or plans. The four-component arm averaged 11.16 ms with reuse versus 9.59 ms without it. Split reused more frequently and timed slightly faster, with one pass per history. No persistent economic advantage is established. The shared cache had up to roughly 19 KB average serialized state on the split panel versus 4.6 KB without cross-query reuse. Slot tuples include complete action effects and preconditions, so identical keys denote the same local rule even when they arise from different worlds. This is conventional memoization, not generalized acquisition. No retained expected-answer field is supplied to any run.

## What dominated cost

For split assemblies, explicit objectives reduced mean expansions from 335 to 33 and candidate inspections or derivation attempts from about 5,687 to 97. These counters refer to different operations. The backward arm first materialized feasible grounded passage bindings, so CPU rose from 17.85 to 29.56 ms. The stronger constraint control exploited the supplied independence and solved the same task in 0.04 ms average. The independent reviewer also checked exact regression against 2,000 separately enumerated finite systems. The review found a contradictory-goal defect and verified the correction. Timing savings cannot be inferred from abstract candidate counts.

## Cumulative capability ladder

|Capability|Assessment|
|---|---|
|Direct deduction and inverse reasoning|Demonstrated in bounded mechanics. Inversion is explicit finite preimage calculation.|
|Constructive and cross-domain cognition|Demonstrated under supplied mechanics, geometry, object and duration laws.|
|Dynamic relational reasoning|Demonstrated under movable components and pivots.|
|Intermediate objective formation and resolution|Demonstrated in finite deterministic unit-cost planning through ordinary goal regression.|
|Intermediate objective reuse|Preliminary. Exact tuple reuse and one portable role-based transfer.|
|Cognitive abstraction|Preliminary. Reusable moment and goal templates with narrow declared scopes.|
|Autonomous acquisition and recursive compounding|Outside this milestone. No autonomous or distinctive advantage claim.|

No planner changes were needed for the richer mechanics. Explicit objectives did require an additional backward agenda and writer index. Joint consideration, known-scope revisions and route alternatives work. A general planner for partially observed, timed or continuous mechanics is outside the supported fragment. The evidence does not yet show that cognitive capability grows faster than architectural complexity.

## Next confirmatory protocol

Lock independently reviewed models, proofs, timing boundaries and seeds before evaluation. Test a lifted condition preimage that returns factorized constraints over component positions instead of enumerated bindings. Include at least 24 fresh histories per stratum with independent assemblies, shared-resource components, competing routes and known or unknown forces. Hold out whole topologies. Use raw state enumeration for small cases and independent constraint-based verification at scale. Compare conventional constraint propagation, indexed forward A*, grounded regression, and lifted regression with equal compilation and caching privileges. Preserve goals that are already true, interference cases and routes with no shared landmark.

Require identical verified outcomes and optima without unsafe exclusions. Price loading, derivation, continuation, exact replay, persisted reuse, invalidation and peak memory from the first task through the full stream. Treat any distinctive economic claim as unsupported without a positive paired interval versus the strongest matched baseline. The smallest presently supported system is the existing forward agenda plus scoped signed relations. Retain regression as a diagnostic and candidate source until factored preimages show that explicit intermediate investigation can repay its cost.
