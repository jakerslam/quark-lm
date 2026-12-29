# Cycle 66 follow-up at 1377ee7

**Decision.** Keep the existing proof and synthesis work, but narrow the selection and speed claims. A query can eliminate entire families when there is a shared necessary condition. The current operator lookup cannot discriminate within the surviving family. All new indexing and experiments below live in the benchmark. Production code and the LLM are unchanged.

## 1. Everyday abstraction through ordinary resolve()

One learner received three manually encoded problems using opaque variables. I supplied the relevant quantities, data types, labels, graph direction and partitions. I supplied no formulas, intermediate steps, task-specific operators or natural language to the solver. I serialized and restored the learner before testing acquired tokens. [Inputs and execution](../../concept/benchmarks/audit66/everyday.py) · [Outcomes](everyday.json)

### Bicycle rental

A receipt lists hours, hourly price, fixed charge and total. Four demonstrations included two hours at 5 plus 3 costing 13. Two separate receipts were reserved for validation. Concept synthesized **fixed charge + hours × hourly price**. Seven hours at 8 plus 4 gave **60**. The restored token passed 27/27 new combinations, including zero hours. This tests numerical extrapolation within a linear tariff. A five-hour billing cap would instead give 44. Nothing in the representation reveals a cap.

I also found a lifecycle defect. Repeating the verified request returned rejected with reason promotion_declined. The internal event for that request says reused and names the original token. The expression still executes. The promotion path recognizes an existing implementation and returns no new token. The resolution path recognizes reuse for a top-level CALL, whereas this solve returned ADD. See [promotion](../../concept/tokens/constructive_reasoner.py) and [resolution](../../concept/tokens/relations.py).

### Community workshop entry

Inputs are a current membership, a badge and a temporary pass. Admission requires membership plus either credential. The code supplies six labeled cases and holds out none present and all present. The first expression fit the examples but denied a current member carrying both credentials. Verification correctly prevented admission of the rule. Fresh learners trained on seven cases and checked on the remaining one succeeded on **4 of 8** splits. With every label supplied, ordinary solve expressed the policy as (member AND badge) OR (member AND pass). This last check establishes expressibility only.

### Shift swaps

An arrow from A to B means A covers B's shift. Is everyone who covers someone covered by that same person in return? I supplied six labeled small graphs and two validation graphs. Concept acquired **converse(R) ⊆ R**. After restoration it classified 64/64 graphs correctly and reported reuse when asked again. These are all directed loop-free graphs on three varying participants plus a fixed mutual pair and an isolated participant. A covers B, B covers A, and B covers C fails because C does not cover B. A three-person rotation also fails, even though each person has cover. Mutuality and general staffing feasibility are different questions.

The numerical and graph results demonstrate reuse after translation. The Boolean failure separates fitting observations from recognizing the intended policy. None of these experiments tests whether Concept can decide which variables matter from the original wording.

## 2. Semantic collisions

Cycle 66's retrieval benchmark leaves exactly one validated COMP consequence in its index. It returns a list reference. Measuring that access alone omits the work of using its members. I populated two real CognitiveToken libraries with 4,096 distinct predicates each, with ledger registration, a positive and a negative check per predicate, and a separate benchmark mapping to the implied goal. All use the same four fixed edge labels a–d and all length-six words W. These are generated instances of two mathematical families, not 8,192 independent inventions. Labels denote fixed bindings. Arbitrary role unification is outside this test.

* **Same operator.** Each premise W ⊆ identity entails W composed with W ⊆ W. A doubled chain labeled WW violates that conclusion for W and no other word of length six. The goal therefore differs semantically for every entry. A lookup query used a single six-step chain, so the matching premise was inapplicable. Exact matching retained one candidate and rejected it.
* **Same entire goal.** For a fixed X, each premise X ⊆ (identity ∩ W) entails transitivity of X. A directed six-cycle labeled with one word and X containing only the starting self-loop makes exactly that word applicable. Even rotations differ because the starting point is fixed. Trials at the first, middle and final positions recovered exactly the one applicable token each time.

| Library of 4,096 | Operator key | Exact goal | Exact + shared evaluation |
|---|---:|---:|---:|
| Different conclusions | 4,096 scanned, 8.43 ms | 1, 0.047 ms | 1, 0.042 ms |
| Identical conclusion | 4,096 scanned, 83.63 ms | 4,096, 78.65 ms | 4,096, 56.37 ms |

Times are medians over three query positions, each timed three times with fresh evaluation caches. Registration, validation and building both indexes cost 1.27 s and 0.63 s respectively. These are benchmark indexes over fixed snapshots. The experiment checks authorization before evaluation. It does not establish that a production index can be kept current freely. See [measurements](selection.json).

## 3. Acquired requirements

I supplied five independent labeling functions over all 512 directed graphs on three nodes. Cycle 66 synthesized each formula from its own labels. All 20 ordered pairs of distinct results were submitted to its prover and checker. Five implications verified. A generic backward traversal collected sufficient premises for a requested goal. No operator-specific retrieval rule picked which property to request.

