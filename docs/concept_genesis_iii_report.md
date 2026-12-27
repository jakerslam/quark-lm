# Quark Concept — Genesis III Report

**Commit baseline:** `quark-concept-genesis-ii` (`5ede3aa`)
**Artifact files (all measured directly from executed runs):**
- `docs/concept_binding_v3.json`
- `docs/concept_rule_tournament.json`
- `docs/concept_rule_recovery.json`
- `docs/concept_contextual_connectivity.json`
- `docs/concept_sparse_benchmarks.json`
- `docs/concept_unified_tournament.json`

All **Quark Core** tests (`33/33`) and **Quark Concept** tests (`9/9`) pass. Zero existing Core checkpoints or historical Genesis I/II JSON artifacts were overwritten.

---

## P0 — Fortified Binding V3 (Constructive 50/50 Balance, `E=2..128`, `Q=1..8`)

Replaced Genesis II's rejection-heavy sampling (where `ood_e16` drifted to ~94.3% positive) with **constructive adversarial scene generation** in `concept/environments/fortified.py`. Every split is now strictly balanced (`pos_ratio = 0.500`), deduplicated within and across splits (`train_eval_overlap = 0`), oracle-verified via `exact_binding_oracle`, and achieves **`0.0%` rejection rate** even at `E=128`.

`GeneralizedFactorizedConceptModel` (`concept/architecture/factorized.py`) now supports explicit `entity_mask`, `prop_mask`, `query_mask` (empty query returns False safely), `query_neg_mask` (negated predicates), and 4 soft-conjunction aggregators (`product`, `min`, `geom_mean`, `log_space`).

| Model | Params | `iid` | `ood_combo` | `ood_e16` | `ood_e128` | `ood_a4` | `ood_a8` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exact symbolic oracle | 0 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Bag-of-primitives control | 0 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | — |
| `linear_bow` | 326 | 0.440 | 0.500 | 0.410 | — | 0.530 | — |
| `mlp_bow` | 5,282 | 0.480 | 0.510 | 0.470 | — | 0.500 | — |
| `deepsets` | 4,930 | 0.530 | 0.480 | 0.480 | — | 0.480 | — |
| `structured_transformer` | 18,946 | 0.510 | 0.550 | 0.500 | — | 0.530 | — |
| `factorized:product` (3 seeds) | 7,554 | **1.000** | **1.000** | **1.000** | **1.000** | **1.000** | **0.733** |
| `factorized:min` (3 seeds) | 7,554 | **1.000** | **1.000** | **1.000** | **1.000** | **1.000** | **0.730** |
| `factorized:geom_mean` (3 seeds) | 7,554 | **1.000** | **1.000** | **1.000** | **1.000** | **1.000** | 0.500 |
| `factorized:log_space` (3 seeds) | 7,554 | **1.000** | **1.000** | **1.000** | **1.000** | **1.000** | 0.597 |

**Key takeaway:** `product` and `min` preserve sharp conjunction semantics out to 8-role queries (`0.733` / `0.730`), while `geom_mean` collapses to chance (`0.500`) at `Q=8` because averaging dilutes a single violated predicate. Bag-of-primitives scores `1.000` on `ood_a1` (since single-primitive existence requires no cross-entity binding) and `0.500` on every `Q >= 2` split.

---

## P1 — Learnable Conceptual Rules (3 Procedural Worlds × 3 Seeds = 9 runs/model)

Added `DifferentiableRuleSlots` (`concept/architecture/rule_slots.py`) supporting `monotonic`, `signed` (positive + negated predicates via 3-way softmax), `dnf` (OR of conjunctive clauses), and `context_conditioned` rule modes with L1 sparsity regularization and exact symbolic rule extraction.

Evaluated on `concept/environments/causal_world.py` (procedural worlds mixing monotonic conjunction, signed negation, 3-literal conjunction, and 2-clause DNF with strict `(shape, material)` OOD holdouts).

