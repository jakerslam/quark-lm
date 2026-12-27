# Cycle 30 · Compositional Reasoning and Self-Reinforcing Intelligence

## Findings

The constructor can derive intermediate objectives and combine forward anchors with backward constraints. It expands the reachable frontier on some tasks. Cycle 29 outperformed the frozen analogy variant on the primary suite, while autonomous learning improved that variant on the primary suite. Autonomous promotion sometimes helps individual forks, but the preregistered checkpoint-100 causal requirement failed. The independent confirmation suite is reported separately.

## Checkpoint 100

Each score lists the three seeds in order. Times include common warmup for B, D and E, and ordinary learning costs. Frozen evaluation and diagnostic forks are outside that clock.

### Primary

| Mode | Frozen solved / 8 | Ordinary verified / 100 | Max verified depth | Mean learning seconds | Complete bytes by seed |
|---|---|---|---|---:|---|
| A_foundation | [2, 2, 2] | [19, 19, 18] | [2, 2, 2] | 6.542 | [0, 0, 0] |
| B_cycle29 | [4, 4, 4] | [78, 78, 76] | [3, 3, 3] | 2.6198 | [10532, 10652, 10397] |
| C_decomposition | [0, 0, 0] | [34, 31, 32] | [0, 0, 0] | 0.1877 | [0, 0, 0] |
| D_analogy | [2, 3, 3] | [83, 85, 83] | [2, 2, 2] | 0.403 | [10546, 10664, 10411] |
| E_learning | [3, 5, 5] | [94, 94, 92] | [11, 11, 10] | 0.899 | [36952, 37459, 35353] |

### Confirmation

| Mode | Frozen solved / 8 | Ordinary verified / 100 | Max verified depth | Mean learning seconds | Complete bytes by seed |
|---|---|---|---|---:|---|
| A_foundation | [0, 0, 0] | [18, 17, 19] | [0, 0, 0] | 6.1645 | [0, 0, 0] |
| B_cycle29 | [3, 2, 1] | [78, 78, 78] | [3, 2, 2] | 2.3841 | [10579, 10465, 10457] |
| C_decomposition | [0, 0, 0] | [31, 31, 34] | [0, 0, 0] | 0.1742 | [0, 0, 0] |
| D_analogy | [2, 2, 3] | [83, 82, 84] | [2, 2, 3] | 0.3735 | [10592, 10480, 10471] |
| E_learning | [2, 2, 3] | [93, 94, 94] | [2, 2, 3] | 0.8162 | [35260, 36609, 37167] |

### Confirmation v2

| Mode | Frozen solved / 8 | Ordinary verified / 100 | Max verified depth | Mean learning seconds | Complete bytes by seed |
|---|---|---|---|---:|---|
| A_foundation | [0, 0, 0] | [20, 19, 19] | [0, 0, 0] | 6.2282 | [0, 0, 0] |
| B_cycle29 | [5, 5, 5] | [79, 79, 79] | [3, 3, 3] | 2.4137 | [10406, 10495, 10564] |
| C_decomposition | [0, 0, 0] | [33, 33, 33] | [0, 0, 0] | 0.1781 | [0, 0, 0] |
| D_analogy | [3, 2, 3] | [83, 85, 86] | [3, 3, 3] | 0.351 | [10419, 10509, 10575] |
| E_learning | [3, 2, 3] | [92, 93, 95] | [3, 3, 3] | 0.8303 | [33342, 37422, 34184] |

## Ordinary search expenditure

Primary suite at checkpoint 100, averaged across seeds. Counts exclude the common warmup and diagnostic forks. Promotion validation is charged separately in the state artifact. Calls are counted separately from primitives.

| Mode | Constructed | Evaluated | Runtime primitives | Calls | Inverse operations | Symbolic steps | Verified tasks/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_foundation | 105146 | 105146 | 1587501.6667 | 0 | 0 | 0 | 2.8533 |
| B_cycle29 | 56965 | 56965 | 448985.3333 | 130154 | 105524 | 0 | 29.5507 |
| C_decomposition | 579.6667 | 579.6667 | 1672 | 0 | 176064 | 0 | 172.361 |
| D_analogy | 6475.3333 | 6475.3333 | 37958.6667 | 12353.6667 | 160620 | 16086 | 207.7957 |
| E_learning | 8342 | 8342 | 141218.6667 | 50247.3333 | 54780 | 16086 | 105.188 |

