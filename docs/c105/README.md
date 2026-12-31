# Cycle 105 · Shared reasoning on unfamiliar finite objectives

All six families met the locked correctness and settlement targets. A shared interpreter generated optimal plans, scoped impossibility or an explicit unknown under one computational model. Indexed A* matched its economics. The result supports reasoning across supplied domains and provides no evidence of a proprietary planning advantage.

[Protocol](protocol.md) · [Fresh seeds](seeds.json) · [Raw records](raw.jsonl.gz) · [Results](results.txt) · [Replay audit](checks.txt) · [Knowledge models](../synthetic/README.md)

## Status and methods

Verified parent 7b7cc2b and production reference 10ba197. Protocol and implementation frozen at 7a760bb, then 208 entropy seeds frozen at 4ed1a5c. The 32 seeds per main family and 16 interaction seeds were disjoint from development. I performed the methodological and code review myself per the user's solo direction. A separately implemented domain oracle, time-layer planner and direct replay verify different assumptions, but do not substitute for the independent pre-lock reviewer required by the proposed confirmation. This run is exploratory despite source and seed locks.

The new route structures extend F105's linear corridor with branching, reconnection, alternative parcels, consumable charge, recharging, time windows and a competing inspection objective. Topology templates are shared with development in this cycle. Seeds hold out case combinations, rather than entire topology families. The equation panel has 29 distinct specifications across 32 fresh seeds. Other families each have 32 distinct specifications. The target-independent equation action table contains bindings and local relations only. The audit checked that changing the target leaves its action table invariant.

The compiler receives local facts, width and cost laws. It grounds finite movement, rotation, resource and timing actions, with no complete plans. The same F105 Search class handles every domain. Indexed Dijkstra, equivalently indexed A*, flat A* and indexed Dijkstra without the goal restriction all operate over identical problem models with a 5,000-expansion allowance. A conventional explicit-time solver provides a separate exact outcome and timing. The direct domain oracle reasons about raw specifications and bypasses the action compiler. Brute references are offline, and planner verification time is charged.

## Results

|Family|Solved|Scoped impossible|Unknown|
|---|---:|---:|---:|
|Branching routes|22|10|0|
|Reconnecting routes|28|4|0|
|Fuel and inspection|7|25|0|
|Timed delivery and inspection|21|11|0|
|Missing clearance|0|9|23|
|Coupled bounded equations|14|18|0|
|Total|92|77|23|

All **768** planner results agreed with the independent implementations. Every claimed witness replayed at the reported finish time. In the targeted interaction panel, all 16 full cases solved. No-turn, no-refill and one-unit shorter deadline each rendered all 16 impossible. These are designed dependence controls. They show the planner used the interaction without supplying a plan, and do not estimate effects under an arbitrary task distribution.

The missing-clearance panel returned 23 unknowns. Supplying a measured width resolved 19 into verified solutions and four into scoped impossibilities. The other nine were already impossible within the declared constraints. On the seven successful resource tasks, withdrawing a move used by the prior plan invalidated all seven witnesses. Fresh reasoning recovered three alternative solutions and found four impossibilities. Returning the action restored all seven original optima. The planner rebuilt from updated facts. Incremental repair is still open.

## Economics and gate accounting

The primary cost includes conceptual import, grounding, setup, search, witness replay, model serialization and cold read. Separate diagnostic allocations include the measured Python planning harness for one resource case. Derived model bytes exclude live threads. All pairs had matched coverage.

|Conventional comparison|Median paired total CPU savings for shared indexed Dijkstra|95% stratified bootstrap interval|
|---|---:|---:|
|Indexed A* with same preimages|−0.55%|−1.41% to 0.46%|
|Unpruned indexed Dijkstra|−1.80%|−2.54% to −0.96%|
|Flat A* with same preimages|21.35%|18.91% to 23.49%|

The 20% gate against equally indexed A* failed. Indexing explains the difference from flat A*. On reconnecting tasks, median planner CPU was 0.390 ms while median import and grounding were about 2.209 and 0.626 ms respectively. These are separately calculated medians. The resource family remains search-heavy and its ground action representation grew to a median 23,019 bytes in the indexed arm. Full enumeration of actions multiplies edges by objects, orientations and resource levels. The cost of raising model expressiveness now matters as much as navigation.

Correctness, settlement, designed dependence and revision gates passed in the solo panel. The economic gate failed. Independent confirmatory status was unavailable. Finite waiting, one actor, static widths, coarse resource granularity, an engineered positive control and fixed topology templates bound the claim. Full physical geometry, concurrent events, automatic ontology acquisition, cross-runtime compatibility and persistent proof invalidation are unresolved.

## Reproduce

From repository root, standard Python 3. Run docs/synthetic/verify.py for model export and import checks, docs/c105/run.py for locked-seed regeneration, docs/c105/analyze.py for the stratified report, and docs/c105/audit.py to recheck archived witnesses and objective-independent grounding. Run docs/c105/transfer.py for the post-lock disk round trip and reuse through the original planner. Preserve archives before regenerating. Timing changes by machine and execution context.
