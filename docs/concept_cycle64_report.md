# Cycle 64 · Efficient composites and a failed compounding test

**Outcome B.** Exact sharing helps execution. Learned operands sometimes expose a useful decomposition, but they displaced more solutions than they enabled. The strongest primitive control won on both the controlled sequence and the blinded workload. Keep local sharing and the checked execution API. Keep decomposition, activation and cross-candidate caches experimental.

## A · Reproduction and freeze

Branch codex/cycle64 starts at 0d55c72, which adds only Astra research to 5e6614c. [Protocol](c64/protocol.md) and [task generator](../concept/benchmarks/cycle64/tasks.py) frozen in cc95486 before production edits. [Baseline table with component times](c64/baseline.md), [raw replay](c64/base), [pinned report](pre64/report.md). IDs, counts and held-out outcomes reproduced, including 30/30 and 16,220 repeated COMP operations out of 19,215. Only timings and timing-bearing snapshot sizes varied. Native stock took 387.87 ms versus the historical 388.24 ms. Exact links took 272.82 ms and local sharing 293.56 ms. With shared verification, links took 113.93 ms and balanced primitive search 95.91 ms. Replay used the original resolver because Astra instruments recursive function calls by copying the old source.

## B · What a composite represents

The 32-step property has 191 expression occurrences and eight structurally distinct nodes after restoration. The existing canonical DAG keeps the inlined expression, identity, evidence, scope and dependency records. No storage format changed. Stable identity is compatible with multiple execution plans. The [finite and representation checks](c64/controls.json) re-expand linked terms and check equality.

[Relational execution](../concept/tokens/relations.py) now uses one operation implementation for both shared and unshared evaluation. By default a synchronous invocation has one private intermediate map keyed by immutable structural expression. Graph, bindings and domain stay fixed for its lifetime. No entry survives the call or crosses any trust, scope, revision or evidence boundary. Raw expression evaluation has no authority to approve a claim. Use eval_rel_token for authorized unary token execution. It resolves the root against the attached ledger every time. No memo of final predicate answers or persistent compiled plans.

The checked path requires a validated same-scope parent predicate and constructor, positive validation counts, compatible roles, and exact equality of parent substitution with the current body. Discovery edges and logical support alone cannot pass. On mismatch it evaluates the authorized body directly. Invalid roots are refused. Independent recovery can authorize a body while leaving a revoked parent unusable. The caller must serialize concurrent mutation with the read. No claim of atomic mid-call revocation. The benchmark prepares checked steps once per frozen search. Production search keeps its existing candidate policy. Checked token execution is available directly, without making the experimental search mandatory.

## C–D · Matched execution and primitive controls

[Chain driver](../concept/benchmarks/cycle64/chain.py) and [trials](c64/chain.json). Seeds 64171–64175. Warmup then five shuffled repeats, summed per-seed medians in ms. Each of 30 tasks uses fresh train, validation and audit partitions from the same power-friendly generator. Every arm passed all 30. Timings include acquisition, search, promotion, verification, serialization, restoration and a fork revision. Search counts and peak Python allocations are separate profiles. The stock arm uses the common evaluator with sharing disabled. See A for untouched historical stock.

| Arm | Total ms | Search COMP | Median peak KiB |
|---|---:|---:|---:|
| Stock recursive | 385.44 | 19,215 | 508 |
| Shared search and verification | 131.23 | 2,995 | 508 |
| Checked links | 271.52 | 2,995 | 505 |
| Links and sharing | 115.82 | 2,995 | 506 |
| Forward primitive | 339.35 | 18,675 | 422 |
| Primitive local sharing | 217.78 | 7,485 | 476 |
| Balanced winner only | 347.46 | 18,675 | 422 |
| Balanced with local sharing | 148.50 | 7,485 | 454 |
| Balanced with shared prefixes and verification | **96.88** | 1,520 | 1,279 |
| Links with shared prefixes and verification | 118.40 | 2,470 | 2,045 |

The controlled learned run eliminated 84.4% of search joins with local sharing. Exact links plus sharing reduced total time by about 70% from unshared stock. The equal-coverage balanced prefix control still won all five seeds. Prefix reuse retains more sets. Its lifetime in research is one immutable task and each map is isolated by graph and binding. Balancing only reassociates COMP in order at primitive promotion. It produced the same 25 post-root expression IDs. The forward baseline gets a path prior and supplied transitivity and symmetry schemas. This is deliberately favorable on this sequence.

