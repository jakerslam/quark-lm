# Concept standardized intelligence and efficiency benchmark

## Purpose

Cycle 51.5 establishes a permanent evaluation specification for measuring whether Concept gains useful intelligence and uses computational resources more efficiently. Run it at every cycle against the previous release under matched conditions. This document specifies the protocol. A unified runner and sealed holdout are still to be implemented.

## Evaluation suite

| Category | Measurement |
|---|---|
| Novel reasoning | Accuracy on unseen expression structures and independent inputs |
| Intellectual acquisition | Independently verified new capabilities per episode and per second |
| Compounding | Matched downstream accuracy and cost with and without newly acquired capabilities |
| Abstraction | Held-out parameter generalization and verified reuse of abstractions |
| Composition | Successful combinations of independently acquired capabilities |
| Targeted activation | Root candidates activated, dependencies executed, retrieval and expansion cost |
| Efficiency | End-to-end time and charged work per correct solution |
| Retention | Previously verified capabilities still correct after learning and restoration |
| Cross-domain transfer | Verified transfer across supported domains with semantic constraints |

The suggested research emphasis is 20%, 15%, 15%, 10%, 10%, 10%, 10%, 5%, 5% respectively. These weights guide coverage. Publish each metric separately without an aggregate intelligence score.

## Complexity frontier

Evaluate increasing difficulty across the following levels. Freeze concrete task generators and verification rules before running comparisons.

1. Foundational operation
2. Multiple composed operations
3. Independently acquired capabilities
4. Branching composition
5. Shared intermediate objectives
6. Coupled higher-order relationships
7. Recursive abstraction
8. Unfamiliar structural decomposition
9. Cross-domain transfer
10. Acquisition enabling subsequent acquisition

Report accuracy and resource expenditure per level. Report the highest level reaching the preregistered reliability threshold, initially 90% across at least 30 independent tasks and three seeds. Mark unsupported levels as unmeasured. Depth alone does not establish novelty.

## Accumulated knowledge

Test fixed workloads at library sizes 0, 10, 100, 1,000 and, when practical, 10,000 and 100,000. Record actual sizes and resource limits. Separate synthetic distractors from independently acquired capabilities. Include structurally similar distractors, unrelated knowledge and useful rare dependencies. Keep task information and search budgets identical. Measure indexing and maintenance as well as query costs.

## Continual learning

Evaluate nested learning trajectories at 0, 10, 30, 100, 300 and 1,000 episodes as resources permit. Use at least three seeds and matched fresh, frozen and continual learners. Retain each checkpoint's state. Evaluate on separate tasks without promoting evaluation answers.

Fork identical states for causal tests. Allow one fork to promote a newly verified capability and prevent promotion in the other. Record whether the new capability actually executes and whether its presence improves downstream performance. Include cases where it is redundant. Track useful acquisitions separately from successful tasks.

## Partitions

- Permanent frozen tasks provide historical comparisons.
- Procedural tasks use versioned generators and recorded seeds.
- Sealed holdout tasks are independently controlled and withheld from tuning. Report them only after an evaluation has been authorized and executed.

Record partition hashes, generator versions and structural overlap with training. Freeze budgets and verification criteria before evaluation. Changing tasks requires a new benchmark version and parallel reporting where possible.

## Measurement

Record accuracy, candidate construction and evaluation, primitive operations, calls, retrieval visits, active roots, expansion, verification failures, wall time, peak process memory and actual serialized bytes. Include acquisition, validation, indexing, consolidation and restoration costs in lifecycle reports. Report cold and warm measurements separately. Use warmups and repeated timed trials, with median and tail latency, and record hardware, Python version and commit.

Report time and work per correct solution, including failed attempts. Report verified useful acquisitions per total learning second only when downstream utility has been demonstrated. Record zero denominators as unavailable.

## Cycle report

| Metric | Previous | Current | Change |
|---|---|---|---|
| Novel reasoning accuracy | | | |
| Acquisition accuracy | | | |
| Causal downstream advantage | | | |
| Reliable frontier level | | | |
| Work per correct solution | | | |
| Verified acquisitions per second | | | |
| Active roots per problem | | | |
| Storage per useful capability | | | |
| Peak memory | | | |

Preserve raw per-task and per-seed records with commit, configuration, partition hashes and reproduction commands. Retain failed runs and mark incomplete measurements. Compare against earlier commits only where the protocol and task semantics are compatible. Archive historical results without overwriting them.

## Implementation status

Existing benchmark modules provide partial coverage. The unified runner, frozen task manifests, sealed holdout process and automated historical dashboard remain to be built. No Cycle 51.5 benchmark scores have been measured under this specification.
