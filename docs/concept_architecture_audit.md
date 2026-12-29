# Concept architecture audit

Baseline 47edc5d. Scope is the Concept package alone. This review combines a package import inventory, source inspection, targeted counterexamples, regression tests and CPU measurements. It does not evaluate trained model accuracy. The proposed changes live in a separate worktree.

## Main finding

Concept has several working ways to represent or discover knowledge. It lacks a common way to decide when that knowledge is reliable enough to reuse. A counterexample to a universal rule, a missing observation, a low neural score and an exhausted search currently have incompatible interpretations across components. Reusing an unreliable result can multiply that error across later generations.

The highest-value change is to share **evidence and dependency tracking** across the existing solvers. Keep their execution models specialized. Start with a single vertical test from discovery to a verified answer, restoration and selective retraction.

## Where information flows

| Layer | Existing implementation | Consequence |
|---|---|---|
| Ontology and semantics | ConceptRegistry, ConceptualSetEngine and SemanticResolver use primitive IDs, rules and typed edges. | The registry invalidates its local cache on version changes. A downstream acquired token has no general link to this version. |
| Perception and language | relational_engine.select_object explicitly marks ties. semantic_codec_v2 translates rules through PersistentRule and renders TruthStatus. | These are useful precedents for ambiguity and explicit negatives. The scalar world query originally picked the first target. |
| Learned representations | UnifiedQuarkConceptModel exposes separate binding, rules and propagation calls. IntegratedQuarkConcept combines edge scoring and a learned pair classifier. | The former's docstring includes a resolver that is never instantiated. Its halt_head is counted but unused. The latter's scene score is not a symbolic proof. |
| Connectivity | ContextualSparseGraph scores all edges, masks gates, then vectorizes over live edges. GenuineSparseGraph gathers selected pairs. | A top-k counter on the first path measures routing choices, not actual transforms. Hook the operators before claiming savings. |
| Rules and deduction | IndexedRuleEngine, WatchedRuleEngine and registry derivation use different premises, exception handling and budget semantics. | Compare full-scan and indexed results on their common monotone subset. Specify explicit negation separately from absence before compiling exceptions. |
| Search and acquisition | ContinuousLearner works on grids, AutonomousReasoner on numbers, ConsolidatingLearner on numeric and Boolean expressions. UnifiedScheduler uses domain-specific evaluators. | ExprNode is a useful common syntax. Numeric, graph, Boolean and grid operations still require distinct validation. |
| Memory and persistence | SQLiteKnowledgeStore stores sourced rows, CognitiveTokenLibrary stores procedures, RecursiveLibrary stores sources and executable dependencies. World packages serialize another view. | A package load and a validated replay are different guarantees. State and derived indexes can drift after replacement or retraction. |
| Relational discovery | post58_relations uses a local closed-world evaluator and inline substitution. | It has no durable parent call after expansion. Removing a library before discovery demonstrates search dependence, not revocation of a stored descendant. |
| Evaluation | The benchmark layer imports across all these systems. The architecture package imports ontology, representations and connectivity, while world imports quantitative and tokens. | The benchmark can glue these paths together without a reusable end-to-end learner. Static import edges alone cannot establish runtime integration. |

## Tested changes in the proposed patch