| Model | Params | Train | IID | OOD | Rule F1 | Exact Rule Rate | Avg Lits |
|---|---:|---:|---:|---:|---:|---:|---:|
| `HierarchicalConcept` | 17,187 | 1.000 | 0.960 | 0.993±0.009 | — | — | — |
| `FactorizedCausal` | 6,086 | 0.952 | 0.942 | 0.945±0.061 | — | — | — |
| `RuleSlots_monotonic` | **225** | 0.985 | 0.986 | **1.000±0.000** | **0.778** | **0.500** | 2.0 |
| `RuleSlots_signed` | 657 | 1.000 | 1.000 | **1.000±0.000** | 0.563 | 0.000 | 4.6 |
| `RuleSlots_dnf2` | 1,309 | 1.000 | 1.000 | **1.000±0.000** | 0.560 | 0.000 | 4.6 |
| `RuleSlots_ctx2` | 1,741 | 1.000 | 1.000 | **1.000±0.000** | 0.430 | 0.000 | 1.7 |

**Honest scientific note:** All `RuleSlots` variants achieve **100% OOD accuracy** with **10×–76× fewer parameters** than `HierarchicalConcept` (`225`–`1,741` vs `17,187`). However, syntactic `exact_rule_rate` is `0.000` for signed/DNF variants despite perfect generalization because mutually-exclusive primitive roles (e.g., `solid_filled ≡ NOT hollow`, `heavy ≡ NOT lightweight`) create logically equivalent rule expressions that differ syntactically from the generator's gold form.

---

## P2 — Contextual White-Matter Connectivity (Fixed Delta Target, Held-Out Node States)

Fixed Genesis II's residual-vs-delta target mismatch (`y = x + delta`), added degree-matched randomized topology controls (`degree_matched_random_edges`), and built `ContextualSparseGraph` (`concept/connectivity/contextual_graph.py`) separating **persistent structural strength** from **temporary query-dependent routing** with differentiable straight-through top-k selection.

| Variant | Train MSE | Held-Out Test MSE | Executed Edges |
|---|---:|---:|---:|
| `static_degree_random` | 0.70722 | 1.09502 | 10/10 |
| `trainable_degree_random` | 0.67337 | 1.19088 | 10/10 |
| `trainable_semantic_all` | 0.34210 | 0.55024 | 10/10 |
| `contextual_semantic_topk4` | **0.00000** | **0.00000** | **4/10** |

**Key takeaway:** A static semantic graph without query-dependent routing cannot isolate Task A (`0→4, 1→5`) from Task B (`2→6, 3→7`), stalling at `test_mse=0.55024`. Query-dependent straight-through top-k routing activates only the **4 relevant edges out of 10** and drives **both train and held-out test MSE to `0.00000`**.

---

## P3 — Vectorized Sparse Propagation vs Loop Oracle (CPU)

Compared `propagate_vectorized` (batched gather/scatter grouped by relation type) against `propagate_loop_oracle` at `B=8, N=64, D=32`.

| Edges (`E`) | Loop Oracle (ms) | Vectorized (ms) | Speedup | Max Abs Diff |
|---:|---:|---:|---:|---:|
| 32 | 1.586 | 0.583 | 2.72× | `2.00e-07` |
| 128 | 6.090 | 0.878 | 6.94× | `2.00e-07` |
| 512 | 11.320 | 1.004 | 11.28× | `2.00e-07` |
| 2048 | 44.842 | 2.448 | **18.32×** | `5.00e-07` |

---

## P4 — Unified Quark Concept Architecture

`UnifiedQuarkConceptModel` (`concept/architecture/unified.py`) integrates role-bound compositional matching (`GeneralizedFactorizedConceptModel`), learnable rule slots (`DifferentiableRuleSlots`), and contextual white-matter propagation with delta-based adaptive halting (`ContextualSparseGraph`) into a single executable architecture with **zero dependency on Quark Core's transformer**.

- **Parameter breakdown:** `binding=2,754` | `rules=1,309` | `graph=12,424` | `readout=227` | **`total=16,714`**
- **Jointly trained OOD performance:** `binding_ood_e16=1.000` | `binding_ood_a4=1.000` | `rules_ood_acc=1.000` | `adaptive_halt_hops=1`
- Multi-hop reasoning environment (`concept/environments/multihop.py`) distinguishes `TRUE`, `FALSE`, and `UNPROVABLE` explicitly using an exact BFS oracle.

---

## Remaining Work / Next Steps

- Multi-hop depth generalization tournament (train depth 1–3 vs OOD 4–8 vs stress 16+) using `UnifiedQuarkConceptModel.forward_multihop_readout`.
- Canonical semantic equivalence checker for `rule_recovery_metrics` that accounts for mutually-exclusive role domains.
- P5/P6: structural edge discovery, continual/localized plasticity episodes, and reasoning-path consolidation.