## E · Blind test of intellectual contribution

[Experiment](../concept/benchmarks/cycle64/blind.py) and [raw answers](c64/blind.json). Five seeds, 14 solvable-in-principle tasks per seed plus one exact conflict each. Signed oracle words of lengths 2–5 include both endpoints, opposite directions and two independently named graphs. The evaluator generates independent join labels on 6, 8 and 12 nodes with changing densities. Search sees opaque role names and training observations only. Both arms have the same two supplied predicate schemas. Count success only if the first training fit passes all validation examples and all independent audit cases. Training failures do not receive hints from validation. Conflicts are abstention controls and excluded from the 70 discovery denominator. All five were rejected.

Each learner gets the same task data. Prior experience consists of six shuffled, separately labeled problems with failed items retried while progress is possible. The experimental arm alone pays for acquiring and storing the successful bank. Its unary terms can become atoms under either direction and bind to any compatible input slot. No target expression, target operator choice or parent ID reaches search. Both arms enumerate by atom count with lexical ties, compose signed words lazily, deduplicate identical expanded words, balance expressions and share local intermediates. Each gets at most 128 distinct predicates. Learned atoms change representational cost and therefore candidate order. This is the treatment. Replacing an acquired atom by its exact primitive expansion in the same slot isolates the contribution of identity from that of ordering.

| Access | Verified /70 | Constructed incl. conflicts | Training rejects |
|---|---:|---:|---:|
| Primitive only | **41** | 4,224 | 4,169 |
| All eligible learned operands | 33 | 5,140 | 5,092 |
| Checked references only | 33 | 5,140 | 5,092 |
| Negative endpoint compatibility | 33 | 5,140 | 5,092 |
| Shallow top two | 34 | 4,912 | 4,862 |
| Inlined operands, same slots | 33 | 5,140 | 5,092 |
| Flatten to primitive vocabulary | 41 | 4,224 | 4,169 |
| Randomized learned atom order | 32 | 5,629 | 5,579 |
| Restored bank | 33 | 5,140 | 5,092 |

Per-seed learned versus primitive scores were 6/9, 6/7, 8/10, 9/9 and 4/6 out of 14 each. The two shared-endpoint tasks are familiar controls. Removing them leaves 23/60 versus 31/60. Of all 70, both solved 31, only learned solved two, only primitive solved ten and neither solved 27. Learned search exhausted the stream on 22, failed validation on 13 and failed independent audit after validation on two. Both audit failures were three-step symmetry cases. Primitive search exhausted 15 and failed validation on 14. No audited answer feeds the bank. Discovery outputs are independently persisted and revoked on isolated forks, not chained into subsequent test tasks.

**Causal controls.** Both learned-only wins occurred on the same two-input structure, two forward steps on each input, seeds 64172 and 64174. Removing the selected learned operand lost both. Retaining only that operand solved both in 35 exams. Equivalent inlined slots preserved both. Of 25 learned successes using any acquired operand, four lost success when all selected operands were masked. Both successes with two distinct operands survived either mask and joint removal. The masks remove search access and preserve other knowledge; they do not prove logical necessity. The two-input wins can therefore support useful search ordering in a narrow case, without establishing general compounding.

**Selection ceiling.** [Post-freeze diagnostics](c64/diagnose.json) enumerate every subset of the small acquired bank. Selecting the most economical successful subset with knowledge of the audit answers gives 46/70. This is a hindsight upper bound within the given stream policy. Of 36 parent uses in these oracle winners, full, exact and requirement filters exposed 36 of 36 among 285 retrieved slots, 12.6% precision. Shallow exposed 10 of 36 among 75 slots, 13.3% precision. These are micro counts against a single chosen witness, with alternative valid explanations possible. Lexically reversing opaque role names yielded 34/70 learned and 41/70 primitive. Broad retrieval found the potentially useful operands but still lost solutions before the candidate cap.

**Equal work check.** [Additional ceilings](c64/limits.json) charge every uncached algebra operation through final audit with the same 128 candidate cap. At 256, 512, 1,024 and 2,048 visits, primitive solved 9, 28, 39 and 41 versus learned 7, 19, 32 and 33. No task exhausted 2,048. An exploratory subtraction skips a complete word's converse only for the two predicates proved invariant to converse. At 2,048 this gave 42 versus 37. Do not generalize that shortcut to arbitrary predicates.