### Parameter inference

The corrected warmup discovers families from verified programs. A binding is inferred from observations and checked by execution. Counts below are ordinary verified episodes with an inferred family call.

| Mode | Inferred bindings by seed | Verified episodes using an inferred call |
|---|---|---|
| A_foundation | [0, 0, 0] | [0, 0, 0] |
| B_cycle29 | [0, 0, 0] | [0, 0, 0] |
| C_decomposition | [0, 0, 0] | [0, 0, 0] |
| D_analogy | [55, 53, 55] | [55, 53, 55] |
| E_learning | [55, 53, 55] | [55, 53, 55] |

## Costs and causal tests

Full per-seed checkpoints, first-occurrence and repeat accuracy, construction, evaluation, primitive work, promotion costs and throughput are in docs/concept_autoresearch_cycle30.json. Ordinary verified-task throughput includes repeated tasks and is distinct from useful acquisition throughput. Primitive counts for ordinary episodes exclude warmup and promotion; warmup replay counts and promotion validation counts are recorded separately in the warmup and checkpoint storage artifacts. Runtime primitives, calls, inverse probes and symbolic steps are separate counters. Symbolic steps count visited symbolic nodes and elimination cell updates, which have different costs from runtime primitives. The constructive budget bounds their combined count. Elapsed time includes retrieval and bookkeeping. Parameter inference attempts and bindings are recorded per task in the tournament.

| Suite | Checkpoint | Causal contributions / forks |
|---|---:|---:|
| Primary | 0 | 6 / 39 |
| Primary | 10 | 1 / 39 |
| Primary | 30 | 0 / 39 |
| Primary | 100 | 0 / 39 |
| Confirmation | 0 | 3 / 18 |
| Confirmation | 10 | 3 / 18 |
| Confirmation | 30 | 1 / 18 |
| Confirmation | 100 | 0 / 18 |
| Confirmation v2 | 0 | 3 / 18 |
| Confirmation v2 | 10 | 3 / 18 |
| Confirmation v2 | 30 | 0 / 18 |
| Confirmation v2 | 100 | 1 / 18 |

A contribution requires the promoted definition to execute, a measured improvement over the no-promotion control and loss of that improvement under ablation. The criterion permits a candidate or primitive saving, which may trade off against the other metric. The report records maintenance time and total paired elapsed cost. Repeated forks across checkpoints are not independent acquisitions.

- Primary checkpoint-100 diagnoses: {'retrieved_without_execution': 12, 'no_new_implementation': 3, 'new_definition_not_retrieved': 24}.
- Confirmation checkpoint-100 diagnoses: {'retrieved_without_execution': 7, 'new_definition_not_retrieved': 11}.
- Confirmation v2 checkpoint-100 diagnoses: {'retrieved_without_execution': 7, 'new_definition_not_retrieved': 9, 'no_measured_gain_over_ablation': 1, 'contribution': 1}.

### Downstream acquisition follow-through

A separate post hoc replay attempts downstream promotion in both branches. A linked acquisition requires execution of the newly promoted initial definition and a new validated downstream implementation with better accuracy or candidate count than control. Initial and downstream promotion costs are included in the artifact.

| Suite | Checkpoint | Linked downstream acquisitions / forks |
|---|---:|---:|
| primary | 0 | 6 / 39 |
| primary | 10 | 1 / 39 |
| primary | 30 | 0 / 39 |
| primary | 100 | 0 / 39 |
| confirmation | 0 | 3 / 18 |
| confirmation | 10 | 3 / 18 |
| confirmation | 30 | 1 / 18 |
| confirmation | 100 | 0 / 18 |
| confirmation_v2 | 0 | 3 / 18 |
| confirmation_v2 | 10 | 3 / 18 |
| confirmation_v2 | 30 | 0 / 18 |
| confirmation_v2 | 100 | 1 / 18 |

