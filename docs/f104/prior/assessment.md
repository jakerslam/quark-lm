# Foundations 104 decision | Spatial computational substrate and emergent organization

**Recommendation: authorize a short Foundations 104 investigation before the next implementation cycle. Keep the existing executable graph authoritative. Defer a permanent coordinate system.** The highest-value question is whether learning where to put a concept can eliminate future investigative work. A reversible layout on the existing graph can answer that question. Adopt permanent spatial semantics only if a property actually requires them.

This is a pre-implementation review. The only new measurements are offline address-length calculations on existing Quark fixtures. No spatial runtime, learning algorithm or prototype has been built. Historical evidence below is from the [Cycle 103 research tree at b7747f7](https://github.com/jakerslam/quark-lm/tree/b7747f7/docs).

## 1. What changes mathematically?

Write an occupied address as (region, local coordinate). A local coordinate is a finite tuple of integers with trailing zeros ignored. Let c assign distinct addresses to concepts. Within one frame an outgoing record at u can store displacement δ = c(v) − c(u), an edge kind, and any required port, guard, evidence or preference. Resolution adds δ and checks that the resulting address names a live, valid destination. An unoccupied location is a miss. A dormant occupant may be unavailable even though the reference is well formed.

This is coherent. There are three separate propositions to test.

1. **An address can identify a concept.** A sparse dictionary suffices. Its empty mathematical cells cost no records, though real directories, page slack and retired entries still cost space.
2. **An address can predict useful computation.** This requires regularity between placement, workload and applicability. Measure it on future objectives.
3. **An address can certify a restriction.** This requires a sound rule connecting location to executable behavior, maintained under every relevant edit. An association alone cannot certify anything.

A useful invariance test follows. Relabel every occupied coordinate by any bijection, recompute the stored displacements, preserve the same edge order, and ignore address-dependent costs. If execution only follows explicit edges and reads the same payloads, every trace has an isomorphic trace after relabeling. This follows by induction on transitions. The choice of coordinates contributes no reasoning power in that model. An address becomes consequential when a rule reads its structure, when it changes the cost of access, or when it generates a relation that was previously explicit. Record which of these happened.

### Intrinsic properties and duties of the runtime

|Proposal|What follows directly|What still needs a rule or evidence|
|---|---|---|
|Sparse immutable coordinates|Stable references while the mapping persists|Allocation, fast resolution, retirement and snapshot consistency|
|Outgoing vectors|Source-local directed access|Range, typing, port order, guard validity and cross-region interpretation|
|Uniform primitives and composites|Common naming and dispatch|Evaluation semantics, dependencies, repeated arguments, side effects and termination|
|Proximity and regions|A chosen neighborhood or partition|Semantic relevance, learning the partition, correction and overlap|
|Conductivity|A stored preference|Updating it economically, deciding when to explore, and proving exclusions|
|Map|A possible representation of current obligations|Derivation from evidence and selective access to matching edges|
|Thread|A possible representation of suspended work|Scheduling, fair recovery, state equivalence, fuel and cancellation|
|Dead address|A retired name|Revoking dependent claims, reclaiming storage and actual forgetting|

An edge A→B means neither that B is executable now nor that A caused B. Keep ordered executable child links distinct from suggestions, proofs and reverse lookup views. The two inputs of a noncommutative operation must retain their order even when their geometric positions change. A composite that needs the same argument twice must retain multiplicity. The existing Cycle 100 ordered DAG already solves this part.

A destination does not need to expose incoming links. Given the displacement of the arrival, subtraction recovers the source in a shared frame. Without that record, vector addressing grants no reverse lookup. Access direction is separate from mathematical invertibility. Neither supplies the full preimage of a many-to-one computational function. A reverse dependency index can be private to maintenance, outside the investigative interface. Without one, invalidation may require a scan or lazy version checks.

## 2. Address economics, with a Quark-specific check

Ordinary adjacency lists and compressed sparse row storage already imply the source. A relative vector competes with **one destination reference**. For known source U and an invertible address coding, H(δ | U) = H(V | U). Gains come from making the destination distribution easy for a practical codec to exploit. Clustering, shared prefixes, local dictionaries and repeated patterns can help either layout.

For N occupied points, a dense local ID needs about log₂ N bits. A rectangular capacity of Q cells needs about log₂ Q fixed-width bits, with a sparsity penalty near log₂(Q/N). A directory can replace these with dense references at a lookup and maintenance cost. A signed displacement can require more bits than an endpoint. Variable-length encoding helps short deltas and complicates random access. Sorting adjacent destinations and coding the gaps **between destinations** is a stronger comparator than storing every offset from the source. Preserve semantic order with explicit ports if sorting would change execution.

### Offline audit of existing executable links

I reconstructed Cycle 100's dense fixtures with the published seeds and its original Graph.encode allocation order. I counted bytes that would be required for ordered child references only. No payloads or root references were counted. Values are median bytes per directed child reference across 24 fixtures at 10,000 roots and one stress fixture at 100,000 roots.

|Coding|10,000 roots|100,000 roots|
|---|---:|---:|
|Fixed packed destination, ideal bit budget|1.750|2.125|
|Absolute ID, unsigned variable length|1.757|1.995|
|One-dimensional backward gap, unsigned|1.800|2.755|
|Two signed components, row width 64|2.559|2.919|
|Width 64, signed column and unsigned backward row|2.336|2.877|
|Two signed components, row width 256|2.456|3.342|

The median fixture had 16,136 nodes and 32,256 references. The stress fixture had 108,271 nodes and 216,526 references. The one-dimensional backward gap lost to absolute variable-length IDs in all 24 fixtures. Only 3.83% of stress references went back eight IDs or fewer. Shared children can be cheap to name by a small absolute ID from many distant parents. A placement optimized for every parent faces incompatible demands.

[Raw address counts](address-audit.csv). Reproduce from [Cycle 100 experiment.py](https://github.com/jakerslam/quark-lm/blob/b7747f7/docs/c100/experiment.py) and seeds.json. For each seed call fixture(seed,10000,False), encode every returned program in order, and count each of the two links from every nonleaf before the edit. Repeat with the first seed at 100000. For source s and target t, count unsigned seven-bit groups for t and s−t, at least one byte each. Map ID i to (i mod width, floor(i/width)). Count each signed difference separately using zigzag then seven-bit groups. The mixed version exploits the DAG's older-child guarantee for the row. Fixed figures use the bit length of the largest ID divided by eight, without padding.

This tests several plausible encodings under existing allocation. It leaves open better learned placement, joint vector coding, repeated templates, and different locality in associative edges. It measures no navigation latency. A compact reference can still cause an expensive random memory access. Benchmark native packed layouts with identical payloads before making speed claims.

A useful break-even check is E × (absolute bytes − vector bytes) > extra directory, allocator, overflow, and fragmentation bytes for E edges. For example, a hypothetical 8-byte extra directory per node at mean outdegree two needs over four bytes saved per edge just to break even. A packed two-byte reference cannot fund it. Charge only the incremental directory cost over the alternative.

## 3. Permanent identity, changing meaning

Keep an immutable concept identity separate from physical layout and mutable beliefs. Even if a coordinate is the external name, a compact handle can resolve it to a movable page. Then movement costs a directory edit and physical compaction, while coordinate deltas continue to refer to the logical space. If the logical address itself changes, outgoing and incoming displacements may both need rewriting, along with indexes, certificates and saved thread references.

A tombstone can be implicit in a monotonically issued, never-reused namespace with a live directory. Historical references must still fail safely. Distinguish a retired root, a dormant preference and a refuted executable claim. Revoking a claim must invalidate proofs that used it. A dormant preference need not invalidate a valid child. Reclaim unreachable payloads after suspended readers and retained justifications release them. A warm cache hit must check its dependency version.

A permanent region can economically encode **one stable fact** such as an immutable input type when construction enforces it. This trades repeated tags for a prefix and an invariant. If the classification is learned, treat it as a preference until verified. A region can store a universal certificate once only if all residents satisfy it, admission checks preserve it, and the certificate's scope remains current. Spatial membership itself does not prove that a resident still qualifies.

Independent overlapping properties expose a limit. With k independent binary properties there can be 2^k distinct membership patterns. A single disjoint hierarchy either splits into combinations, spends bits in the address or uses cross-links and secondary postings. A sparse hierarchy stores only realized combinations but may still make queries cross many branches. A new classification can invalidate an old boundary. Prefer immutable addresses for provenance, mutable views for investigative relevance. Compare a frozen layout, an append-only layout and a periodically rebuilt view, charging drift and repair.

### Regional dimension growth

Trailing-zero equivalence gives a precise extension rule. Normalize trailing zeros before hashing or equality checks. A key (4,7,0) must resolve exactly as (4,7). The first new nonzero coordinate can extend a region without editing existing local records. If coordinate axes have no finite bound, the region never mathematically fills. With b positions per axis, d axes give b^d slots using about d log₂ b bits. Increasing one axis by a factor b or adding one b-valued axis has the same capacity gain. Hierarchical page IDs or variable-length scalar IDs give the same benefit.

A displacement between different regional frames is underspecified. An eastward step in one region need not have meaning in another. Supply a shared global basis, a frame transition or a target-region tag and local ID. The last is simplest. A relative edge cannot silently change its interpretation when either frame grows. Independently learned axes need aligned meanings before equal vectors can support analogy. Extra storage capacity alone supplies no new computational distinction.

**Decision:** defer adaptive dimensions. Test additional semantic axes only when a learned distinction predicts future restriction or reuse beyond a conventional posting with the same information.

## 4. Maps and threads are the strongest parts of the proposal

### Navigation, inspection and execution

Use four counters. Count edge records read, destination headers fetched, payloads opened and executable operations performed. One visit can require zero or many operations. Keeping small adjacency and guard records apart from large bodies permits cache-friendly navigation and delayed materialization. A graph can follow hundreds of references without opening the program bodies. This also works with a conventional packed adjacency array and a separate payload arena.

The economic question is how many bytes and expensive operations were actually avoided. If every guard requires a new payload evaluation, traversal merely moves the work into the header or index build. If the payload is a tiny primitive, an extra hash probe, branch or cache miss may cost more than execution. A navigation edge can skip interpretation of a body. Skipping a necessary dependency requires a valid cached result, substitution or proof. For effectful concepts the snapshot, effects and order matter.

### Can a map open the right doors economically?

Yes, under a precise condition. The question posed by the map must match an inexpensive access path over the outgoing relationships. At a vertex with d opaque guards and one successful guard at an arbitrary position, a deterministic algorithm guaranteeing discovery may need all d tests. Under a uniformly hidden winner without informative side data the expected count in a nonrepeating order is (d+1)/2. Certifying no winner requires checking all d in the worst case. Adding coordinates leaves this argument intact. Returning k distinct answers costs at least k output operations.

Use an ordinary composition of obligations as the map. A concrete example is a known input, an unknown middle computation and a known suffix g required to output y. Derive the acceptable set S = {z | g(z) = y}. A candidate middle must send the known input into S. An existing executable relationship can express the test. Computing the preimage may still cost a scan. A cached reverse view, symbolic restriction, or verified regional range can make the *family* inexpensive to address.

Suppose a region's entire output range on the current input is certified to lie in {0,2,4,6}. If S = {1,3}, skip that region without opening individual members. If S = {2,3}, membership identifies a possibility only. Admit one new resident capable of output 3 and the old regional exclusion is invalid. This example illustrates a proof obligation. Supplying that partition to the learner would spoil an autonomy test.

Formally, if R is a set of candidates, X the reachable inputs and B(R,X) a sound superset of every f(X) for f in R, then B(R,X) ∩ S = ∅ certifies exclusion. A proof for immediate operations does not automatically extend to every continuation. A region containing a program with a later escape edge needs a bound over the relevant paths or a verified invariant closed under those edges. Exact repeated constraints on the same unknown program must retain shared identity. Independent witnesses per observation can give a spurious joint match.

Represent the logical map as ordinary predicates, equality, conjunction, preimage and substitutions where already available. Store ephemeral bindings and unresolved obligations in the thread. Compile selective repeated tests into disposable indexes. The semantics can be compositional while discovering which index or predicate pays remains a learning problem. A closure that runs once per outgoing edge is still a scan. To show emergence, derive a useful map from earlier verified work without supplying its discriminating predicate, then remove that acquired fact while leaving the evaluator intact.

For a hub, start with the smallest applicable necessary posting or certified group, intersect remaining tests lazily, try a cheap preferred edge if eligible and leave a continuation for the rest. If only empirical information exists, restrict the first batch, not the feasible set. Historical success can propose an ordering. A failed full path seldom refutes every occurrence of its last edge. When scope changes, restore deferred alternatives and invalidate only exclusions that lost support. Count the work of computing the key and choosing the posting.

### Bounded investigation

A thread needs at least a location, bindings, unresolved map, continuation cursor, relevant evidence version and remaining budget. A persistent trail can share prefixes between alternatives. On backtracking restore branch-local assumptions. Traversal history supplies the route back, not an inverse to destructive computation. Delaying side effects until commitment simplifies recovery.

With eight active threads, the ninth candidate can remain as a cursor into an ordered successor set. Rotate fairly through deferred work, charging both queue storage and resumed computation. If memory forces eviction, keep a regeneration cursor or record lost completeness. Distinguish verified, inconsistent within scope, unresolved under budget, and unknown outside the scope. A bounded beam can miss a rare solution. Exhaustion of eight threads is never an impossibility proof. A finite search with fair scheduling and sufficient retained continuation information can remain complete given enough total work.

Merge investigations only when they have the same future obligations, bindings, relevant history and version, or one provably dominates the other. Equal coordinates alone are insufficient. Share pure subcomputations under the same semantic key. A visited flag per coordinate can silently destroy valid solutions. Track active slots, deferred bytes, visited states, duplicated expansions, queue latency, total CPU and span separately. A bounded frontier supplies an incentive only if learning can observe wasted work and alter a future decision. The cap itself teaches nothing.

A local resistance hint may estimate immediate cost divided by success probability for independent competing trials. Shared prerequisites, delayed rewards and conflicts need information about continuation cost. Keep one recent verified winner per useful key plus fair fallback as the control. Compare against sparse negative evidence with exact scope. If calculating a better distribution touches all neighbors, the apparent navigation gain may be consumed before travel starts.

## 5. Can this break the Cycle 103 barrier?

Cycle 103 indexed candidate syntax while the grid proposal addresses concepts. These are different spaces. At depth seven the warm solver used about 124.76 MB serialized and 530.95 modeled ms versus the bulk join's 0.239 MB and 10.53 ms. Replacing concept IDs with shorter references leaves the number of syntax positions unchanged. Making each possible program an unoccupied cell saves storage only until a query has to distinguish among those cells. A sparse list helps once survivors are rare. It cannot cheaply represent every broad arbitrary subset.

There is a stronger target: **one verified description that applies to many possible future paths without maintaining one entry per path**. A region could implement this as a quotient of behavior, a repeated transition template or a verified abstract transfer function. A conventional graph can carry the same quotient. The spatial hypothesis must explain what placement makes easier to *discover, maintain or apply*.

Two constraints on that possibility are especially important.

* **Packing and growth.** On an integer lattice of fixed dimension p with bounded step length r in maximum norm, at most (2rh+1)^p distinct points lie within h steps. A tree with b distinct children per vertex can have b^h distinct endpoints at depth h. If paths share few nodes, some combination of long edges, extra dimensions, indirect addressing or collisions is unavoidable. This is a limitation on uniformly local embedding. Arbitrary long vectors restore expressiveness and lose the promised uniform locality.
* **Commuting translations.** Two unguarded, location-independent displacements a and b have the same endpoint in either order. Executable operations generally do not commute. If a thread carries state, that state may distinguish the histories. If edges have source-dependent meanings, the common translation no longer supplies the law. Inferring equivalence from a geometric parallelogram alone is unsound. Translation symmetry is a useful hypothesis for repeated computation only after testing the relevant guards and outputs.

The earlier pair-orbit diagnostic illustrates the desired boundary. The structured family admitted a compact invariant and rejected 369 of 384 random objectives after two probes. One disruptive operation removed that exclusion. A geometric cluster will face the same problem. Test whether the system learns the *scope* of regularity and can preserve unaffected work when a boundary fails.

### Unexpected capabilities worth looking for

1. **Transfer of a neighborhood pattern.** Repeated typed offsets could propose missing links in a new region, including absent edges that a simple adjacency scan could never return. Check them against executable behavior. Compare with structural motif matching using the same evidence. A spatial benefit requires fewer proposals or cheaper validation, including alignment costs.
2. **Shared descriptions of translated transitions.** If a common offset and guard apply almost everywhere in a region, one rule plus sparse exceptions can replace many edges. This changes what is stored. An explicit vector at every source cannot deliver the full saving. Compare against graph grammars, a block dictionary and a parameterized ordinary composition.
3. **Local proof repair.** A mostly valid region may admit a small exception set. One violated premise could force only an exception update if the proof decomposes appropriately. Compare against dependency tracking on the same certificates. Invalidating the whole region after every change would squander the benefit.

These are predictions. No claim of emergent analogy, intuition, categorization, deliberation or creativity follows from their names. The strongest cumulative test would learn a restriction on one family, use it to derive a different condition more cheaply in a new family, then demonstrate the same effect on a third acquisition. Equalize candidate execution, preserve raw history and remove each learned relation separately. Reusing a short path or repeatedly applying one cache recurrence is insufficient.

## 6. Conventional comparators and theoretical anchors

These are precedents for specific mechanisms. None establishes the full hypothesis.

|Framework|Question to put to the spatial proposal|
|---|---|
|[Boldi and Vigna, WebGraph](https://webgraph.di.unimi.it/), packed adjacency, blocked CSR with update buffers, [FlatBuffers offsets](https://flatbuffers.dev/internals/)|Can vectors beat source-implicit lists, local IDs, gap coding and shared neighbor patterns once update and random-access costs are charged?|
|[Kleinberg, Navigation in a small world](https://doi.org/10.1038/35022643), greedy embeddings, [HNSW](https://arxiv.org/abs/1603.09320)|Can a local rule find a goal because metric and long-range links match the workload? Short paths alone do not supply directions. Approximate neighbors can propose, not certify.|
|[Guttman, R-trees](https://doi.org/10.1145/602259.602266), k-d trees, hierarchical pages and space-filling orders|Does the objective induce selective, low-overlap spatial ranges? A point address supplies neither range search nor efficient high-dimensional lookup by itself.|
|[RETE](https://doi.org/10.1016/0004-3702(82)90020-0), inverted indexes, relational joins, constraint propagation|Can a shared partial match beat the smallest indexed posting under both read-heavy and changing workloads?|
|[Cousot and Cousot, abstract interpretation](https://www.di.ens.fr/~cousot/COUSOTpapers/POPL77.shtml), simulation and bisimulation quotients, reduced ordered decision diagrams|What precisely can be inferred about every member of a region? Measure the cost of deriving and refining the partition, including poor variable order and worst-case growth.|
|Launchbury, *A Natural Semantics for Lazy Evaluation* (1993), call-by-need, tabling and dataflow|Can a deferred computation reuse a verified value safely under the same bindings? Count retained thunks, joins and repeated forced evaluations.|
|[Willsey et al., egg](https://arxiv.org/abs/2004.03082), graph rewriting and congruence closure|Can a shared representation or verified rewrite eliminate many expressions at once? Equality requires justification. Saturation and extraction also cost work.|
|Korf, iterative deepening (1985), Russell, memory-bounded search (1992), beam search and work stealing|Does a bounded thread policy improve total work or just latency? Compare against a single resumable cursor and an equally budgeted conventional scheduler.|
|[Quark Cycle 99](https://github.com/jakerslam/quark-lm/tree/b7747f7/docs/c99), [100](https://github.com/jakerslam/quark-lm/tree/b7747f7/docs/c100) and [103](https://github.com/jakerslam/quark-lm/tree/b7747f7/docs/c103)|Can a learned layout outperform the same implicit postings, executable DAG, learned partition and pooled half-program join?|

Cycle 100's dense fixture already reduced median proposals from 2,165.5 to 29 using joint requirements, while inspecting 1,271 postings or tests. That was supplied selectivity. It is a strong implementation baseline and a weak demonstration of independent discovery. I independently recalculated the depth-seven Cycle 103 price and serialized size from its 12 archived streams per arm. These are checks of historical records, not timing predictions for the new design.

## 7. Minimum experiment worth doing

**Foundations 104 should be a decision experiment with a stopping rule.** Keep Cycle 104's compact-invariant question as the workload. Do not start a second architecture. No new primitive, regional dimensions, permanent migration, parallel engine or special analogy mechanism is needed to start.

### Hypotheses and controls

Use one authoritative ordered graph, one terminal verifier, identical payloads and a single resumable cursor initially. Acquire the same executable library in all arms. Provide only primitive semantics, training experience and goal observations. Withhold the target program, useful partition, coordinates, regional descriptors, proof boundaries and future request distribution.

1. **Encoding control.** Replay identical logical edges and investigations under packed scalar IDs, blocked/delta adjacency and coordinate offsets. Make edge order and verification identical. Separately measure logical relabeling and physical memory layout. Freeze addresses in an online arm. Allow the conventional arm the same allocation information and compaction budget.
2. **Organization control.** From prior verified traces only, try one simple online allocator such as placing a new item near frequently co-used predecessors. Give the identical co-use graph to a nonspatial clustering or posting index. Compare random placement, learned placement and a shuffled-coordinate intervention that preserves all logical edges and the evidence. Compare with learned region IDs stripped of distance. If region IDs tie, geometry has contributed no additional signal.
3. **Restriction control.** Use ordinary executable composition and finite verification to test candidate region bounds. Supply identical certificate derivation and reuse privileges to a conventional partition refiner. At a held-out goal, record complete candidate families omitted *before* enumeration, bound construction cost and time to the first new verified restriction. Remove the relevant certificate while preserving placement and executable capability. Then retain the certificate while erasing geometry. If the latter retains the benefit, keep the certificate.
4. **Scheduling control only if warranted.** Repeat promising conditions with 1, 2 and 8 interleaved cursors, a rare correct ninth branch, matched total expansions and a conventional resumable queue. Separate fewer expansions from concurrent wall-time gains. Add exploration only if stale preferences cause recoverable failure.

For geometry-based certificates, shuffling may invalidate the certificate. Rebuild and recharge any dependent views before trusting them. A semantic certificate attached to the original member set can be preserved by carrying the set explicitly. This is the correct nonspatial control.

Use hidden, relabeled structured transformations as a positive control. Include a new operation that breaks an old invariant, overlapping families, a shifted objective distribution, an adversarial high-degree hub, unstructured maps and an unseen goal requiring an unusual branch. Interleave older and newer tasks. Hold out entire transformations and objective families, not just new examples with the same route. On small instances exhaustively replay every excluded family and every survivor. At larger scales require a sound proof or treat a candidate as deferred. Provide all arms the same access to counterexamples, probes and revisions.

### Lifecycle ledger

Over a fixed horizon charge build and acquisition once, then sum allocation and address resolution, index construction and edits, map derivation and invalidation, edge and header reads, scheduling and deferred work, payload fetches, execution, verification, external observations, rejected proposals, recovery, retirement, compaction and final persistence. Time each phase exclusively. Report CPU and wall separately. A modeled price can add specified external charges to CPU, without adding internal operations already paid for as if they were another invoice. Publish sensitivity to query prices and churn. Report peak working memory, steady resident bytes, allocated slack, tombstones, edge lengths, overflow references, page misses and bytes rewritten per edit. Keep computation and storage in their own units unless an explicit conversion is justified.

For constant conditions with incremental setup B and net savings s per request after maintenance, break-even is ceil(B/s) when B is positive and s > 0. Otherwise report any actual crossing from cumulative paired traces. Track whether gains survive the next shift. An allocation policy that needs future knowledge is an oracle ceiling, never a deployable comparator.

### Proposed decision gates, before preregistration

* **Safety:** no false exclusion or unsupported certainty. Incomplete work remains resumable or explicitly unresolved. Any counterexample invalidates the relevant soundness claim.
* **Storage:** consider a new codec if it saves at least 15% of total resident graph bytes against the best compressed comparator with no more than a 5% increase in tail latency or update cost. A storage win warrants a codec, not a cognitive claim.
* **Organization:** require at least 20% lower matched lifecycle price on unfamiliar objectives versus the strongest equal-information comparator, with a positive lower paired 95% confidence bound across independent histories. Require the placement effect to disappear or materially weaken when geometric information is removed. Test the shifted workload separately.
* **Acquisition:** require fewer paid investigations or less derivation work on a genuinely new restriction after equalizing execution. Record a history-preserving ablation. A positive first transition justifies a later three-generation test. It does not establish cumulative intelligence.

These are suggested engineering decisions, not existing Quark requirements or a locked experiment. If geometry fails but a learned partition succeeds, retain the partition as a derived graph view and proceed directly with compact invariant research. If only a codec wins, take the storage improvement separately. If none wins, stop spatial work.

## Bottom line

The smallest defensible architecture is an executable graph with stable identities, scoped evidence, disposable access paths and resumable investigations. The spatial proposal earns a place in that architecture if learning a layout unexpectedly makes **new valid restrictions easier to discover**. The cleanest evidence would be a verified rule shared by a region that the same learner struggles to find after the coordinates are removed. Until then, keeping geometry reversible is the most informative way to test it.
