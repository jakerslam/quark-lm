# Astra Siege before Cycle 44

Source snapshot `a197454`. Exploratory diagnostics below precede the proposed experiments. No engine changes.

**The strongest hypothesis is that a learned abstraction can predict which constraints to impose together.** A repeated callable can couple distant branches. A shared intermediate can couple several outputs. Either can remove choices before execution. If ordinary composition already imposes those constraints at the same cost, the higher-order representation has no intrinsic search advantage. Keep the option to compile a learned pattern into first-order calls.

## Autopsy

The [Cycle 43 benchmark](../concept/benchmarks/autoresearch_cycle43.py) called the binder directly for T1 with H and ran the scheduler for the control. I reran the acquisition and matched the entry points. See the [routing control](../concept/benchmarks/pre44_routes.py) and [results](concept_pre44_routes.json). All four passed the independent rows.

| T1 route | Evaluations | Work.spent() | CALL events | H executed |
|---|---:|---:|---:|---|
| Scheduler, H disabled | 8 | 210 | 42 | No |
| Scheduler, H enabled | 8 | 210 | 42 | No |
| Direct first-order index, operator unspecified | 1 | 60 | 18 | No |
| Direct learned binder | 1 | 60 | 24 | Yes |

Both scheduler runs found a residual join before the higher-order wave at 48 evaluations. Both direct routes used the same polynomial complement index. H can select ADD earlier, but its observed 8-to-1 advantage disappears under the routing control. `Work.spent()` omits CALL events and much retrieval work, so equal charged work leaves elapsed cost open.

T2 has a structural shortcut at **any** distractor count. With E the scheduler found `C+E`. Without E it found `S2+A`, where `S2=C+D` and `E=A+D`. Both were residual joins at 11 evaluations and 516 charged operations. This makes T2 a good redundancy control. The [property index](../concept/tokens/property_index.py) also has a separate blind spot. On the restored final snapshot, `derive_exact_poly(tok.template, tok.param_names[0], lib)` returned `None` for E, while applying it to `graph.expand(tok.template)` yielded coefficients `(2,0,2)`. A solved, bound higher-order call can disappear from later polynomial retrieval. Summarize bound calls compositionally while preserving original identities and excluded dependencies. Avoid expanding full trees on the hot path.

**Minimal coverage failure.** I supplied two verified composite sources over four shifted squares. Recursive discovery produced `2F(x) − 3G(x)` and passed six source checks. On a new pairing the binder returned no expression after 4 evaluations and 72 charged operations out of 400 and 100,000. A privileged binding passed all nine rows. The [indexed path](../concept/tokens/higher_order.py) requires a unit left weight, and neither fallback handles this tree. More budget cannot add that missing binding path. This probe isolates binding, with no claim of autonomous source discovery.

## 1. Generalized requirements

Test the smallest shared change first. Let a learned template and a partial first-order program enter the **same** agenda as typed expressions with unresolved slots. A requirement records a node, desired values or allowed sets per example, relevant input rows, a scoped binding environment and evidence. Keep callable identity separate from its output on each input. Repeated slots must agree across branches and examples. Different slots may coincide unless explicitly constrained.

1. Propagate known children forward. Propagate requirements backward through one primitive at a time, reusing [inverse](../concept/tokens/constructive_reasoner.py) where exact. For `2F−3G=t`, after choosing F, subtraction requires `3G=2F−t`, then multiplication requires `G=(2F−t)/3`. The same steps work with coefficients or example vectors.
2. At an unresolved application, query validated, signature-compatible IDs under transitive exclusions. Intersect candidates across occurrences of the same slot. For `F(G(x))`, known inner values permit another ordinary application lookup. An unknown inner input to a noninvertible F may require bounded branching. Select a constrained unresolved slot, bind one alternative, propagate again and backtrack on contradiction.
3. Distinguish impossible, unconstrained, ambiguous, unsupported and budget-exhausted states. A zero multiplier with zero target leaves a row free. A zero denominator fails. Conditional branches constrain only active rows. Never turn a failed polynomial fit, an inverse cap or a missing index entry into proof of impossibility. Verify complete programs with the existing evaluator and independent rows.
4. Share a solve-local cache keyed by typed node, rows and masks, requirements, relevant bindings and frozen library/exclusion context. Record failed alternatives and charge joins, probes, constraint updates, verification and fallback to a shared budget.

Compare the present binder, recursive propagation using only example vectors, and propagation plus symbolic summaries. Freeze the supported primitive, slot and arity contract before testing. Generate held-out trees by grammar, including both operand orders, repeated slots, nested applications, zero cases, contradictory rows and distractors. On small finite libraries compare the **entire** binding set with exhaustive execution. Require no invalid accepted bindings, no lost solutions under exhaustive settings and no new template-specific cases for held-out shapes. Report bounded misses separately. Keep specialized paths only as equivalent accelerators with measured benefit.

## 2. Higher-order advantage

A fixed template with finitely many bound operations can be instantiated into a first-order expression here. Test **discovery of structure**, **use of learned constraints** and **runtime representation** separately.

| Arm | Available information |
|---|---|
| A | Strong first-order reasoning with immediate index access, sharing, the same primitive rules and all source instances |
| B | A plus frequency-based ordering learned from the same history |
| C | A plus the learned template constraints, emitting ordinary direct calls |
| D | Same selection, constraints and binding plan as C, executing H |
| Diagnostic | Supply the right skeleton only, never callable identities, to estimate the selection gap |