For transitivity, the traversal recovered emptiness and containment in identity (every edge is a self-loop). Removing the direct emptiness implication still recovered both via the two-step chain. Removing the intermediate property as well left neither. Removing symmetry left both. On 300 new graphs the learned alternatives certified **155 of 238** true cases with zero false certificates, compared with 81 from emptiness alone. This sample intentionally includes empty, diagonal and rectangular graphs. The extra link from emptiness is logically redundant when the stronger test for containment in identity is available.

**Proof sensitivity.** The synthesized rectangle expression (R composed with TOP) composed with R did not yield a checked implication to transitivity. Manually reassociating it as R composed with (TOP composed with R) succeeded. The original proof gap left 78 rectangular examples uncertified. Both formulas denote the same relation. This is a concrete obstacle to using a separately synthesized concept.

**Group rejection.** A sufficient premise for a goal need not be necessary for the goal. To reject rules safely, the experiment additionally intersected necessary conditions of their actual premises using a supplied, general intersection-elimination rule. It found X ⊆ identity in the identical-goal family. Building this common condition took 15.87 ms. One off-diagonal edge then ruled out all 4,096 rules in 0.013 ms versus a 71 ms scan. The goal itself can still be true. On the unique matching cycle the condition holds and cannot distinguish the 4,096 rules. Removing the learned links disabled the filter. A hand-built common-conjunct index alone could also identify this condition. The pilot establishes a way to use acquired implications, with supplied proof search and indexing machinery. It does not establish that ordinary resolve() learned a selection algorithm or that the learned links are economically indispensable.

## 4. Economic verification

[Cycle 66 source](../../concept/benchmarks/autoresearch_cycle66.py) · [Unchanged rerun](replay.json) · [Stop audit](decisions.json)

The original timing ratios were reproducible in broad terms. For 5, 10, 20, 40 and 60 nodes I measured **3.22×, 1.74×, 2.15×, 2.52× and 2.41×**. The source repeats eight words three times and plants an empty or rectangular first relation on half the graphs. More importantly, the arms do different work. The primitive loop breaks when transitivity is false. The cached loop can also break when a rectangle guarantees it is true. On negative examples a true result should reject the word, while a false result should continue to the next example. Neither original arm returns a decision vector. Reconstructing loop completion at 60 nodes gives 24 primitive completions versus nine cached completions. Under the stated negative labels all 24 words fail the first example. The measured timings cannot substantiate equal-answer speedups.

The new controls use 24 distinct words per batch of lengths four to six, five seeded batches per cell, 12 observations per batch and six rotated passes. Both arms cache converses and path prefixes, stop on emptiness, and test transitivity via adjacency inclusion without materializing the final square. The first-factor arm adds a cached check for empty or rectangular factors on negative observations. A third arm checks any factor. Every pass must match a separate direct-composition oracle's full list of surviving words. All cache construction and checks are timed. Graph generation, target generation, correctness auditing, property acquisition and proof are excluded. These are query costs for a supplied certificate, not end-to-end autonomous learning costs.

The original-style planted control makes every candidate incompatible at the first observation. The sparse and random stress tests request false on every graph, at edge probabilities 1/n and 0.25. A target-generated arm (named mixed in the logs) uses labels from an actual word. At 20 and 60 nodes these labels all became positive, so I added a separate balanced target test with exactly six observations per label, drawing probabilities between 0.4/n and 1.8/n. A fixed 1.4/n generator had failed to produce both classes for every large target in 10,000 attempts. The balanced test is a follow-up. The same five batches recur in each pass. Timings on shared hardware are descriptive.

The first-factor optimization paid on planted examples. At 60 nodes it sped them up by 1.54×, while sparse and random batches slowed down. Checking every factor makes the planted benchmark nearly trivial because every word contains the specially constructed relation. Even that apparent best case says little about target discrimination. At 20 nodes the balanced result of 1.85× dropped to 1.07× in a second run on the same samples. At 60 nodes the balanced ratios were 1.02× and 0.94×. There is no reliable twofold speedup across unfamiliar workloads.

[Timing table](timings.md) · [Raw timings](economics.jsonl) · [Balanced](balanced.jsonl) · [Repeat](balanced_repeat.jsonl)

## Recommendation

First fix the mismatch between the two stop conditions and require exact decision parity in future benchmarks. Then test proof transport across associative rewrites, including deliberately inequivalent negative controls. For the next everyday test, ask the learner to select a distinguishing observation after several candidate rules fit. The workshop case supplies a concrete question about a member carrying both credentials. Keep this separate from parsing language and from adding domain expertise.

## Reproduction

From the repository root, use Python 3.12 and the Concept test dependencies. All scripts print their results. Re-running the balanced module produces the replicate. The summary module reads the saved first-run logs. The 60-node dense target comparison can take several minutes.

```sh
python -m concept.benchmarks.audit66.everyday
python -m concept.benchmarks.audit66.selection
python -c 'from concept.benchmarks.autoresearch_cycle66 import run_computational_crossover as run; print(run())'
python -m concept.benchmarks.audit66.replay
python -m concept.benchmarks.audit66.economics
python -m concept.benchmarks.audit66.balanced
python -m concept.benchmarks.audit66.summary
python -m pytest -q concept/tests
```
