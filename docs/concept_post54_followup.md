# Backward reasoning after Cycle 54

Exploratory run on jakerslam/quark-lm at 3953537. The new research harness uses Concept's ordinary solver, expression representation and exact evaluator. It supplies trace extraction, arithmetic enumeration, interventions, predicate fitting and macro reuse. These findings do not establish autonomous acquisition in the deployed learner.

## Transfer

Of eight existing laws, six produced solutions passing VERIFY, HELD and a signed grid including zeros. The product solution failed at zeros and the branch had no solution. For each of 32 operand occurrences, replace that occurrence alone by h. Paths in the JSON use zero-based child indices. Given inputs s,a and output g, recover h. Passive examples observe the original intermediate on five TRAIN points. Active examples replay the verified expression with h set to −4 and 7 at each point. These are simulated interventions. Only numeric rows enter the synthesizer. It enumerates trees of up to two binary arithmetic operations, retaining distinct training vectors by syntactic goal use. No inverse calls or path templates enter synthesis. Syntactic goal use allows cancellation.

Test each first fit on 117 different input pairs with h in {−13,0,11}. Count recovery where the three outputs distinguish h. These contexts are affine in the masked occurrence. This tests new bindings in the same context, not solving unseen task families end to end. Repeated operands and equivalent contexts count separately.

| Training | Fits | All identifiable cases correct | Distinct passing expressions |
|---|---:|---:|---:|
| Passive | 32 | 14 | 11 |
| Active | 19 | 19 | 13 |

Examples include g/(s−a), s−g/a and s²−g. Passive shortcuts include s+(g−g). Active failures include paths beyond the size budget.

## Applicability

Fit a single predicate minimizing recovery classification errors on the grid [−3,3]² using constants, zero comparisons and pairwise inequalities over s,a,g. No error codes enter selection. With calibration holes −2 and 3, g≠0 ties with s≠a for g/(s−a) and wins by order. It misses 111 valid zero outputs per such occurrence. Adding h=0 selects s≠a. The cubic rule selects a≠0. Across the 19 passing active occurrences, the resulting guards accept all 6,489 recoverable probes and reject all 180 ambiguous probes. This is conditional on a correct formula and consistent goals. It does not test arbitrary invalid goals or prove global validity.

## Reusing a procedure

An additional deliberately matched law s+a(s−a) was solved from observations. For the two deepest occurrences, active search with two slots failed both alone and with either unrelated prior (g−s or g+a²). Counting the passively learned cubic procedure P=(g−s)/a as one slot yielded a+P and s−P in 154 and 39 proposals. Each recovered 330/330 identifiable probes. Three primitive slots also solved both in 2,834 and 1,657 proposals. Counts include duplicate and undefined proposals and exclude prior acquisition. This demonstrates one guided reuse step. Prior selection and the curriculum were supplied.

## Runtime

Six alternating-order repetitions per arm. Median milliseconds, excluding shared source acquisition, discovery, and initial tournament table setup. Search timing includes diagnostic logging and excludes held scoring. Both search arms returned identical expressions or misses over 192 goals, with 72 correct and 1,819 branches. Flat96 took 1,230.66 ms for 14,482 constructions. Indexed took 29.10 ms for 72. This is a 42.3× speedup on the workload with 99.5% pruning.

The separate chain comparison sums generation times across seeds 71–73. All 36 promotions per arm passed restoration checks. Phase medians need not sum to the total.

| Arm | Search | Index rebuild | Promote | Save | Restore | Held check | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exhaustive inverse |34.88|119.11|231.85|246.34|410.61|122.68|1165.34|
| Induced |37.30|127.23|244.51|262.11|431.87|130.45|1231.32|

Both already construct 36 candidates. Search work falls from 7,152 to 4,440 but search still executes 1,584 token calls and rebuilding indexes executes 6,864 in both. The arithmetic meter omits Python overhead. No measured search time gain here. Total ranges overlap (1,140–1,226 and 1,158–1,448 ms). Removing all search would save roughly 3% at baseline. Profile restoration and serialization first, then test incremental indexing while retaining correctness checks.

## Replay

Run from the repository root. Raw JSON timing fields are nanoseconds.

```
python -m concept.benchmarks.post54_procedures
python -m concept.benchmarks.post54_costs
python -m unittest concept.tests.test_post54_procedures
```
