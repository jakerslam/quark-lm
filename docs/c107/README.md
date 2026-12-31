# Cycle 107 · Dynamic relational cognition

**The same finite planner constructed plans in which moving a fulcrum or clearing an obstruction changed the applicability of later transitions.** Across 120 cases, demand-driven binding, a projected cache, an indexed join, a full-state cache and static grounding agreed with a raw-fact oracle. They found 34 shortest plans, 78 scoped impossibilities and eight unknowns. The pinned planner and portable expression interpreter were unchanged.

[Model manifest](model.json) · [Protocol](protocol.md) · [Raw traces](heldout.gz) · [Measurements](results.txt) · [Independent review](independent-review.md)

## Reproduction and continuity

Verified remote heads for Foundations 107 at b4f54bf, Cycle 106 at 63b009e, Foundations 106 at 990fc10, Synthetic 105 at 00fcda7, Foundations 105 at 7b7cc2b and Foundations 104 at 7fef839. Foundations 107 is an ancestor of this branch. Reran its 1,840 arm records from the original code with exact agreement on witnesses, outcomes and operation counts. Timing fields were excluded from equality. The reproduced full-model tally is 62 shortest plans, 112 impossibilities and 26 unknowns. Earlier cycles establish the conventional control tradition and reusable pack scope. [Foundations 107 results](../f107/README.md) · [Cycle 106 results](../c106/README.md)

## Capability ladder

|Level|Observed evidence|Boundary|
|---|---|---|
|1 · Direct deduction|All 96 scoped force/position tuples satisfy the agreement check against raw integer torque.|Static ideal equilibrium rather than motion.|
|2 · Inverse reasoning|Enumerating the six bounded position pairs per force pair recovers every satisfying configuration. Fourteen of 24 coupled instances have at least one.|Finite inversion by enumeration. No symbolic rearrangement.|
|3 · Construction|Eight lever instances solved. Freezing moment inputs at the initial configuration loses seven.|Position-changing actions and search are necessary on this panel.|
|4 · Cross-domain composition|Eleven coupled plans use mechanics and geometry with temporal and object-state constraints.|Supplied interaction rules. No learned applicability.|
|5 · Adaptation|Twenty-four changed efforts replan correctly. All eleven old positive witnesses become invalid. Eight formerly impossible cases become feasible.|Full frontier rebuild. No persisted proof repair.|
|6 · New composition|Clearance and coupled fixtures were held out from lever pilot execution. A separately proposed reviewer fixture needed pivot, obstacle removal, and a branch traversal.|The authors supplied all schemas. This is a fixture-family holdout, with no blind creation of a domain.|
|7 · Intermediate objective discovery|Open.|The search visits and reuses states. It does not formulate and retain a new intermediate objective.|

The reviewer fixture's verified five-step plan is pivot to position 3, clear the obstruction, then traverse three edges. Reducing its deadline by one makes it impossible. Hiding the sensor returns unknown. Widening a shortcut produces a three-action solution using the same knowledge and agenda. These are post-pilot cases chosen by a separate reviewer. [Reviewer traces](reviewer.jsonl)

## Where the reasoning resides

The rigid massless lever has a load at coordinate zero and a counterweight at coordinate x. The fulcrum p is movable. Forces are positive integer newtons and distances are integer decimeters. Equilibrium checks load × p = effort × (x − p). An equilibrium latch is a supplied feasibility condition for crossing a final edge. It has no implication for acceleration or physical release dynamics. Positions must remain on opposite sides of the pivot. A stable cart has a fixed rectangular cross-section. The obstacle bit and room are mutable. Unmodeled entities and track properties are trusted fixture facts. There is no collision or continuous dynamics solver.

The JSON pack adds one definition, mechanics.balance_at, composing mechanics.equilibrium and math.sub. Both are previously admitted definitions. Rectangle clearance reuses Spatial and Mathematics. State carries stable implicit entities and mutable properties. The agenda's time accumulator, fixed horizon and unit-duration actions supply the Temporal semantics. Equality and conservative conjunction support operational guards. No new independent temporal, object or logic packs were needed or added. Every schema and law is supplied. The runtime derives bindings and constructs plans.

