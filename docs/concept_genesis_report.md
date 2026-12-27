# Quark Concept — Genesis Campaign Report

## Deliverables Completed (Phase 25)
1. Preserved Quark Core baseline with git tag `quark-core-v1` (all Core checkpoints & CLI entry points untouched).
2. Research program ([`concept_research_program.md`](concept_research_program.md)) and acquisition registry ([`concept_acquisition_registry.md`](concept_acquisition_registry.md)).
3. Isolated `concept/` package:
   - `ontology/`: Typed primitive schema (`TruthStatus` distinguishing `TRUE`/`FALSE`/`UNKNOWN`/`DISPUTED`), decoupled hierarchical addressing, 64-primitive tree (`32`/`64` tiers), and architecture-independent `ConceptRegistry` with rule provenance and cache invalidation.
   - `operators/`: Deterministic `ConceptualSetEngine` (FCA intent/extent, minimal distinguishing descriptions, greedy info gain), logic/contradiction/reachability, and geometric/topological operators.
   - `representations/`: `FlatPrimitiveEmbedding`, `HierarchicalPrimitiveEmbedding`, HRR `SlotBindingEncoder`, and `SemanticResolver` (`IDENTITY -> MINIMAL -> ACTIVE -> EXPANDED` with cycle detection and budgets).
   - `environments/`: Procedural `objects.py` (`ZORB_*` unseen-object compositional split) and `logic_spatial.py` (anti-bag-of-words two-entity role-bound scenes).
   - `architecture/`: Trainable `FlatConceptModel`, `HierarchicalConceptModel`, and `BoundConceptModel`.
   - `tools/`: CLI `inspect_registry.py`.
   - `tests/`: Automated invariant suite (`concept/tests/test_concept.py`, wired into CI).

## Controlled 3-Seed Genesis Tournament (`docs/concept_genesis_tournament.json`)

Executed on CPU (`steps=300`, `seeds=[1337, 1338, 1339]`):

### Task 1: Unseen-Object Compositional Reasoning (`ZORB_*`)
- Split: `320` balanced train, `128` balanced IID, `160` balanced OOD (held-out `(shape, material)` pairs + unseen `ZORB_*` names).

| Model | Type | Neural Params | `TrainAcc` | `IIDAcc` | `OODAcc` |
| --- | --- | ---: | ---: | ---: | ---: |
| `SymbolicControl` | Pure symbolic rules | `0` (hand-coded rules) | `1.000` | `1.000` | `1.000` |
| `HierarchicalConcept` | Neural Concept | `29,123` | **`0.986±0.013`** | **`0.979±0.015`** | **`0.588±0.005`** |
| `FlatConcept` | Neural Concept | `16,451` | `0.894±0.009` | `0.878±0.024` | `0.562±0.112` |
| `QuarkCoreTransformer` | Conventional Transformer | `69,408` | `0.651±0.069` | `0.547±0.050` | `0.492±0.060` |

### Task 2: Role-Bound Anti-Bag-of-Words (`red ball + blue box`)
- Split: `240` balanced train, `120` balanced OOD (held-out `(cylinder, orange)` and `(cube, red)` pairs; adversarial negative queries swap attributes between entities).

| Model | Neural Params | `TrainAcc` | `OODAcc` |
| --- | ---: | ---: | ---: |
| `FactorizedBound` | **`7,554`** | **`1.000±0.000`** | **`1.000±0.000`** |
| `BoundConcept` | `49,410` | `0.889±0.082` | `0.489±0.051` |
| `QuarkCoreTransformer` | `66,816` | `0.500±0.000` | `0.500±0.000` |

## Honest Interpretation & Unresolved Problems
- **Supported preliminary evidence (`H2` & `H3` on IID/in-distribution):** `HierarchicalConcept` (`29k` params — **2.4× smaller** than the `69k` Transformer control) converged to **`97.9%` IID** and **`98.6%` train** in 300 steps, outperforming `FlatConcept` (`87.8%` IID, lower variance `±0.015` vs `±0.024`) and `QuarkCoreTransformer` (`54.7%` IID).
- **Partially supported / open gap on OOD (`H1`):** `HierarchicalConcept` beat `QuarkCoreTransformer` on `ZORB_*` OOD (`0.588±0.005` vs `0.492±0.060`), **but still dropped from `97.9%` IID to `58.8%` OOD** (vs `100%` symbolic rules). Neural controllers still entangle `(shape, material)` correlations instead of isolating single-attribute rules cleanly.
- **Breakthrough (with inductive-bias caveat) on `FactorizedBound` (`H6`):** Removing `BoundConcept`'s joint pair MLP and replacing it with independent role cosine similarity + differentiable soft-AND within each entity slot (`FactorizedBoundConceptModel`) jumped Task 2 OOD accuracy from **`0.489±0.051`** to **`1.000±0.000`** across all 3 seeds with only **`7,554` parameters** (8.8× smaller than the `66.8k` Transformer control). Caveat: this architecture carries a strong compositional inductive bias tailored to two-role entity matching; testing it on noisier, multi-hop, and unseen-arity queries is the necessary next validation.
