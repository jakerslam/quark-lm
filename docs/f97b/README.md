# Foundations 97B | What becomes cheaper when a network changes?

Exploratory extension of ae0a929. [Primary literature](literature.md) · [Critical review and proposed protocol](protocol.md) · [Measurements](results.txt). No confirmatory lock.

**Keep a resumable worklist, scoped tried alternatives, sparse hints, executable contracts and a verifier.** The strongest effect of structural change was on search depth. Whether it saved computation depended on the cost of expanding the shortcut and maintaining it.

## Evidence entering the experiment

Genesis used named properties and single-pass rules. Square One recovered closure by feeding conclusions back. Cycle 94 needed explicit registers for synchronous transitions and unbounded tape semantics for its universal simulation. Foundations 95 provided the intermediate cue. Cycle 95's third suite gave away a feature through parity. Cycle 96 tied a first-coordinate cache on the principal workload. The stale exclusion reference and dense budget artifacts make shift direction and unique attempts essential controls. [Earlier audit](../f97/c96_review.md) · [Cycle 94](../c94/README.md) · [Foundations 95](../f95/README.md).

The earlier sparse dispatch, persistent negative exclusion, backward preimages and exact state sharing remain serious conventional controls. Similarity is a proposal source. Terminal credit and independent invention of useful predicates remain open. Local guard feedback in this study is a privilege. [Foundations 97](../f97/README.md)

## Model

Let G contain guarded directed edges e with partial executable maps f_e. Reachable computations are compositions whose successive guards hold. Weights change preference. A valid shortcut must implement the composed map on the conjunction of guards pulled back through preceding maps and inherit their dependencies. Static hops count edges. Weighted distance minimizes the sum of expanded costs. Navigation pays for consulted candidates, state management, verification and execution as well.

For objective g, let state s consist of verified bindings, pending alternatives, cursors, scoped failures and remaining fuel. F_G(s,g,B) advances a bounded worklist until a resource limit or a checked goal. Budget B must bound expansions, inspections, operations and scratch space separately. Persistent records and total time are additional resources. The BFS probe bounds one vertex expansion per tick with at most five outgoing choices. Its frontier and visited records persist. A chain of n steps needs n ticks at one transition per tick. A branching search may need growing memory. Returning to the same complete deterministic state with the same goal can repeat forever. Return unresolved on fuel exhaustion, inconsistent on checked incompatible evidence, provisional on incomplete evidence, and solved only after verification. A stationary score vector is insufficient.

Backward feasible sets obey X_i = guard_i intersect inverse_image(f_i,X_next). For noninvertible maps preserve all preimages. A proven empty intersection permits exclusion. A failed terminal path generally excludes only that path. Memoize equivalent states only with identical continuation semantics, scope and revision. Negative evidence expires on dependency change.

For additive resistance r, on a finite acyclic graph the Gibbs next-hop law is proportional to exp(−r_e/T) Z(next), where Z sums valid continuation weights and terminal Z=1. Dropping Z biases against high-mass continuations. Two equal-cost first edges with one versus nine equal-cost completions give 1/2 locally and 1/10 globally for the first. On cycles require a horizon or a convergent partition. Minimum-cost relaxation uses min over r_e + V(next). Include execution and verification costs, estimated downstream work and an optional cost of failure. Negative log reliability needs conditional probabilities. Value of information is expected reduction in decision loss net of probe cost. Treat invalidity as a hard constraint only with evidence. A sparse preferred edge and a complete fallback avoid normalizing every candidate. Preserve nonzero support on alternatives when optimizing beyond first success.

## A. Network structure and navigation

Eight seeds, 64 vertices, 256 directed edges including both unit directions on a ring. Each edge translates a value modulo 64 by the signed displacement, executing every unit. The same ordered pair always has the same output. Distance to goal is given to all local policies. Uniform test pairs, 128 per seed. Training links in the learned graph are frequent requests from a forward-biased distribution. Degree-matched directed swaps preserve the ring. Small-world is a directed variant replacing both extra contacts at 20% of sources. Hierarchy prefers nearby multiples of eight. Report median graph means and pooled greedy navigation.

|Graph|Shortest hops|90th percentile|Clustering|Fixed-block modularity|Local hops|Unit operations|Hop optimal %|
|---|---:|---:|---:|---:|---:|---:|---:|
|Regular|8.38|15|.500|.688|8.40|16.34|100|
|Random extras|3.07|4|.048|.350|4.74|22.36|41|
|Small-world|4.38|7|.413|.631|6.70|19.10|49|
|Hierarchical|4.21|6|.416|.500|4.29|17.73|100|
|Modular|6.78|11|.418|.812|7.15|16.68|70|
|Frequency learned|3.38|5|.049|.349|7.24|18.42|41|
|Matched swaps|3.13|4|.049|.354|4.90|21.79|43|

All reachable, all delivered, weighted mean optimum 16.254 throughout by the ring triangle inequality. Removing the highest indegree vertex left the remaining ring connected. Hierarchy concentrated 8% of visits at its busiest vertex versus 2.2% regular. Learned edges shortened paths while retaining little clustering. The supplied geometry and backbone ensure progress. No general small-world formation law follows.

