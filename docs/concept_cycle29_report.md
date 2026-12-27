# Cycle 29 · Recursive Intelligence and Autonomous Learning

## Findings

The ordinary warmup produced a hierarchy of depth 2. Restored execution checks passed, and 2 rewrites were reversed. The campaign distinguishes recorded source solutions, executable abstractions and demonstrated downstream contributions.

## Checkpoint 100

| Condition | Distinct verified tasks by seed | Source records | Abstraction counts | Verified tasks/s | Frozen solved | Novel solved |
|---|---|---|---|---:|---|---|
| A_foundational | [53, 53, 53] | [0, 0, 0] | [0, 0, 0] | 45.3 | [6, 5, 6] | [6, 5, 6] |
| B_cycle28 | [50, 50, 50] | [50, 50, 50] | [4, 4, 4] | 26.7 | [2, 2, 2] | [2, 2, 2] |
| C_recursive | [55, 55, 55] | [23, 23, 23] | [2, 2, 2] | 70.1 | [7, 6, 7] | [7, 6, 7] |
| D_autonomous | [56, 56, 56] | [56, 56, 56] | [5, 5, 4] | 69.7 | [7, 6, 7] | [7, 6, 7] |
| E_guided | [56, 56, 56] | [56, 56, 56] | [5, 5, 4] | 70.5 | [7, 6, 7] | [7, 6, 7] |

Seeds are 2901, 2902 and 2903. Novel counts use 8 frozen structures with no detected rational equivalence to the training pool. The equivalence check is conservative about unsupported expressions and does not prove domain equivalence. The verified rate counts distinct successful task identities, including the shared warmup, divided by measured learning time. It is not a rate of independently useful intelligence acquisition.

## Ordinary reuse and marginal forks

- A_foundational executed prior definitions in [0, 0, 0] verified ordinary episodes. At checkpoint 100, 0 of 9 forks demonstrated a linked contribution.
- B_cycle28 executed prior definitions in [80, 79, 79] verified ordinary episodes. At checkpoint 100, 0 of 9 forks demonstrated a linked contribution.
- C_recursive executed prior definitions in [80, 79, 79] verified ordinary episodes. At checkpoint 100, 0 of 9 forks demonstrated a linked contribution.
- D_autonomous executed prior definitions in [82, 81, 82] verified ordinary episodes. At checkpoint 100, 0 of 9 forks demonstrated a linked contribution.
- E_guided executed prior definitions in [82, 81, 82] verified ordinary episodes. At checkpoint 100, 0 of 9 forks demonstrated a linked contribution.

A marginal contribution requires a newly linked definition to execute and improve accuracy or candidate expenditure against the unchanged fork. A prior call by itself does not establish a causal benefit. All checkpoint and seed results, including failed forks, are in the tournament artifact.

### Exploratory paired ablation

After the primary campaign, the same streams were replayed with executed post-warmup definitions removed from the alternative search. Only first occurrences of problems are counted below. This is separate from the preregistered marginal test.

| Mode | Unfamiliar paired trials | Accuracy gains | Fewer candidates | Fewer primitives |
|---|---:|---:|---:|---:|
| D_autonomous | 10 | 1 | 3 | 7 |
| E_guided | 10 | 1 | 3 | 7 |

Candidate and primitive improvements can overlap and may trade off. These selected trials do not establish a general learning advantage.

## Storage and cost

The complete warm learner occupied 19019 bytes, compared with 9482 bytes for source-only records with evidence. Plain graph encoding occupied 15937 bytes. The graph includes original bodies, evidence, identity metadata, history and reversible rewrites. These are actual serialized UTF-8 byte counts. Graph factoring can increase storage even when repeated code is shared.

The tournament records candidate construction, evaluation, primitive operations, calls, elapsed learning time, factoring time, index time, verification failures and expanded reasoning depth. Budget accounting includes inverse probes and production execution. Serialization snapshots and frozen evaluation are outside the learning clock. Search bookkeeping and graph processing are reflected in elapsed time.

