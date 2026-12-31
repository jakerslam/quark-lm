# Foundations 107 · Capability-first synthetic cognition

**The pinned planner constructed and verified lever, transport and coupled release-and-delivery plans through one action interface.** Across 200 new cases it found 62 shortest plans, proved 112 scoped impossibilities and abstained 26 times. Every outcome matched a separate raw-fact oracle. The existing planner and portable library interpreter are byte-for-byte unchanged. The new capability required three executable definitions and handwritten adapters for finite physical relationships.

[Model manifest](model.json) · [Mechanics pack](mechanics.json) · [Protocol](protocol.md) · [Independent review](independent-review.md) · [Raw tournament](heldout.gz) · [Ablation counts](heldout.txt) · [Selection and revision probes](probes.txt)

|40 cases each|Verified plans|Impossible|Unknown|Maximum actions|
|---|---:|---:|---:|---:|
|Counterbalance|26|14|0|2|
|Transport|21|19|0|4|
|Interlocked transport|8|32|0|5|
|Reconnect topology with interlock|7|33|0|5|
|Interlock sensor missing|0|14|26|0|

The longest reconnect witness selected one qualifying object, configured an admissible counterweight, and traversed three passages. Capacity and orientation were checked on that same selected object. No route, intermediate configuration or action ordering entered the search as an answer. Numeric cases vary in every family. Reconnect changes graph structure relative to the other templates. It was present in development, so the main panel holds out instances within families. The result establishes composition in these finite templates. Broad generalization across mechanics or previously unseen goal languages remains open.

## Physical and computational contract

The lever is massless and rigid, with known vertical point forces in newtons and perpendicular arms in decimeters. Equal opposite moments, measured in N·dm, satisfy the idealized interlock. The fixture supplies a load arm of two decimeters. Equilibrium authorizes a latch operation only. It is not a prediction of motion. On a level track the supplied friction ratio is an integer numerator over four. The traction test compares four times the available force with load weight times that numerator, modeling maintenance of quasistatic sliding at a rated force. It excludes static breakaway, acceleration, time-varying forces, deformation and energy conservation. Orientation changes are atomic quarter turns in clear rooms. Apertures compare two rectangular dimensions. Travel durations and release windows are observations, with no dynamic motion integration. An unknown inspection sensor prevents verifying latch activation. A known failed sensor is distinct from missing information.

The reusable pack supplies the torque calculation and its optional composition through multiplication, equilibrium via equality of opposing moments, and traction via a scoped inequality. The interpreter performs exhaustive bounded fixture checks over 4,096 equilibrium and 512 traction inputs in the probe. The arithmetic kernel comparison is used where intermediate products exceed the narrower portable comparison scopes. A controlled alternative traction body reuses the portable comparison within its safe subdomain. The library rejects an incompatible replacement under an existing ID. A separate restore reconstructs the dependency closure from JSON; it is not a new knowledge store.

## Causal evidence

Removing the balance relationship eliminated all 15 successful interlocked routes and left all 21 unlatched routes intact. Removing aperture validity produced four physically invalid shortest witnesses across the interlocked families. Removing traction produced 18 invalid witnesses there. Dropping object eligibility produced 11 invalid witnesses there. These are changed semantics, and each purported witness was checked against the original physics. Resetting destination effects to the origin eliminates delivery and leaves equilibrium outcomes intact. This is a destructive connectivity ablation. The type-bypass control passes the same valid rows on clean cases, and therefore addresses neither a general untyped representation nor the consequences of changing kind semantics. Removing the temporal prefilter changed no outcomes because action windows still encoded the same restriction. The separately tightened deadline removed both successes in a 24-case revision probe. Forty geometry revisions were rerun from new world facts, with reference agreement. No incremental repair claim follows.

The unchanged planner settled a contradictory single-slot objective as a contradiction. A known inspection failure gives a scoped negative where the sensor cannot release the latch. In an early pilot, backward pruning eliminated a reachable unknown guard and returned impossible where the unpruned oracle reported unknown. That trace is retained. The benchmark uses the existing unpruned setting and does not change the engine's uncertainty algorithm.

## Selection and economics

Instrumentation counts available, inspected, type-deferred, considered, accepted and rejected rows, concept calls and repeats. Search records expansions, inspections, exclusions and the actual shortest witness. It does not retain every rejected path or detailed proof. The flat control lacks an independently optimized semantic-selection algorithm. The conventional control uses explicit minute-layer search over the grounded instance. A second oracle operates on physical states and raw facts before grounding and independently replays full-model witnesses. The independent reviewer reproduced all 200 full-model plans with conventional flat truth tables. A post hoc traction-link permutation preserved topology and per-track guard-value counts but changed 23 outcomes or optima. Twenty-three of its 60 returned plans failed original-physics replay.

