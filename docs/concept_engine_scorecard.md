# Quark Concept — AutoResearch Engine Scorecard (Cycle 1)

**Permanent Registries:**
- [concept_benchmark_registry.json](concept_benchmark_registry.json) (`8` active versioned benchmarks across Tiers 0–5)
- [concept_capability_registry.json](concept_capability_registry.json) (evidence-graded capability tracking, 1–8 scale)
- [concept_autoresearch_cycle1.json](concept_autoresearch_cycle1.json) (all 5 executed Cycle 1 CPU experiments)

**Reproduction command:**
```bash
python3 -m concept.benchmarks.autoresearch_cycle1
```

---

## Cycle 1 — 5 Completed Controlled Experiments

### 1. Binding Query-Arity Siege (`Q=2` → `Q=4`, `Q=8`, 3 seeds)
- **Hypothesis:** `Q=8` drop (`0.733`) was caused by unseen role embeddings rather than query length or temperature.
- **Result:** Confirmed! `product_t16` (`0.713`) and `min_t8` (`0.723`) did not fix 4-role training, while training on `Q=2` over all 8 roles jumped **both `product` and `min` to `1.000±0.000` on `Q=8`** (4× query-length generalization!).

### 2. XOR & Multi-Clause DNF Rule-Learning Siege (64-state exhaustive domain)
- **Hypothesis:** `DifferentiableRuleSlots(dnf, clauses=2)` failed `xor_AB` (`0.500`) and `exception_AnotB_or_CD` (`0.562`) due to symmetric initialization and single-restart optimization.
- **Result:** **6/6 exact functional equivalence (`cex=0`)** with symmetry-breaking init + 4 **training-loss-selected** restarts (zero test leakage!):
  - `mono_AB`: `1.000 → 1.000` (`exact=True, cex=0`)
  - `signed_A_notB`: `1.000 → 1.000` (`exact=True, cex=0`)
  - `triple_AB_notC`: `1.000 → 1.000` (`exact=True, cex=0`)
  - `dnf_AB_or_CD`: `1.000 → 1.000` (`exact=True, cex=0`)
  - **`xor_AB`: `0.500 → 1.000` (`exact=True, cex=0`)**
  - **`exception_AnotB_or_CD`: `0.562 → 1.000` (`exact=True, cex=0`)**

### 3. Primitive Representation Tournament (3 seeds, w/ randomized hierarchy control)
- `learned_dense`, `fixed_random_ortho` (frozen), `hierarchical_semantic`, and `hierarchical_random_ctrl` **all tied at `1.000` IID & `1.000` OOD (`7,554` params)**.
- **Honest interpretation:** Hierarchical ancestral embeddings show no measurable advantage over frozen random orthogonal vectors on exact role-matching. Taxonomic inheritance benchmarks are required to test whether hierarchy helps outside exact matching.

### 4. Active-Node Compact Buffer vs Dense Update Buffer (CPU, fixed `k=16`)

| Graph (`N, E`) | Dense Delta Buffer | Compact Active Buffer | Buffer Reduction | Latency (Dense Buf → Compact) |
|---|---:|---:|---:|---:|
| `N=100, E=400` | `51,200 B` | `8,192 B` | `6.2×` | `0.112ms → 0.012ms` |
| `N=1,000, E=4,000` | `512,000 B` | `8,192 B` | `62.5×` | `0.200ms → 0.012ms` |
| `N=10,000, E=40,000` | `5,120,000 B` | `8,192 B` | **`625.0×`** | `0.335ms → 0.012ms` (**`27.9×` faster**) |

**Constant `0.012ms` execution and `8,192B` active buffer across a 100× larger graph!**

### 5. Shortcut Detection Audit (`concept/environments/integrated_scene.py`)
- **`edge_count`: `0.975` ← SHORTCUT!**
- **`brittle_count`: `0.933` ← SHORTCUT!**
- **`elastic_count`: `0.779` ← SHORTCUT!**
- **`rigid_count`: `0.733` ← SHORTCUT!**
- `entity_count`: `0.500` | `causes_edge_count`: `0.500`
- **Action for Cycle 2:** Rewrite `integrated_scene.py` negative construction with matched edge counts and identical per-scene material counts (counterfactual edge rewiring!) so `ablate_binding` and `ablate_routing` are tested strictly without superficial shortcuts.