Train on disjoint source bindings. Freeze new combinations, whole held-out tree shapes and an unrelated workload. Include simple sums as a negative control, repeated operations such as `F(G(x))−F(x)`, and shared stages such as `F(G(x))+J(G(x))`. Include valid solutions that violate the familiar equality. Require fallback. Distinguish repeated slot identity from accidental equal outputs. Use direct interpolation as a competing baseline on suitable numeric tasks and include tasks outside the quadratic index.

A C-over-B win supports learning relational constraints. D-over-C tests whether explicit higher-order execution earns its extra machinery. If C ties D at lower cost, retain learned structure and compile it. Where ordinary reasoning already infers equality, there may be no gain at all.

For compounding, fork before acquiring E. Compare no promotion, promotion of a direct implementation and promotion via H. Independently generate later challenges, including non-associative recombinations and cases with an equally short alternative. Enumerate shallow alternatives over the frozen library before testing, stratify by shortcut availability and retain both strata. Require actual execution, independently validated downstream promotion, loss on matched ablation and recovery on restoration. Test a further task using the downstream acquisition. Report ties even when the call trace contains E.

## 3. Which abstractions should survive?

[Recursive discovery](../concept/tokens/higher_order.py) checks a pair of support sources and records an estimated node saving. The first pair per skeleton can suffice. Source replay establishes consistency with witnesses. It leaves future utility unknown.

Compare no retention, retain every validated abstraction, a support/node threshold and probation with measured marginal utility. On a sampled stream of subsequent episodes replay from the same pre-task snapshot with the candidate disabled. Charge the extra audit work. Track additional independently solved tasks, lost tasks, elapsed savings including failures, discovery and maintenance time and full serialized bytes. Count distinct supporting lineages and new bindings. Attach evidence to the stable identity even if removed from active retrieval.

Proposed policy to test over 100 subsequent opportunities: keep a candidate active if it enables independently verified wins on two distinct new bindings without observed losses, or recovers its full time cost at equal correctness. Archive uncertain cases reversibly. Compare on recurring, one-off and shifting workloads under the same storage cap. Report the accuracy/time/storage tradeoff. Do not optimize this threshold on the acceptance stream.

## 4. Transfer

Start with a structure having no arithmetic operator to translate. Acquire repeated composition `F(F(x))` in the numeric domain. Transfer only the typed equality and wiring to a spatial task over grid-to-grid operations. Hide the target expression and operation identity. Search over eligible spatial primitives, independently verify on asymmetric held-out grids, and include cases requiring two different operations, accidental symmetry and incompatible types. Preserve distinct meanings.

[Current validation](../concept/tokens/recursive_library.py) restricts INVOKE to unary numeric calls. A small experiment can lower a bound pattern to existing spatial SEQ nodes and replay the real spatial evaluator. If no target operation exists, report the missing prerequisite. Compare target-only search, a generic repetition prior, learned wiring and shuffled wiring. Charge translation and selection. Equal performance with a generic prior weakens the case for transfer. The grid signature and lowering are supplied. A gain establishes structural transfer only. The [existing role adapter](../concept/tokens/structural_transfer.py) additionally receives a target relation, so it cannot establish autonomous semantic mapping.

## Experimental integrity

Before implementation, freeze generator code, partition hashes, seeds, permitted information and decision rules. Use paired library snapshots and insertion permutations, at least three seeds, identical 400-candidate and 100,000-work ceilings, and a separate matched-time comparison. Report each seed, cold and warm total times, failures, index construction and scans, candidate and CALL counts, retained bytes and held-out performance. Make no efficiency claim from candidate counts alone. If advantage disappears when first-order search receives equal scheduling and constraints, prioritize one shared resolver.

## Reproduce the coverage diagnostic

Run from the repository root at the source snapshot. The final explicit call is a diagnostic witness only.

```python
from concept.benchmarks.autoresearch_cycle43 import (
    ConsolidatingLearner, E, HierarchicalPropertyIndex, Work, _check_expr,
    _samples_1d, bind_higher_order_autonomously, discover_recursive_abstractions,
    scope_math,
)

g = ConsolidatingLearner(incremental=True)
x = E("VAR", ("x",))

def square(k):
    a = E("ADD", (x, k))
    held = _samples_1d(lambda x: (x + k)**2)[6:]
    return g.promote(str(k), E("MUL", (a, a)), ("x",), held)

def task(i, j):
    return _samples_1d(lambda x: 2*(x + i)**2 - 3*(x + j)**2)

a, b, c, d = map(square, (1, 2, 3, 4))
graph = g.graph
for tag, l, r, i, j in [("s1", a, b, 1, 2), ("s2", c, d, 3, 4)]:
    terms = tuple(E("MUL", (k, E("CALL", (t, x)))) for k, t in [(2, l), (3, r)])
    graph.add_source(tag, scope_math(E("SUB", terms)), "number", "verified",
                     task(i, j)[6:], skip_expand_check=True)
new = discover_recursive_abstractions(graph)
print(new)
w = Work(400, 100000)
expr, trace = bind_higher_order_autonomously(
    graph.lib, graph.domains, task(1, 4)[:6], ("x",), w,
    property_index=HierarchicalPropertyIndex(graph.lib, graph.domains),
)
print(expr, trace, w.evaluated, w.spent())
witness = E("CALL", (new[0]["token"], x, a, d))
print(_check_expr(witness, task(1, 4), graph.lib))
```
