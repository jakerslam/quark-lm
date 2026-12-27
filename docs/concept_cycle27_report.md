# Quark Concept — AutoResearch Cycle 27 Report

**Title:** Selective Cognitive Activation & Learning Productivity  
**Baseline:** `ef0818a` (Cycle 26)  
**Test Suites:** `concept/tests` `36/36` OK · `tests` `33/33` OK (pure Python, zero PyTorch, zero Core expansion)

## Executive Summary

Cycle 27 addressed Cycle 26's central bottleneck: indiscriminate activation of acquired unary tokens inflated search cost (`1,264` vs `1,081` candidates). Introducing **capability descriptors, leak-free objective-sensitive problem descriptors, canonical consolidation, unary+binary `CALL` support, staged competitive interleaving, and runtime primitive/`CALL` accounting** produced a **decisive positive result**:

- **Gate A (Selective Cognitive Activation):** **Passed.** On the frozen 25-token library (including 20 distractors and 1 duplicate), `adaptive_selective` achieved **`87.5%` solve rate (`7/8`) at `1,130` candidates** versus Cycle 26 `unrestricted` **`50.0%` (`4/8`) at `1,642` candidates** (`+37.5 pp` accuracy, `-31.2%` candidates) and `primitive_only` **`62.5%` (`5/8`) at `1,000` candidates**.
- **Gate B (Reasoning Strategy Learning):** **Completed (Mixed / Negative vs Deterministic).** Learned contextual Bayesian guidance beat `fixed_signature` (`3/6` vs `2/6`, `1,278` vs `1,384` cands), but **tied** `deterministic_behavior` (`3/6`, `1,278` cands) and slightly trailed it inside Cumulative Tournament V2 (`0.7917` vs `0.8333`). Per protocol, **deterministic behavioral guidance is retained as the simpler winner**.
- **Gate C (Cumulative Learning Tournament V2, 3 seeds × 0/10/30 episodes):** **Passed.** At checkpoint 30 under matched `budget=250`, **`D_selective` simultaneously beat both `A_fresh` and `C_unrestricted`**:
  - **vs `A_fresh`:** `0.8333` vs `0.5000` accuracy (**`+33.3 pp`**), `986.3` vs `1,228.0` candidates (**`-19.7%`**), `4,924.0` vs `9,228.0` primitive executions (**`-46.6%`**), and `28.00` vs `24.00` validated acquisitions.
  - **vs `C_unrestricted`:** `0.8333` vs `0.7500` accuracy (**`+8.3 pp`**), `986.3` vs `1,009.0` candidates (**`-2.2%`**), `4,924.0` vs `5,632.0` primitive executions (**`-12.6%`**).
  - **vs `B_isolated`:** Tied accuracy (`0.8333`), fewer candidates (`986.3` vs `1,053.3`), fewer prim execs (`4,924.0` vs `5,641.3`), and `+4.0` more validated acquisitions (`28.00` vs `24.00`).
- **Gate D (Grounded Intelligence Expansion & Interference V2):** **Passed.** Frozen-engine SHA256 unchanged after loading the declarative `thermal_materials` package, connected qualitative `is_conductive == true` to **independently acquired** `tok:heat_rate` (`150 W`), passed multi-entity `count`/`sum`/`all_eq`/`any_eq` distinguishing `unknown` from proven `False`, and resolved a true `cost=5` principle past 25 equal/lower-cost distractors (`cost 1..5`) while detecting a `cost=0` contradiction.

## Gate C — Cumulative Learning Tournament V2 (Mean Across Seeds `2701, 2702, 2703`, Checkpoint 30)

| Condition | Val. Acq (/30) | Frozen Acc | Frozen Cands | Frozen Prim Execs | Marginal Acq Rate |
|---|---:|---:|---:|---:|---:|
| `A_fresh` | 24.00 | 0.5000 | 1228.0 | 9228.0 | 1.00 |
| `B_isolated` | 24.00 | 0.8333 | 1053.3 | 5641.3 | 1.00 |
| `C_unrestricted` | 29.00 | 0.7500 | 1009.0 | 5632.0 | 1.00 |
| **`D_selective`** | **28.00** | **0.8333** | **986.3** | **4924.0** | **1.00** |
| `E_selective_learned` | 28.00 | 0.7917 | 987.3 | 5397.3 | 1.00 |

## Complexity Frontier V2 (`budget=250`)