## F · Cost, repeated use and scaling

The blind bank cost 47.51 ms across seeds, including failed attempts, checks, initial snapshot, restoration and revision. Cold first passes including conflicts cost 251.41 ms learned before setup versus 181.89 ms primitive. Later per-seed median passes across three repetitions summed to 251.07 versus 182.27 ms. With one setup, 298.58 versus 182.27 ms. Warm learned cost exceeded primitive on every seed, even excluding setup. No cumulative prefix of 15 tasks broke even including acquisition. Repeating this task mix at observed rates has no finite crossover. Raw expanded-slot warm time was 250.93 ms. There is no timing claim about other distributions.

The separately instrumented single pass spent 181.78 versus 123.65 ms executing training candidates, 29.35 versus 21.71 in generation and residual search, 0.60 versus 0.04 in selection, 25.72 versus 27.06 checking validation and audit, 8.41 versus 9.32 in persistence and 1.23 versus 1.36 in promotion and revision. Costs are learned then primitive. Peak per-query traced allocations were approximately 1.97 MB for each, excluding resident bank. The learned arm executed 20,052 COMP operations versus 17,678 including verification. These instrumentation runs are separate from repeated timings.

[Interference](c64/interference.json) reuses Cycle 63 synthetic distractor construction, including acquisition, index build, two solves, restoration, revision and rebuild. At 1,000 renamed aliases median total fell from 238 to 89 ms with grouping, and at 10,000 from 2,690 to 1,196 ms. Both conditions verified both high-size trials. On varied signed-word distractors, grouping reduced 1,001 slots to 1,000, verified zero of two and increased median cost from 434 to 468 ms. Both conditions solved 0/5 at ten and 1/5 at 100. Some alternate predicates matched training and validation but failed audit. The high-size probes have only two seeds. Grouping redundant aliases does not solve diverse interference.

The [opaque everyday probe](../concept/benchmarks/cycle63/transfer.py) independently searches 20 candidate direction words from two demonstrations. It recovered the resource dependency composition, moved two outputs when availability changed and filled the missing output after new evidence. Structural encoding, enumeration and missing-data inspection were supplied by researchers. The native unary resolver alone cannot acquire a two-input procedure. No semantic or scheduling competence is inferred.

## G · Architecture and verification

Production changes are confined to [relations.py](../concept/tokens/relations.py). Shared and uncached paths use one implementation of each relational operation. No persistent result cache, token language, second graph, learned selector or new primitive. Keep the ordinary resolver's signature and fall back to the body when links are unproven. Retire duplicate benchmark interpreters only when historical replay can be preserved. Do not adopt the provisional selector, cross-candidate maps or predicate-specific shortcut as defaults.

[Regression log](c64/tests.txt) records 193 passes and a single missing quark-wiki103.pt skip. [Execution tests](../concept/tests/test_cycle64.py) cover distinct bindings, nested and restored bodies, mismatched edges, scopes, evidence withdrawal and reauthorization. [Blind regression](../concept/tests/test_blind64.py) checks conflicting evidence and a causal mask. The [finite replay](c64/controls.json) repeats 1,573,888 checks against independent set operations. Component stages are cc95486, 8817610, 0edc865, 0aa19eb, b5d5c46, 53f5075 and 91a20ff.

Run from the branch root with local Git history and the existing Python test environment. The [script](../concept/benchmarks/cycle64/reproduce.sh) exports the frozen baseline to temporary storage and runs the new trials separately. Raw time units are nanoseconds. Timing, memory and metadata bytes vary.

```sh
sh concept/benchmarks/cycle64/reproduce.sh
```

## H · Decision

Outcome A failed the [preregistered criterion](c64/protocol.md). Outcome C is inconsistent with the observed execution savings. **Outcome B survives.** The next discriminating question is whether training observations alone can identify when *not* to spend a candidate slot on a composite. Use the same optimized primitive stream, equal operator ceilings and independent first-fit checks. Compare any proposed decision rule against abstaining from acquired expansion and the hindsight ceiling. Do not expand the architecture merely to recover these examples.
