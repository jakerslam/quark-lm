# Quark Concept — AutoResearch Cycle 42 Report
**Indexed Higher-Order Intelligence and Progressive Learning**

- **Baseline commit:** `99ea505` (Cycle 41)
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **Updated / new modules:**
  - [property_index.py](../concept/tokens/property_index.py) — fixed repeated-coefficient degree-overflow bug in `derive_exact_poly()`, added transitive exclusion enforcement (`blocked_fn`), and added mixed-degree fallback.
  - [higher_order.py](../concept/tokens/higher_order.py) — added `discover_recursive_abstractions()` (operational recursive anti-unification over verified `graph.sources` with schema-v32 registration & MDL accounting) and indexed descriptor-space higher-order complement binding (`property_index`) in `bind_higher_order_autonomously()`.
  - [unified_scheduler.py](../concept/tokens/unified_scheduler.py) — passes transitive `blocked` predicate into `property_index.find_poly_pair()` and forwards `property_index` into `bind_higher_order_autonomously()`.
  - [autoresearch_cycle42.py](../concept/benchmarks/autoresearch_cycle42.py) — complete Cycle 42 audit, tournament, and frozen-ladder progressive learning suite.
- **JSON artifacts:**
  - [concept_cycle42_poly_audit.json](concept_cycle42_poly_audit.json)
  - [concept_cycle42_transitive_exclusion.json](concept_cycle42_transitive_exclusion.json)
  - [concept_cycle42_indexed_ho.json](concept_cycle42_indexed_ho.json)
  - [concept_cycle42_recursive_ho.json](concept_cycle42_recursive_ho.json)
  - [concept_cycle42_progressive_learning.json](concept_cycle42_progressive_learning.json)
  - [concept_autoresearch_cycle42.json](concept_autoresearch_cycle42.json)

---

## 1. Correctness & Transitive Exclusion Audits

1. **Differential polynomial composition (`derive_exact_poly`):** Fixed the repeated-coefficient composition check (`if idx < len(tok_p) - 1:` instead of comparing `coeff != tok_p[-1]`). Verified:
   - `f(f(x))` for `f(x) = x^2 + 1` (coeffs `(1, 0, 1)`, degree 4): **`overflow_rejected = True`**.
   - `f(2x + 3)` → exact `(10, 12, 4)`: **`True`**.
   - `(x^2 + 1) - x^2` → exact `(1,)`: **`True`**.
   - Differential check vs `eval_math_expr` across 10 exact inputs (negatives, zero, fraction `1/2`): **`True`**.
2. **Transitive exclusion enforcement:** Wrapper token depending on an excluded base token is blocked through both `property_index` and `UnifiedScheduler`: **`used_excluded_or_wrapper = False` (`ok = True`)**.

---

## 2. Indexed Higher-Order Binding Tournament (`F(x) + G(x)`, 20 Quadratic Distractors)

| Mode | Solved | Evals | Charged Ops | Retrieved | Time (ms) | Method |
|---|---:|---:|---:|---:|---:|---|
| `eager_bank_no_index` | True | 25 | 498 | 24 | 2.87 | `complement_lookup` |
| **`indexed_ho_cycle42`** | **True** | **1** (`−96.0%`) | **42** (`−91.6%`) | **1** (`−95.8%`) | **0.47** (**6.1×**) | `property_index_ho_complement` |

---

## 3. Operational Recursive Abstraction Discovery (Weighted Combination)

From two verified sources `A(x) + 2*B(x)` and `C(x) + 2*D(x)` (NOT covered by any fixed pattern detector):
- **Discovered token:** `tok:ho:au:25e3eb8f7d1670488494`
- **Template:** `ADD(INVOKE(?operation_0, ?arg_0), MUL(INVOKE(?operation_1, ?arg_0), 2))`
- **MDL:** `raw_nodes = 18 → compressed_nodes = 13` (`5` nodes saved)
- **Persistence:** Schema **v32**, restored cleanly, and verified on **novel unseen pairing `(0, 3)`** (`novel_pairing_verified = True`).

---

## 4. Progressive Autonomous Learning Ladder (`0, 10, 20, 40` ep × 3 Seeds)

Fixed evaluation suite across ALL checkpoints (`easy_0`, `mid_0`, `mid_1`, `adv_0`), where `mid` and `adv` tasks genuinely depend on capabilities discovered in episodes `10..19`:

| Condition | ep=0 Acc (ev / ops) | ep=10 Acc (ev / ops) | ep=20 Acc (ev / ops) | ep=40 Acc (ev / ops) |
|---|---:|---:|---:|---:|
| `A_fresh` | 0.2500 (1,364 / 44,388) | 0.2500 (1,364 / 44,388) | 0.2500 (1,364 / 44,388) | 0.2500 (1,364 / 44,388) |
| `B_frozen_10` | 0.2500 (1,364 / 44,388) | 0.6667 (712.3 / 64,743) | **0.5833** (776.0 / 70,123) | **0.5833** (776.0 / 70,123) |
| `C_frozen_20` | 0.2500 (1,364 / 44,388) | 0.6667 (712.3 / 64,743) | **1.0000** (272.3 / 26,983) | **1.0000** (260.7 / 26,536) |
| **`D_continual_indexed`** | 0.2500 (1,364 / 44,388) | 0.6667 (712.3 / 64,743) | **1.0000** (272.3 / 26,983) | **1.0000** (263.0 / 27,358) |

Unlike Cycle 41 (where `frozen_10` already plateaued at `1.0000`), **`B_frozen_10` stalls at `0.5833` (`776` ev / `70,123` ops)** while **`C_frozen_20` and `D_continual_indexed` reach `1.0000` (`−66.1%` evals, `−61.0%` ops)** and retain `1.0000` through `ep=40` despite 20 additional competing quadratic distractors.

---

## 5. Honest Caveats & Next Steps

1. **HO binding scope:** `property_index` fast-path currently accelerates parallel `ADD`/`SUB` two-callable templates; extending descriptor constraints to `compose_seq` (`F(G(x))`) and `compose_self` (`F(F(x))`) remains open for Cycle 43.
2. **Retrieval complexity:** `find_poly_pair()` is `O(1)` per anchor (hash lookup), not `O(1)` total over the library; it still scans degree-matched anchors before falling back to mixed degrees.
3. **Incremental property index:** The learner still builds `HierarchicalPropertyIndex` on demand; persisting incremental updates directly on `ConsolidatingLearner.promote()` is a clean next step.
