# Cycle 72 independent audit of recursive acquisition

**Baseline 9eadb05.** Concept can use an acquired expression to construct its successor across three successive transitions. This was causal in four deliberately compositional curricula. We did not find a case where a third transition of acquired proof reuse was necessary for a later result, or reliable savings against strong alternatives. The selection policy does not decide to initiate relationship discovery by itself.

[Protocol](protocol.md) · [Reproduction and metric definitions](reproduce.md) · [Benchmark code](../../concept/benchmarks/independent72) · [Original Cycle 72 report](../concept_cycle72_report.md)

## 1. Distinguishing three kinds of evidence

### Actual expression acquisition through ordinary resolution

Four new curricula used only graph examples with Boolean labels. Each applied a different relation property to paths of lengths 1, 2, 4 and 8. The properties checked reciprocity, closure among nodes sharing an origin, closure among nodes sharing a destination, and whether three consecutive steps imply a single step. The learner received neither the path length nor the formula. These are engineered opportunities for repeated substitution.

For example, in the reciprocity curriculum Concept first synthesized that every edge can be reversed. It then found that the next examples were explained by applying this rule to the two-step relation. It reused that resulting statement for four steps and again for eight. We checked the actual parent ID on every transition, restored the learner after every wave and executed the resulting program on held-out graphs.

| Visible history during the specified search | Verified expressions across four curricula |
|---|---:|
| All acquired expressions | 16/16 |
| Only the immediate predecessor | 16/16 |
| Hide predecessor at transition 1 only | 4/16 |
| Hide predecessor at transition 2 only | 8/16 |
| Hide predecessor at transition 3 only | 12/16 |
| Hide all history, ordinary shallow search | 4/16 |
| Rebuild to equal depth from primitives with shared evaluation | 16/16 |

All targeted removals caused the next acquisition to fail. Later searches again had access to the older history but did not recover. Each native run used the prior statement three times and recorded **zero semantic proof certificates**. This is recursive expression construction. It does not establish that an acquired implication directed synthesis.

The stronger comparison enumerated the same root predicates and up to three levels of the existing generic substitutions. It memoized subexpression evaluations per graph and retained answers for execution without consulting them to guide search. The two methods returned the **same 16 expression trees** in all three rotations. Native construction examined 160 candidates versus 2,208 for reconstruction. Median total process CPU across four curricula was 1.821 s versus 1.527 s. The ranges overlapped. At 250 ms per curriculum the median coverage was 11 versus 12. At two seconds both completed every wave. The native path checks multiple competing constructions and retains more dependency information. The independent enumerator stops at a verified fit and stores its flat program. They match on answers and validation, not on provenance services. The timing does not isolate an execution speedup.

**Negative control that changed the test.** In the [first run](small.jsonl) the reconstructed final cube property accepted R¹⁶ ⊆ R⁸ in place of R²⁴ ⊆ R⁸. Both passed the original small graphs. A 16-edge directed chain separates them. I added longer chains to training, validation and audit at different node counts and reran every arm. The table uses the corrected run. [Corrected trials](construction.jsonl) · [Parent control](parent.jsonl) · [Checks and CPU budgets](construction_summary.json)

### Transfer to unfamiliar, unselected predicates

The [earlier cold-start study on this commit](../compounding72/report.md) excluded the historical seven predicates and transitivity. Across six disjoint five-wave curricula both methods acquired the same 36 expressions and 12 implications. Expanding the goal grammar yielded 25 implications on each side. Neither study found even two successive proof-reuse transitions on those unselected tasks. These earlier results are context, not a new replication.

### Can acquired proofs themselves be reused recursively?

For three new ladders I generated five independent signed-path obligations per curriculum and added three distractors. A graph witness distinguished each obligation. An observation-only benchmark search selected the smallest fitting conjunction from the eight possible atoms, then validated it on 64 larger graphs. The four successive predicates involved two, three, four and five atoms. The harness provided the vocabulary, curriculum, conjunction search, registration and discovery trigger. It ordered the new conjuncts to favor nested projection. It passed the entire vocabulary as possible consequences to production discovery, without identifying the correct group. The seed stage allowed singleton proofs. This is a favorable positive control, not blind transfer.

Cycle 72's default helper order reached one transition in every curriculum. A benchmark intervention trying the newest certificate first produced a checked lineage spanning **all three transitions in each curriculum**. The conclusion remained fixed as increasingly restrictive premises were discovered. Blocking any one of the three helper generations reduced maximum lineage to two. Forbidding reuse of already composed proofs reduced it to one. Every intervention retained all 42 distinct within-curriculum premise–goal results and the same execution answers. The three-transition route was genuine and replaceable.

## 2. Equal-budget economics

The original [Gate 3 replay](gate3.json) reproduced **1.79×** (1,176 versus 657 ms). This compares the later call only. The reuse arm entered with seven certificates and made 51 primitive prover calls during that stage, after 14 during setup. The other arm entered empty and made 48. Both reported 48 outer attempts. They recorded 30 versus 26 new certificates, with two supplied premise pairs collapsing under canonicalization. These are different start states and different outputs. The ratio cannot establish a matched total-cost advantage.

The new tests start cold. Time includes observation processing, candidate search, failed prover calls, lookup, splicing and checking, ledger maintenance, serialization, restoration and execution. Both sides must retain identical checked implication pairs and agree with independent evaluation on 24 fresh graphs after each wave. Common fixture generation and external scoring are excluded. Credit uses completed waves within the cumulative CPU limit. The primary limit was two seconds per curriculum. Times below are median sums across three curricula over three rotated repetitions. Calls are per curriculum. Each arm returned 42/42 pairs within the primary budget.