Across eight reconnect cases the baseline scanned 700 rows and called 585 distinct-in-case expression instances. Adding 10,000 metadata rows per case left 585 calls but raised row visits to 80,700. Adding 10,000 compatible-looking rejected balance rows raised calls to 593 with scalar caching and 81,153 without, while both visited 80,700 rows. In the noisy panel, cache reuse avoids most scalar execution, with linear scan cost remaining. These duplicate guard panels test a controlled source of ambiguity, not diverse semantic competition. Fixed-depth names are registered by supplied relation bindings. Discovering an initially unanticipated connection is outside this experiment.

Mean grounding cost varied from 0.20 ms for counterbalance to 1.09 ms for reconnect, and shared search from 0.05 to 0.15 ms in this run. These are one-pass process CPU and exclude model load, the physical oracle and offline replay. The separate compatibility timings include their stated costs. Neither result establishes an advantage over a conventional planner. The index and pruning economics from Cycle 106 still apply.

## Growth ledger

|Layer|Change from Cycle 106|What it contributes|
|---|---|---|
|Execution, state search, posting index, resumable agenda, verifier|0 modified lines in pinned components|One planner and one expression interpreter for all supplied worlds|
|Existing executable identities|Reuse math multiplication, spatial rectangle, temporal window and object admissibility with their scoped dependencies. Import affine and its dependencies for legacy tasks.|Compositional ground guards and backward compatibility|
|New primitives|0 host operations|Existing equality, order and multiplication are sufficient for this model|
|New composites|3 scoped definitions|Moment, equilibrium and traction|
|Local relation families|3 row kinds and four action templates|Choose, turn, configure a counterweight and move along a track|
|New domain-specific machinery|World-to-row fixture adapter and raw-fact reference|Binds object, arm, track, orientation and time fields. It contains the interlock rule, object indexing, units and slot assignment. The reference is offline.|
|New reusable machinery|Small finite row evaluator and metrics|Converts supplied guards into existing action records. No new search strategy.|
|Acquired laws|0|All definitions are supplied. Plans are constructed at runtime.|

Three legacy families also ran through the same search with the expanded model across 120 further cases. The previous equations, branching transport and time-window benchmarks matched their independent oracles. Importing a verified record adds an action through the existing interface, and no pilot required a new host primitive. Arbitrary plugin code registration and dynamic safety of unverified definitions were not tested. [Compatibility results](compatibility.txt)

## Research lineage and decision

Genesis I established stable conceptual identities, typed relations and resolution depth. Genesis II and III illustrated binding and out-of-combination generalization while exposing control-design pitfalls. Cycle 94 supplies the computation baseline. Cycles 95–103 separated execution, reachability, useful topology and the price of discovery. Foundations 104 and Cycle 104 isolated logical transport from placement. Foundations 105 established the shared finite planner. Foundations and Cycle 106 showed that demand-driven activation, memoization and macros have strong conventional equivalents. This work builds on those results without inheriting a superiority claim. Verified research tips were 63b009e, 00fcda7, 7b7cc2b and 7fef839. [Historical overview](../f104/README.md) · [Cycle 94](../c94/README.md) · [Cycle 106](../c106/README.md)

The next capability limit is **state-dependent relationship binding**. Static guarded rows suffice for an equilibrium latch and quasistatic transport. The fixture must still enumerate candidate relations and separately encode effects, window semantics and applicability. Try a mechanism in which moving the fulcrum or placing a payload changes the set of applicable mechanical relations mid-plan. Verify the model against raw state and compare lazy joins with ordinary constraint propagation. Continue expanding scope only if the same runtime can interpret those changing relationships without a task-specific solver.

## Reproduction

From docs/f107, use standard Python 3.12 and assertions enabled.

```sh
python mechanics.py
python run.py pilot > pilot.txt
python run.py heldout > heldout.txt
python probes.py > probes.txt
python compatibility.py > compatibility.txt
```

The pilot failure is stored separately. The larger evaluation used fixed seeds 11700–11739 after resolving development issues. Genre and family design were chosen by the researcher. This is exploratory and the review is within the shared research environment. Production and historical artifacts are unchanged.

A clean rerun matched all 1,840 held-out arm records on outcomes, witnesses and operation counts. Timing was excluded from equality.
