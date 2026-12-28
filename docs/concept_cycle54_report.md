# Concept AutoResearch Cycle 54 — Hierarchical Intelligence & Goal-Conditioned Selective Activation

Baseline: `4f2ccc0` (Cycle 53 + initial post-53 preservation) · Post-53 batch preservation commit: `78bb21c` · Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle54` · Raw data: [concept_autoresearch_cycle54.json](concept_autoresearch_cycle54.json) · [scalability](concept_cycle54_scalability.json) · [compounding](concept_cycle54_compounding.json).

## Summary

Cycle 54 introduced a lean, domain-general module [`concept/tokens/hierarchical.py`](../concept/tokens/hierarchical.py) combining:
- `HierarchicalStructureStore` (canonical deduplicated intermediate DAG, parent/child edges, inverted indexes by `(domain, vars)`, `(domain, op_root)`, `(domain, vars, op_root)`, and `(domain, vars, op_root, depth)`, lossless JSON persistence).
- `ContextualRelevanceStore` (episode-ID deduplicated Laplace-smoothed `Relevance(context_key, structure_key)` strictly learned from verified outcomes).
- `GoalConditionedActivator` (observable context inference with zero target leakage, relevance-first O(|ctx|) lookup + bounded inverted-index scan + optional 1-hop relational expansion).

## 1. Hierarchical & Selective Activation Tournament (3 seeds × 54 = 162 tasks)

All learned pools include the verified intermediates extracted from the 8 disjoint source `RULES` **plus 20 valid irrelevant distractor structures**. Persistence round-trip verified (`persistence_roundtrip_ok=True` on all 3 seeds).

| Condition | Budget 64 | Work (64) | Evals (64) | Budget 256 | Work (256) | Evals (256) | Scanned |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_generic_var_first` | 30/162 | 16,988 | 9,474 | 66/162 | 61,784 | 31,161 | 0 |
| `B_improved_generic` | 45/162 | 16,520 | 9,075 | **84/162** | **55,952** | 28,005 | 0 |
| `C_hier_random` | 13/162 | 24,853 | 9,952 | 27/162 | 102,708 | 37,730 | 4,374 |
| `D_hier_fixed_rel` | 52/162 | 20,179 | 8,818 | 81/162 | 65,502 | 27,045 | 1,658 |
| `E_hier_contextual` | 52/162 | 20,181 | 8,818 | 81/162 | 65,497 | 27,043 | 1,658 |
| `F_hier_ctx_relational` | **53/162** | 19,712 | **8,706** | 78/162 | 56,943 | **26,814** | 1,658 |

**Honest findings:**
- **Positive:** At tight budget (`64`), `F_hier_ctx_relational` (`53/162`) beats `A_generic` (`+23`), `B_improved_generic` (`+8`), and `C_hier_random` (`+40`), while scanning `−62%` fewer candidates than random pool selection (`1,658` vs `4,374`).
- **Negative / Nuance:** At `budget=256`, `B_improved_generic` (`84/162`, `55,952` work) still outperformed `D/E` (`81/162`) and `F` (`78/162`). And `E_hier_contextual` tied `D_hier_fixed_rel` (`52/162` at 64, `81/162` at 256) — on this small 28-item pool, the coarse context key did not yet add signal beyond the fixed structural prior.
- **Oracle Failure Autopsy on `F`:**
  - `budget=64`: `81` `budget_or_availability_gap`, **`28` `ranking_or_activation_miss`** (solution existed in pool!).
  - `budget=256`: `71` `representation_or_depth_gap`, **`13` `ranking_or_activation_miss`**.

## 2. Large-Library Scalability (`N = 100` to `100,000` Valid Structures)

Initial run caught a real defect: insertion-order `scan_cap=256` gave **`recall=0.0`** at `N=10,000` and `100,000` when target structures were inserted last. Adding **relevance-first lookup** inside `GoalConditionedActivator` (consulting `ContextualRelevanceStore` before pulling arbitrary bucket entries) resolved it completely:

| `N` | Scanned (`%` of `N`) | Warm Query (ms) | Linear Scan (ms) | Recall | Precision | Build (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 12 (`12.000%`) | 0.0212 | 0.0099 | **1.0** | 0.5 | 0.39 |
| 1,000 | 102 (`10.200%`) | 0.0833 | 0.0637 | **1.0** | 0.5 | 4.22 |
| 10,000 | 256 (`2.560%`) | 0.1725 | 0.7163 | **1.0** | 0.5 | 43.31 |
| **100,000** | **256 (`0.256%`)** | **0.2572** | — | **1.0** | 0.5 | 705.06 |

**Honest qualification:** Build time scales roughly linearly (`705 ms` for `100k`), and `recall=1.0` at `100k` depends on targets having recorded relevance in the matching observable context key. Cold zero-shot retrieval from an unranked 100k bucket would still face `scan_cap`.

## 3. Longitudinal Intellectual Compounding (3 seeds × 3 waves = 36 tasks)

| Arm | Solved | Total Work | Disc / 1k Work | Wave 0 | Wave 1 | Wave 2 |
|---|---:|---:|---:|---:|---:|---:|
| `fresh` | 6/36 | 7,737 | 0.775 | 3/12 (`2,379`) | 0/12 (`3,089`) | 3/12 (`2,269`) |
| **`cumulative_hier_ctx`** | **15/36** | **5,900** | **2.542** | **9/12** (`1,122`) | **3/12** (`2,159`) | 3/12 (`2,619`) |

`cumulative_hier_ctx` solved **`2.5×` more tasks** with **`−23.7%` less work** (**`3.28×` more discoveries per 1k work**). Notably, Wave 1 compositions (`s - a³`, `a³ - a`, `s * a³`, `2a²`) went from `0/12` (fresh) to `3/12` (cumulative) by reusing Wave 0's verified structures.

## 4. Cross-Domain Check (Boolean Logic)

Extracted **`3`** verified Boolean intermediates from `XOR` (`AND(a,b)`, `NOT(AND(a,b))`, `OR(a,b)`) with `roundtrip_ok=True` — confirming `HierarchicalStructureStore` is not arithmetic-specific.

## 5. Status Classification & Cycle 55 Recommendations

| Capability | Status |
|---|---|
| Post-Cycle 53 artifact preservation | **Demonstrated** (`78bb21c`) |
| Hierarchical verified intermediate extraction & persistence | **Demonstrated** (arithmetic + Boolean logic) |
| Relevance-first sublinear selective activation (`100k`) | **Demonstrated** (`0.257 ms`, `0.256%` scanned, `recall=1.0` with learned relevance) |
| Longitudinal multi-wave reuse & compounding | **Preliminary positive** (`15/36` vs `6/36`, `3.28×` disc/1k work) |
| Contextual relevance beating fixed structural prior | **Unresolved / tied** (`E=52/81` vs `D=52/81`) |
| Hierarchical beating strong generic at high budget (`256`) | **Negative result** (`B=84/162` vs `D/E=81`, `F=78`) |

**Cycle 55 priorities:**
1. **Richer learned relevance features** (behavioral/descriptor fingerprints beyond coarse `degree_bucket`) to beat fixed priors (`E > D`) and cut the `28`/`13` ranking misses identified by the oracle autopsy.
2. **Depth-matched hierarchical composition** (combining `improved_generic` operator hygiene with hierarchical seeds so `F` dominates `B` at *both* 64 and 256!).
3. **Transition/interventional experiments** from [`concept_state_transition_spec.md`](concept_state_transition_spec.md) wired directly into `HierarchicalStructureStore` + `GoalConditionedActivator`.
