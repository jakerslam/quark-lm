# Foundations 105 · Reasoning with supplied knowledge

One finite planning loop constructed and verified unfamiliar plans across arithmetic, temporal scheduling, delivery, and combined delivery and scheduling. In combined tasks, spatial fit, orientation, object identity and temporal dependencies influenced the same search. Ordinary indexing and backward reachability explained the measured gains.

[Protocol](protocol.md) · [Results](results.txt) · [Raw records](records.jsonl.gz) · [Independent review](review.md) · [Earlier handoff](handoff.md)

## Provenance and architectural history

This continuation starts from Foundations 104 at 7fef839. The earlier Foundations 105 experiments reached us as a progress transcript. Their code and raw data were unavailable, so this branch preserves the reported findings and presents a fresh reproducible continuation. Cycle 104 was already published. Its archived statistics reproduced the failed investment decision. [Handoff and Cycle 104 replay](handoff.md)

Genesis separates primitive identity, semantic classification, properties and relations. Square One showed that its one-pass rules need feedback for multi-step closure. Genesis II and III studied sparse connectivity, without showing when a candidate satisfies a goal. Cycle 94 separated executable composition from additional state and control semantics. F95 and F97 found supplied cues and exact scoped exclusion more dependable than dense scoring. F97B separated shorter graph paths from reduced execution. Cycles 98–102 established the value of shared fragments and necessary conditions while repeatedly matching conventional indexes and joins. Foundations 104 showed that preimages and resumable search can be valuable without assigning permanent physical positions. This prototype restores stable names and typed context without making either an execution coordinate. [Genesis](https://github.com/jakerslam/quark-lm/tree/acd98ad5/concept) · [Cycle 94](../c94/README.md) · [Foundations 95](../f95/README.md) · [Foundations 97](../f97/README.md) · [Foundations 97B](../f97b/README.md) · [Foundations 104](../f104/README.md)

## Shared architecture and supplied knowledge

The objective is a finite initial state, required final facts and a deadline. The authoritative model is one tuple of local actions. An action has a name, value guards, simultaneous writes, positive duration and optional release and completion limits. The interpreter applies the same guard, transition and queue laws across families. Time may advance through waiting. A prior arrival with identical facts dominates a later arrival because it can wait. The index is a derived candidate list. A search thread retains its heap, arrival map and backpointers.

The optional goal map follows each required value backward through the action table while ignoring other-slot guards and time bounds. This computes a necessary restriction, and the full verifier checks the real conditions. Goal closure, ordinary search, budget exhaustion and unresolved evidence remain distinct outcomes. Optional A* uses a lower bound from unmet goal facts and maximum writes per action.

|Knowledge|Supplied|Constructed or derived|
|---|---|---|
|Arithmetic|Registers modulo 12, increment, doubling, addition|A valid operation sequence with optimal finish time|
|Temporal|Durations, release times, windows and dependencies|A valid work order or scoped impossibility|
|Delivery|Named objects, dimensions, doors, travel and rotation laws|Object and orientation sequence|
|Combined|Delivery facts plus preparation and calibration guards|A single valid sequence across the two domains|
|Abstraction|Opaque lookup, proposed refinement and finite reference law|Validated refinement and selective expansion|
|Identity|Stable IDs, namespaces and fact descriptions|Inherited context, postings and isolated revisions|

Fixture compilers ground local actions. For example, an oriented movement exists only if its dimensions fit the destination opening. Those laws and discretizations are supplied computational knowledge. The grounder supplies no complete path or schedule. The same planner is used for all four task families. The identity and resolution experiments are separate probes.

## Correctness and causal results

Forty distinct task specifications per family. Six variants agreed with the separate time-layer oracle on all **960** planner-case outcomes and optimum times. Every successful plan was replayed. The compiler-independent oracle agreed on **80** delivery and combined tasks. [Direct checks](checks.txt)

|Family|Solved / 40|Proven impossible|
|---|---:|---:|
|Arithmetic|23|17|
|Temporal|9|31|
|Delivery|23|17|
|Delivery plus scheduling|17|23|

In combined tasks, the indexed planner averaged **81.9** expanded states without projected goal restrictions and **15.4** with them. Mean candidate inspections went from **716.8 to 132.5**. Flat A* benefited from the same check, dropping from **79.6 to 15.3** expanded states. Indexed A* with equal information averaged **15.3** and matched coverage. An earlier global-producer shortcut was ineffectual and is archived. Arithmetic and temporal cases did not benefit comparably from the projected restriction.

Removing rotation made **5 of the 17** successful combined tasks impossible. Increasing the deadline rescued **7 of the 23** initially impossible combined cases. Withdrawing a move from each successful combined plan invalidated all 17 witnesses. Rebuilding found **10 alternative plans** and verified **7 failures**. Registering the same move through the ordinary action interface restored all 17 optima. This tests rebuilding and replay, with incremental repair still open. The focused controls preserved unknown premises, unknown goals, contradictions, valid waiting and deadline failures.

The first 12+12 resume probe settled nothing. The projected-preimage diagnostic later settled every combined case in its first slice. To evaluate continuation under interruption, the final diagnostic uses the unpruned planner. The same total 96-expansion allowance settled **25/40** cases with a retained 24+72 frontier and **15/40** with a restart at 72 after the first 24. Fifteen remained unresolved in both. The finding supports ordinary retained search state under this schedule, with no claim about a tuned restart portfolio.

## Representation and economics

Shared regional properties and stable object IDs preserved two equal descriptions as independently editable entities. Across eight 3,000-object catalogs, inherited context plus postings occupied a median **50,818 bytes** serialized against **78,370** for flat records with ordinary postings. The flat postings were faster across 48 lookups, **6.5 µs** versus **1,487.5 µs** for the hierarchical view and **7,155 µs** for flat scans. The measured tradeoff is shared storage versus query speed.

The affine concept retained its ID after a verified multiply/add definition was attached. The finite certificate rejected the incorrect order and checked the selected definition on 24 values. The surface table answered 16 values. Eager expansion answered all 24 in 48 operations. Surface-first access with fallback reached all 24 in 32 operations, with one lookup counted per surface attempt. The body and its applicability evidence were provided. This tests relative primitiveness and downward refinement in a fixed scope.

Means on combined cases, including grounding, plan construction, replay and model serialization, were **1.670 ms** for flat search, **0.624 ms** for indexed search without restrictions, **0.264 ms** with restrictions and **0.271 ms** for indexed A* with the same restrictions. One timing per case supports the broad difference, with close timings unresolved. Serialized model size includes derived query indexes and excludes the live thread. Frontier/reached state counts describe working search. Peak allocated memory, restore costs and incremental graph maintenance were outside this panel.

## Smallest supported architecture

Keep stable identifiers, scoped typed facts, executable guard/effect records, derived postings, necessary goal restrictions, a resumable agenda and witness replay. The prototype has one authoritative action format, one transition interpreter, one queue, one optional projection rule, zero neural rankers and zero separate domain planners. It has supplied model grounders. A namespace and a checked decomposition are separate representation conveniences and currently play no role in search.

The experiment meets the immediate goal for deliberately bounded models. It shows that supplied knowledge can support shared search across unfamiliar combinations and survive scoped revision. It gives no evidence for autonomous law discovery, missing-knowledge diagnosis beyond conservative unknown handling, arbitrary geometry, concurrent resources or performance at realistic scale. It inherits the ordinary equivalence to symbolic planning, index lookup and multilevel execution. A strongly matched confirmation should determine how much of this result survives held-out topologies and interaction types before treating autonomous learning as the next main bottleneck. [Proposed confirmation](confirm.md)

## Reproduction

Python 3 standard library. From docs/f105 run run.py, representation.py (redirect to representation.jsonl), summarize.py, and check_delivery.py with python3. Preserve the archived output before retiming. Development archives record the ineffective initial pruning rule and the first projected-preimage panel. The final panel is exploratory. The implementation, producer change, control arms and safety correction are dated in Git and the protocol amendments.
