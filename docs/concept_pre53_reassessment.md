# Pre-Cycle 53 reassessment at 15800c9

[Original Siege](concept_pre53_siege.md) · [Independent runner](../concept/benchmarks/pre53_recheck.py) · [Raw records](concept_pre53_recheck.json)

This supplements the original mechanism inventory and supersedes its subtraction conclusions. Run `python3 -m concept.benchmarks.pre53_recheck > /tmp/recheck.json` from the repository root. No production changes. Exploratory, with prior access to the tasks. The original "full" condition passed an untrained store and never committed observations. It could not measure removal of the trained policy.

## Where the advantage actually comes from

Use the original Cycle 52 master strategy learned on offsets 12, 14 and 16. Rebuild the supplied 32 reciprocal functions for each arm. Compare the original eight episodes, the same functions with different coordinates and the original twelve acquisitions starting empty. Same five demonstrations, two independent verification rows, 400 evaluations and 100000 search units. The easy polynomial occurs twice. Each arm verified 8/8, 8/8 and 12/12 respectively. All stream arms also executed all twelve promoted IDs successfully at three further inputs after restoration. The reciprocal suites are queries only, so zero stream retention entries there mean inapplicable.

| Search configuration | Original | Changed inputs | Stream |
|---|---:|---:|---:|
| Broad |10447|10447|5023|
| Cycle 52 full |700|17660|9409|
| Without organizational store |1070|17780|9384|
| Without direct probe |6240|17660|9409|
| Without residual posting requests |6050|17660|11100|
| Without complement wave |700|22640|9554|
| Without inverse deduplication |700|17660|9409|
| Without initial restriction and widening |2140|10417|4908|
| Broad plus direct only |7593|10447|5023|

One change per full ablation except that removing initial restriction also removes the now unnecessary widening. Direct and replay still have access to postings when residual requests are removed. The last row adds direct to broad. These are interacting effects. Adding differences double-counts work.

**Paired intervention.** Shift the coordinates from (−3,−1,1,3,7,9,13) to (−5,0,2,5,8,11,14). Then keep all shifted inputs and outputs fixed and build the same index at the new first three coordinates. Full returns from 17660 to 700 and without organization from 17780 to 1070. Broad stays at 10447. This isolates access to the index. Building an index anew for each query would scale with the library. Alignment is a diagnostic upper bound where a deployment lacks shared coordinates. Exact rational examples make prefix collisions rare. A coordinate mismatch says nothing about whether a callable exists. Preserve the distinction between unavailable evidence and a negative match.

**Learning within evaluation.** The trainer supplies a subtraction strategy. The first addition episode can teach an additional strategy before the second. On aligned shifted rows, full spends 40,40,190,50,180,180,10,10. Resetting the trained store before each query gives 820 total. Reversing original task order gives 680 online and 820 reset. Thus 1070 to 820 is evidence for transfer of prior strategy under aligned coordinates, while 820 to 700 includes adaptation inside this stream. The reset diagnostic changes setup cost and is for charged work only. No sealed generalization claim.

**Continual acquisition.** Removing the initial gate while retaining direct, replay and requests saves 4501 of 9409 charges. It beats broad by 115 charges but still costs more time. Losing the store alone saves only 25. A policy that archives strategies cannot address most of the excess. The scheduler couples access to stored knowledge with exclusion of ordinary candidate generation. Decouple these decisions. A new posting can extend a branch without suppressing cheap existing roots.

## Costs and limitations

Median query or stream ms across three shuffled rounds after warmup, seed 53. Parentheses give KiB peak Python allocations from a separate traced pass including setup, serialization and retention. Memory excludes resident interpreter and prebuilt master. No process RSS claim.

| Arm | Original | Changed inputs | Stream |
|---|---:|---:|---:|
| Broad |118.67 (1394)|93.55 (1396)|23.09 (866)|
| Full |5.69 (950)|75.45 (1542)|60.36 (1206)|
| Without gate |35.64 (1205)|108.82 (1456)|33.08 (962)|

Times include verification, event updates and stream promotion and index maintenance. Raw ns includes shared setup, subtract setup for the table. through_restore_ns includes serialization and replay checks. Each arm builds postings, even broad, for matched setup. Deployment could omit unused work. Timings noisy. Changed inputs cost more charged work yet less elapsed time than broad. Full vs broad stream snapshots took 7110 vs 6520 B in the first timed round. Counts include metadata whose lengths vary. This excludes the cost of training the supplied master strategy, shared across comparisons, and does not establish net learning productivity. The paired follow-ups were added after the primary runs. All runs use existing code paths. No smaller implementation, new solver or measured code-size reduction is implied.

## Integrity before compression

The original conflict probe changed the implementation of a master with existing square evidence. The independent probe instead constructs a token-only master from a separately validated double and gives it a colliding ID. Each input computes its own expected outputs. Both graphs pass structural checks. Merge commits the incoming square-plus-one dependent against double. Its outputs on 6,8,10 become 13,17,21 instead of 37,65,101. No graph issue is reported. This is a constructed namespace collision, not a measured natural occurrence rate.

The opposite case is equally revealing. With the same square under a different ID, merge recognizes equivalence, skips the incoming square and drops its parent as missing a dependency. It still reports a commit. A blanket collision check alone cannot repair both cases. Token-only extraction with evidence requested carries two tokens but zero sources and zero promotion events, while retaining a validation count of two. Explicit source extraction copies the list but shares the mutable validation environment dictionary with the master in memory. Freeze or deep-copy the records.

