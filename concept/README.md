# Quark Concept (`concept/`)

Isolated experimental conceptual reasoning framework built alongside **Quark Core** (`model.py`).

## Package Layout
- `ontology/`: Typed primitive schema (`TruthStatus` distinguishing `TRUE`/`FALSE`/`UNKNOWN`/`DISPUTED`), decoupled hierarchical addressing, 64-primitive tree, and architecture-independent `ConceptRegistry` with rule provenance and cache invalidation.
- `operators/`: Deterministic `ConceptualSetEngine` (FCA intent/extent, minimal distinguishing descriptions, greedy info gain), logic/contradiction/reachability, and geometric/topological operators.
- `representations/`: `FlatPrimitiveEmbedding` vs `HierarchicalPrimitiveEmbedding`, HRR VSA + explicit `SlotBindingEncoder`, and `SemanticResolver` (`IDENTITY -> MINIMAL -> ACTIVE -> EXPANDED`).
- `environments/`: Procedural `objects.py` (`ZORB_*` unseen-object compositional split) and `logic_spatial.py` (role-bound anti-bag-of-words scenes).
- `architecture/`: Trainable `FlatConceptModel`, `HierarchicalConceptModel`, and `BoundConceptModel`.
- `evaluation/`: Multi-seed `tournament.py` comparing Symbolic Control, matched `QuarkCoreTransformer`, Flat, Hierarchical, and Bound Concept models.
- `tools/`: CLI `inspect_registry.py`.
- `tests/`: Automated invariant suite (`python3 -m unittest discover -s concept/tests -v`).
