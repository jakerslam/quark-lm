# Insufficient evidence under unanimous predictions

At 4f2ccc0, run `python3 -m concept.benchmarks.post53_consensus`. [Code](../concept/benchmarks/post53_consensus.py) · [Records](concept_post53_consensus.json). Exploratory follow-up, no production edits.

## Test

Use the prior 400-candidate collector with three alternatives per observed signature. Require every collected fit, including the stock answer, to give the same defined prediction. Disagreement and missing fits are logged separately. Within a declared polynomial family, ask the existing exact parameter solver in abstraction.infer whether the evidence is consistent with both the predicted value and a deliberately different value at the query. The latter is a hypothetical constraint, never training evidence.

For rational coefficients the feasible set is affine. A scalar linear evaluation over it is either fixed or can take any rational value. Thus any nonzero displacement suffices once the initial prediction is feasible. The prototype uses 7/3. An earlier displacement of 1 yielded the same decisions, experiments and revised predictions. The argument does not cover integer-constrained coefficients or arbitrary nonlinear model classes.

When both constrained solutions are unique, their difference spans the remaining freedom. Test the first legal, unobserved input where those solutions differ, excluding the requested input. Refit from the real simulated outcome without either hypothetical label. Multiple unresolved degrees of freedom are reported without designing further probes. No fitted result is promoted to persistent knowledge.

## Evidence

Unshifted square corners plus center yielded dissent at (1,0), so those trials do not establish a consensus failure. A subsequent translation to center (4,5) with radii 2, 3 and 5 yielded unanimous predictions. This is a selected diagnostic, not an unbiased estimate of prevalence. Two worlds use s+a and s+a+(s−4)²−(a−5)². They agree at all training points. No alternative law is passed to the audit. The quadratic family is researcher-supplied and contains both.

At radius 2 the 111 expressions all predicted 10 at (5,5). A quadratic with value 37/3 also fit. At (5,7) the linear world returned 12 and the other returned 9. Refitting recovered 10 and 11 respectively. Across all radii the quadratic check initiated six experiments, corrected three errors and confirmed three correct predictions. All six refits passed 20 separate points each. At (5,6) the same evidence fixed 11 across the entire quadratic family despite coefficient ambiguity. All six tests skipped experimentation. A linear-only check missed the gap. A cubic check left unresolved freedom. The radius-2 example used 175 initial and 12890 collection search charges, 463 expression-check operations and 1552 quadratic solver steps. These counters measure different work. The rank check can operate directly on the first prediction without collecting any votes.

## Limit

The original hidden-step world and ordinary addition agree for every permitted action 0 through 3. Both yield 117 votes for 7 at (3,4). The polynomial audit detected an initial gap and solicited evidence, then returned 7 in both worlds. The hidden world required 24 and passed only 12/20 extra checks. Those checks are evaluator-only. No agent with those observations and allowed experiments can distinguish these worlds. Report conclusions conditional on the model family and separately flag predictions outside experimental reach. A gap is a reason to seek evidence, not proof the answer is wrong. A future frozen test should require autonomous choice of an audit family, compare against coverage alone, and charge for unnecessary questions and abstention.
