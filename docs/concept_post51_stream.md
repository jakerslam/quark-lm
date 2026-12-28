# Cycle 51 single-solve audit

At ee343b9 run `python3 -m concept.benchmarks.post51_stream > /tmp/post51-stream.json` from the repository root. [Benchmark](../concept/benchmarks/post51_stream.py) · [Recorded output](concept_post51_stream.json). No production changes.

## Historical measurement and correction

A temporary wrapper counted calls inside [run_snowball_stream_check](../concept/benchmarks/autoresearch_cycle51.py). Every one of the 12 first solves per arm had an identical replay by program, evaluation count and charge. Historical lifecycle time included both searches. The historical operations column covered the first search alone. Actual search charges with replays were 10,046 and 22,200. The correction passes the first verified expression directly to promotion, retaining the learner's validation and evidence checks.

Same three blocks, five demonstrations and two held rows each. Same 400/100000 caps, exact scheduling flags, initial roots and 80/20000 expansion triggers. One warmup, six alternating-order trials, fresh learners, first measured trace retained. Both verified and promoted 12/12.

| Single-solve stream | Broad | Resumable |
|---|---:|---:|
| Search charge by block |770 / 3418 / 835|720 / 5098 / 5282|
| Evaluated candidates |231|445|
| Primitive / inverse / symbolic |1448 / 3575 / 0|2745 / 8355 / 0|
| Total search charge |5023|11100|
| Search CALL events |518|841|
| Held primitives / CALLs |114 / 32|100 / 18|
| Promotion validation primitives / CALLs |342 / 120|300 / 78|
| Search charge plus held and promotion primitives |5479|11500|
| Median lifecycle ms before serialization |22.48|35.12|
| Median final serialization ms separately |1.25|1.25|
| First recorded serialized bytes |6520|6480|

Lifecycle includes learner construction, row generation, activation, solving, verification, promotion, both indexes and instrumentation. Raw stage times are nanoseconds. Behavior rebuild time is nested in promotion. Serialization is in memory. No disk I/O in learner time. The sums use Work's accounting convention. CALLs are separate events. Inverse charges count vector elements, not CPU instructions. Python traversal, probes, index construction and administrative work appear in elapsed times. No hardware energy or allocator measurements. Identical stream repeats quantify timing noise only.

Of 6,077 excess search units, 4,780 are inverse charges. All three widening episodes together account for +6,492 against the corresponding broad tasks. Other tasks offset 415. At b1_0, b2_0 and b2_1, narrow roots grew from two to 4, 8 and 9 respectively. This is a comparison of evolving trajectories. Prior solutions can differ between arms, so it does not isolate causal penalties at identical snapshots. The principal lead is a poor initial request plus expensive residual exploration before the missing branch enters. No size threshold follows.

## Audit of implementation and evidence

- **Enumeration is an implementation cost.** Cycle 51 sorts every unary ID and constructs the inactive complement. [UnifiedScheduler](../concept/tokens/unified_scheduler.py#L296) traverses the entire catalog even for telemetry, sorts it again without BehaviorIndex, then counts inactive entries. The lookups in Work.retrieved omit this work. Use a positive root view, maintained counts and lazy posting cursors. Instrument visits separately.
- **Maintenance is avoidable.** [Promotion](../concept/tokens/constructive_reasoner.py#L682) calls refresh even in incremental mode. [BehaviorIndex](../concept/quantitative/behavior_index.py#L12) traverses the entire token set. These 12 promotions visit 78 entries per trajectory, though this scheduler uses index=None. The first measured internal rebuild timers total 0.38 and 0.41 ms. This cannot explain the measured gap. Prefer demand-driven or incremental indexing with transitive invalidation on rewrite.
- **Deactivation leaks.** [HO dispatch](../concept/tokens/unified_scheduler.py#L661) passes hard exclusions alone. The Cycle 47 supplied reciprocal composition fixture returned the same verified HO program when deactivating the template, all five bindings or both. Each case had zero expansions. Both template selection and free callable binding need the current eligibility view. Preserve hard dependency checks separately, since an already bound parent can legally execute an inactive dependency.
- **Frontier regeneration is partial.** [Expansion](../concept/tokens/unified_scheduler.py#L673) registers binary tokens but only queues new unary calls on leaves and at most 12 older nonleaf terms, unlike [ordinary admission](../concept/tokens/unified_scheduler.py#L463). Binary candidates can appear on later admissions. No guarantee exists for old argument tuples. The unary backfill also omits the normal depth guard. Queue lazy deltas over retained compatible tuples with a shared depth policy. Track dropped opportunities explicitly.
- **Statistics can disappear.** The b1_0 widening is visible in Work.retrieved_ids but the returned activation_stats is empty. Several ordinary success exits, including [line 806](../concept/tokens/unified_scheduler.py#L806), omit the argument to _finish. Populate it centrally.
- **Preservation is not a savings count.** The [counter](../concept/tokens/unified_scheduler.py#L699) copies len(seen_exprs), including leaves and rejected representatives. We compared expression multisets actually entering _eval_expr across the two restart waves on identical inputs. Both continuation cases claimed 80 preserved. Rare recovery overlapped by 1 evaluator expression, sixth by 76. Restart versus continuation charges were 2151 vs 2016 and 19854 vs 19000. Sixth failed both. The overlap excludes leaf insertion, inverse work and within-expression memoization. It cannot be interpreted as a causal saving either.
- **Constraint scope needs an architectural contract.** With monotonic widening and immutable semantics, existing exact evaluations remain valid. Absence in an old domain is provisional. Expansion reopens complement search and reseeds the target, but retains goal_seen, only follows the first parent during reconstruction and does not reopen ho_ran. Existing backward subgoals need not meet newly admitted inverses. Requirement solver domains are local to a binding invocation. There is no demonstrated persistent constraint closure across widening. Version the domain per hole, retain proven constraints, and replay new edges against old goals and old edges against new goals once. Test against a small exhaustive fixed-domain closure and multiple insertion orders. This is a completeness risk under bounded search, not observed incorrect arithmetic.