| Method | Primitive searches or graph requests | Median CPU |
|---|---:|---:|
| Direct Tarski reconstruction | 14 | 2.988 s |
| Memoized Tarski reconstruction | 14 | 2.719 s |
| Breadth-first intersection projection | 14 | 2.520 s |
| Production helper order, memoized | 11 | 2.713 s |
| Most recent first, memoized | 8 | 2.638 s |
| One-step reuse only | 11 | 2.723 s |

The separate retained implication-graph comparison traversed conventional edges, cached proved routes and emitted certificates checked by the same verifier. It took **2.461 s** versus **2.760 s** for default production composition and 2.496 s for direct projection in that run. At one second per curriculum all three credited 37 pairs in each repetition. These graph controls exploit the structure of conjunctions and do not solve general relation algebra. At two seconds the recursive path produced no exclusive result. Reduced search calls were real, while checking longer proofs, restoring and executing still cost time.

[Primary ladder logs](ladder.jsonl) · [Graph traversal](traversal.jsonl) · [Timing, call and budget summaries](summary.json)

## 3. Same-scope competition

I constructed mathematically valid stress fixtures with one input R, one scope, one verified status, and the identical consequence R ⊆ R³. Each competing premise has a different truth signature on a common 1,712-graph sample. Each is incompatible as a bridge from the new premise on at least one observed graph. A single further helper works. These are generated stress fixtures with verified projection proofs, not claims of 1,025 autonomous discoveries.

| Competitors | Internal calls with helper last | Direct proof ms | Helper first ms | Helper last ms |
|---:|---:|---:|---:|---:|
| 8 | 9 | 22 | 18 | 2,248 |
| 32 | 33 | 24 | 70 | 8,909 |
| 128 | 129 | 72 | 109 | 19,222 |

Every discovery request was capped at **one outer attempt** and returned the same verified pair. With the helper last, 128 failed internal searches preceded one success. Reversing the retained list changed no evidence. This is an adversarial order test with single timings, not an estimate of average runtime. Discovery was capped at 128 competitors for this diagnostic. Indexing and execution were tested through 1,024 plus the helper.

At 1,025 retained pairs, building and registering took 3.34 s, serialization 11.72 s and restoration 13.26 s. The first reject query, including index construction, took 419 ms. A warm failed prerequisite could exclude the entire group. The opposite case required examining the members.

| Warm applicability query | Returned | Guard on | Guard off | Conventional shared evaluation |
|---|---:|---:|---:|---:|
| Group rejected | 0 | 0.067 ms | 65.72 ms | 36.95 ms |
| Partial match | 179 | 163.81 ms | 176.87 ms | 42.27 ms |
| All match | 1,025 | 74.55 ms | 76.23 ms | 39.27 ms |

Each row uses a different fixed graph, with three rotated passes and identical token IDs. Do not infer a latency curve from hit count alone. These query timings exclude setup, which is given separately. Common consequence lookup is very effective when the condition fails. It provides little discrimination among plausible members and can make later proof discovery much more expensive.

[Noise and maintenance](noise.jsonl) · [Matched execution](selection.jsonl)

## 4. Does Concept initiate discovery?

I restored the same six observation-derived unfamiliar predicates without proofs before each arm. Each stream queried the complete three-node graph set twice. Instrumentation counted calls to the production discovery function.

| Requests per arm | Discovery calls | Certificates | Guarded queries |
|---|---:|---:|---:|
| 1,024 plain | 0 | 0 | 0 |
| 1,024 adaptive | 0 | 0 | 0 |
| 1,024 adaptive with goal and counterexamples | 0 | 0 | 0 |
| 1,024 with one discovery request at the start | 1 | 8 | 57 |

All 4,096 answers were exact. The instructed arm skipped 78 member evaluations. The resolver's economic estimator is consulted only after semantic groups exist. It chooses whether to use an available guard. The decision to spend resources discovering a relationship still comes from the caller. [Controls](entry.json) · [Production resolver](../../concept/tokens/relations.py)

## 5. Generality and architectural assessment

Ordinary Boolean resolution acquired all four increasingly restrictive conjunctions with and without memory. Work counts were identical. The semantic discovery request returned no Boolean proof relationships. Using exhaustive execution on all 16 assignments, I manually encoded true cases as diagonal relations. The existing subset evaluator recovered all six strict implication pairs. This shows a possible finite-domain representation, with the translation supplied externally. It does not demonstrate autonomous proof transfer.

Arithmetic resolution acquired all four offset functions, at higher reported work with memory. For successive powers, repeated squaring and repeated application of x² + 1, both arms solved only the initial task in each family. No relational discovery was reported. Finite observations cannot certify unrestricted arithmetic implications. No specialized domain solver was added.

The strongest positive evidence is the loss of acquisition after hiding the immediate parent in all 12 native transitions. The strongest negative evidence is that equal-depth reconstruction recovered every formula and conventional traversal recovered every proof objective. An acquired expression expands the effective reach of bounded search. Proof splicing, memoization, projection and caching are conventional engineering operations. The content they operate on can be learned. The experiments have yet to show that learning when and how to organize that content improves its own future acquisition beyond those operations.

## Three priorities for Cycle 73

1. **Enforce a real computational budget inside discovery.** Charge failed helper probes, proof construction, verification and maintenance. Use observed counterexamples to reject impossible bridges before proof search. Require recovery of the same result under adverse helper order.
2. **Make the decision to discover measurable and autonomous.** Compare expected future savings with discovery and retention costs using ordinary request history. Test unannounced shifts between rejection-heavy and partial-match workloads. Require gains after all setup costs.
3. **Connect learned implications to subsequent expression construction.** Compare with equal-depth shared primitive search and graph traversal on fresh curricula. Require a third successive transition whose removal loses a verified acquisition or reliably increases total cost. Use finite Boolean truth sets as a first cross-domain control.