A schema names the exact state slots read by its expressions. The binder verifies that declaration, unique rule names and Boolean guard results. Projected caching stores true, false and unresolved results keyed by rule identity and values of just those slots. A new world constructs a fresh binder. The cache makes no assertions about dependency reuse across external law revisions. The conventional join indexes candidates by a local slot equality and uses the same projection cache. This is established relational indexing. Static tracks and finite pivot/counterweight moves are enumerated as templates, with the dynamic full product constructed only in the static control.

On fixed immutable worlds and singleton-valued sensor scope, projection and full materialization agree. An unresolved sensor can block a transition but cannot generate an unconditional executable action. The agenda may conservatively abstain when any otherwise applicable guard is unknown. This does not show that resolving that guard would make the goal feasible. Three malformed-rule regressions reject undeclared reads, bare unknown literals and numeric guard truthiness. Their original failure mode was found before final interpretation by independent review. The agenda was kept in its unpruned setting.

## Matched tournament

|24 cases per family|Solved|Impossible|Unknown|
|---|---:|---:|---:|
|Lever|8|16|0|
|Obstacle and clearance|15|9|0|
|Coupled|11|13|0|
|Missing sensor|0|16|8|
|Known closed sensor|0|24|0|

The conventional full-state cache is a weak diagnostic because the agenda already deduplicates expanded states. The indexed join is the stronger comparison, with identical law evaluation and cache privileges and a better candidate access path. The reference operates independently on raw facts with a breadth-first queue. All solved paths replay there. Frozen leverage is a causally destructive intervention and gets no credit for parity. It lost seven lever and seven coupled solves. It also converted seven legitimate unknowns into unsupported impossibility claims by excluding potentially applicable equilibria. It leaves the clearance control intact.

The coupled mean guard evaluations per request were 112 static, 295 demand, 64 projected and 22 indexed join. Inclusive measured CPU was 6.32, 8.35, 4.12 and 1.74 ms respectively. The numbers include Python trace recording in both setup and run, physical replay of returned solutions, and serialization of a research packet. Candidate and call counters and individual timings are in the raw log. All arms are subject to the same 10,000 expansion cap. Complete oracle enumeration is outside the price. The 10.4 ms package load was measured separately, and most comparisons use a trusted warm loaded model. A single allocation probe per arm used tracemalloc with traces enabled. It measures Python allocated bytes, not RSS, and is exploratory. Snapshots are measurement artifacts, not resumable process checkpoints. No persistent across-process cache or externally incremental revision advantage is claimed.

## Ledgers and verdicts

|Layer|Added or modified in Cycle 107|
|---|---|
|Host primitives|0|
|Expression or agenda engine changes|0|
|Supplied executable composites|1 portable position-dependent moment relation|
|Reusable execution machinery|One finite rule binder, validated read sets, projection and indexed generation views|
|Domain-specific adapter|One supplied fixture schema compiler and independent offline raw-fact oracle|
|Supplied transition types|Place pivot, place weight, clear an obstruction, move along eligible track|
|Model persistence|Existing manifest and pack interpreter plus one additional JSON definition|
|Autonomously acquired definitions or reusable objectives|0|

**Computational capability.** The bounded rule engine evaluates changing relational properties and constructs successors with no full grounding in demand modes. **Cognitive capability.** The tested configurations require constructive investigation beyond fixed row retrieval. **Relational contribution.** Freezing the position dependency causes verified coverage losses. **Adaptability.** Changing an effort or aperture gives new correct plans or scoped failures through the same interface. **Architectural superiority.** Unsupported. Conventional indexed binding is the fastest observed control. **Autonomous acquisition.** Untested. No evidence of declining marginal engineering cost follows from one adapter.

The next milestone should represent multiple movable loads and component relationships in reusable data. Test whether the same binder can derive each lever arm and combine moments without adding a domain-specific search path. Use failures with unsupported relations to separate missing ontology from search exhaustion. Test explicit reusable intermediate requirements only after the resulting transition model has independent coverage.

## Replay

Use Python 3.12 from docs/c107 with assertions enabled.

```sh
python pack.py
python run.py pilot > pilot.txt
python run.py heldout > heldout.txt
python analyze.py > results.txt
```

The baseline replay command is `python run.py baseline-replay` from docs/f107. Replaying the new suite rewrites its trace files. The guard-type fix was applied after the first full run and the suite was rerun unchanged in fixture design. This is exploratory review and evaluation, with no preregistered timing or superiority claim.