Exploratory controls on 512 more learned-graph pairs gave exact weighted solutions for A*, bidirectional Dijkstra, backward distance propagation and local cost plus ring distance. Median routing CPU respectively 14, 35, 64.5 and 24 µs including backward computation. Shuffled perceived weights gave 355 optimal outcomes. The ring heuristic is exact here. This is a favorable constraint case.

## B, C, G. Depth, capacity and further discovery

256 paired extensions of earlier paths. A single expansion solved zero, 16 expansions solved ten, resumed BFS solved all, and resetting the cursor solved zero. Adaptive stopping is supplied by goal detection. Ordinary BFS is the same recurrence. Unlimited single-call BFS executes those same expansions. At median it touched 36 stored vertices with frontier four and 32 ticks. Giving one earlier endpoint link reduced ticks to 16 and storage to 21.5, raised frontier to eight and raised expanded path length from nine to ten. A half-ring link took 44 ticks and 21 expanded edges. The random-labeled control uses a fixed antipode. The shortcut reduced work to find a route to a different nearby goal on this designed curriculum. Expansion uses an external shortest-path routine outside the timer. The comparison establishes search access only. Independent structural acquisition, higher-order algorithm discovery and causal recursive growth remain unresolved.

## D–F, H. Conductivity, abstraction and economics

A separate synthetic typed pipeline uses 4–32 stages, 8 or 64 choices, two scopes and 80 requests over new integers modulo 257. Exactly one guard per stage succeeds. Its role r executes (r+1)x+i+1 at stage i. After two verified occurrences of an adjacent pair, fit the exact affine composition by ordinary partial evaluation and verify all 257 inputs. Keep original roles. Change the first valid role in one scope at episode 48, explicitly invalidate chunks and exclusions, and preserve hints. All 20,480 trajectories of individual requests passed independent replay. Median over eight 64-choice, 32-stage streams below.

|Policy|Events|Failed probes|Affine executions|Total CPU ms|
|---|---:|---:|---:|---:|
|Scan|84376|81816|2560|8.68|
|Sparse winner|4637|2077|2560|4.89|
|Score sort|4654|2094|2560|18.72|
|Weighted sampling|16029|13469|2560|39.68|
|Persistent exclusion|6661|4101|2560|13.20|
|Compile pairs|9610|8202|1408|6.03|
|Winner plus sequence records|4637|2077|2560|5.84|
|Combined|3485|2077|1408|10.79|

Combined median events fell from 1040 on the initial query to 16 before mutation. Sparse dispatch reached 32. Combined inference cost 0.84 ms plus 0.29 ms replay and 9.67 ms maintenance. Sparse paid 4.05, 0.27 and 0.58 ms respectively. Extra compilation failed to repay by 80 requests against sparse. Exhaustive certification, overlapping unused pairs and per-request serialization matter. Replay still checks all original stages. The transformation is exact over new inputs but its algebra and recurrence threshold are supplied. This is compilation and chunking. Learned higher abstractions require stronger evidence.

Weighted sampling uses independent exponential clocks, so every role remains accessible. All complete searches recovered after the announced change. Cheap deterministic fallback sufficed. Early stopping on valid roles never tests a superior still-valid alternative here. Persistent exclusion helped attempts but required expensive snapshots. This qualifies the earlier economics under a different maintenance schedule.

## Answers and subtraction

1–3. Structure changes traversal effort. Learned links shortened paths, with no general small-world or decentralized navigation guarantee.
4–6. Bounded expansion supports longer chains with persistent memory. Activity concentration arose from explicit local dispatch and goal geometry. Familiar requests shortened via stored hints. Neither independent attention nor intuition was identified.
7–9. Repetition triggered externally defined compilation, with no optimized investment rule. Exact shortcuts generalized across values. Sampling preserved alternatives at high cost. Novel creative exploration remains untested.
10–11. Backward distance changed preferred transitions. Earlier paths helped nearby search under engineered overlap. No verified chain of self-improving discovery emerged.
12–14. Variable duration and reduced repeated search follow from state retention, stopping and sparse preference. BFS, dynamic programming, weighted sampling and specialization account for the observed effects. Use guarded transitions, a resumable queue, evidence-scoped exclusions, a preferred successor and an independent checker. Add compilation only after measuring repayment. No separate cognitive modes are justified here.

## Reproduce

Python 3.13 and NetworkX 3.6.1. From docs/f97b run navigation.py, controls.py, recurrence.py, flow.py and audit.py with python3. Raw JSONL files are regenerated. Capture flow stdout in peak.txt and audit stdout in results.txt. Navigation records are hops, expanded work, inspections, shortest flag and CPU ns. Controls give seed, endpoints, method, hops, cost, ns and optimality. Recurrence gives seed, trial, arm, ticks, frontier, stored, expanded, search ns, optimum and success. Flow rows give episode, context, input, output, events, probes, failures, affine calls, chunks, inference ns, checking ns, maintenance ns, total ns, wall ns, serialized bytes and roles. Timing includes instrumentation and serialization in flow. Setup of the shared teacher, test generation, external audits and graph construction are excluded. A traced combined run peaked at 367191 Python bytes including records. No physical energy measurement. Counts of events exclude internal sorting and list copies, so consult CPU alongside them.
