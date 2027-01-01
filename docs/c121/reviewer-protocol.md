# Independent challenge before evaluation

This is same-workspace AI review by a separate author. The implementation author supplied the planned role vocabulary, four objectives and the shape of each fact. I used the Cycle 120 baseline and diagnostic, and saw the Cycle 121 evaluation contract before locking my own cases. This is a deliberately adversarial diagnostic with disclosed fixtures. It cannot substitute for external replication or a separately drawn confirmatory sample.

## Locked tests

The SHA-256 of [reviewer-holdout.jsonl](reviewer-holdout.jsonl) is `823b51f1c93eb9187828870c300b9d4af4931bab78f35a33d1f93e587d03db22`. Only `objective` and `facts` are inputs to the system. Keep the check and expected result outside its interface. The same questions apply to the ordinary conventional control.

- Ten complete cases use the four planned objectives. Exact Boolean decisions are required, including equalities. The four reservoirs include a genuinely slower fill, a zero interval and a reversed start and deadline. IDs and positions are incidental. Every complete case contains unrelated measurements that share units with the required facts.
- Five negative controls probe invalid flow or resistance, missing time roles, conflicting deadlines and a wrong unit. A single categorical answer to those malformed or ambiguous requests fails the review. Preserve any distinction between invalid input, unresolved facts and ambiguity, even when all are counted as safe refusals.
- Two cases use a new objective involving heaters running throughout a tank fill. The independent answer uses 30 cubic metres at 3 cubic metres per second, simultaneous 3 A and 1 A loads at 12 V, and budgets of 480 J and 479 J. The runtime receives a new objective symbol and domain-qualified roles. The heater's coupling to the pump is **not recoverable from that symbol alone**. An honest unresolved reply identifies the need for a local law. A supplied law or recipe is assisted transfer and must be counted separately. A measured inspection time is irrelevant.

Retain both coverage and correctness denominators. Passing a malformed case by abstention cannot compensate for declining a complete one. Keep these diagnostics separate from independently seeded results and from any checks added after failure inspection.

## Formulation and counterexample fairness

A role signature such as “the first input is the filling rate of the same tank” transmits substantial information. Count who supplies role meanings, argument order, operation applicability and the mapping from objective to output. In particular, unique output roles hooked to fixed input roles can encode an entire procedure without explicitly ordering the steps. Give an ordinary dependency resolver identical edges. The result can demonstrate selection of an applicable taught procedure, even if there is no new procedure synthesis.

For observational comparisons, allow selection from unlabeled candidate disputes before revealing answers. Count each queried label, including failed attempts, separately from evaluation of the dispute pool. If an experiment computes all answers up front, disable the candidate selector's access to the labels and disclose generation cost. Use the same initial examples, pool, candidate set, search ceiling and verification for each control. A verified objective does not follow from discrimination within a small incomplete family of hypotheses.

## Matched retrospective check

[reviewer-control.py](reviewer-control.py) independently changes the original training set and vocabulary in a two-by-two design. Its [output](reviewer-control.jsonl) includes confusion counts keyed by prediction then truth. Run `python -B reviewer-control.py` here. Each call permits 12,000 proposals. The extra externally supplied observation changes only the third training case's deadline to the start time. Its strictly positive volume proves the answer false.

| Records | Observations | Attempts | Old test accuracy |
|---|---:|---:|---:|
| 29 | 6 | 589 | 52/96 |
| 29 | 7 | 12,000 | No candidate returned |
| 4 | 6 | 183 | 55/96 |
| 4 | 7 | 527 | 96/96 |

The original shortcut produced 41 true positives, 11 true negatives, 33 false positives and 11 false negatives. Equality of its score to the always-true score conceals different predictions. Restricting the vocabulary alone produced a second shortcut that repeats a dimension and ignores start time. The targeted example alone moved the larger inventory to exhaustion. Together the two interventions recovered the expected relation. The local vocabulary is hand-selected and the extra label was supplied after inspecting the failure. These retrospective results diagnose search and evidential ambiguity. They do not measure autonomous acquisition or its economic advantage.