| Mode | Mean learning seconds | Mean candidates | Mean primitives | Mean verification failures | Maximum verified frozen depth |
|---|---:|---:|---:|---:|---:|
| A_foundational | 1.170 | 57026 | 430992 | 0.0 | 3 |
| B_cycle28 | 1.877 | 26341 | 368076 | 0.3 | 3 |
| C_recursive | 0.785 | 20400 | 208357 | 0.0 | 6 |
| D_autonomous | 0.804 | 17713 | 189140 | 0.0 | 8 |
| E_guided | 0.794 | 17713 | 189140 | 0.0 | 8 |

## Failure autopsy and Core readiness

- square_shift — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.
- shift_product — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved True, oracle-ranked search solved True.
- ratio_shift — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.
- affine_two — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved True, oracle-ranked search solved True.
- difference_product — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.
- nested_affine — previously_solved. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.
- ratio_product — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.
- branching — bounded_search_exhaustion. Known primitive witness valid True. Exact bounded stream found it False. Normal search solved False, oracle-ranked search solved False.

The oracle ranks generated candidates using held-out answers. The exact-stream test separately checks whether the known witness syntax is reachable under bounded search. A direct witness is also checked. None is autonomous reasoning. Equivalent paths may exist even when the exact syntax is absent. The evidence does not establish a need for neural ranking.

## Domains and inspection

Logical factoring produced 1 definitions and spatial factoring produced 1. These tests supplied source programs. The numeric learner discovers its own programs during ordinary use.

Inspector full trace recorded {'ADD': 1, 'CALL': 2, 'MUL': 2}. Timing batches for none, summary and full detail are in the inspector artifact. Counterfactual replay is labeled separately from the original execution. The gap query required an external observation. Scoped rejection is limited to the same problem and observations.

The grounded experiment executed a learned recursive definition for packaging cost and energy use. Role mappings, fixed fees and units were supplied. The experiment did not establish automatic semantic binding or a matched transfer speedup. Callable-parameter composition passed held-out execution and restoration True.

## Acceptance gates

| Requirement | Status | Evidence |
|---|---|---|
| Baseline reproduction | Passed | Cycle 28 family, interference and cumulative results compared with committed evidence. |
| Recursive execution and restoration | Passed | Ordinary warmup produced the recorded graph. Held-out execution and reversal were checked. |
| Actual storage reduction | Failed | Compare serialized graph including evidence and journal with source-only records. |
| Ordinary acquisition and execution | Passed | Counts verified ordinary episodes that executed a previously learned definition. Contribution is tested separately. |
| Controlled marginal contribution | Failed | Requires a newly linked definition to execute and improve correctness or candidate count over the fork control. |
| Novel reasoning improvement | Passed | Compare held-out structures without algebraic overlap with the warmup or training pool. |
| Scoped failure recovery | Passed | An independently rejected candidate is avoided only for the same problem and observations. |
| External gap verification | Passed | The proposed query is answered by an external benchmark oracle. |
| Cross-domain factoring | Passed | Logical and spatial source programs are supplied fixtures. |
| Grounded recursive transfer | Passed | A learned recursive definition executes in two supplied semantic roles. Transfer efficiency remains unmeasured. |
| Operation parameters | Passed | Synthesized call compositions were generalized to callable parameters and tested with a new binding. |
| Autonomous cross-domain learning | Deferred | The ordinary learner currently synthesizes numeric programs only. |
| Inspectable execution | Passed | Arithmetic execution records contain nested calls, bindings and primitive operations. |
| Neural ranking necessity | Blocked | A privileged witness is an upper bound. Exact stream reachability does not prove ranking is the sole bottleneck. |
| Concept and Core regressions | Passed | Both suites ran without Core changes. |

## Hypotheses

