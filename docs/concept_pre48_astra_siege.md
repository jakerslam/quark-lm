# Astra Siege before Cycle 48

Snapshot `b805527`. This research note separates reproduced diagnostics from proposed experiments. No engine changes.

**Learn which decisions must agree. Let the cheapest correct plan enforce that agreement.** The positive result justifies pursuing this idea. The evidence supports a supplied search prior on one difficult target. The [matched follow-up controls](concept_pre48_controls.md) extend that result to eight pairings and narrow its scope. Shared slots beat independent slots 8/8 to 4/8 in the scheduler. A shape-informed first-order pair index matched 8/8 with little timing separation from enforcing reversed pairs. Systematic discovery and net savings across a stream remain open.

## 1. Causal higher-order advantage · 35%

The [Cycle 47 tournament](../concept/benchmarks/autoresearch_cycle47.py) kept the scheduler entry point and top-level limits fixed. For reciprocal composition the baseline failed at 400 evaluations. The supplied template succeeded at 49 and passed two held rows. The [recorded](concept_cycle47_coupled_ho_causal.json) 42.79 versus 6.35 ms compares time to failure against time to success. It cannot estimate a 6.7× speedup between two correct solutions. Repeated outer composition did have two successes at 62 versus 49 evaluations. Neither comparison includes learning the template.

I inspected the [requirement core](../concept/tokens/req_solver.py) during replay. The scheduler and direct diagnostic produced the same core counts for each target.

| Target | Backend | Initial IDs | Anchor trials | Propagations | Posting lookups | Arithmetic child requirements |
|---|---|---:|---:|---:|---:|---:|
| F(G(x)) + G(F(x)) | polynomial | 4 | 5 | 6 | 0 | 0 |
| F(G(x)) − F(x) | polynomial | 4 | 12 | 16 | 0 | 3 |

The rational token never entered those successful polynomial passes. Both recorded only the initial domain snapshot. For reciprocal composition each child still needs the other callable after one binding. The core anchors again and tests the completed sum. Its success is consistent with knowing the tree, sharing identities and favorable search order. There is no evidence here of progressive domain intersection driving the win. The [scheduler](../concept/tokens/unified_scheduler.py) starts its higher-order wave at 48, earlier than the ordinary complement wave at 64. The 49th evaluation counts one final verification after the anchors. A fully supplied shape and a new search route are both interventions.

### Proposed primary test

Freeze five seeds, callable counts 5, 12 and 25, four independently varied identity partitions per compatible tree, and disjoint discovery, selection and test pairs. Test both orientations of asymmetric expressions. Include rational and mixed inputs, no-solution rows, valid untied targets, competing templates and additive controls. Randomize identity ordering independently of source order and balance early and late witnesses. For the small libraries enumerate admissible assignments offline to flag accidental equivalent solutions. Keep such cases in a separately reported stratum. Hold out entire skeletons to test transfer of the discovery algorithm.

| Arm | Information available | Contrast |
|---|---|---|
| Ordinary scheduler | No template | Operational baseline |
| Shape only | Same ordered tree, fresh slot per occurrence | Value of shape and access to the resolver |
| Shape plus strongest untied join | Same tree, pair index where applicable | Value beyond efficient first-order factorization |
| Shared slots | Same tree, true equality pattern | Incremental effect of coupling |
| Permuted sharing | Same number of slots and occurrences, independently permuted ties | Information in the particular correspondence |
| Learned | Templates mined and retrieved with no target hints | Autonomous yield including failed discovery |
| Learned and lowered | Identical retrieval, bindings and verifier, first-order execution | Runtime dispatch cost |

Run the middle arms at the same scheduler step with identical fallback opportunity. A test-supplied skeleton or partition is a diagnostic upper bound. For learned comparisons derive the untied version from the same learned candidate, then fork before search. Remove compiled descendants and index entries when ablating a learned template. Keep all first-order source intelligence. Check example accuracy, actual held execution and route for every arm. Distinguish exhaustion, invalidity, wrong generalization and rejection. Count all test episodes even when no template emerged.

