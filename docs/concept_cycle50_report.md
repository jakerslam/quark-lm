# Quark Concept — Cycle 50 Report
**Progressive Intellectual Distillation and Adaptive Snowball Learning**

- **Engine baseline:** `da53cfd` (Cycle 49)
- **Research baseline:** `63c061b` (Astra's pre-Cycle 50 artifacts, preserved untouched: [concept_pre50_distill.md](concept_pre50_distill.md), [pre50_distill.py](../concept/benchmarks/pre50_distill.py), [concept_pre50_distill.json](concept_pre50_distill.json))
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **New / updated modules:**
  - [distill.py](../concept/tokens/distill.py) — domain-agnostic `extract_shared_subtrees()`, transactional `distill_rewrite_sources()` (with atomic rollback & v32 verification), and `evaluate_counterfactual_utility()`.
  - [autoresearch_cycle50.py](../concept/benchmarks/autoresearch_cycle50.py) — Cycle 50 extraction, utility confirmation, and snowball cadence suite.
- **JSON artifacts:**
  - [concept_cycle50_distillation.json](concept_cycle50_distillation.json)
  - [concept_cycle50_utility.json](concept_cycle50_utility.json)
  - [concept_cycle50_snowball.json](concept_cycle50_snowball.json)
  - [concept_autoresearch_cycle50.json](concept_autoresearch_cycle50.json)

---

## 1. Autonomous Extraction & Transactional Canonical Restructuring

| Family | Candidates Extracted | Rewritten & Verified | Preserved After v32 Restore | Total Bytes (Before → After) |
|---|---:|---:|---:|---:|
| Polynomial (from empty learner) | **2** | **`True`** | **`True`** | `2,491 B → 2,977 B` *(+486 B)* |
| Non-polynomial rational (`1/(x+c)`) | **6** | — | — | — |

*Honest storage note:* Total persistent bytes increased by `486 B` because `source.original`, validation rows, and provenance are losslessly retained. This confirms Astra's distinction between **active working-set reduction** and **total archive compression**.

---

## 2. Independent Counterfactual Utility Confirmation (Zero Post-Hoc Leakage!)

Pre-specified calibration (`x²+x`, `x²+1`, `x²−x`):
- **`sq` (`x²`):** `keep_active = True` (**`+600` ops saved**)
- **`dbl` (`2x`):** `keep_active = False` (**`−210` ops — interferes with search!**)

**Disjoint mixed confirmation suite (`x³+x`, `(x³+x)²`, `2x²+3`, `x²+3x`, `3x−1`, `1/(x+2)`):**

| Arm | Solved | Evals | Charged Ops |
|---|---:|---:|---:|
| `all_active` | 5/6 | 611 | 27,708 |
| **`utility_pruned`** | **5/6** | **584** (`−4.4%`) | **13,619** (**`−50.8%`**) |

---

## 3. Acquisition–Distillation Cadence Tournament (2-Round Snowball Stream)

| Arm | R1 Ops | Cal Ops | R2 Ops | R2 Solved | Archived | Total v32 Bytes | Time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_acquisition_only` | 770 | 0 | 3,418 | 4/4 | 0 | 4,483 | 18.11 |
| `B_periodic_distill` | 770 | 840 | 3,418 | 4/4 | 2 | 4,964 | 23.27 |

*Honest finding:* On this small 4-task stream, calibration archived both extracted candidates (`archived=2`), so `B_periodic_distill` matched `A_acquisition_only` on Round 2 (`3,418` ops) while paying `840` calibration ops and `481 B` provenance overhead. Distillation repays its cost when extracted primitives beat the existing active library on future tasks.

---

## 4. Recommendation for Cycle 51

Proceed with **Minimum Sufficient Activation**: keep all canonically retained knowledge safely in the library, while routing retrieval through goal-conditioned utility filters so inactive/low-utility concepts (`dbl`, unneeded HO tokens) impose zero search cost as the master library grows.