| Priority | Failure or cost | Change and scope |
|---|---|---|
| High | A deleted token left a hole. The next synthesized ID overwrote a surviving procedure. | Both grid promotion paths now pick an unused ID. This protects live entries. A durable generation ID remains necessary to prevent reuse of historical IDs. |
| High | Empty held evidence could credit a numeric solution before storage rejected it, or silently count as success with promotion disabled. | AutonomousReasoner.experience rejects missing evidence before mutating state. Use solve for unverified exploration. |
| High | Quantitative query returned the first success despite enabled contradiction detection. Strict checks dropped prerequisite rules. Changing an output left the old index populated. | Evaluate equal-cost alternatives, restrict only the root in strict mode, and maintain the output index on replacement. Strict checks cover root cost tiers, not every possible subproof. |
| High | A scalar relation with two targets depended on insertion order. | Return unknown with an ambiguity reason for that input. Explicit aggregation still works. Single-valued applications relying on first insertion must disambiguate. |
| High | A graph example changed output when batched with an example that converged earlier. | Freeze each example's states and gates independently. The public hop count is the batch maximum. Finished rows still consume compute. Training skips the unused convergence reduction. |
| Medium | Identical comma-joined context keys collided and callers could mutate cached lists. Composite identity ignored UID and ordering mode. | Use immutable context keys and cache snapshots, isolate returned lists, and distinguish ordered and named composites. |
| Medium | A replaced macro could be deleted by a former parent. Empty-premise rules never fired in indexed deduction. | Detach obsolete dependencies and seed the agenda once for rules without positive premises. Sort initial facts for reproducibility. |
| Performance | Dependency removal repeatedly scanned the remaining library. Relational joins used a Cartesian product and repeated subtree work. | Use a temporary reverse index for deep cascades and a queue. Index the right side of each join and share subexpressions within each immutable graph and mining call. |

## Measurements and limitations

At 4,000 stored tokens, median invalidation across six alternating trials fell from 267.37 to 2.69 ms for a chain and from 19.80 to 0.24 ms for a fan-out. A single removal took 0.196 versus 0.204 ms. Measurements include reverse-index construction and exclude fixture generation. Each case checks removal order and surviving IDs. The chain is synthetic. No end-to-end learning speedup is inferred.

The five-seed relational replay compared all serialized results against the checked-in post58_relations.json, including controls and rejection counts. Four alternating CPU runs per version took a median 7.31 seconds at baseline and 1.19 seconds with the changes. The suite was running concurrently for part of the comparison, so these are indicative timings. The optimized evaluator exchanges memory for speed. Scope caches to an immutable search and measure peak memory before larger runs. Exact reproduction retains the historical pilot's known negative-inference flaw. Refuting transitivity or symmetry does not refute an unseen pair. Keep that pilot out of open-world inference.

## Next changes in order

1. **Prove safe reuse across layers.** Persist a learned property with stable identity, version, domain and role types, evidence IDs, positive and negative observations, validation scope, and parent versions. Store both the executable expression and the derivation. A parent that merely suggested a candidate is different from a parent required for its proof. On withdrawal, invalidate dependent proofs and attempt independent verification before removing the result.
2. **Make missing information explicit.** Reuse TruthStatus for assertions, with a separate execution outcome for ambiguity, unsupported input and exhausted budgets. Keep exact values typed with units. World contradiction comparison still stringifies values. Registry derivation can consume a disputed positive primitive. ContinuousLearner's color validation can skip an example when no changed color is available. Test these before automatic cross-domain promotion.
3. **Separate retrieval from verification.** Let neural scores and prior success nominate a bounded set of reusable expressions. Check every candidate with the existing domain evaluator. Compare against equally funded primitive and unfiltered libraries. Use held-out families, independent seeds and shuffled presentation order. Meter source discovery, retrieval, validation, saving and restoration together.
4. **Measure actual sparse work.** Count transformed example-edge pairs, index construction, memory and synchronization. Compare the contextual and selected-only paths on identical weights, gates and inputs before changing the training backend. The current straight-through formula in contextual_graph gives selected gates an extra gradient contribution. Establish the intended estimator before changing it.

A decisive acceptance test starts with a learned relation, discovers a second property, saves and restores it, uses it in a world query, then withdraws a premise. Dependent answers should lose support, independently verified answers should survive, and unrelated answers must stay unchanged. Run the same test with incomplete graphs and contradictory evidence.

## Reproduction

The full run passed 131 tests, including 13 new audit cases, and three subtests. One third-party pytest plugin issued a deprecation warning. From the audit worktree with CPU PyTorch and pytest installed, run the following commands.

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q concept/tests
python -m concept.benchmarks.architecture_audit
python -m concept.benchmarks.post58_relations
```
