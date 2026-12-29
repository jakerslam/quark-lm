# Can an acquired property help discover another?

Exploratory follow-up to jakerslam/quark-lm db807bf. All additions are experimental. The existing solver and production model are unchanged.

## Recursion

The strongest result is one step of learned search compression. Across seeds 101–105 a generic enumerator found just one discriminating law on source partial orders, transitivity. It serialized the law using Concept's ExprNode, restored it and offered every qualifying source law as a one-step predicate on any derived target relation. The target search received no named law or target expression.

On a different relation B it discovered that **having a common destination is transitive**. Write C = B composed with its reverse. If x shares a destination with y and y shares one with z, then x shares one with z. This is a property of B that does not follow for arbitrary graphs. The source rule by itself does not say which derived relation to test.

| Target search | Unique predicates tested per seed | Seeds finding the law |
|---|---:|---:|
| Three operations, no library | 38 | 0/5 |
| Three, symmetry learned elsewhere | 54 | 0/5 |
| Three, learned source library | 46 | 5/5 |
| Three, all short predicates | 70 | 5/5 |
| Four, no library | 378 | 5/5 |

The last three successful searches each found exactly the same single property. It held on all 200 larger target graphs and failed on all 200 random controls. Counts cover complete target enumerations, excluding four source predicates. They do not measure wall time or first-hit speed. The all-predicates control shows the gain comes from filtering the library. The four-operation control shows that a larger primitive search can replace reuse.

### What was supplied

Researchers supplied reversal, relational composition, subset comparison, substitution, the choice of source and target distributions, and the cost of a learned call. Programs can reuse intermediate results. Retain predicates holding on all 16 training graphs and failing on at least eight of 16 independent controls. Source graphs use strict two-coordinate dominance. Target rows in each of two groups choose three of five destinations within a group. Independent permutations obscure the groups. Held rows choose four of seven. Controls sample the same row degree across all destinations. All graphs are fully observed.

This deliberately creates overlap within groups and excludes it across groups. Five seeds replicate a single designed mechanism. The experiment does not establish discovery across arbitrary families, partial observations, automatic curriculum choice or repeated self-improvement. A stronger follow-up would freeze a diverse library before drawing unrelated target families and charge source discovery and library selection against the same total compute budget.

## Emergence and logical integrity

In concept/benchmarks/autoresearch_cycle58.py lines 27–140, separate fields and loops implement chain, reverse and diagonal tests. Evidence selects statuses. Lines 251–315 explicitly check product, ratio and monotonicity, choose the Ohm signature and calculate Boyle's answer directly. Removing the cluster would leave the prediction calculation intact.

One negative chain endpoint refutes universal transitivity. It leaves another chain endpoint undecided. The original query method nevertheless returns false for that new pair, and likewise for a new converse after one symmetry violation. The new reproduction records both answers. Without a separately supported exclusion law or explicit negative evidence, abstain. The original pilot also skips chains with identical endpoints.

The new invariant benchmark searches one- and two-operation arithmetic trees for within-group constants taking at least three distinct values across groups. It recovers xy and, on a modified family, x(x+y), excluding both controls each time. It infers the new constant from one observation and searches integer outputs from −100 through 100. All 14 nonzero queries have the correct unique answer and neither zero query has a solution in range. Group boundaries, constancy, arithmetic primitives and integer range are supplied. No universal zero guard follows from this finite search.

## Unification

Cycle 58 uses a record, numeric feature dictionaries, dedicated quantifier and causal routines, and a local Boolean evaluator. The new relational prototype demonstrates a common executable syntax using ExprNode. DOMAIN yields a unary concept, REV and JOIN yield binary relations, SUBSET yields a proposition, and a proposition with a free relation variable is a reusable abstraction. These share evaluation and serialization. The arithmetic evaluator and Boolean search remain separate, and the prototype has no unified evidence or uncertainty model. A shared syntax is feasible. Full semantic unification remains untested.

## Boolean transfer

Cycle 57 seeds 81–85, 16 sources and 12 unseen targets each. Preserve the 14 demonstration, seven validation and 11 audit assignments. Only validation controls admission. Keep the contract search, storage round trip and target budget fixed. The cached evaluator charges 14 operations per new binary expression and uses only demonstration signatures. A duplicate still costs work. The original evaluates until mismatch.

| Source method | Validation | Full source audit | Target audit | Source operations |
|---|---:|---:|---:|---:|
| Original 96 | 18/80 | 16/80 | 2/60 | 19,667 |
| Cached 96 | 18/80 | 16/80 | 2/60 | 69,860 |
| 96 distinct demonstration vectors | 45/80 | 43/80 | 6/60 | 161,770 |
| Cached 384, no filtering | 45/80 | 43/80 | 6/60 | 161,770 |

Both expanded searches hit the 4,500-operation ceiling on 16 sources and returned identical accepted expressions. With fixed enumeration order a repeated demonstration vector cannot be the first fit. Skipping it frees a slot but still requires computing its signature. Downstream scores by seed went from 0,0,0,0,2 to 2,1,0,1,2. Five of six successes used acquired items. This measures source filtering alone. It does not test changing the generator's parent pool or filtering downstream candidates. The original three-variable pilot changed the parent pool and used all eight assignments.

## Reproduction

Run from the Cycle 58 worktree. Each benchmark prints its raw JSON. Timing fields vary.

```
python -m concept.benchmarks.post58_relations
python -m concept.benchmarks.post58_invariants
python -m concept.benchmarks.post58_boolean
python -m unittest concept.tests.test_post58
```
