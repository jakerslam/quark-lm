# Pre-Cycle 51 Siege — what should enter search?

Baseline d89b203, including 63c061b. Exploratory Python fixtures only. Reproduce with
`python3 -m concept.benchmarks.pre51_activation > /tmp/pre51.json`.
[Probe](../concept/benchmarks/pre51_activation.py) · [raw A and C](concept_pre51_activation.json) · [B report](concept_pre51_executable.md) · [B data](concept_pre51_executable.json).

## Finding and architectural decision

A known requirement can select a small posting list cheaply. Generating a useful requirement when the decomposition is unknown remains the harder operation. The missing interface is **a resumable request for candidates at a particular unresolved position**. It needs a reason to widen, a continuation and a record of what remains unexplored. Re-running search after guessing the wrong roots can cost more than activating everything.

The [doctrine](architecture_principles.md) calls for variable resolution and preserved semantics. Cycles 41–43 established descriptor lookup and learned templates, with a routing confound in 43. Cycles 44–46 unified requirement traversal across polynomial and behavioral evidence. Cycles 47–48 separated coupled structure from execution and compilation. Cycle 49 showed useful reuse alongside interference. The [pre-50 probe](concept_pre50_distill.md) and [Cycle 50](concept_cycle50_report.md) show why recurrence alone cannot set eligibility. Cycle 50 saved 14089 operations on confirmation with static calibration but periodic calibration added 840 operations with identical second-round search work. No evidence here establishes sustained compounding.

## 1. Activation as constraint propagation

Use one request containing scope, type, role, known inputs, required output or allowed set, constraints, evidence strength and remaining budget. Propagate through the existing req_solver traversal. At a hole, start from the most selective available posting in HierarchicalPropertyIndex and check other constraints on demand. Avoid constructing the entire allowed_ids domain before solving. A proven type or domain contradiction may close a branch. A fitted polynomial or failed probe merely orders it. Exact descriptor matches still require execution.

Keep the current frontier, memo scope and work counter. Widen on empty intersection, contradictions exhausting current alternatives or an unsuccessful work slice. Resume at the affected hole. Preserve a fair fallback for unknown descriptors. Exhaustion means unresolved. Bounded widening cannot guarantee completeness. Neither this nor greedy early stopping proves minimum cardinality. Exhaustive small-subset replay can measure excess activation offline.

Static calibration is cheap at query time but insensitive to the goal. Whole-library scoring still scans. Indexed demand fits existing property_index and req_solver. Extend typed postings to relational predicate and argument role, then causal effect and satisfied prerequisites, with unknown preconditions left open. No cross-domain transfer measured here.

### A. Dynamic activation

Three validated supplied unary capabilities, square, double and 1/(x+17). Cycle 50's six tasks plus a shifted reciprocal. Identical five demonstrations, two check rows, 400 evaluations and 100000 charged operations. A common candidate adapter controls ordinary retrieval and the complement index. Static uses the prior square-only policy, with no recalibration. Goal fits degree at most two, prefers exact matches then up to two same-degree entries in insertion order. An unfit goal guesses degree two. This heuristic is weak and order-sensitive. Expansion restarts after at most 80 evaluations or 20000 operations using the remainder. Held outcomes never trigger widening.

| Policy | Verified | Work.retrieved | Charged operations | Median suite ms |
|---|---:|---:|---:|---:|
| All |6/7|27|31171|57.81|
| Static |5/7|9|23435|60.55|
| Goal |5/7|9|23440|64.01|
| Expand |6/7|24|25813|54.89|

One warmup and four rotating trials. Times include routing, local index creation, failed waves, search and verification. Shared setup separate. Retrieval counts include repeated visits, exclude fitting and routing. Raw stages record root IDs, route time and expansion. All missed (x³+x)². Shifted reciprocal required widening under this policy. Square spent 1986 operations before the wider wave solved it in 165 more, executing the reciprocal. This is a bounded recovery control, not mathematical necessity. Expansion saved 17.2% charged work against all. The small timing difference is inconclusive.

For a fixed x+9 goal among 10, 100 and 1000 supplied offsets, exact postings returned one root. Median route times after two warmups were 57.5, 59.0 and 58.5 µs over ten probes. Total query medians were 194, 198 and 196 µs. Incremental promotion and index construction for successive batches of 10, 90 and 900 took 1.36, 41.3 and 3393 ms. This isolates a warm exact hit. Neither misses nor growth in maintenance cost can be ignored. No general scaling law follows.

