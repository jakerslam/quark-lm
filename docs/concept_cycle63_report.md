# Concept Cycle 63 · Reliability improved, economic compounding failed

**Decision.** Keep the persistence, verification and execution fixes. Keep the two-operand search and alias grouping in research. Live learning now matches restarted learning on the audited sequence. Strong forward enumeration still costs less at equal coverage. No new foundational operators or Core changes.

## A · Baseline and design

The implementation branch starts at Astra 7f9a083, whose production tree matches 33f4e7c. [Audit](astra62/report.md), [frozen protocol](c63/protocol.md), [rerun before changes](c63/base), [rerun after changes](c63/after). Freeze af58e16 precedes integrity work 49bef80. Composition 4c28348, economics 400f322 and transfer b663187 preceded final integrity hardening 921706d. Release measurements include that hardening.

The [historical replay](c63/base/replay.json) and [corrected replay](c63/after/replay.json) both pass the 13 checks, all three 20/20 families, ancestor removal, 11 lifecycle stages and sabotage controls. Normal passed, disabled, raw and blind failed. Historical artifacts remain intact. Before implementation all six strict expected failures reproduced. Afterward the same assertions pass without xfail. One Cycle 39 differential previously *required* returning stale 11 from a reused memo after implementation mutation. It now requires 21 from both shared and fresh memos. This explicitly changes that obsolete expectation.

## B · Knowledge integrity

| Paired outcome | Before | After |
|---|---:|---:|
| Controlled five-stage live stock | 10/25 | 25/25 |
| Restarted stock | 25/25 | 25/25 |
| Temporary dependency-free selector | 25/25 | 25/25 |
| Prefix collision exact construction | 0/5 | 5/5 |
| Same evidence with suffix collision | 5/5 | 5/5 |

See live, pressure, autonomy and integrity in the two rerun directories. [Restart tests](../concept/tests/test_cycle63.py) compare repeated triple round trips per step, parents, result, ledger, alternative grounding and recovery. The cold and live answers agree on all five parity pairs. All 25 statements in new-seed terminal snapshots also verified in separate interpreters.

* [Packing and restore](../concept/tokens/canonical_dag.py) retain declared relational lineage even for inlined expressions. Actual CALL references remain derived from bodies. [Learner restoration](../concept/tokens/constructive_reasoner.py) checks scope, identity and ledger consistency. It recovers missing old inline links only with corroborating support. Legacy execution_edges includes historical lineage for compatibility. Its presence alone does not prove runtime invocation.
* [Resolver and ledger](../concept/tokens/relations.py) allow verified derived predicates, check every training label, remove partial promotion and unsafe prefix elimination, and retain just the selected fallback. A supplied validation_graphs partition must be nonempty, disjoint by exact graph and correct after selection. Failure ends that attempt. Isomorphic conflicting labels cannot both fit these invariant terms. There is no general isomorphism detector. Independent sampling and semantic scope still require the caller. Scope is an exact optional key. Evidence fingerprints identify batches, without proving independence or retaining all observations. Fitting observations is limited evidence.
* Empty evidence cannot revive a conclusion. Logical support recomputes grounding, evidence withdrawal removes that support, and independent or alternative justification may preserve a conclusion. A discovery link alone does not imply a logical premise. Unrelated role counterexamples no longer refute every predicate. Supplied nonempty evidence IDs remain a trust boundary.
* [Authorization](../concept/tokens/cognitive_token_lib.py) checks attached ledger and token state, prevents duplicate registration replacing an implementation and refuses ordinary re-registration as recovery. Numeric memo identity includes trust mode and reachable template, signature and authorization state. This costs a dependency walk. [Adversarial results](c63/after/integrity.json) include nested denial, archival execution, cache reuse after revision, direct mutation and duplicate identity. The replacement probe now restores the unchanged original because replacement was refused.
* Concurrency contract is authorization at CALL entry. A call already admitted can finish. The paused call returned 36 and subsequent entry was denied. Writers must serialize acquisition, revision and snapshot operations. There is no atomic mid-execution revocation. Direct edits to Python dictionaries are unsupported. Attached libraries use the ledger as a veto and keep token status for compatibility. Standalone legacy libraries retain their status-based contract. This is not a tamper-proof single immutable authority.

## C · Composition

[Experiment](../concept/benchmarks/cycle63/composition.py) and [records](c63/composition.json). Five seeds 63071–63075, eight tasks each, at most 128 predicate examinations. Independent joins and layered graphs supply observations and separate validation and audit labels. Learners receive opaque names. The harness teaches 1,2,4, shared origin and symmetry first, then retains a training and validation winner on 3. This favorable sequence and using right-hand terms as operands are researcher decisions. Neither parent ID is supplied to search. The origin task is familiar. Named-input trials test execution only because persistent relational acquisition remains unary.

