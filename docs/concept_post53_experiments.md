# Can a disagreement become an experiment?

Exploratory at b0611fe. Run `python3 -m concept.benchmarks.post53_experiments` from the repository root with [the prior transition fixture](../concept/benchmarks/post53_transitions.py). [Code](../concept/benchmarks/post53_experiments.py) · [raw results](concept_post53_experiments.json)

## What is native

UnifiedScheduler returns its first fit. Its bank normally keeps one representative per observed behavior. Cycle 6's [Boolean environment](../concept/environments/rule_families.py) already explores splitting candidate sets. This arithmetic prototype adds a collector and generalizes that experiment selection principle to multiple outcomes. The solver, residual joins, evaluator, promotion and restoration are unchanged. The collector intercepts exact fits at the evaluator boundary and withholds them from the agenda so search can continue. This changes pruning and is incomplete, including for leaf solutions. No competing formulas are supplied.

## Protocol

Five observations with binary actions. Each pair of worlds gives exactly the same initial data. The learner sees no hidden law. It uses up to 400 candidates and 100000 charged search units. A supplied simulator permits resetting to four states and choosing actions from −2 through 2. Group fits by predicted behavior across the 20 choices to avoid duplicate votes. Count undefined predictions separately. Minimize the worst remaining group size, then sum of squared group sizes, then pool order. This is a bounded disagreement heuristic. No probability prior is estimated. The simulator supplies a new label only after selection. Eliminate inconsistent programs, repeat up to three times, and abstain if the pool remains ambiguous or empty. If one class remains, select its shortest printed member and test promotion on three independent validation rows. Check restored execution on 30 other points. A singleton class is only agreement on available experiments.

## Results

For the original addition fixture the stock first fit is equivalent to s+a. Search found 79 expressions in six pool classes. At (0,−2), four classes predicted −2, 1, −8 and 4 respectively, and two were undefined. The linear world returned −2. The quadratic world returned 4. Both yielded a single class and restored programs passing 30/30. The quadratic survivor was a more complex expression algebraically equivalent to s+a². In that world the initial program passed 10/30. Discovery and scoring cost 10470 + 6610 charged operations versus 175 for first fit. These omit selection, external observations, promotion and audit. The 20-point scoring pool is a separate cost. No compute efficiency advantage established.

| Hidden world | Initial /30 | Selected queries | Filtering and promotion | Fresh solve after first query /30 | Random first query leading to 30/30 |
|---|---:|---:|---|---:|---:|
| s+a |30|1|30/30|30|20/20|
| s+a² |10|1|30/30|30|12/20|
| s−a |30|1|30/30|30|20/20|
| s−a² |10|1|30/30|30|12/20|
| sa |30|3|unresolved|30|20/20|
| sa² |10|1|rejected|30|9/20|
| s+a plus 17 when a>1 |20|1|rejected|20|0/20|

The last two columns are a separate follow-up. Rerun ordinary discovery on six observations after either the selected query or each possible first query. Score the returned program directly, without promotion. Selection yielded six perfect refits across the first six worlds versus 93/120 for exhaustive uniform random choice. Among the three initially wrong squared variants the comparison is 3/3 versus 33/60. This measures information per observation only. The random control gets the same label budget and refit algorithm, without needing the expensive committee. Counterfactual labels never enter selection. These are paired synthetic examples with only three distinct initial datasets, not independent population estimates.

The product-square survivor was 2a/((1+a)/s). It agreed at the chosen input but failed validation. Keeping three bank alternatives per behavior recovered the right product-square program after two questions. Restricting addition experiments to binary actions could eliminate undefined candidates but left linear and quadratic programs indistinguishable. The additional validation gate rejected the selected linear program in the quadratic world. The missing step rule also defeats one-query refitting. Repeated runs matched on deterministic outcomes.

## Consequence

Separate search pruning from retention of testable alternatives. Keep a bounded set of disagreement witnesses. Reopen synthesis on new observations even if filtering appears decisive. Treat validation failures as reasons to reopen or abstain. Do not count simulated predictions as empirical evidence. The next control should budget the cost of generating tests versus asking for ordinary labels, vary reachable actions, and test whether Concept can decide when an experiment is worthwhile without being told a task is ambiguous.