A coupling claim needs a gain beyond shape alone. An economic claim needs a gain over the best feasible alternative after including acquisition and unsuccessful use. A positive result limited to the existing scheduler supports a local routing improvement.

## 2. Search-space factorization · 25%

For n equally eligible unary callables, the four independent positions of U(V(x)) + W(Z(x)) admit n⁴ ordered assignments. Tying U=Z and V=W permits n², including the diagonal. No distinctness assumption follows from two different parameter names. For a pure total commutative sum the reciprocal pair has only n(n+1)/2 unordered choices. Preserve ordering where errors, provenance or applicability differ.

**Assignment count can overstate computational savings.** A first-order solver can compute signatures of the n² ordered compositions and probe the complement of each against the target. For fixed row width this can take quadratic work plus matching and verification, with quadratic storage. A tied solver can stream pairs and check their reversals with little extra storage. Both may inspect quadratically many pairs. The useful advantage may be memory, early rejection, disambiguation or cheaper verification.

I checked the original five functions on the five demonstration inputs. All 25 ordered composition vectors were distinct. Exactly two ordered sums matched the target, the two orientations of the reciprocal pair. This is an offline count using the benchmark functions. The follow-up controls above ran both pair plans directly. Integrating plan selection into ordinary search still needs index construction, collision lists and exact execution charged. Use the same arithmetic domain, backend and input rows on both sides.

Measure four things separately. Record independent slot count, log₂ of admissible assignments before observing the target, actual partial assignments visited, and peak live intermediate rows or bytes. After each binding record the remaining choices for each slot and the reason for any reduction. A drop in slot count is structural. A drop in work must survive better joins. Include a three-branch cyclic reuse test where a two-branch complement no longer resolves the entire sum. Generate it from the same grammar and freeze it before tuning.

## 3. Autonomous coupled abstraction discovery · 20%

[Recursive anti-unification](../concept/tokens/higher_order.py) already maps repeated pairs of token IDs to one callable variable. A single repeated pair in two sources is weak evidence of a useful restriction. I reproduced a support bug. With `min_support=3`, two reciprocal programs plus unrelated ADD roots promoted a reciprocal template with exactly two supporting sources and four validation rows. The threshold guards the root bucket. Pair validation and template deduplication do not aggregate witnesses for that template.

Use the existing operation on typed, aligned call positions. Group by compatible structure. For each position collect its vector of scoped callable identities over independent supporting programs. Equal vectors suggest a shared slot. Track role, arity, applicability, source dependence, counterexamples and the weaker untied parent. Count distinct supporting programs and binding configurations per candidate before promotion. Multiple validation rows, aliases or the same pair with swapped ADD branches cannot create independent support. Treat a conflicting example as evidence about scope. Preserve an untied fallback. Validate a proposed tie on fresh bindings beyond the sources that suggested it.

The bootstrap problem is fundamental. A system that never constructs a reciprocal solution cannot mine that complete tree from successes. Test a curriculum with smaller libraries and easy early examples solved by ordinary search. Promote only verified solver output. Move to larger pools and unseen pairings without supplying witnesses, templates or marked episodes. If first-order successes use algebraic shortcuts, record missing source structure. Separately test mining repeated fragments across verified traces. Label experiments with supplied source ASTs as discovery from demonstrations. Report the full funnel from eligible problems to solved sources, usable traces, independent supports, discovered templates, retrieval, binding, verification and causal downstream gains.

## 4. Constraint propagation economics · 10%

The shared core copies domains per anchor. Indexed and contextual leaf paths return on the first compatible ID. The snapshots do not establish that sibling decisions benefited from retaining narrowed domains. Compare ordinary binding alone, branch-local domains and multi-occurrence intersection under identical variable order. Count restrictions that actually change a later decision. For vectors, try the most discriminating input row first and verify all rows. Preserve unknown and nonzero cases. Charge row selection and any contextual index. Only retain the extra passes where rejected branches repay them.