The earlier duplicate observation test remains valid. In requirements.py try_replay also increments support before held verification. commit_observation compensates a rejection if delivered. A lost callback or checkpoint between these actions leaks evidence. Separate pending execution statistics from immutable verification events and aggregate support by independent episode lineage. An imported strategy's local ordinal is not a globally stable ID. Preserve the evidence required to distinguish a replication from a copied trace.

## What to build instead

The main missing distinction is between **a reusable relation, an attempted application and evidence for that application**. A Boolean flag on a token cannot represent all three. Rebuild around one typed graph with immutable revisions and one run-local dependency graph of claims and open obligations. Materialize indexes and executable plans as views. Do not force every form of reasoning through a numeric vector.

1. A relation states what combinations are admissible. Keep scoped CALL, exact arithmetic, error semantics, typed roles, logical constraints and independent evaluators. Forward execution supplies values. Backward propagation narrows unknowns where sound. Underconstrained problems retain alternatives. Generalization proposes a new relation and requires new evidence.
2. An application binds a revision in a scope and records remaining variables, constraints and interested parents. Use a shared worklist inside the existing scheduler. A posting is one producer, a forward term another, a specialist request a third. A successful result wakes every compatible waiting parent. A failed lookup is relative to a provider, coordinate set and revision. Memoize derivations separately from delivery to consumers. Reuse req_solver's local domain restrictions and higher-order shared-variable semantics. Preserve separate bindings for contradictory branches.
3. Evidence links the application, environment, result, verifier, source lineage and costs. A single ordinary episode can propose a computational root, a matched structural family and a search path. Only the outcome was independently checked. Verify each broader proposal on separate contexts. A path can be a typed, bounded plan over the same graph with request and budget effects. Keep it out of the pure evaluator's value cache. The selector can learn which plan works from occasional randomized controls. Log propensities and include observed failure costs. A successful trace cannot identify which alternatives would have been cheaper.

### Implementation decisions

- **Keep** verification independent, alias history, hard exclusions, coordinate guards, executable dependency closure and rollback. Keep complement lookup. Its removal regressed both shifted and stream workloads. Keep direct and residual probes. No case here justifies deleting higher-order binding or replacing the property index.
- **Combine** direct, residual and replay requests at the provider boundary. Ask for compatible results, coverage status, cost and a continuation. An exact descriptor, sampled posting, behavioral rank and remote package offer different guarantees. Reuse one revision and reverse-reference table for invalidation. BehaviorIndex can be lazy when no consumer uses it. Rewrites invalidate ancestors and bound compiled plans before publication. Count postings examined, reopened consumers, hard rejections and actual calls separately.
- **Derive** templates, signatures, indexes, specializations and exports from versioned roots. Stable semantic IDs may share implementations while retaining roles and validation. Resolve every incoming name into a staged revision before rewriting dependent CALLs, bound operation arguments, source history and evidence references. Cross-check declared and actual edges, preserve original manifests, validate the remapped closure and atomically publish or quarantine the affected component. Require requested roots to survive. An executable-only export should explicitly state its evidence deficit.
- **Retire** eager support mutation, independent writable copies of roots, counts presented as proof, and unconditional degree gating as a default. Keep the gate as an experimental action. Inverse deduplication showed zero work delta in all three fixtures. Test repeated subgoals before deleting it. Its current key deduplicates the entire visit, which risks skipping a new match when the bank changes. A targeted test should add the missing operand between two identical inverse requests.
- **Investigate** consolidation of repeated skeletons only against exact DAG sharing and ordinary first-order joins. A general solver can lose useful algorithms. Keep domain-specific inverse and join implementations as interchangeable ways to discharge the same obligation. The demonstrated simplification is a common contract. Minimality of the solver remains unproven.

### Capacity and migration

First fortify identity, evidence and restore using both counterexamples. Then separate discovery of candidates from suppression of candidates. Measure the accumulated cost of requesting, updating and invalidating each provider. Only then change policy learning.

For capacity, preregister paired streams and hardware limits. At each checkpoint fork identical state across broad, full, ungated requests and a provider that abstains on incompatible coordinates. Cross matched vs shifted coordinates with fixed vs increasing distractors, varying structural novelty independently. Replay identical verified additions in a second pass to isolate maintenance from different discovery trajectories. Measure solve, inverse, index, verification, restore and full consolidation separately. With and without consolidation use the same future prefixes. Freeze a retention panel, accuracy floor, p95 latency and memory limits before trials. Report time and episodes to first sustained breach, censored trials, and paired differences across seeds. A faster query after consolidation only counts if the extra successful work pays for the pause. This experiment has not run.

Allocate Cycle 53 effort to identity and evidence (35%), shared request and eligibility semantics (25%), controlled capacity experiments (20%), low-cost policy learning (15%) and state-transition specification (5%). A temporal relation can express a proposed transition. Reliable prediction additionally requires time-indexed observations, uncertainty and calibration. Autonomous experimentation requires explicit intervention semantics and independent outcome collection. Begin offline hypothesis tests after evidence isolation. Defer autonomous action and general compounding claims.

**Verdict.** Composition has enabled real new combinations. The strongest economy observed here relies on favorable index coverage. The proposal to make all intelligence an ordinary executable token conflates truth, search advice and evidence. Share structure and provenance while preserving their different verification rules. The next meaningful result would be a simpler controller retaining aligned performance and avoiding excess lifecycle cost when coverage disappears.