| Hypothesis | Evidence |
|---|---|
| H304 | Supporting |
| H305 | Contradictory |
| H306 | Mixed |
| H307 | Supporting |
| H308 | Supporting |
| H309 | Inconclusive |
| H310 | Supporting |
| H311 | Supporting |
| H312 | Inconclusive |
| H313 | Mixed |

## Research questions

1. Recursive discovery worked on the ordinary warmup and produced two levels.
2. Structural sharing did not reduce total persisted bytes in the warm learner.
3. Verified ordinary problems supplied source programs and triggered factoring.
4. Paired removal found some benefits in the exploratory replay. The primary marginal gate failed.
5. A scoped rejection recovered an ambiguous case after independent verification.
6. A separating query identified an input requiring external evidence.
7. Recursive search improved frozen results over the Cycle 28 comparison. Frozen and novel scores were similar for C, D and E.
8. The factoring code handled supplied logical and spatial programs. Autonomous synthesis remains numeric.
9. Oracle ranking did not improve the bounded stream on the autopsy tasks. Neural guidance remains unproven.
10. Arithmetic execution and dependency traces can be expanded. Full tracing adds overhead.
11. The graph shares the existing expression representation, with additional storage and maintenance costs.
12. Verified-task throughput improved in this synthetic comparison. Useful acquisition throughput remains less certain.

## Architecture audit

| Mechanism | Purpose and cost | Decision |
|---|---|---|
| Structural factoring | Shares typed subprograms and infers literal parameters. Scans the source corpus and checks expansion. | Retain for bounded learning |
| Shared graph and journal | Preserves identities and reversibility. Hashing, evidence and history add bytes. | Retain inspectability, investigate bounded history |
| Linear normalization | Exposes equivalent total arithmetic. Limited to exact linear forms. | Retain with strict error boundaries |
| Goal refinement | Inverts uniquely determined binary goals against a forward bank. Costs inverse probes and misses ambiguous inversions. | Retain as a bounded option |
| Context guidance | Soft ranks previously used definitions. Can favor familiar paths. | Keep experimental until matched gains persist |
| Scoped rejection | Avoids repeating verified failures for identical observations and problem identity. | Retain with narrow scope |
| Gap queries | Selects an input separating hypotheses. Requires independent evidence. | Retain as an explicit request |
| Inspector | Records actual calls and supports labeled replay. Full traces allocate and cost time. | Retain selectable detail |
| Domain adapters | Reuse the graph with existing spatial execution and a small Boolean evaluator. | Retain experiments, defer autonomous cross-domain synthesis |

## Remaining bottlenecks

Bounded search does not infer arbitrary nonlinear parameters. Source factoring uses syntactic matching after limited normalization. The numeric search accepts only unary and binary learned calls. Semantic binding and domain-independent source discovery remain incomplete. The corpus is synthetic and repeated. Timing includes warmup and maintenance but not evaluation. A valid oracle witness cannot distinguish unavailable candidates from poor ranking in every case. Core was unchanged.

## Reproduction

Run from the repository root with Python 3.10 or newer and Git history containing 6f4c34b.

~~~sh
python3 -m concept.benchmarks.autoresearch_cycle29
python3 -m concept.benchmarks.cycle29_report
python3 -m concept.tokens.cognitive_inspector docs/concept_cycle29_learner_state.json execute --identity warm_affine_ADD_1 --inputs '{"x": 2}'
python3 -m unittest discover -s concept/tests
python3 -m unittest discover -s tests
~~~

The runner accepts --part baseline, tournament, diagnostics or tests. The first run uses a temporary archive of the baseline. See docs/concept_cognitive_spec.md for portable semantics and docs/concept_cycle29_preregistration.md for the protocol.

## Research context

- [DreamCoder](https://arxiv.org/abs/2006.08381) studies iterative library learning from solved programs.
- [Stitch](https://arxiv.org/abs/2211.16605) studies corpus-guided abstraction search.
- [ReGAL](https://proceedings.mlr.press/v235/stengel-eskin24a.html) studies program refactoring for reusable abstractions.
