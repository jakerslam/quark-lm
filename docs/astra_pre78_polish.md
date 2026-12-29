# Pre-Cycle 78 implementation polish

Engineering comparison only. The previous agent's scratch files were unavailable, so this is a new matched replay based on Cycle 77 fixtures. No change to the grammar, search budgets, ranking policies, evidence criteria or model. No Cycle 78 scientific results.

## Changes and tradeoffs

* Discovery shares intermediate relation values within a single graph and binding. It packs truth vectors into integers, preserving graph positions and using exact bit inclusion for implication screening. Equal observations never establish a proof. The existing scalar evaluator remains the differential oracle.
* Discovery and conjunction preparation share canonicalization within each request. Scope and arity exclude irrelevant work before authorization in conjunction preparation. Already bound trees avoid an identity substitution. No authorization result persists.
* Both promotion paths register fresh relations through one helper. They retain distinct identity selection, existing-token handling, provenance and status reporting. The helper attaches the learner ledger if the library is detached. No new authority or token schema.
* Failed proof scheduling indexes scoped history on first use within discovery. New failures replace the indexed entry immediately. The persisted list remains authoritative. Writes and building the view still scale with history length.
* Ordinary saves bypass discarded package size diagnostics. Explicit package construction retains the original statistics by default. This reduces work during serialization, with no claim of smaller files.

## Protocol

Run from this checkout with Python 3.13 and the project dependencies.

```sh
git worktree add --detach ../polish-base 88c4c2a
python3 scripts/compare_polish78.py ../polish-base > replay.json
python3 -m pytest -q -rs tests concept/tests
git worktree remove ../polish-base
```

Four alternating pairs of fresh processes run the identical benchmark script against two clean source trees. Fixed hash seed. The 16 combinations of promotion, positive prefiltering, implication pruning and canonical deduplication each see 17 successive requests on one learner. The tasks reuse symmetry, density and coreflexivity in combinations with varying evidence sizes. These are repeated engineering workloads, not independent generalization tests. Four additional discoveries use all 512 three-node graphs. Three more start from a learner seeded with 5,000 unrelated failed investigations. History fixture creation is excluded.

Fixture timing metadata is zeroed before requests only. Compare SHA-256 digests of the reply representation and serialized text after each request. Store one common digest sequence only after equality checks. Timings include failed requests and serialization, exclude graph and learner fixture creation, hashing, interpreter startup and restoration. Memory uses separate warm discovery calls under tracemalloc, excluding the existing learner and reporting peak additional Python allocations, not process RSS. The medians of individual stages need not sum to the median total.

## Intermediate results and limitations

[Initial index](polish78_initial.json) and [goal-filtered index](polish78_concurrent.json) were measured alongside regression runs. All 279 reply/state pairs matched across revisions. The first index allocated 1,013,486 bytes at peak on the history workload versus 193,183 for baseline. Filtering to ranked goals brought this down to 201,330 bytes. This workload intentionally contains unrelated goals. If the history concentrates on live goals, the extra memory can approach the first index again. Graph-local evaluation also retains intermediate sets until each graph finishes, which can be expensive on much larger graphs.

During concurrent tests the final implementation had a slower median synthesis stage (1,476 vs 1,391 ms) despite a faster overall replay. Treat small differences cautiously. The implementation bundles several edits. These measurements do not attribute individual speedups to any one edit. No decrease in proof effort or improvement in acquired intelligence is inferred.

An early regression run overlapped source edits and failed in the post-61 sabotage harness while compiling inspected source. The same controls passed on unchanged files without editing the harness or expectations. Use the fixed-source run below.

## Final replay after regression processes exited

[Raw timings and hashes](polish78.json). All 279 pairs matched in all eight processes. The fixed-source Concept and Core run passed 185 tests with one skip for missing quark-wiki103.pt. No test expectations changed.

| Median per replay | 88c4c2a | 54a5416 | Change |
|---|---:|---:|---:|
| solve (ms) | 1,076.3 | 1,019.1 | -5.3% |
| discover (ms) | 1,089.3 | 697.6 | -36.0% |
| history (ms) | 225.2 | 150.5 | -33.2% |
| save (ms) | 500.9 | 327.9 | -34.5% |
| total (ms) | 2,920.6 | 2,198.3 | -24.7% |
| peak_discovery_bytes  | 355,087.0 | 204,351.0 | -42.5% |
| peak_history_bytes  | 193,183.0 | 201,330.0 | +4.2% |