## 2. Availability and participation

Keep one semantic registry. Inspection resolves an identity. Search enumerates eligible roots. Execution follows the selected root's dependencies under ordinary validation and safety rules. An authorization or invalidation exclusion must still propagate transitively. Low expected utility must not use that exclusion. The dependency probe activated only x²+1 and recorded both parent and square during held execution. In production unify scheduler retrieval, complement fallback and higher_order enumeration behind the same root iterator. The current scheduler can scan all tokens when a complement round is empty or repeated. The prototype disables that path for empty views and uses one round. It covers numeric unary search only.

## 3. Recursive distillation

See [executable autopsy](concept_pre51_executable.md). Keep stable semantic IDs pointing at versioned canonical DAG roots. Evidence references original roots. Derive token templates, dependency lists, lookup aliases and compiled forms from the chosen revision. Use distill.py to propose and RecursiveLibrary.factor's transaction and undo model to install changes. Check expansion, scope, errors, dependencies, held outcomes, restore, duplicate promotion and rollback before switching roots. Exact repeats default to DAG sharing. Introduce callable boundaries only for measured reuse or independently meaningful roles. Parameterization must save more than bindings, evidence and journal costs or enable verified new behavior. Compilation is a disposable execution choice. Eligibility is a separate query decision. The current packer is a persistence format, not yet this live authority.

## 4. Adaptive capacity

### C. Cumulative stream

Three consecutive blocks of four, starting empty. First two reproduce Cycle 50's curriculum, then higher-degree combinations, a linear control and a reciprocal. These mix variations and changed structures without certifying semantic novelty. Periodic runs attempt two Cycle 50 source rewrites after blocks one and two with index refresh. No calibration. Same query limits as A. Times include acquisition, routing, extraction, verification, promotion, maintenance and serialization. Operation counts cover search only. Median of three after one warmup, fixed order.

| Activation | Periodic | Search ops by block | Lifecycle ms |
|---|---|---|---:|
| All | no |770 / 3418 / 835|27.68|
| All | yes |770 / 5989 / 2709|36.00|
| Expand | no |720 / 5114 / 5212|44.65|
| Expand | yes |720 / 6171 / 5832|48.96|

All promoted 12/12. The second extraction even proposed wrapping existing CALLs. Reject aliases with no new generalization or measured benefit. The first block's small gain reversed. Cheap successful small-library search leaves little room to repay restarts. This experiment cannot locate a capacity boundary.

Define capacity as the longest prefix since consolidation meeting preregistered rolling accuracy, tail latency, memory, lifecycle expenditure and old-skill retention limits. Record right censoring when no breach occurs. Fork identical checkpoints, randomize matched streams, separate known skeletons from held-out dependency graphs, and compare time to breach over seeds. Keep provisional status and revision age on the same indexed graph. Promote verified discoveries immediately with provenance. Incrementally maintain changed subtree counts and affected postings. Consolidate only when conservative expected future savings exceed rewrite, verification and rebuild costs or a measured resource limit requires intervention.

## 5. Learning relevance

Represent a successful request path as an ordinary typed expression over requirements and intermediate roles. Anti-unify repeated paths across distinct solutions, replacing specific IDs with roles where supported. Store evidence of cost and success relative to an alternative in that context. Validate by randomized matched replay on new problems, including rare exceptions and descendants. Give stale failures a decaying ordering penalty with occasional exploration. A timeout cannot prove irrelevance. Separate realized execution from hypothetical replay. A shared abstraction can index many instances, but only if its discrimination saves more work than binding and maintaining it.

Run a frozen knowledge versus growing knowledge by frozen routing versus learned routing factorial. Measure novel acquisition per total second, activation overhead, transferred pathways, missed opportunities and retention. A learned route earns promotion only if future net benefit survives controls. This experiment remains open.

## Cycle 51 allocation

1. 30% resumable requirement-driven activation and recovery across all candidate paths.
2. 25% executable transaction, stable identity, restore and reversible deduplication.
3. 20% learned request paths with causal controls.
4. 15% capacity-to-breach streams and adaptive maintenance.
5. 10% cross-domain transfer, telemetry and negative controls.
