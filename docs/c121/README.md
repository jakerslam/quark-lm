# Cycle 121 · Requirement-driven formulation

The optional canonical-model interface resolves four objectives from typed facts with declared semantic roles. It builds an ordinary executable recipe and delegates execution to the existing evaluator.

## Reservoir autopsy

Cycle 120 accepted fits_axis(distance(length,width),width) after 589 proposals. Six training labels admitted this shortcut, which ignores depth, flow, start and deadline. Its 52/96 accuracy matched the always-true baseline, although its predictions differed. At selection there was no budget exhaustion or missing arithmetic. With one targeted zero-slack counterexample, the full search exhausted its 12,000-proposal cap. A four-operator vocabulary alone still selected a wrong repeated-dimension expression. Combining the smaller vocabulary with the counterexample recovered the correct recipe in 527 proposals. [Reproduction](autopsy.txt) · [Independent factorial control](reviewer-control.jsonl)

## Scope and results

Thirteen supplied role contracts declare producer and argument roles, including intermediate quantities. Backward resolution selected and bound these relations for 192/192 distinct cases spanning reservoir deadlines, parallel electrical heating, lever clearance and ideal mechanical work. Conventional forward dataflow with the same contracts also passed 192/192. Explicit recipes continue to execute directly. Local and full role catalogs were tested. A separately wired partial-recipe mode was not implemented. Names and order may change without changing results. Removing roles yields unknown, and two bindings for a necessary role yield ambiguity. A same-unit start/deadline swap can still change the answer if it corrupts the supplied role contract.

The independent holdout yielded 10 correct complete cases, five safe nonanswers and two unsupported transfer cases. The reviewer resolved the latter only by supplying seven further relationships. The reviewer adapter maps the original electrical objective spelling to the explicit parallel objective. That scope excludes series circuits. Unrecognized input roles are ignored and do not change an objective's physical meaning. No autonomous formulation, arbitrary alternative search or relationship discovery is claimed.

## Costs and retention

The optional resolver adds 3,331 source bytes and 1,028 role-metadata bytes. The core evaluator, 35 executable definitions and ordinary invocation path are unchanged. All 940 previous expectations passed. Export and JSON restoration reproduced outputs when paired with the same role catalog. The catalog is required alongside a portable executable closure.

Across 192 full-catalog cases, backward formulation took 6.39 ms and canonical execution 18.12 ms. Conventional forward formulation took 3.29 ms and execution 17.14 ms. These are single-pass CPU totals for complete requests. The forward control runs on prevalidated fixture data and does not price malformed inputs. Role metadata costs authoring and review. No measured acquisition leverage follows.

In a separate four-label-budget probe, active split scoring and random selection both rejected the misleading committee member across all 12 histories. Active selection incurred 5,040 candidate votes and additional CPU. The simulator supplies labels only for selected inputs. The committee is supplied and includes two equivalent correct candidates on its positive-rate scope. No candidate is promoted from behavioral agreement.

The retained improvement removes hand wiring per request in declared scopes. The next capability test should hold out complete role topologies and require selecting among independently verified competing formulations. Keep conventional forward and backward binding as the null.

## Replay

From docs/c121 run tournament.py, counterexamples.py, reviewer.py, reviewer-replay.py and ../c119/prior.py under Python 3.12. Use ../synthetic/cumulative/formulation.py example.json for the working interface. The implementation lock was 4fb7324 and the fresh seed commit was 6f372f9. Production is unchanged.

[Raw records](raw.jsonl) · [Timings](results.txt) · [Independent review](independent-review.md) · [Regression](regression.txt)
