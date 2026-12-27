# Quark Concept — AutoResearch Cycle 6 Report: Raw Intelligence, Baseline Correction & Autonomous Abstraction

**Baseline:** `af85c43` (Cycle 5)
**Reproduction command:** `python3 -m concept.benchmarks.autoresearch_cycle6`
**Executed Artifacts (all measured, zero fabricated numbers):**
- `docs/concept_symbolic_noise_robustness.json` (P0 Cycle 5 baseline correction)
- `docs/concept_arc_procedural.json` (P1 ARC-inspired grid synthesis & library reuse)
- `docs/concept_abstraction_utility_v2.json` (P2 autonomous abstraction discovery)
- `docs/concept_active_acquisition_v3.json` (P3 genuine interactive active learning)
- `docs/concept_autoresearch_cycle6.json`

---

## 1. P0 Baseline Correction — Noise-Tolerant Symbolic Beats Neural Slots (`15` rules, `k=32`)

Reproduced the independent review's finding **exactly**: Cycle 5's neural advantage (`+34.6` to `+39.6 pts`) was strictly against an *overly rigid exact-consistency* symbolic baseline that abstained (`0.500`) on any single noisy label.

| Label Noise | `exact_consistent_sym` | `min_disagreement_sym` | `DifferentiableRuleSlots` | Winner |
|---:|---:|---:|---:|---|
| `0%` | 1.000 | **1.000** | **1.000** | Tie |
| `5%` | 0.600 | **`0.979`** | `0.946` | **`min_disagreement_sym` (+3.3 pts)** |
| `10%` | 0.533 | **`0.981`** | `0.929` | **`min_disagreement_sym` (+5.2 pts)** |
| `15%` | 0.533 | **`0.963`** | `0.927` | **`min_disagreement_sym` (+3.6 pts)** |
| `20%` | 0.500 | **`0.912`** | `0.865` | **`min_disagreement_sym` (+4.7 pts)** |

**Corrected interpretation:** For bounded 1–2 literal conjunctions, **minimum-disagreement symbolic search** dominates both exact symbolic and differentiable rule slots even under 20% label noise. `DifferentiableRuleSlots` remains valuable where exact search spaces explode (larger primitive vocabularies, deeper multi-clause DNF/XOR, continuous perceptual inputs).

---

## 2. P1 — ARC-Inspired Procedural Grid Reasoning & Library Reuse (`exact full-grid match`)

Added `concept/benchmarks/intelligence/arc_procedural.py`: colored `4×4` grid demonstrations across 8 primitive operators (`rot90`, `flip_h`, `flip_v`, `shift_r`, `shift_d`, `swap_12`, `swap_23`, `gravity`), 16 `2op` pairs, and 12 held-out `3op_ood` compositions — **zero transformation IDs given to the solver**.

| Library Condition | Split | Exact Full-Grid Solve | Mean Programs Evaluated |
|---|---|---:|---:|
| Fresh primitives (`8` ops) | `1op` (8 tasks) | **1.000** | 4.5 |
| Fresh primitives (`8` ops) | `2op` (16 tasks) | **1.000** | 31.9 |
| Fresh primitives (`8` ops) | `3op_ood` (12 tasks) | **1.000** | 204.0 |
| **Library-reused (`+15` discovered `2op` macros)** | **`3op_ood` (12 tasks)** | **1.000** | **`136.2` (`1.50×` fewer searches)** |

---

## 3. P2 — Autonomous Abstraction Discovery (`8`-bit domain, `k=16`)

- Mined recurring 2-bit co-occurrence among Task 1 positives without labels: **discovered `(0, 1)` (`matches_true_hidden_pair=True`)**.
- *Honest limitation:* Task 2 downstream accuracy was `1.000` across all 3 conditions (`no_abs`, `rand_abs`, `discovered_abs`) because `monotonic` induction at `k=16` already saturated; harder multi-clause tasks are needed to measure a downstream utility gap.

---

## 4. P3 — Genuine Interactive Active Learning (`30` random hidden rules, `6`-bit domain)

| Acquisition Strategy | Mean Queries to Identify | Median Queries | Identified within `≤8` Queries |
|---|---:|---:|---:|
| `random` | `10.87` | `10.0` | `0.133` (13.3%) |
| **`version_space_info_gain`** | **`6.67`** | **`7.0`** | **`1.000` (100.0%)** |

**`1.63×` fewer queries on average and `7.5×` higher exact-identification rate within `≤8` interactions!**
