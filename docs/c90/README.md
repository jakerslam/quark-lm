# Cycle 90 — Generative inquiry

**Joint verdict — fail.** The locked run was invalid for register identification. The corrected replay supports generative transfer within a narrow family. A conventional learner matched it. Three applications of one rule did not establish recursive acquisition.

## Provenance

Production 10ba197 unchanged. Research base 9a9dc09. The Cycle 87 [blind audit](https://github.com/jakerslam/quark-lm/blob/astra/blind87/docs/blind87/report.md) found strong reconstruction. Foundations88 showed finite fits could fail and representative histories could match generative questioning. Replaying Cycle 89 in a temporary copy reproduced 1,664 passes, 367 abstentions and 81 wrong stress answers across arms. Full versus priced median savings were 3.76% here versus the archived 5.83%. Neither met 20%.

[Protocol](protocol.md) 51e2961 and evaluator lock c0b0496 preceded seed draw. In [original.gz](original.gz) the learner multiplied register readouts by three, while the independent teacher returned counts. The full arm falsely reported 32 extra inadequacies and had 224 conditional successes. The audit caught this. Only the register readout was corrected. All numbers below describe the same-seed diagnostic replay [raw.gz](raw.gz), without fresh confirmatory status. No optimization followed.

## What did Concept actually learn that the conventional learner did not learn as cheaply?

**Nothing demonstrated.** Both inferred a procedure. Given public candidate capacity k, write k+1 copies of the first symbol and pop k times. A bounded FIFO that discards overflow is empty. An unlimited FIFO still has one item. This separates both laws in one observation, the maximum possible split of a binary version space. The experiment length grows as 2k+1. No particular word, coefficients or desired operation order were supplied. Both learners received the family, capacity, ordered ports, explicit transition hypotheses, an integer affine run-length fitter and product search. The experiment tests learning the parameters and structure of a witness within this bias. The choice to try affine runs was human.

Breadth-first paired execution merges identical state pairs and finds a shortest disagreement. The grid arm enumerates simultaneous 2×2 inputs. Previously successful words are stored with candidate parameters. Full refits against compatible family history before proposing a word. Linear uses only the last two observations for fitting. Linear-only skips literal fallback. Every proposal must be executable and split the predictions before purchase. A separator costs one additional call, independent of length, with CPU charged. No investment policy was learned. The rule is reconstructed from evidence each time. It has no proof authority.

## Costs and causal evidence

32 seeded trajectories, 11 jobs each. Medians in ms include unsuccessful tasks. Each arm with search validated 256/256 resolvable cases against independently implemented readouts. Each also faced 96 negative controls.

|Method|CPU|Calls|Priced|
|---|---:|---:|---:|
|Fresh product search|19.177|47|66.177|
|Continual literal plus search|19.920|47|66.920|
|Full history induction|0.676|47|47.676|
|Construction and retention disabled|19.254|47|66.254|
|Reversed witness substitution|19.499|47|66.499|
|Cold replay alone|0.121|39|39.121|
|Last two plus replay|0.681|47|47.681|
|Last two without replay|0.665|47|47.665|

Cold replay solved zero because it never bootstrapped. The informative replay control is continual literal plus search. The strongest continual control was last two without replay. Full paired saving **−0.047%**, bootstrap interval **−0.177% to −0.039%**. Single rotated timings across 32 seeds cannot resolve such small differences reliably. Against continual literal plus search the saving was 28.79%. Equal observation counts across search arms isolate computational savings. The conventional method had the same prior opportunities and synthesized the same witnesses.

|Transfer stage|New fitted separators|Median fresh expansions|Median full expansions|Median ms saved vs disabled|
|---|---:|---:|---:|---:|
|1|32|346|0|0.500|
|2|32|1491|0|3.177|
|3|32|6346|0|15.205|

Deleting either first example from retrieval cost about 0.51–0.55 ms at stage one. Deleting the third or fourth example had no material later cost. Earlier search was still charged. Thus the growing gap reflects increasingly expensive reconstruction. The two original examples suffice for all three stages. No newly necessary intermediate capability emerged. Reversal is a matched word-length negative control, not a separately learned unrelated domain.

## Constraints and audit

All initial observations agree for realizable pairs. Both models remain possible when only pops are permitted from empty. The reachable product closes after one expansion. The composed queue plus count pair at capacity nine instead stops at two expansions with an open frontier. The off-family constant 99 contradicts both candidates immediately. Full distinguished these three outcomes 32 times each. This obvious contradiction does not address undetectable misspecification. No predictions became trusted knowledge. The modular finite-state versus unbounded register, queue plus accumulator and right-versus-down XOR grid jobs used fresh search. The grid transfers the inquiry interface only. Alphabet IDs are cosmetic under known port order. Only two starting capacities vary, with repeated structures across seeds. No transfer claim across arbitrary laws.

Independent audit recomputed evidence, allowed actions, separations, survivors and longer predictions across all 4,224 replay jobs. All 96 generated transfer questions lay outside initial observations. Full logged 352 fitted or replay proposals, 96 accepted and 256 unsuccessful, including blocked actions. The two-model version space is fixed. Full median serialized history grew from 42 to 151 bytes over five FIFO jobs and ended at 244 bytes. Matching inspects prior run vectors and fitting costs grow with history. The last-two control still saves all evidence. Large-library scaling and unbounded memory safety remain open.

[Summary](summary.txt) gives all arms, individual deletions, paired intervals and stage medians in order of source, expansions, generation ns, prediction ns, persisted bytes and fresh expansions. Raw gzip JSON lines include evidence, hypotheses, rule, attempts, work, predictions, call CPU, generation including selection, checks, execution, upkeep including pickle round trips and total process ns. Hypothesis selection instantiates an existing executable interpretation. No compiler or learned new transition law. Initial filtering and record construction are included in total. No disk deployment. Evaluation fixtures and external scoring excluded. Per-trajectory memory bound covers retained serialized state only.

## Subtraction and next decision

Keep conventional product search, retain evidence and validate generated counterexamples before use. Drop full-history fitting and literal fallback for this workload. Preserve existing production scope, provenance, authorization and invalidation. No production integration or regression claim.

Next test whether previously discovered experiments can **change the hypothesis language** when every available model agrees. Require a new distinction that cannot be expressed by refitting old coefficients, and a later task that loses coverage when that distinction is removed. Give conventional synthesis the same expansion rights. If the same small extrapolator suffices, stop treating increasing reconstruction costs as evidence of recursive growth.

## Reproduction

Use Python 3.13 from docs/c90 in a disposable copy. Run python3 trial.py then python3 audit.py. Seeds reproduce jobs, not timings. To reproduce the historical failure use commit 3469c83 and copy original.gz to raw.gz before running the audit. The expected assertion is on the register survivor set.