| Search | Verified /40 | Examined | Search evaluator visits |
|---|---:|---:|---:|
| Expanded grammar | 23 | 2,394 | 63,695 |
| Pair acquired operands | 29 | 835 | 39,727 |
| Pair, negative observations first | 29 | 835 | 60,947 |
| Wide direction words | 28 | 1,873 | 65,559 |
| Forward words | 20 | 766 | 54,999 |

Three-, five- and seven-step constructions each solved 5/5. Removing the selected operand on three steps erased all successes. Five steps had alternative solutions in all seeds. Seven used two distinct retained operands. Removing either or both erased all five. Four mixed-direction successes also required both selected operands under the tested grammar. Shared ancestry remains possible. This is causal search dependence within one grammar. Primitive computation can reconstruct these paths. Masking access differs from logical retraction.

Pairing solved symmetry of two steps and two named inputs, but missed both endpoint families as standalone targets. Shuffling candidates dropped pairing to 21/40. The first training fit can fail independent validation, and the experiment does not retry with evaluation labels. The original primitive arms saw only the first name. A [follow-up](c63/transfer.json) on seeds 63101–63105 let primitive words range over both inputs. Both solved 5/5 named cases. Across the changed seven-task protocol primitive words solved 32/35 against 24/35 paired. A necessary join-witness filter eliminated zero proposals on these negatives and increased operator visits from 24,904 to 25,434. These observations argue against promoting the composer or filter.

## D · Lifecycle economics

[Raw measurements](c63/economics.json). Warmup plus three shuffled-order repetitions per seed. Totals sum per-seed median chain times in milliseconds. Peak is median separately traced Python allocation peak in KiB. Visits count recursive evaluator invocations during search, excluding validation. Wall times include initialization, retrieval, failed steps, construction, execution, verification, promotion, dependency bookkeeping, persistence, restoration, independent checking and a revision fork for each accepted result. Separate diagnostic forks, subprocess startup, label generation, JSON output and allocation profiling are excluded. Instrumentation costs are present. Input tasks grow in size. Short local timings do not imply an asymptotic law.

| Chain arm | Correct /25 | Visits | Total ms | ms/correct | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Fresh | 5 | 1,080 | 6.81 | 1.36 | 304 |
| Exclude dependent statements | 10 | 3,715 | 17.24 | 1.72 | 347 |
| Bounded two | 20 | 14,239 | 77.97 | 3.90 | 415 |
| Corrected stock | 25 | 22,795 | 137.26 | 5.49 | 533 |
| Dependency-free view | 25 | 22,795 | 137.38 | 5.50 | 514 |
| Wide primitive | 15 | 39,470 | 66.39 | 4.43 | 356 |
| Forward primitive | 25 | 11,240 | 98.90 | 3.96 | 435 |

Per-seed stock times were 26.63, 28.06, 25.43, 26.78 and 30.36 ms versus 19.44, 20.05, 17.77, 18.99 and 22.66 ms. **Zero of five** cleared the 15% threshold. Stock cost roughly 39% more. Masking the selected prior statement erased all 20 post-root discoveries in the paired controls. This satisfies four causal transitions per seed within the restricted search. The power-friendly primitive prior tests the same family directly, while recursive search repeatedly evaluates expanded statements across active predicates. It made roughly twice as many search visits. Reuse is causal and still economically inferior.

The matched-visit wide subruns solved 10/25. Keeping only the selected parent among prior statements retained 20/20 downstream successes, as did placebo removal of an older statement when available. These are diagnostic access controls. They still pay for restoring the library. The primary comparison uses the strongest equal-coverage primitive, not these subruns.

[Exploratory full operand costs](c63/paired.json) include prior acquisition and a terminal revision fork where a persistent library exists. All arms pay for verification and unary success serialization and restoration. Named answers are execution only. Pair and screen pay for reconstruction of the retained three-step winner. The grammar arm uses its own initial prerequisite library. One pass per seed with separate allocation profiling, no economic acceptance claim.

| Arm | Correct /40 | Total ms | Peak KiB |
|---|---:|---:|---:|
| Expanded grammar | 23 | 867.91 | 684 |
| Acquired pairs | 29 | 193.46 | 711 |
| Negative first | 29 | 209.04 | 707 |
| Forward | 20 | 80.27 | 375 |
| Wide | 28 | 87.14 | 410 |
| Multi-input primitive | 33 | 66.97 | 411 |

No accepted answer in this follow-up failed final checking. Coverage and preparation differ. The primitive controls receive transitivity and symmetry schemas explicitly, and enumerate words lazily. The learned arms must discover schemas and recover operands. Increased grammar capacity also materializes terms before examination. Shared examination limits do not equalize these costs.

### Interference

