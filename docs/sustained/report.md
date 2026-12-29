# Sustained dogfood after Cycle 77

Astra • production comparison of [Cycle 76](https://github.com/jakerslam/quark-lm/commit/35e15c9) and [Cycle 77](https://github.com/jakerslam/quark-lm/commit/88c4c2a)

**The original bottlenecks respond to targeted changes. The remaining cost depends heavily on which observations rule out candidates and how much work happens before proof search.** The production tests use ordinary acquisition with promotion and optional discovery. Two additional checks below are explicitly experimental.

## Paired production results

We replayed both original 32-request streams and added two 36-request streams with new graph samples, longer path expressions and a harder repeated failure. Both revisions ran on the same 136 requests. Each acquisition started from a restored snapshot in a fresh interpreter. No audit labels entered learning.

| Full policy | Cycle 76 | Cycle 77 |
|---|---:|---:|
| Original streams, CPU seconds | 49.67 | 22.57 |
| Original streams, exams | 28,326 | 1,481 |
| Original streams, prover calls | 656 | 65 |
| Fresh streams, CPU seconds | 87.11 | 27.89 |
| Fresh streams, exams | 53,916 | 19,517 |
| Fresh streams, prover calls | 654 | 65 |

The full policy opts in to post-promotion discovery on both revisions. CPU includes restore, acquisition, discovery and serialization. Timings are descriptive single runs on a shared host. The deterministic work counts give stronger evidence. The two fresh curricula share a domain and some tasks. They do not establish scalability across domains.

Both revisions selected the same expressions on the fresh streams. Each passed all 512 held-out checks on each of 56 answers and left 16 deliberately unrepresentable requests unresolved. Ten of 32 new targets used a retained compound. The original streams produced 56 correct answers and eight appropriate failures per revision. The earlier case where a static library made five audit errors on one replay task persisted.

### Fresh-stream controls, Cycle 77

| Policy over 72 requests | Exams | CPU seconds |
|---|---:|---:|
| Fixed primitive library | 4,271 | 3.60 |
| Retain, no discovery or positive filter | 54,394 | 20.09 |
| Retain, default settings | 19,517 | 7.52 |
| Retain and discover, implication pruning off | 19,517 | 27.36 |
| Retain and discover, implication pruning on | 19,517 | 27.89 |

All five arms matched on held-out correctness for these fresh requests. Retention reduced revisits from 169 to 92 exams relative to the fixed library, yet revisit CPU grew from 0.59 to 1.34 seconds even with discovery off. The positive filter alone reduced the retaining policy's CPU by 63% compared with unfiltered retention. Discovery still cost 3.71× the total CPU of default retention for the same answers.

[Methods and commands](methods.md) · [Validated summary](summary.json) · [Runner](run.py)

## What scaled

* Repeating the original disjunction at each growth checkpoint now costs **7, 7, 7, 7** examinations. It previously cost 1,141, 2,025, 3,277 and 4,961. The same improvement holds with the new signed paths. In each fresh stream only three atoms survive the positives. Seven is the number of nonempty subsets of those three.
* Each learner starts with 15 supplied expressions. Cycle 77 finishes with 31 rather than 32. It reuses the existing density token, avoiding the previous duplicate. The 16 genuinely new acquisitions still enter each library.
* On [eight identical requests](repeat.json), automatic reuse after the first promotion incurs zero further prover calls and leaves seven certificates. Forcing discovery on every reuse produces 16, 15, 2, 0, 0, 0, 0, 0 prover calls and retains 15 certificates. All last five rounds skip 12 prior failures each. Both warm and restored trials agree. The two policies differ in knowledge retained, so the reuse saving alone does not show that every skipped investigation was worthless.

## What still grows

On the new unsuccessful query, symmetry and density with even edge count, all but two atoms survive the positives. Both new streams require **833 → 1,561 → 2,625 → 4,089** examinations. At the last checkpoint this is exactly the number of singletons, pairs and triples among 29 survivors. The library grew by 63% between checkpoints while examination count grew 4.91×. This is an intentionally difficult workload, not a prevalence estimate.

[Separate replication of the published scaling fixture](scaling.json) shows the same dependence. All unfiltered counts at 64 are 43,744.

| Supplied tokens | Original disjunction | Symmetric, dense and even | Diagonal and even |
|---:|---:|---:|---:|
| 15 | 7 | 129 | 469 |
| 32 | 14 | 833 | 4,991 |
| 64 | 14 | 5,488 | 41,727 |

The original 3,124.6× examination reduction reproduces. On the last task the filter removes one atom. At 64 tokens the fixture has ten distinct behaviors across all 512 three-node graphs. These are 64 syntactic competitors, with limited observed semantic diversity.

## How much did discovery contribute?

On both fresh streams, Cycle 77 gained seven certificates at the first acquisition and eight at the second. No later acquisition added a certificate. Across 72 requests, 25 of 32 discovery runs made zero internal prover calls. These zero-call runs still spent **15.12 seconds** in discovery out of 18.82 discovery seconds overall. No implication pruned a candidate in any of the four Cycle 77 streams. Removing certificates from newly acquired premises made no difference.

In a [separate instrumented replay](work.json), the fourth acquisition made **51,200 expression evaluations inside discovery**, skipped eleven known failures and made zero prover calls. [Production discovery](../../concept/tokens/relations.py#L518) computes signature vectors before [checking failed attempts](../../concept/tokens/relations.py#L731). Skipping a proof can leave almost all of the preparation cost intact.

The [converse-orientation replay](orientation.json) no longer saves examinations from learned proofs in either orientation. Filtering already discards the redundant candidates on these tasks. [Post-promotion discovery](../../concept/tokens/relations.py#L1973) still requires an opt-in and does not turn on the benchmark's separate live-atom and converse options. These streams give no evidence of a learned decision to invest in discovery.

## Could the remaining failure cost be avoided?

Every failed request had a [training witness](witness.json). At least one negative graph satisfied every atom that passed the positive examples. No conjunction of those atoms can reject it. Both fresh hard probes had 26 such graphs. No successful request had one.

We tried the same sound check at two locations in benchmark-only copies of the synthesis function. Each trial used both fresh streams with discovery off and compared against its own stock baseline. These are resolve-only CPU times. Both variants preserved byte-identical learner state and all answers after every request.

| When the check runs | Candidate exams | Paired CPU seconds | Reduction |
|---|---:|---:|---:|
| [After scoring](guard.json) | 19,517 → 1,245 | 11.45 → 11.43 | 0.2% |
| [During scoring](early.json) | 19,517 → 1,245 | 11.53 → 8.13 | 29.5% |

The second trial shuffled observations in both arms. It evaluates one negative across surviving atoms at a time and stops at the first decisive witness. Hard failures fell from 3.87 to 0.35 seconds. New successful requests rose from 4.79 to 4.94 seconds. This exploratory result depends on how often witnesses occur and how soon they appear. It does not cover failures caused only by the arity limit. No part of either variant was installed in production.

## Decision

The evidence supports continuing with this architecture. It shows large, reproducible reductions in avoidable search and repeat proof work. It leaves the economic case for autonomous discovery open. The strongest next test is to skip discovery preparation itself when no relevant proof opportunity has changed, then measure total cost against retained expressions alone. Test early rejection on workloads with few failures and late or absent witnesses before adopting it. Both changes should preserve the same outcomes and report actual evaluation cost.

Regression suite at 88c4c2a passed 150 tests and three subtests, with one deprecation warning. No changes to production or the LLM core.
