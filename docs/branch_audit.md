# Identity and branch retrieval audit

Baseline 9ae8de6. Run `python3 -m concept.benchmarks.branch_audit > docs/branch_audit.json` and `python3 -m unittest concept.tests.test_branch_audit`.

Incremental promotion previously hashed original names while deduplicating by argument position. The new ID hashes the same structural key used for lookup, including ordered argument positions, domain and arity. Integral rational literals normalize to integers. Parameter scope is checked before reuse. Index mode follows the learner across promotion, consolidation and restore. Legacy packages without the flag default to the previous full mode unless explicitly overridden. Existing IDs are retained. Fresh incremental IDs may differ from historical ones. This is structural identity within a library, not a proof of algebraic equivalence across different dependency graphs.

Four shifted squares were synthesized independently from six observations each with no library and promoted against three disjoint examples. Thirty supplied distractors were added. Four sums were tested under three shuffled insertion orders per condition, using 400 candidates and 100000 charged operations per search. Both methods disable recency. Counts below aggregate three orderings of four tasks. They are not twelve independent tasks.

| Distractors | Method | Verified | Candidates | Charged operations |
|---|---|---:|---:|---:|
| Affine | Diverse scheduler | 12/12 | 195 | 20376 |
| Affine | Complement lookup | 12/12 | 309 | 13320 |
| Quadratic | Diverse scheduler | 6/12 | 4030 | 205302 |
| Quadratic | Complement lookup | 12/12 | 282 | 14958 |

The experimental search evaluates unary calls in stable ID order and probes for an exact complementary output vector using each binary arithmetic operator. It may scan the entire eligible library. It has a narrower grammar than the scheduler and no fallback. Removing either required branch gave zero verified results in each ablation. The comparison confounds retrieval and construction. Runtime samples are single trials. The nonlinear condition was added after the affine comparison.

The learner grouped two verified sums by shared structure and lifted both differing call targets into operation parameters. After restoration the resulting template executed a third pairing on three fresh inputs. That pairing was withheld from lifting but was present in the search benchmark. The experiment supplies the operation bindings and triggers consolidation explicitly. The group detector currently supports sibling unary calls over x. Autonomous general higher-order discovery remains open.