At checkpoint 100, total paired elapsed costs include both promotion attempts. These short timings are noisy and do not establish an amortized benefit.

| Suite | Mean fork seconds | Mean control seconds | Linked acquisitions |
|---|---:|---:|---:|
| primary | 0.0276 | 0.0268 | 0 |
| confirmation | 0.0409 | 0.0381 | 0 |
| confirmation_v2 | 0.0358 | 0.036 | 1 |

## Mechanism experiments

| Search ablation | Primary frozen solved / 8 |
|---|---:|
| backward | 0 |
| forward_backward | 2 |
| backward_library | 1 |
| combined | 2 |

Cycle 29 marginal failure diagnoses at checkpoint 100: {'no_new_linked_definition': 7, 'initial_discovery_or_validation_failed': 2}. These labels describe observed outcomes and do not establish a unique cause.

Across the two frozen suites, combined search verified 4 tasks for which privileged ranking of the bounded foundational candidate stream found no verified solution. A direct witness is representable for each task. Exact syntax reachability is a lower bound and oracle ranking never injects candidates.

Boolean learning validated 2 / 3 initial tasks. Learned downstream search solved 1 / 3, versus 0 / 3 with the learned token excluded. This is a small truth-table experiment and includes failures. The source and target semantic roles, dimensions and target relation in the grounded transfer test are supplied. Independent target observations verify the call; wrong roles, dimensions and evidence are rejected.

Exploratory strategy selection chose {'multi': True, 'unary_linear': True, 'unary_other': True}. Held-out successes were fixed_backward 0 / 24, fixed_combined 6 / 24, learned 6 / 24. Training evaluated both strategies and its cost is recorded. This does not demonstrate a learned-policy advantage.

## Storage

| Workload | Sources | Naive source bytes | Active bytes | Archive bytes | Complete envelope bytes |
|---|---:|---:|---:|---:|---:|
| repeated | 10 | 3391 | 978 | 3154 | 4154 |
| repeated | 30 | 10191 | 2458 | 9194 | 11674 |
| repeated | 100 | 33991 | 7638 | 30334 | 37994 |
| repeated | 300 | 102191 | 22638 | 91134 | 113794 |
| parameterized | 10 | 3421 | 2485 | 6015 | 8522 |
| parameterized | 30 | 10352 | 6625 | 17386 | 24033 |
| parameterized | 100 | 34803 | 21117 | 57377 | 78516 |
| parameterized | 300 | 105803 | 62917 | 173177 | 236116 |
| mixed | 10 | 3895 | 3421 | 7064 | 10507 |
| mixed | 30 | 11933 | 8024 | 17538 | 25584 |
| mixed | 100 | 39971 | 24196 | 56528 | 80746 |
| mixed | 300 | 121303 | 70616 | 170199 | 240837 |

The envelope includes audit history and the active-archive binding. Naive source records include evidence and provenance but no rewrite journal. These workloads do not establish sublinear total storage growth. Complete learner bytes in the tournament also include learner metadata.

## Acceptance

| Requirement | Status |
|---|---|
| Cycle 29 reproduction | Passed |
| Constructive reasoning exceeds backward-only on frozen tasks | Passed |
| Typed transfer with supplied semantics and rejection | Passed |
| Autonomous semantic role discovery | Deferred |
| Non-arithmetic discovery and downstream reuse | Passed |
| Reliable causal improvement at checkpoint 100 | Failed |
| Total persistent storage reduction on scaling workloads | Failed |
| Learned strategy exceeds fixed combined on held-out tasks | Failed |
| Neural ranking is necessary | Blocked |
| Concept and Core regressions | Passed |

## Hypotheses and research questions

H314 has bounded-stream evidence, with the exact limitations described in the construction autopsy. H315 has partial support from the forward/backward ablation. H316 has support conditional on supplied semantics. H317 is mixed at earlier checkpoints and fails the checkpoint-100 gate. H318 is contradicted by total bytes. H319 has limited support from the Boolean experiment. H320 remains unsupported by the fixed-policy comparison.

