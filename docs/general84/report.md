# Can strategies generalize without a new interpreter?

Baseline 0191673, Cycle 84 production 3d2f009. Research branch only. [Protocol](protocol.md), initial freeze 77cb012. The strongest result is a learned indication that a proof attempt is worthwhile. Learning to choose every transformation, decide when to stop transforming, and recognize unsupported situations together is still unresolved.

## What the learner actually saw

The [existing ledger](../../concept/tokens/relations.py) stores a signature, operations and counters. It lacks the examples and intermediate states needed for this test. The harness therefore reconstructed 30 successful training episodes (28 distinct starting premises) from [previous run metadata](../depth84/latest.json) and its frozen fixture generator. It used both orientations with 1, 2 or 4 distractors. No prior transfer rows entered training. It reverified each original sequence and recorded the next effective action in each state. The terminal state was labeled as a handoff to the existing proof search, since that search had completed the proof. This is a researcher-supplied observation convention. It does not reveal whether earlier handoffs might also have worked.

The experiment applied [anti-unification](../../concept/tokens/anti_unify.py) to state/goal pairs with the same next decision. It used [existing substitution matching](../../concept/tokens/compositional_solver.py) to reject patterns with conflicting labels or fewer than two supporting episodes. Full trees and uniformly truncated views were compared. The latter hide everything below a given depth for matching only. Full expressions always reach the verifier. Episode support does not imply independent families.

The [adapter](../../concept/benchmarks/general84.py) filters transitions and/or expensive proof attempts in the existing bounded breadth-first search. An available operation can apply again whenever a later state matches. There is no authored repeat count, projection order, terminal formula, target branch index or new procedural operator. The adapter, observation views, choice of labels and rule induction protocol are experimental scaffolding. Stock Concept does not perform this extraction automatically. Proof success remains mandatory. A missed match indicates uncertainty, never falsity.

## Evidence integrity

The [preliminary files](preliminary/) preserve a support-counting error. Two states within a single demonstration initially sufficed. Fourteen of the 992 truncated patterns lacked two distinct training episodes. All reported results below use a corrected rerun. The source check reconstructs each positive on the first panel and checks a concrete countermodel for each impossible request. With two nodes, edges (0,0) and (0,1) satisfy all the constructed distractor paths while the sink violates the requested implication. Positive proof checking uses Concept's existing kernel, not an independently implemented logic. No negative result is inferred just from budget exhaustion.

## Frozen generalization test

[Results](results.json). Five seeds 8501–8505, two sizes (5 and 9 distractors), 40 provable goals and 10 false ones. First, last and interior each have 10 nontrivial positives. Direct goals are already present as premises. Caps are 40 dequeued states, depth 20 and 64 steps per prover call. Rewrite controls use up to 40 leaf attempts. A call to the proof engine costs much more than a structural transition. No false proofs were returned.

| Decision filter | First | Last | Interior | Direct | Total prover attempts |
|---|---:|---:|---:|---:|---:|
| Native | 10 | 10 | 10 | 10 | 610 |
| Retain flat sequences | 10 | 10 | 10 | 10 | 530 |
| Actions only | 10 | 10 | 0 | 10 | 200 |
| Handoff only | 10 | 10 | 10 | 0 | 30 |
| Both | 10 | 10 | 0 | 0 | 20 |
| Both, full trees | 0 | 0 | 0 | 0 | 0 |
| Both, train one orientation | 0 | 0 | 0 | 0 | 0 |
| Both, permuted labels | 0 | 0 | 0 | 0 | 45 |
| Rewrite left / right first | 10 | 10 | 10 | 0 | 270 / 280 |

The joint policy failed the preregistered coverage criterion. In particular it learned superficial predictors of which branch to project. The terminal patterns fared better. Letting unmodified search find the states and learning only when to attempt a proof gave one successful attempt on each nontrivial positive. It never tried the direct cases. This is a stopping cue for this transformation task, not a reliable test of whether search should terminate.

## Exploratory subtraction and falsification

[Compression](compact.json). Greedy coverage on training states reduced 978 patterns to four that still covered all 54 distinct state/decision examples. Three predicted operations. One recognized a state where reassociation had exposed the converse on the right, in agreement with the requested goal. It did not encode a fixed number of projections. This observation is retrospective. It was not supplied to the learner.

On new seeds 8601–8605, give every arm the existing premise proof test before transforming. The single handoff rule plus ordinary search solved 40/40 positives with 30 attempts, vs 200 and 210 for the two conventional rewrite orders. Neither approach accepted a negative. Local CPU for handoff was 70 ms plus 622 ms replay, induction and compression, vs 1,552 and 1,657 ms for rewrite. The four-rule policy solved only 20/40. Preserving training coverage lost the entire first-branch family. No economic credit for missing cases.

[Context shift](scope.json). On 8701–8705, the raw handoff missed all ten renamed cases, all ten alternate goals and all ten empty-relation premises. A consistent one-variable substitution plus verification in the original context restored all ten renamed cases. Neither other group improved. Native search solved every one. The rule learned one sufficient-looking configuration without observing other successful ways of proving a conclusion.

[Bounded retry](fallback.json). On 8801–8805, use existing strategy signature membership to decide eligibility. If the handoff pass fails, try native search within the remaining 40 pops including repeated states. Both arms solved all 40 positives and accepted no negatives. Attempts fell from 610 to 180 (70.5% fewer), CPU from 13,867 to 2,914 ms plus 683 ms fitting. One deliberately selected additional counterexample shares a training signature. For R contained in the intersection of identity and R composed with its converse, the original prover already proves the goal. The learned gate skipped it. Retry recovered the proof after four total visits instead of one. If the first pass exhausts the budget this protection disappears.

Timings are descriptive, single local process-CPU runs with Python instrumentation and some concurrent probes. Historical Cycle 84 strategy acquisition is sunk and excluded. Neither deployment overhead nor persistence of inferred policies was tested. This is not evidence of sustained economic compounding. Seeds change words within a controlled grammar and share a goal structure. The experiment cannot separate general procedural understanding from recognizing one family of useful proof states.

## Next experiment

Keep the existing verifier and search. Retain a compact sample of pairs of before/after states, goals and proof outcomes with acquired strategies. Record unsuccessful proof attempts as scoped search evidence. Test a soft ordering preference against unassisted and conventional search on held-out goal families and variable arities, reserving native work. A clean win must survive cost of evidence collection and policy derivation. No special loop language, separate strategy engine or automatic promotion is justified here.

## Reproduce

Run at repository root with Python 3.13. Only the corrected results are regenerated. Primary rows contain per-arm proof attempts, state pops, successful operation lists and process milliseconds. The rewrite control counts attempted leaves in the pops field. Timing is not a deterministic assertion.

```sh
for probe in general84 general84_check general84_compact general84_scope general84_fallback
do
  python3 -m concept.benchmarks.$probe || exit 1
done
```
