# Astra • Pre-Cycle 58 investigation

Review of [quark-lm at dfc5a06](https://github.com/jakerslam/quark-lm/tree/dfc5a06). Source paths below are relative to that revision. No repository edits, production integration, training or Cycle 58 runs. The accompanying script contains retrospective diagnostics on known cases. I designed the Boolean ordering after seeing the benchmark. It is an explanatory control, not an independent acceptance result.

## Decision

Reject a single missing relational faculty as the explanation for the current failures. Concept already manipulates some relations as knowledge. What is uneven is **which roles, evidence and permitted inferences remain available when a relationship moves between acquisition, storage and solving**. Several serious limitations arise even while those data remain unchanged.

Keep validated executable expressions and sourced statements authoritative. Test a temporary view of a partially bound relationship over those existing records. Compare against better enumeration and an identical index with no new semantics. Require a separate win in learning before calling an access improvement intellectual growth.

## 1 · What counts as a relationship?

A relationship is a constraint on assignments to distinguishable roles, scoped by conditions and supported by evidence. It can admit zero, one or many bindings. For Concept to treat the relationship itself as knowledge, it must also be possible to reference the assertion or rule, inspect its scope, query an unfilled role, and use its identity as an argument to another verified statement or procedure.

Keep three matters separate. A statement can be true. A particular inference from it can be licensed. An index can suggest inspecting it. None guarantees the others. A connection between two items is evidence of adjacency only until its interpretation is established.

### Source audit

| Source | What is explicit | Remaining qualification |
|---|---|---|
| concept/ontology/schema.py, registry.py | Primitive IDs, parents, attributes, negative facts, exceptions, truth status, typed RelationshipEdge with provenance, Rule and DerivedFact. The curated registry connects elasticity to rebound capability. | Edges lack their own stable assertion ID. neighbors filters an outgoing list. derive_for_concept checks a fixed active set once. Rule.consequence_relation exists in the schema but the derivation path emits consequence_primitive. Forbidden-primitives absence checks differ from explicit negative evidence. |
| concept/knowledge/sqlite_store.py | SourcedFact has an ID, subject, predicate, value, condition and source. | An addressable statement is available here, but subject lookup does not make the statement a callable rule or prove predicate semantics. |
| concept/world/knowledge_engine.py | add_relation stores one-to-many predicate links. PrincipleSpec declares required roles, units, applicability, output, epistemic status and executable body. query recursively resolves inputs through output-indexed principles. teach_relationship can synthesize a mapping. | The caller supplies domain, role names, units, output meaning and conditions. Ordinary rel_via uses the first related object. Aggregation has a separate entry point. Predicate strings do not themselves supply inverse or transitive rules. |
| concept/tokens/cognitive_token_lib.py, recursive_library.py, hierarchical.py | Tokens have identities, parameters, executable bodies, dependency IDs, provenance and validation counts. Subexpressions can be indexed and linked. Dependency invalidation is explicit. | Registration alone does not entail verification. A computational dependency says what was executed, not what caused a real event. Hierarchical keys use expression spelling. Avoid conflating independent semantic identities with one computation. |
| concept/tokens/structural_matching.py, abstraction.py, higher_order.py | Ordered role bijections, repeated variables, anti-unification, exact parameter fitting, callable parameters and recursive abstraction over distinct source programs make some relationships between relationships executable. | align accepts supplied operator correspondences. discover_recursive_abstractions restricts its source search to numeric expressions. A generalized pattern of CALLs cannot automatically certify properties of arbitrary grounded predicates. |
| concept/tokens/req_solver.py, property_index.py, procedures.py | Shared control for partial requirements, distinct unconstrained/nonzero states, exact symbolic descriptors versus fitted hypotheses, guarded executable goal transformations. | Existing symbolic descriptors cover limited mathematics. Empirical guards and numerical simplification heuristics do not confer semantic authority. |
| concept/operators/logic.py, connectivity/edges.py, sparse_exec.py | Open-world property checks, directed reachability, typed adjacency and sparse activation exist. | multi_hop_reachable accepts untyped pairs. It returns true for a path regardless of the original predicates. Reachability does not entail implication. Weighted activation is not independent proof. |
| concept/perception/relational_engine.py, architecture/rule_slots.py | Spatial reference roles and transformations, and separately trainable logical clauses, already exist. | Specialized operator vocabularies and supervised query slots constrain what is learned. Neither establishes general autonomous semantic alignment. |
| concept/world/causal_world.py, knowledge_engine.py, benchmarks/post53_initiative.py | Physical models, input overrides, recomputation, and experimental disagreement planning exist in different paths. | Counterfactual predictions depend on stipulated models. I found no general automatic conversion from association into intervention-supported causal knowledge in these paths. |

**Answer to the central audit question.** Yes for a subset. A numeric token can be discovered, referenced, compared, retrieved, composed and generalized over its operation arguments. A supplied predicate can be retrieved and used to bind an input. I found no demonstrated end-to-end route that learns an unfamiliar grounded relation, discovers its permitted transformations, persists those as scoped claims about that relation, then uses them for independently verified cross-domain learning. That narrower gap is worth testing.

## 2 · Attempts to falsify the hypothesis

### Boolean acquisition and a correction to Cycle 57

I replayed the five frozen Boolean batches. Validation remained seven examples after fourteen demonstrations. Independent checking used all 32 Boolean assignments, including the eleven audit points. For the alternative source prefix I used the existing AND/OR grammar, enumerating distinct unordered input pairs and triples, avoiding repeated operands and symmetric duplicates. This uses researcher knowledge of Boolean identities. Neither the downstream workflow nor the 96 candidate and 4,500 operation caps changed.

| Diagnostic | Historical | Alternative prefix |
|---|---:|---:|
| Different functions in first 96 proposals | 37 | 96 |
| Source targets present in that prefix /80 | 19 | 76 |
| Promoted /80 | 18 | 58 |
| Exact first answers on all assignments /80 | 16 | 55 |
| Source search interpreter operations | 19,667 | 15,525 |
| Targets expressible as one stored term or one binary join /60 | 2 | 40 |
| Reachable targets missed by actual solve | 1 | 34 |
| Correct function in first eight requirement hits /60 | 0 | 2 |
| Final independently correct /60 | 2 | 7 |

The original 555-candidate grammar contains all 80 source functions. That is a retrospective capacity bound only. No extra evaluations were given to either 96-slot solver. Source exact successes by seed rose from 5/2/2/3/4 to 11/11/11/11/11. The alternative is a prefix diagnostic for this particular grammar, not a proposed production algorithm.

**Correction.** Equal historical oracle and solver totals of two concealed only one overlapping success. The oracle excluded foundational fallback. It is incorrect to infer that the solver reached both available targets. The new overlap was six of forty. Just 18 of those forty had a unique correct behavior among the stored pool consistent with fourteen demonstrations. Twenty-two had competing compatible functions. This ambiguity and search loss overlap. They should not be added together.

A specific mechanism deserves investigation. In concept/benchmarks/cycle57_relevance.py, hits deduplicates by required values. Three Boolean probes admit only eight possible vectors. The same vector can arise through several distinct parent paths. Visiting a requirement once is sound for sharing its computation. Retaining only one continuation can lose solutions. For example, AND(h,x) and OR(h,x) coincide on rows where h=x and differ on the other rows. The probe found weak hit coverage, but has not isolated deduplication from the eight-hit ceiling, stopping on first fit or collisions. Preserve these competing explanations.

### Relationship-conditioned retrieval

For one hub I inserted one CONTAINS edge and N unrelated RELATED_TO edges. In 50 timed warm lookups after one warmup, all three paths returned the correct single object after filtering. The conceptual baseline exposed N+1 neighbors before filtering. The predicate-filtered registry and world lookup each exposed one. No hidden label inference was involved.

| N | Concept then filter | Registry predicate | World keyed lookup | World build |
|---:|---:|---:|---:|---:|
|10|0.625 µs|0.500 µs|0.167 µs|0.009 ms|
|1,000|35.3 µs|21.8 µs|0.167 µs|2.69 ms|
|10,000|330 µs|205 µs|0.167 µs|230 ms|

These are microbenchmarks of different storage paths, not matched whole-engine benchmarks. At 10,000 the registry took about 3.06 ms to build. World add_relation checks membership in a list, making high fan-out insertion expensive. The keyed path could avoid 10,000 downstream candidate instantiations **if** the caller otherwise constructs one per neighbor. This probe measured exposed records, not program construction or multi-hop inference. The last two lookup paths agree because the predicate was supplied. A correct result demonstrates addressability, not discovery.

A more important counterexample was reproducible. Two entities with exactly the same related targets in reversed insertion order returned different statuses from the same qualitative principle, inapplicable versus derived. get_relations returned both. Ordinary rel_via selected the first. An unresolved role must distinguish one designated participant, any witness, all participants and an aggregate. Inferring which was intended from insertion order is unsound. If cardinality or scope is unknown, preserve alternatives or abstain.

### Logic and causality

With opaque predicates v, w and z, I supplied v implies w and w implies z. The registry produced w in one pass. The goal-directed knowledge engine derived z, returned unknown for a converse query from z alone, and inapplicable when v was false. This demonstrates reusable execution of two supplied rules. It does not establish that Concept discovered implication, class inclusion, or a syllogism. A bare path through two different predicate kinds also passes the untyped reachability test.

For two binary worlds let X=U. In the first Y=X. In the second Y=U. Both produced (0,0) and (1,1) for observed (X,Y). With U=1, overriding X to zero changed Y to zero only in the first. Given the two supplied response expressions, the existing post53 disagreement planner selected action zero and excluded action one. I supplied the hypotheses, mapped U to state and intervened X to action, and supplied the admissible action set. The model predicted the intervention. No independently observed intervention or autonomous causal model induction occurred.

One observation can be compatible with X causing Y, a common cause, or a reverse mechanism. Temporal order can exclude some hypotheses without identifying the survivor. A functional fit does not establish a physical mechanism. Observing an effect can justify retrieving multiple possible causes. It does not authorize asserting any one. A change predicted by an internal model is not fresh evidence.

## 3 · Minimum encoding and inference rights

| Hypothesis | Strength | Displaced complexity or limit | Judgment |
|---|---|---|---|
| A · explicit relation primitives | Clear contracts for foundational operations, cheap direct execution | Each new meaning can require new code. The current ontology labels already show that naming a relation does not give it an inference rule. | Keep primitive semantics that must be trusted. Use extra named types only as a supplied-information control. |
| B · typed connections | Efficient role-specific access, provenance and applicability. Independent concepts can be linked with no common implementation. | A direction alone does not specify quantification, causal status, or composition. Additional reverse indexes cost maintenance. | Use existing fact/principle records. Reference the assertion when its evidence or permissions matter. |
| C · topology | Repeated paths, shared dependencies and role symmetries suggest reusable hypotheses. | The same directed chain can encode inclusion, direct parenthood or temporal succession. A topology-only learner cannot distinguish identical inputs with conflicting valid conclusions. Recovering topology on every query also consumes work. | Use as a proposal and compression signal. Never promote meaning from adjacency alone. |
| D · reusable substructures | Existing typed programs support decomposition, reconstruction, abstraction and higher-order calls. | Coextensive programs may represent different roles. Expanded execution and matching can dominate savings. | Prefer an executable view over verified programs, preserving grounded identifiers. |

**Recommendation to test** is B plus D with C as a derived view. The first experimental addition should be an adapter that projects an existing fact, principle or token into an open requirement. It should reference the source identity, ordered roles, known bindings, remaining constraints, requested role, scope and evidence. Its only new responsibility is preserving the route back to the parent claim when several paths share a requirement. If the existing requirement solver already carries that route, reuse it. For bare edges without stable IDs first try references to sourced facts or stored rule IDs. Do not invent another persistent store.

A query for what contains sugar binds the object and requests subjects. A query for what sugar contains binds the subject. Both can use the same fact by changing which slot is projected. Returning the original subject via a reverse lookup never asserts the converse. With a recession as the known participant, precursor, consequence, prevention and increased risk require different evidence. Unknown predicates require competing hypotheses or clarification. An accessible neighbor becomes active only when it can fill a specific role, supply a prerequisite or challenge an assumption. Bound traversal by work and role-compatible frontier. Record rejected links. Deduplicate computations by context, retain distinct continuations and evidence.

### Learning a relationship between relationships

Two independently learned mappings can have a common property without the same mechanism. Use observed comparisons of pairs of inputs and outputs under controlled conditions. Ask whether a single reusable rule predicts the direction of output change on withheld pairs. Test unseen units, role permutations, plateaus, sign changes and confounded covariates. A map from two observations to a change descriptor is itself a representational prior. Supply exactly the same observations, ordering operations and pairing opportunities to all arms. Do not give the learner the intended pairs or the word “decreasing.” If it cannot represent order at all, record a vocabulary limitation.

Represent a proposed property as a scoped claim referencing the original relationships and supporting contrasts. Store the verification result separately. Require that the claim guide an actual later acquisition. Applying a supplied general rule to two supplied examples is insufficient. Across eight desired stages, decomposition and executable composition are demonstrated. Role alignment and constraint discovery are partial and often seeded. Numeric generalization, verification, persistence and reuse have bounded demonstrations. Independent discovery of a common semantic property across domains followed by acquisition of another rule is missing.

A property such as symmetry can be hypothesized by exchanging roles and testing. Asymmetry requires excluding reverse pairs under stated assumptions. A missing reverse observation is insufficient. Transitivity needs valid composed witnesses and adversarial chains. Equivalence requires a stated domain and defensible reflexivity, symmetry and transitivity. Reversibility requires uniqueness or explicit sets of preimages. Implication permits a forward conclusion under its conditions. A converse requires separate evidence. Causal claims require an intervention contract or explicit structural assumptions. Store empirical support, counterexamples, scope and proof status independently. These are tests of potential transformations, not a mandate to add one primitive per property.

## 4 · Bottleneck diagnosis

| Symptom | Strongest current explanation | Distinguishing test |
|---|---|---|
| 18/80 Boolean promotions | Candidate redundancy and first-hit ambiguity | Fixed candidate stream versus valid alternative ordering with identical representation |
| 2/60 Boolean downstream | Missing operands plus inadequate continuation coverage | Compare actual task intersections, then force available operand access without adding candidates |
| Shifted coordinates | The benchmark explicitly substitutes an empty table on a probe mismatch in cycle57_scaling.query | Hold the program fixed, independently vary stored coordinates and query coordinates, compare direct structural and supported symbolic descriptors |
| 59/60 arithmetic | Fully acquired sources, shared probe coordinates and near-complete join coverage | Rotate inputs, remove probe overlap, use unseen operators only if all controls support them |
| Distractor tolerance | Binding-specific keys work under shared coordinates. Index build and full rescans still scale with population. | Price acquisition and updates at fixed query volume and changing coordinates |
| Reconstructed hierarchy matches persistent hierarchy | The tested operands were recoverable from source trees | Introduce independent evidence between unrelated programs absent from either tree |
| Limited procedure transfer | Compiler depth, source selection and inference costs compete with missing semantics | Compare available procedure oracle, generated-path oracle and complete forward enumeration separately |
| Cross-domain meaning | Insufficient role evidence or an unrepresentable predicate property remains plausible | Hold topology fixed and exchange governing rules. Add distinguishing evidence without changing labels. |

### Reproduction

From the repository root run `PYTHONPATH=. python3 docs/Astra-pre58/probes.py`. The [probe script](probes.py) prints JSON. Compare it with the [original results](results.json) on baseline dfc5a06. See the [Gemini research specification](Cycle58-Gemini.md) for proposed follow-up work. Timing is machine-specific. The script only patches an in-memory candidate generator during source acquisition. It neither writes repository files nor invokes training. All comparisons are post hoc and should not be reused as independent Cycle 58 confirmation.
