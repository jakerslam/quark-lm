# Repeated dependency execution at depth 16

Baseline c38fc12. Three Cycle 37 synthetic chains, 400 evaluated candidates and 100,000 charged operations per stage. The first failure is stage 14 (zero based). The baseline reproduces 434,332 total search operations. Reproduce on Unix with Python 3.13 from the repository root.

```sh
python3 -m concept.benchmarks.dependency_replay | gzip -nc > /tmp/replay.json.gz
python3 -m concept.benchmarks.compact_chain_probe > /tmp/compact.json
python3 -m unittest discover -s concept/tests
python3 -m unittest discover -s tests
```

## Execution trace

The compressed JSON includes stage 14 operation frequency tables for each traced search. Identity uses the actual token ID for calls or structural expression for primitives, exact scope and depth. Counts are per search and summed across families. These are charged operator visits including attempted evaluations. Inverse work is counted separately in total expenditure. Counts do not establish general mathematical equivalence.

| Visits at failure | Total | Distinct | Repeated |
|---|---:|---:|---:|
| CALL | 186060 | 2173 | 183887 |
| Arithmetic | 285096 | 5118 | 279978 |

The opt-in prototype memoizes successful rational CALL results after evaluating arguments. Each search creates a fresh dictionary over a frozen library. Keys preserve the token, remaining depth and complete typed scope including legacy free variables. Never share this private dictionary across library mutations or searches. Full provenance callbacks bypass reuse. Search dispatches are counted even on hits. Validation is independent. No final candidate answers are cached.

## Controlled results

Under normal activation, caching reduced combined stage 14 work from 300000 to 30969 but all three searches ran out of candidates. The preceding token was retrieved and dropped before activation. Prioritizing the last promotion within twelve slots changed ordering only. It is a strong prior for these chains and may hurt unrelated tasks.

| Through 16 stages across three families | Completed | Candidates | Search work | Sum of stage seconds |
|---|---:|---:|---:|---:|
| Recent first | 3/3 | 298 | 212932 | 5.05 |
| Recent first plus memo | 3/3 | 298 | 4328 | 3.71 |

Times are single local runs including verification and promotion, excluding fixture and solver setup. Search work uses the existing Work.spent definition, excluding dispatches and promotion. Validation counters in the replay are cumulative. Uncached recent-first runs stopped at stages 19, 18 and 19. Cached runs all registered 21 stages then exceeded a five-second per-stage safety timeout during promotion. This timeout was added after interrupting lengthy exploratory runs. It is a practical bound and does not prove full depth 32 impossible.

## Exploratory depth 32

The compact control retains the scheduler, exact arithmetic, strict token registration, two independent validation rows and an extra input of 5. It memoizes structural cost per search and uses direct token registration with sequential identifiers. It omits full source expansion, deduplication, archival evidence and consolidation. The scheduler depth and work caps remain unchanged. All three runs found stage 31 but the registered CALL wrapper exceeded evaluator depth 64. At validation and extra-check limits 65 and 66 all three registered 32 stages. This changes a recursion guard and the promotion path. Full persistent acquisition at 32 remains unverified. Next isolate expanded implementation keys, source rewriting and redundant validation independently before changing production defaults.
