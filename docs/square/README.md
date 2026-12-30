# Square One | What was actually scaling?

**Outcome D.** Native Genesis has a composition limit even with perfect selection. Once a small feedback loop supplies composition, repeated consideration of inactive rules dominates cost. A conventional derived index almost closes that gap on this static distribution. These results support useful symbolic computation within a limited fragment. They establish neither autonomous general reasoning nor a distinctive advantage for the ontology.

This branch starts at [acd98ad5](https://github.com/jakerslam/quark-lm/tree/acd98ad5), separate from the earlier Cycle 91 acquisition experiment. Only this directory changes. [Freeze](protocol.md) e5aa2fc, generator lock 14d4ce6, [seeds](seeds.json) drawn afterward. Five randomized permutations, two contexts, five depths, five sizes and six arms yielded 1,500 timed observations. Same investigator designed generator and checker. The original six tests passed before freezing. No neural training or historical tournament score is claimed here.

## A. Did the original primitives support useful computation?

Yes for explicit property logic, set queries and applying individual implications. No evidence that registry nodes alone execute arbitrary operations.

* [Primitive inventory](../../concept/ontology/primitive_tree.py) and [schema](../../concept/ontology/schema.py). Default tier 64 actually registers 54 immutable-ID descriptors with names, semantic classes, hierarchical addresses and definitions. A concept is a mutable identified record with positive and negative property sets, attributes, exceptions and metadata. Relationships are directed typed records with epistemic fields. Address migration preserves identity. A descriptor named AND, NOT or transitive does not implement that operation.
* [Registry](../../concept/ontology/registry.py) builds six concepts, six rules and four edges. A rule tests all required identifiers against one subject plus context and blocks on present forbidden or exceptional properties. It emits premise IDs, subject, rule ID, conclusion, confidence, exact flag and registry version. This is a local justification, not a recursive proof graph. Mutating via registry APIs clears cached derivations. The primary harness clears caches on each request and on changing rule views.
* [Resolution](../../concept/representations/resolution.py) can follow neighbor records to collect descriptions. It derives against the subject and context. It does not join variables across neighboring entities. [Binding](../../concept/representations/binding.py) uses approximate circular vector binding and neural slots. [Embeddings](../../concept/representations/primitives.py) can add hierarchical ancestors. Neither changes exact rule application.
* [Objects](../../concept/environments/objects.py), [scenes](../../concept/environments/logic_spatial.py), [models](../../concept/architecture/concept_model.py) and [tournament](../../concept/evaluation/tournament.py) separate synthetic data, trainable classifiers and a symbolic comparator. The comparator explicitly maps five query types to consequence IDs and uses supplied rules. The [six tests](../../concept/tests/test_concept.py) exercise address migration, signed truth, sets, resolution/cache invalidation, binding/geometry/topology, dataset isolation and gradients. They do not prove systematic variable binding, learned rule invention or arbitrary-depth planning.
* Later changes were substantive. [Genesis III](https://github.com/jakerslam/quark-lm/blob/20aeaf4/concept/architecture/rule_slots.py) introduced differentiable clause banks. [III.1](https://github.com/jakerslam/quark-lm/blob/bcd1fa3/concept/architecture/rule_slots.py) exposes thresholded DNF extraction. [Nano](https://github.com/jakerslam/quark-lm/blob/bc71b69/concept/architecture/nano.py) carries executable persistent rules. [Cycle 5](https://github.com/jakerslam/quark-lm/blob/af85c43/concept/architecture/indexed_engine.py) has predicate postings and event-driven chaining. We exercised the [later production implementation](https://github.com/jakerslam/quark-lm/blob/10ba197/concept/architecture/indexed_engine.py) separately. Do not project the Genesis depth failure onto that engine.

## B. Composition or hardcoded algorithms?

[Supplemental checks](basics.txt) compared all 2,916 ordered primitive pairs against flat dictionary intersection, union and exclusion. All agreed. Exhaustive minimal descriptions isolated all six records, five with one property and wooden block with two. These are [dedicated set algorithms](../../concept/operators/sets.py). Difference removes observed positives, so membership in the remainder does not prove explicit negative truth. [Reachability](../../concept/operators/logic.py) directly runs BFS on caller-supplied ordered pairs. Typed filtering removed one contradictory-type edge, two REQUIRES edges supported directed reachability, and reversal failed. [Geometry](../../concept/operators/geometry_topo.py) implements volume, distance, fit and graph algorithms directly. None count as rule invention.

Positive multi-rule inference required an explicit addition in the harness. After one call, pass exact conclusions back as context until the goal appears or nothing changes. This reuses the original evaluator without changing its source. The loop supplies a general computation that Genesis lacks. Native resolution never adds its derived facts back into the active premise set. The generated knowledge consists of supplied conjunctions with random role assignment and earlier prerequisites, including shared prerequisites. No solver receives target-specific branches. Generalization covers unfamiliar combinations within one propositional family. The distribution intentionally provides necessary chains. No independent demonstrations of acquisition or broad domain transfer.

**Integrity boundary.** Open-world lookup returned disputed, false and unknown distinctly. A separate probe derived an exact conclusion already marked false from a disputed premise with an unknown forbidden property. The exact flag tracks rule status. It cannot certify global consistency. The primary loop excludes inexact facts and uses monotone positive rules only. Never infer negation from a missing proof. An arbitrary cross-entity rule such as combining two differently typed edges through a shared variable cannot be written as a Genesis required-primitive tuple. A supplied graph program can answer special cases. Typed relations alone do not provide general relational composition.

## C. Does perfect selection preserve computation?

Both native arms solved 25/125 positive cases, all at depth one. Neither solved any of the 100 multi-step positives. Both feedback arms, ordered Genesis execution and conventional planned execution each solved 125/125. All six arms correctly withheld the conclusion on 125/125 missing-context queries each. The independent full-library flat worklist checked target membership. Each emitted step was checked against the original rule, exact status, prior-round premise availability and consequent. No same-round circular proof. The oracle receives shuffled necessary IDs, no facts or firing order. Its membership exposes the relevant subgraph by design. The plan receives ordered rules only. Both charge fetching those IDs, excluding discovering oracle membership or order.

## D. What changes with autonomous selection?

Median positive CPU in ms at depth 16. The first size must hold 16 required rules. Full means Genesis has no prefilter. All detection and antecedent testing occur inside its scan. The conventional planned control uses flat set containment. Later columns are exploratory.

|Records|Full feedback|Oracle feedback|Plan Genesis|Direct plan|Later agenda|Grouped index + feedback|
|---:|---:|---:|---:|---:|---:|---:|
|16|0.218|0.227|0.046|0.005|0.020|0.234|
|100|0.725|0.219|0.042|0.005|0.038|0.233|
|1,000|4.597|0.213|0.040|0.006|0.165|0.232|
|10,000|44.357|0.214|0.041|0.006|1.427|0.257|
|100,000|544.276|0.228|0.049|0.012|26.134|0.251|

At 100,000 records and depths 1/2/4/8/16 full feedback took 32.206, 66.634, 131.150, 268.778 and 544.276 ms respectively. See [raw curves](results.txt). At depth 16 the paired full growth range was 2,264–2,592×. Oracle stayed near 1×. Primary activation included all 16 useful records with zero missed and 99,984 unnecessary for this goal, versus 16 and zero irrelevant under oracle. Total checks were 1,600,000 vs 256 vs 16 planned. Median wall 544.296 ms vs 0.228 ms. One separate traced allocation probe found 1,970,502 vs 26,667 vs 5,171 incremental peak bytes, excluding resident library. Full rule setup median 225.755 ms common to arms. Reference worklist including construction 29.272 ms. Oracle view preparation median 5 µs. Native evaluation fuses selection and execution so subtracting times estimates the cost of exposing irrelevant work, not pure lookup latency.

Actual concept scaling was separate. At 100,000 records one triple property match competed with partial matches. Genesis intersection took 25.294 ms, flat postings 1.777 ms plus 51.609 ms build. Identical singleton. This is an exploratory property query, not a second inference benchmark.

## E. What limits the system?

* H1–2 supported narrowly for fixed operators and loop-assisted positive composition. Native autonomous multi-hop rule generality failed. Hierarchy and address removal left positive traces unchanged in the supplemental probe. Dropping rules removed all five positive depths. Context withdrawal removed all primary targets. Direct flat execution needed no concept identity beyond a fixed subject. Typed filtering matters for edge choice. Neural representations and HRR were absent throughout, so no learned or symbolic binding ablation benefit is claimed.
* H3 supported for the feedback layer at every depth by the frozen ratios. H4 supported for native inference. After feedback, oracle composition took 4.65× planned Genesis at depth 16, below the 10× cost criterion. H5 best describes both layers together. The large-library cost arises mainly from repeated checks, not costly primitive arithmetic. The negative signed probe and missing variable joins are separate limitations.
* Records are not behaviorally distinct capabilities. Only 54 IDs, a single subject, engineered unreachable prerequisites, similar heads, partial matches, inactive probabilistic rules and active side chains. In particular, all positive tasks have only two starting facts. One timing per instance and noisy microsecond controls limit generalization. No million-record extrapolation.

## F. Smallest change

Reuse the existing agenda for positive closure. For the tested static fragment, derive a lookup keyed by conclusion and the subset of its premises with no exact producer. Such premises must be present initially. Traverse backwards over compatible entries, retain all source IDs, and run the unchanged evaluator on representatives of identical positive implications. No oracle IDs. Rebuild on mutation. This grouping is unsafe for unconstrained provenance, exceptions or changing support. Subset enumeration can be exponential in the number of initial inputs.

At 100,000 rules, reverse lookup alone took 201.937 ms including feedback. Checking impossible prerequisites after retrieval took 10.686 ms and examined 39,309 records in the first seed. A single required-input posting took 95.433 ms including feedback. Grouping before retrieval used 0.021 ms selection plus 0.230 ms reasoning with 16 active rules, plus 53.737 ms initial build. Later agenda setup including conversion cost 175.363 ms. These are warm-query comparisons. No claim of free indexing or learned relevance. The next discriminating test should vary how many alternative producers remain genuinely viable and charge index repair. Do not add another acquisition controller on this evidence.

## Reproduce

From the branch root with Python 3.13, torch and pytest, use a disposable copy for regenerated timing artifacts. The later control needs git object 10ba197. All raw timing fields are ns. Curves in results.txt are CPU µs followed by paired growth factors. Full raw records include round-level rule IDs and derivations. Follow-ups use the same seeds after the primary gate and are exploratory.

```
export PYTHONPATH=.
python3 -m pytest concept/tests -q
python3 docs/square/run.py
python3 docs/square/report.py
python3 docs/square/basics.py
python3 docs/square/follow.py
bash docs/square/later.sh
python3 docs/square/grouped.py
```