1. Some pathways were constructed beyond the measured foundational stream.
2. Forward anchors helped on the ablation. Backward-only search remained weak.
3. Factoring and analogy now share a typed structural matcher.
4. A learned product transferred under supplied role and dimension contracts.
5. Ordinary verified programs were promoted or linked to existing implementations.
6. Individual causal benefits occurred, but sustained marginal benefit was not established.
7. The learned strategy did not beat fixed combined search.
8. Shared nodes did not reduce total persisted bytes on the tested workloads.
9. The Boolean experiment used the same constructor with a small domain adapter.
10. Search records and separately recorded execution traces remain inspectable.
11. The evidence does not establish that neural ranking is necessary.
12. The shared mechanisms increased capability, with added storage and search bookkeeping costs.

## Architecture audit

| Mechanism | Purpose and cost | Decision |
|---|---|---|
| Goal refinement | Derives missing operands from anchors. Inverse probes can dominate work. | Retain bounded |
| Forward bank | Resolves shared observed behaviors. Finite signatures can overfit. | Retain with verification |
| Structural matcher | Checks typed correspondence for factoring and analogy. Roles require explicit contracts. | Retain shared |
| Linear inference | Solves uniquely constrained parameter bindings. Nonlinear cases remain limited. | Retain bounded |
| Consolidation | Links equivalent total linear programs and factors repeated structure. Validation and history add cost. | Retain experimentally |
| Active and archive split | Separates executable nodes from evidence with a hash binding. Total bytes remain high. | Retain for inspection |
| Context policy | Chooses between existing search directions from observed costs. Training explores both. | Keep experimental |
| Inspector | Records bounded search and actual execution separately. Full detail adds allocation. | Retain selective |

## Remaining limitations

The solver uses finite observed signatures, bounded anchor sets and uniquely invertible numeric operations. It cannot infer arbitrary nonlinear parameters or semantic roles. D versus C changes both forward anchors and library access; the separate ablations isolate them. B uses the Cycle 29 search with the shared warm families and supports one- and two-argument calls; D and E also infer parameters for three-argument families. An inferred family is an observational hypothesis, and its semantic applicability still requires verification. The corpus repeats ordinary tasks. Timings are local measurements and are not hardware-independent. The initial tournament is preserved as exploratory evidence after subsequent implementation changes. An audit found that the pre-family runs never invoked parameter inference. These runs are preserved in compressed artifacts. The corrected condition shares automatically discovered warm families across B, D and E. The v2 confirmation was fixed after that audit and before the corrected run. Core remained unchanged.

## Reproduction

From the repository root with Python 3.10+ and Git history containing the baseline, run

~~~sh
python3 -m concept.benchmarks.autoresearch_cycle30
python3 -m concept.benchmarks.cycle30_report
python3 -m concept.benchmarks.cycle30_accounting
python3 -m concept.tokens.constructive_inspector docs/concept_cycle30_state_primary_3001.json docs/concept_cycle30_example_observations.json --names x
python3 -m unittest discover -s concept/tests
python3 -m unittest discover -s tests
~~~

The runner supports --part baseline, tournament, confirmation, confirmation_v2, diagnostics and tests. The preregistration, source hashes, partition hashes, task programs, traces, seed results and negative findings are in docs/concept_cycle30_* and concept/benchmarks/cycle30_tasks.py. The portable specification and cumulative registry are docs/concept_cognitive_spec.md and docs/concept_bottleneck_registry.md. The state files are restored and checked in the follow-through replay. Their hashes are recorded in docs/concept_cycle30_causal_followthrough.json.

## Research context

- [FlashMeta](https://alexpolozov.com/publication/flashmeta/) describes inverse semantics and witness functions for goal refinement. Concept uses bounded inverse operations and forward anchors.
- [Structure mapping theory](https://onlinelibrary.wiley.com/doi/10.1207/s15516709cog0702_3) motivates relational correspondence.
- [DreamCoder](https://arxiv.org/abs/2006.08381) studies iterative library learning.
- [MIT synthesis lecture](https://people.csail.mit.edu/asolar/SynthesisCourse/Lecture9.htm) discusses library learning and search.
