# When should prediction trigger an experiment?

At 4f2ccc0, the stock arithmetic scheduler returns a first fit. The [benchmark prototype](../concept/benchmarks/post53_initiative.py) adds a decision rule to ordinary prediction using the prior collector and symbolic disagreement planner. [Raw traces](concept_post53_initiative.json). Run `python3 -m concept.benchmarks.post53_initiative`.

The caller gives five observations, a prediction request, permitted actions and a simulator callback. Only the evaluator knows the hidden law. The prototype runs its own candidate check for every prediction. If finite predictions disagree at the requested point, it tries to separate the projected polynomial hypotheses at another legal action. If successful it queries the environment once and reruns synthesis. Otherwise it abstains on unresolved disagreement. With no observed disagreement it uses the original prediction if available. Undefined candidates do not vote. No target observation or audit label is available to the planner. The decision rule, action permissions, one-query ceiling and search bounds were supplied by the researcher. There is no autonomous goal creation, learned trigger or persistent belief update.

## Mixed prediction workload

Three shuffled streams with seeds 53–55, fresh state per request. Six arithmetic laws form three observationally identical pairs under binary actions. Each seed varies training states. Query state 3 was absent from training. Request action 4 with either binary or richer observations, or action 1 with binary observations. The simulator permits actions 0 through 3 excluding the target. No task-type flag enters the decision. These related examples do not represent 54 independent laws. The arithmetic cases are distinct from the nine step-rule stress trials.

| Arm | Correct /54 | Experiments | Search charges | Other counted evaluation ops | Timed total ms |
|---|---:|---:|---:|---:|---:|
| First fit |45|0|18720|96|49.7|
| Always random |49|54|45708|197|117.8|
| Disagreement then random |49|18|732536|21109|1554.1|
| Disagreement then symbolic |54|18|735104|21640|1559.2|

On 18 binary-action extrapolations the symbolic arm tested all 18, correcting nine errors and confirming nine predictions. It skipped 18 predictions where the same ambiguous training observations sufficed for the immediate query and 18 with richer evidence. Random arms share the same draws where both query. Compare those arms to isolate triggering from selection. Restricting the quadratic case to actions zero and one caused abstention with no simulator call.

Each discovery, collection and optional refit gets its own 400 candidate and 100000 work cap. Search totals include all of them. Other evaluation counts cover hypothesis predictions, verification of the proposed input and final predictions. Symbolic projection and root solving are timed but absent from arithmetic counts. Timings are one local pass including simulated observations, without a realistic external observation cost. The experiment tests saving labels at higher compute cost. Repetition matched non-timing results.

## Limits

On the step law only three of nine predictions were correct with the symbolic trigger, the same as first fit. In an additional control, y=s+a+17 when a>3 and y=s+a otherwise. Every permitted action and training observation agrees with the linear law. The model returned 7 at (3,4) without requesting evidence. Truth was 24. No permitted experiment can distinguish the two laws. Agreement within a bounded candidate set is insufficient evidence of knowledge. Report extrapolation outside available support separately. Test cheap incremental disagreement detection and the costs of experiments, errors and abstention before deployment.