Anchor and propagation limits are local to a backend invocation. `Work.spent()` excludes much polynomial arithmetic, copies, scans and failed-template activity. Collect failed attempts as well as successes. Enforce one shared envelope across templates and fallback. Report elapsed and peak bytes separately from candidates, primitive execution, symbolic operations, anchors and lookup counts. Include repeated cold and warm trials with rotated arm order, per-seed paired differences and uncertainty. Count caps as consumed cost, never as completed solution times.

## 5. Abstraction utility and compilation · 10%

Keep the learned constraint for search. Once bindings are verified, specialize each scoped INVOKE to a direct CALL of the bound ID. Retain the canonical template, bindings, supporting evidence and dependency edges. A compiled solution should report which constraints guided search and which first-order calls actually ran. This can preserve the intellectual contribution even with zero runtime calls to H.

The follow-up probe already lowered six bound calls successfully on the fixture. Keep the initial contract to closed, validated unary tokens and one plain input variable. The [evaluator](../concept/quantitative/engine.py) checks callable status on INVOKE, permits legacy caller-scope reads, evaluates arguments eagerly and includes remaining depth in memo keys. Raw inlining can change errors, scope and depth. Preserve those checks and logical depth, evaluate a nontrivial argument once or decline specialization, and invalidate plans on dependency, exclusion, type or evaluator changes. Differentially test fractions, invalidated targets, division by zero, recursion boundaries, restore and traces. Fall back if parity is uncertain. Measure lowering separately from discovery. A second experiment can compile the slot constraints into a first-order join plan before binding, which addresses search cost.

For a paired stream measure cumulative baseline time minus all learned-route time including discovery, verification, maintenance, retrieval misses, fallback and compilation. Track verified coverage alongside this difference. If coverage differs, compare independently correct solutions under equal total time. Report the first sustained break-even point or that none was observed. Estimate retention from past paired ablations on a separate selection stream. Archive candidates with negative net contribution while preserving evidence and executable dependencies. Freeze the policy before evaluation.

## Replay of exploratory diagnostics

Run from the repository root. The supplied source programs below deliberately isolate support accounting.

```sh
python3 - <<'PY'
from itertools import product
from unittest.mock import patch
import concept.benchmarks.autoresearch_cycle47 as b
import concept.tokens.req_solver as rs
from concept.tokens.higher_order import discover_recursive_abstractions

core = rs._run_unified_core
def observe(*args, **kw):
    result, stats, trace = core(*args, **kw)
    print(stats, sum(s["step"] == "propagate" for s in trace))
    return result, stats, trace

with patch.object(rs, "_run_unified_core", side_effect=observe):
    b.run_coupled_ho_causal_tournament()

lr, f, ids = b._build_noncommuting_lib()
xs = (-3, -1, 1, 2, 4)
vectors = [tuple(f[i](f[j](x)) for x in xs) for i, j in product(ids, repeat=2)]
target = tuple((2*x+3)**2 + 2*x*x+3 for x in xs)
print(len(set(vectors)), sum(tuple(a+b for a,b in zip(u,v)) == target
                             for u,v in product(vectors, repeat=2)))
E = b.E
x = E("VAR", ("x",))
def comp(i,j):
    return E("CALL", (i, E("CALL", (j, x))))
for i,j in ((0,3), (1,2)):
    a,c = ids[i], ids[j]
    program = E("ADD", (comp(a,c), comp(c,a)))
    rows = b._samples_1d(lambda v: f[a](f[c](v)) + f[c](f[a](v)))
    lr.promote(f"p{i}", program, ("x",), rows[5:])
print(discover_recursive_abstractions(lr.graph, min_support=3))
PY
```
