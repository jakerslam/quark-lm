# Cycle 114 · Synthetic Intelligence Expansion I

[Operational model](../synthetic/cumulative/README.md) · [Manifest](../synthetic/cumulative/manifest.json) · [Foundations 114](../f114/README.md) · [Independent review](independent-review.md)

The canonical experimental model provides 32 executable records across eight standalone domain packs. It accepts a typed problem file, resolves requested outputs, records the concepts and intermediate values used, and distinguishes missing inputs from blocked dependencies. The source data and native runtimes for 27 earlier executable definitions are preserved and tested. The new runtime uses its own names and unit contracts. The prior formats still execute under their original interpreters.

## Capability and outcome

|Scope|What was exercised|Evidence|
|---|---|---|
|Math and logic|Exact signed arithmetic, ratios, affine equation solution sets, Boolean composition|Standalone fixtures, independent affine checks and cross-domain conjunctions|
|Algorithms and spatial|Nonnegative shortest directed routes with witnesses, object extent versus aperture, displacement, area and volume|96 routing cases checked by an independent relaxation algorithm and separate exhaustive simple-path review|
|Temporal and objects|Identity-bound properties, readiness after two predecessors, elapsed execution and deadlines|Asset manifests, fixed-schema objects and deadlines in deployment checks|
|Mechanics and electrical|Signed moment, inverse lever arm, work, parallel resistance, current, power and energy|48 idealized equipment-budget checks and exact independent equations|
|Cross-domain|One request combines route cost, object width, electrical energy, deadline and a readiness decision|25 eligible, 62 ineligible, 9 blocked by lack of a route|

A route uses given travel times. Power draw is constant and the other constraints depend on total duration or a route-independent object property, so there is no hidden route-specific trade-off in this benchmark. The separate equipment fixture compares electrical energy to necessary ideal work with full conversion assumed. It does not establish actual hoist feasibility, efficiency or electrical safety. Force is in newtons, displacement and lever arms in metres. Separate inputs represent lever arm and displacement. All recipes are authored, with no domain-specific dispatch in the evaluator. The model does not formulate an unfamiliar problem from text or search among alternative recipes.

The model worked with new graph topologies and bindings within one recipe family. It used partial reusable arithmetic and typed dependency structure in multiple domains. It did not demonstrate novel cross-format inference spanning old and new runtimes. The dataset is a fixed exploratory engineering corpus with a separate reviewer oracle, not preregistered confirmation. Earlier runs selected fewer goals for unreachable cases based on oracle output. The published run uses a fixed objective list and retains all nine blocked cases. [Raw corpus and traces](cases.jsonl) · [Equipment traces](hoist.jsonl)

## Initial autopsy

Verified the parent at 65fcc3f on cycle113/compiled-cognition. Genesis established typed identity and binding. Foundations 104 separated logical topology from physical addressing. Synthetic 105–108 contributed bounded portable scalar laws, guarded planning, dynamic binding and component relationships. Cycle 109 factored local conditions. Cycles 110–112 explored formulation, executable construction and applicability. Cycle 113 showed useful compilation versus interpreter overhead, with limits from certificate scope and stronger conventional baselines. The published Cycle 113 verifier could not run in this workspace because its transitive NetworkX dependency was missing. The source and reports were reviewed, and this was not treated as a reproduction.

The useful earlier packs remain linked in the [manifest](../synthetic/cumulative/manifest.json). Native validation recovered 17 earlier scalar records and ten Cycle 111 typed records. New mechanics SI identities avoid collision with the previous decimetre contracts. No acquired applicability law or certificate is promoted to an unrestricted property. The earlier compilation and invariant machinery were not needed for the first cumulative model. [Heritage verification](heritage.txt)

## Growth scorecard and gaps

- **Breadth and depth.** Eight independently loadable packs and 32 distinct named operations or composites. These are scoped contributions, not 32 wholly novel reasoning abilities. Algebra remains affine, and spatial, mechanical and electrical laws are idealized.
- **Composition and integration.** Both supplied recipes traverse multi-step dependencies. A conventional evaluator matches the delivery outputs. New failure classes are unavailable downstream relations and invalid unit bindings, both explicitly tested.
- **Formulation and autonomy.** The problem author still supplies the DAG, units and fact bindings. A bounded four-template observation probe picked parallel-load power and matched all 512 bounded checks. It found one supplied template. It provides no evidence of new intellectual construction or cheaper acquisition in the larger model.
- **Performance and scalability.** Exact demand resolution with memoization removes repeated execution on shared subproblems. It still pays for the initial definition and per-request producer indexes. Workload scaling is measured in [Foundations 114](../f114/README.md). No growth claim for a 10,000-concept active library follows.
- **Reliability.** Export/restore reproduces results. Conflicting IDs, dependency omissions, cycles, Boolean evidence masquerading as integer evidence, malformed objects, domain violations and unit mismatches are covered. Correctness remains conditional on declared SI units and trusted observations.
- **Maintainability.** A new scalar composite can be registered by a data record with explicit dependencies and finite checks. A genuinely new procedure such as shortest path crosses a reviewed host boundary. New scenarios still require manually authored relationship bindings. No measured longitudinal rate of declining engineering cost is available.

## Expand the model

Start with an unfamiliar concrete objective and a raw independent verifier. Select existing scoped identities. Add a data-only composite if a new relationship is necessary. State its units, applicability, dependencies and finite evidence. Use a new stable identity if units or semantics change. Expose a mature practical operation as a host primitive only when the current expression grammar cannot express it economically. Add a negative eligibility case and export/restore check. Benchmark complete setup and verification costs against conventional evaluation with the same information. Keep failed scope checks visible.

The next useful expansion is a **constrained routing problem with edge-specific energy and explicit alternatives**. Today's solver handles a weighted route and downstream constraints when shortest time is also sufficient for the energy calculation. The follow-up should use an established resource-constrained search or existing guarded planner and test whether a typed requirement can choose an alternate route when the fastest path exceeds an energy budget. That probes formulation and eligibility under genuine trade-offs.

## Replay

Run standard Python 3.12 from docs/c114.

```sh
python test_model.py > results.txt
python extensions.py > extensions.txt
python heritage.py > heritage.txt
python regressions.py > regressions.txt
```

Production and historical branches are unchanged. Separate review in the shared research environment is linked above.
