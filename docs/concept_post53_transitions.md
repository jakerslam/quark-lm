# Whole transition induction at b0611fe

Run `python3 -m concept.benchmarks.post53_transitions`. [Runner](../concept/benchmarks/post53_transitions.py) · [Raw traces](concept_post53_transitions.json)

Only exact triples and the names s and a enter discovery. The existing UnifiedScheduler starts with no acquired library. No operation, residual target, relation template, or prior strategy is supplied. Both arms have depth 5, 400 candidates and 100000 work units. Only residual_join changes. An external harness supplies the state/action roles, deterministic one-step framing and feedback loop. A candidate must pass three independent checks before promotion, restore and execution on an unseen grid and three recursive rollouts. Verification uses known synthetic laws. Failed first candidates do not trigger a retry.

On the original five observations the winning join constructed a², requested the vector (2,3,8,4,10) to finish an addition and found s. The restored binary CALL passed 183/183 grid pairs and all 11 rollout steps. Both arms found the same complete rule. With joins, 23 evaluations and 550 charges. Without, 282 and 2445.

## Exploratory variation

Eight training pairs sampled without replacement per seed (53, 54, 55). Counts require passing every check.

| Law | Join | Without |
|---|---:|---:|
| s+a² |3|3|
| sa |2|3|
| a−s |3|3|
| (s−a)² |3|0|
| sa−a² |3|3|
| s+a³ |3|0|
| (s+a)(s−a) |3|0|
| s+abs(a) |0|0|
| Total |20/24|12/24|

Across the 24 searches, joins used 2563 evaluations and 113736 charges versus 6109 and 86160. Charges exclude the harness, verification, promotion and persistence. Single timing samples are diagnostic only. The conditional rule exceeds the scheduler's arithmetic vocabulary for general inputs. The product failure produced s²/(s/a), which fails for zero. An investigator-supplied additional observation (0,0,0) recovered multiplication and passed 178 unseen pairs. This follow-up was post hoc. With actions restricted to zero and one, s+a and s+a² agree. Concept chose a linear equivalent and predicted 5 at (3,2), where the quadratic predicts 7. It did not flag uncertainty. No evidence here establishes causal identification, autonomous experiment selection or hidden state discovery.