| Level | Fresh | Selective | Selective Tokens Used |
|---|---|---|---|
| `L1_foundational` (`2x`) | `True` (4) | `True` (4) | `tok:dbl` |
| `L2_two_op` (`2x+2`) | `True` (39) | `True` (111) | `tok:dbl` |
| `L3_multivar` (`2x+y`) | `True` (62) | `True` (176) | — |
| **`L4_acquired_comp` (`2x/y`)** | **`False` (250)** | **`True` (209)** | **`tok:ratio`** |
| `L5_deep_comp` (`2*(x+2)^2`) | `False` (250) | `False` (250) | — |

## Acquired Intelligence Scaling (`0 / 10 / 30 / 100` Capabilities)

| Library Size | Descriptor Build (ms) | JSON Bytes | Unrestricted | Adaptive Selective | Rank Time (ms) |
|---:|---:|---:|---|---|---:|
| 0 | 0.0020 | 41 | `True` (92 cands) | `True` (92 cands) | 0.0000 |
| 10 | 0.2827 | 4020 | `True` (69 cands) | `True` (76 cands) | 0.0105 |
| 30 | 0.7737 | 12078 | `True` (129 cands) | `True` (136 cands) | 0.0617 |
| 100 | 2.7212 | 40289 | `False` (250 cands) | `False` (250 cands) | 0.0765 |

**Honest scaling boundary:** At 100 capabilities (98 synthetic `ADD(x, k)` distractors), both unrestricted and selective hit the 250-candidate ceiling because behavioral probes tie across nearly identical distractors. Breaking ties among large families of closely related operations is a clean target for either richer structural/effect probes or lightweight optional neural ranking.

## Hypotheses H284–H293

- **H284 (Selective activation):** Supported (`87.5%` vs `50.0%`, `-31.2%` cands).
- **H285 (Competitive cognition):** Supported (1:1 interleaved Stage-1 search prevented token monopolization).
- **H286 (Cognitive consolidation):** Supported (`7→5` tokens, caller rewritten & verified, distinct semantic roles preserved).
- **H287 (Contextual strategy learning):** Inconclusive/Negative vs deterministic baseline (beat fixed, tied/trailed deterministic).
- **H288 (Learning productivity):** Supported (`D_selective` beat both `A_fresh` and `C_unrestricted` on accuracy, candidates, and primitive executions).
- **H289 (Expanding complexity frontier):** Supported (`L4_acquired_comp` solved by Selective at `209` cands vs Fresh exhausted at `250`).
- **H290 (Cognitive transfer):** Supported (`tok:heat_rate` autonomously acquired & executed inside declarative `thermal_materials` package).
- **H291 (Robust knowledge activation):** Supported (true `cost=5` principle resolved past 25 equal/lower-cost distractors; `cost=0` contradiction detected).
- **H292 (Mixed intellectual composition):** Supported (`is_conductive == true` gated acquired `tok:heat_rate` → exact `150 W`; foam blocked).
- **H293 (Neural independence):** Supported (pure Python, zero PyTorch, zero Core expansion).

## Artifacts

- [concept/quantitative/selective_synth.py](../concept/quantitative/selective_synth.py)
- [concept/world/knowledge_engine.py](../concept/world/knowledge_engine.py)
- [concept/benchmarks/autoresearch_cycle27.py](../concept/benchmarks/autoresearch_cycle27.py)
- [docs/concept_cycle26_reproduction.json](concept_cycle26_reproduction.json)
- [docs/concept_selective_activation_tournament.json](concept_selective_activation_tournament.json)
- [docs/concept_cognitive_consolidation.json](concept_cognitive_consolidation.json)
- [docs/concept_cognitive_strategy_learning.json](concept_cognitive_strategy_learning.json)
- [docs/concept_cumulative_learning_tournament_v2.json](concept_cumulative_learning_tournament_v2.json)
- [docs/concept_marginal_learning_productivity_v7.json](concept_marginal_learning_productivity_v7.json)
- [docs/concept_complexity_frontier_v2.json](concept_complexity_frontier_v2.json)
- [docs/concept_relevant_interference_v2.json](concept_relevant_interference_v2.json)
- [docs/concept_acquired_intelligence_scaling.json](concept_acquired_intelligence_scaling.json)
- [docs/concept_grounded_intelligence_expansion.json](concept_grounded_intelligence_expansion.json)
- [docs/concept_autoresearch_cycle27.json](concept_autoresearch_cycle27.json)
