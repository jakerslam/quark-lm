# Discovering a challenge from reasoning traces

At 4f2ccc0 run `python3 -m concept.benchmarks.post53_frameworks`. [Runner](../concept/benchmarks/post53_frameworks.py) · [Raw results](concept_post53_frameworks.json). Two runs agreed after removing time fields. This is an exploratory benchmark extension. No production changes.

## What was supplied and what emerged

The previous consensus audit supplied polynomial terms by degree. Here the scheduler and prior collector generate expressions from observations with a 400-candidate budget and three alternatives per observed behavior. Retain the computations submitted to the evaluator, including failed solutions. Evaluate the query only with the fitted programs. All 30 fixtures were unanimous. The simulation law enters learning only through observed labels.

Start with 1 and the input variables. Visit traced expressions in increasing tree size. Use Concept's exact parameter solver to ask whether earlier terms reproduce the current one on all training rows. Add independent terms up to rank n−1. When reproduction succeeds but the expressions differ at the query, their difference D is a witness to a gap. Check that D vanishes on every training row. Challenge the shortest fitted explanation H with H + kD. Select the first permitted non-target input with nonzero D and use its simulated observation to solve for k. Held labels never select a revision.

The engine found its own nonlinear terms and coefficients. The research code supplies the linear-dependence test, search order, rank limit, correction form, experiment access and trigger. These are substantive assumptions. The method is neither domain-independent invention of model classes nor proof of sufficiency if no witness appears.

## Examples

The earlier translated fixture at radius 2 had 111 votes for 10 at (5,5). The trace produced D = (a−5)² − (s−4)². Observing −61 at (5,−3) selected k = −1 and predicted 11. The paired plain-addition world selected zero. No quadratic template was passed in.

On the reciprocal fixture, training points satisfy a = 3 + 7/s. The first witness sa−3s−7 vanishes there. So does that witness divided by s. A probe at state 6 cannot distinguish constant scaling from division by state once both are fitted. The first revision predicted the target correctly and failed 20/20 held inputs. In a post hoc follow-up, allow the correction to be multiplied or divided by either input, fit each using the first probe, and choose the first allowed point with differing predictions. At (1,−3) an outcome of −28 isolated the division-by-state version. This is a bounded human-designed expansion. The result does not independently validate that expansion on new families.

## Controls

Three translated radii plus three seeded variations each of square, reciprocal and interaction relationships, paired with worlds where the baseline remains true. These 24 cases reuse structures and deliberately confound inputs. Half have simple addition as truth. Count success only on all 20 new input pairs per case.

| Mode | Perfect cases | Simulator observations | Total challenge ms |
|---|---:|---:|---:|
| Original variables only |12/24|0|6.8|
| Shuffled trace |18/24|20|971.8|
| Shorter expressions first |21/24|24|212.6|
| Post hoc second experiment |24/24|36|391.8|

Single-run costs exclude common candidate collection, voting and held scoring. Different intervention budgets and work preclude an efficiency claim. One fixed shuffle is diagnostic only. No case establishes learning the search order. Three additional diverse-input addition controls produced no witness. In three further stress cases the hidden correction was the square of the gap. The first revision failed and the second experiment rejected every offered alternative. A rejected record's held count scores the fallback baseline. There is no persistent promotion. Query, training and probe coordinates were checked for overlap.

## Next falsification

A fairer test freezes the grammar and query budget before an independent evaluator supplies new mechanisms and noisy or restricted observations. Compare trace reuse against a matched enumeration of the same primitives without solving first. Randomize coordinate systems and intervention order. Include rival models that agree at the first probe, abstain when incompatible alternatives survive, and charge for the complete search. Without that comparison the benefit of prior reasoning over a generic feature generator is unresolved.
