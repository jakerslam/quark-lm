# Can experience change the search itself?

## Design fixed before the run

Baseline 16ba670. Prototype on exact two-input arithmetic. Use verified first-hit source solutions to extract two-step paths with variable siblings and a hole. Compile those paths backward using Concept's existing inverse operation. Test all 64 two-step contexts (addition, both subtraction directions and multiplication with either input at each step) around each of three independently observed products. Keep ambiguous and redundant targets. Score on 30 independent points. Never provide the target path to search. Compare full construction, requirement lookup, switching root after two misses, prior miss counts, and learned path programs at 12 branch visits. Cap constructed candidates at 48 and metered arithmetic at 10000. Also run exhaustive requirement lookup to separate prioritization from coverage. Record misses only on separate calibration goals. Include a changed workload. Report preprocessing separately. Measure avoided construction and actual work separately.

Attempt twelve consecutive promotions under seeds 71–73, with a single initial product and each later target given through observations alone. Compare learned paths, generic two-step search and a one-step control. Require previous-token use and restored execution. A supplied curriculum is weaker than autonomous invention of abstractions. Findings apply only within the declared grammar.

## Results

Run `python3 -m concept.benchmarks.post54_requirements > docs/concept_post54_requirements.json`. Replay matched excluding timings and serialized byte counts. An initial base product failed validation, so base demonstrations include (0,0). All inverse search inputs are nonzero. Index misses exclude bindings only within this finite table and grammar. Source acquisition took 50 ms, table construction 24 operations. Each of 192 related cases has 30 held checks.

| Arm | Correct | Constructed | Arithmetic work |
|---|---:|---:|---:|
| Flat |54|8226|156024|
| Indexed inverse |72|72|18872|
| Switch after two misses |72|72|24816|
| Calibration miss ranking |68|68|18792|
| Mined path priority |80|80|23304|
| All paths |192|192|48824|
| All paths with leaves only |34|34|109072|

Follow-up flat with 96 slots covered the same 12 paths as indexed search with identical successes, constructing 14482 candidates and spending 274808 operations. The pruning algorithm is supplied. Acquired products provide bindings. The two-step grammar and inversion mechanism are supplied too. Memory cost 8384 calibration work. It improved multiplication-root successes from 0/48 to 40/48 and hurt others from 72/144 to 28/144. Delayed use after misses scored 71 overall.

One-step search reached generation one, generic 12-path search reached 2/1/2. Mined and exhaustive reached 12 on all seeds after aligning restored evaluation with promotion depth 64. Default 10 failed at generation four with recursion_depth_exceeded. Each generation executed all prior generations on restoration. These are acquired concrete procedures on an assigned recurrence curriculum. No evidence for twelve levels of abstraction invention.

Exploratory synthesis from the verified cubic found (goal−s)/a in 96 proposals using a supplied two-operation grammar. It reconstructed five of 192 cases alone including duplicates and the source law. With input permutation and a supplied subtree substitution mechanism it drove generations 2–12 on all three chains without inverse calls. The curriculum deliberately matches this structure. Division at zero remains unresolved. Induced search cost 4440 work versus 7152 exhaustive, index rebuilds cost another 12144 in either case. Total chain time was about 680 ms in both arms. No net runtime gain established. Core and production code unchanged.