[Scaling](c63/scaling.json) compares full scans with a derived, snapshot-local grouping by alpha-normalized unary predicate and scope. Rebuild after revision, retain every original token. All distractors are synthetic role aliases of two schemas. This deliberately isolates structural redundancy. No finite behavior signatures authorize merges.

| Distractors | Full / grouped verified of 5 | Full / grouped median whole ms | Full / grouped search visits |
|---:|---:|---:|---:|
| 0 | 5 / 5 | 1.46 / 1.29 | 200 / 200 |
| 10 | 5 / 5 | 3.33 / 2.23 | 1,664 / 522 |
| 100 | 5 / 5 | 18.48 / 8.52 | 13,964 / 522 |
| 1,000 | 5 / 5 | 181.16 / 87.43 | 136,964 / 522 |
| 10,000 | 0 / 5 | 1,896.57 / 1,204.59 | 1,000,000 cap / 522 |

Totals include construction, persistence, two queries, index work and revision. At 10,000 grouping cost about 334 ms in acquisition alone, 28 ms for post-revision rebuild, 7 ms live resolution and 1.59 MB per snapshot. The index still scans when built, and authorization synchronization remains linear. Recall here measures selection of the designated parent in a verified pathway, with precision measured against the exposed predicate pool. Grouping retained the target among three representatives with distractors. Full scan timed out before selection at 10,000. There is no demonstrated sublinear lifecycle on diverse knowledge. Representative choice under unequal support or exceptions remains untested.

## E · Architecture and generality

Production changes span six existing files, 175 insertions and 57 deletions against the audit. No new solver, scheduler, authoritative graph, token format or model. Reused substitution and set execution, retained ledger and token interfaces, and replaced duplicate full-library promotion lookup with the existing content ID and signature check. Removed prefix-based rejection, partial hits and multi-hit fallback promotion. Optional scopes live with the ledger. A shared permission check supplements legacy token status. Evidence fingerprints and checking reachable memo state add overhead. Future work should measure authorization versions against repeated dependency walks before adopting another cache.

[Mixed trials](c63/economics.json) gave 10/45 fixed, 14/45 shuffled and 34/45 each for size, privileged order and trial-all training policy. Their respective total costs were 15.60, 25.35, 135.83, 187.77 and 510.01 ms. Fixed wide reached 40/45 in 64.11 ms. The trial-all policy is external and has no unique coverage benefit. The size heuristic exploits the chain generator. [Legacy shuffled stream](c63/after/stream.json) improved from 16 to 17 of 100. No autonomous curriculum selection demonstrated.

[Everyday probe](c63/transfer.json) uses opaque job-to-resource and resource-to-release-event edge observations. Two demonstrations distinguish one of 20 direction words. The derived path changes both affected release events after an update and leaves one job without a known event until additional evidence arrives. The experiment supplies edge semantics, enumerator and missing-binding inspector. Concept executes the relationship. It does not infer that an absent edge means impossibility, choose a plan or understand calendar delays.

## F · Assessment and next decision

* **Passed on the tested fixtures.** Live and cold eligibility agree. Scoped revision, exact evidence separation, cache authorization and the six prior regressions pass. Controlled parent reuse has causal effects.
* **Research only.** Combining two selected terms reaches non-power and mixed relationships. Grouping aliases helps a redundant library. Both depend on assumptions about signatures or supplied grammar.
* **Failed.** Economic target, robust order independence and superiority to strong multi-input primitive search. No basis for widening the production grammar or shipping the experimental selector.
* **Unresolved.** Diverse large libraries, automatic semantics, genuine mixed-stream curriculum selection, atomic concurrent updates and formal completeness. No inference about general intelligence follows from finite graph results.

For Cycle 64, freeze a balanced, blinded set with equal named-input support and common schema costs. Compare primitive lazy word construction with reuse of verified subterms under the same enumerator. Measure preparation, repeated set evaluation and activation separately. Remove each helpful subterm and measure lost coverage. Test diverse scopes and negative transfer before generalizing the snapshot index. Keep the simplest control unless the total economics change.

## Reproduce

Use Python 3.13 and the repository test dependencies. From the branch root run the following. The script runs the historical driver in temporary storage, then the audit and new experiments. Output defaults to a fresh directory. Omit the optional directory to avoid overwriting existing evidence.

```sh
sh concept/benchmarks/cycle63/reproduce.sh
ruff check concept/benchmarks/cycle63 concept/tests/test*63.py concept/benchmarks/astra62/test_audit.py
```

[Final regression log](c63/after/tests.txt) records 188 passed and one skip for missing quark-wiki103.pt. Baseline af58e16 contains the unmodified strict probes. Use a separate checkout there to reproduce the pre-change failures. No historical JSON was rewritten. Times and memory vary. All research drivers live in [cycle63](../concept/benchmarks/cycle63).
