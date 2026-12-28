# Verified intermediate transfer

## Protocol fixed before execution

Use all eight post53_transitions rules with ordinary first-hit search (400 candidates, 100000 work per rule), seeds 61–63, eight source observations and a separate verification grid. Extract proper nonleaf subtrees only from verified answers. Perturb all identical occurrences together by ±1, require a changed defined output on verification data. Rank by number of distinct supporting source tasks then intervention coverage, retaining up to eight. No supplied feature identities or target-specific source selection.

Freeze a Cartesian transfer suite of s², a², sa, s+a, s−a, a−s, s³, a³, s²a, sa² under six new contexts (+3, 2×, s minus feature, feature minus a, feature times s, feature squared). Remove constant, leaf, duplicate and source-equivalent outputs by grid fingerprint before scoring. Use eight new demonstrations and 30 unseen checks per task. Primary endpoint is perfect held-out solutions at 64 candidates and 3000 work per problem. Repeat at 256 and 12000. Count the first fit only. Report paired wins and losses across seeds. These are related algebraic tasks with deliberately shared primitives.

Compare breadth-first generation, the same recombination policy seeded by generic variable expressions, equal-count sampled unsuccessful trace terms, and the verified intermediates. Include a dependency-only control without intervention filtering. Remove used learned seeds and rerun to test necessity. All proposed seeds consume candidate slots and expanded evaluation work. Measure source acquisition separately and compare with spending the entire source allowance on extra breadth search amortized across the suite. No target oracle access during learning or search.

## Findings

Run `python3 -m concept.benchmarks.post53_credit > docs/concept_post53_credit.json` from 4f2ccc0 with the local post53 benchmarks. Task IDs index the feature and context lists above from zero. The 54 tasks repeat under three source and demonstration draws. All 30 checks must pass. Three executions agreed on shared non-timing fields.

| Seed source | 64 | 256 |
|---|---:|---:|
| Verified and perturbed | 43 | 79 |
| Verified dependencies alone | 43 | 79 |
| Unused trace sample | 3 | 12 |
| Variable-first generic | 30 | 53 |
| Plain breadth | 0 | 51 |
| Breadth with source allowance | 30 | 51 |

Against variable-first search, verified seeds gained 21 and lost 8 at 64, gained 37 and lost 11 at 256. Removing all matching seeds together cost 36 and 59 successes. This measures dependence on the bounded search order. Removing seeds can shift other proposals. Perturbation measures sensitivity on the grid and gave no additional correct solutions over simply following dependencies. For seed 61 the solver verified a³+s, with a³ sensitive at 20/20 points and a² at 16/20. It subsequently solved s−a³ (7.2) within 64 slots. Generic and removal arms failed.

All arms try five leaves, their seeds, combinations with leaves, then ordinary breadth. Seeds are expanded at execution. Candidate limits count evaluated proposals including repeats. Generator filtering, sorting and queue construction are timed but outside Work. Held-out scoring is external. The generic arm takes the first K variable-only binary forms in breadth order, matching learned bank sizes 5, 6, 8. It cannot seed a cubic directly. This difference in structural depth and the shared variable roles limit generality. No target-aware relevance ranking was learned.

## Exploratory controls and costs

Ten shuffled variable-only orders scored 24–42 and 43–72. Dropping self subtraction and division and grouping by operator scored 37 and 67. Giving variable-first search another 59 slots and 29629 work per task from the full source allowance scored 38 and 56. Rounding leaves 14 candidates and 34 work unallocated per seed. These controls were added after primary results. The best shuffled order nearly erased the primary gain.

Across seeds, learning including verification took 192 ms once. At 64 slots verified search took 63 ms (9058 evaluations, 18882 work) versus 63 ms (9486, 17306) for variable-first. At 256 it took 210 ms (27991, 58102) versus 212 ms (32254, 58573). Single-run times are descriptive. No cold runtime gain emerged. The evidence supports reusing verified subexpressions in related arithmetic. It does not establish general relevance learning, a benefit from intervention scoring, or an advantage against every generic prior. A depth-matched generic library and changed variable roles would further isolate the role of experience.
