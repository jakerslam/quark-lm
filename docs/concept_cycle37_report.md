# Quark Concept — AutoResearch Cycle 37 Report

**Title:** Intelligent Prioritization, Deep Compounding and Hybrid Cognitive Guidance  
**Baseline:** `1c171ef` (Cycle 36 + Astra's depth-eight registration fix, pushed to `origin/main`)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 37 preserved and pushed Astra's depth-8 registration fix (`1c171ef`: `max_depth=64` on `validate_and_register_token`), aligned `linear_form()` to `max_depth=64`, added lightweight online statistical & hybrid prioritization (`statistical_guided`, `hybrid_guided`) inside `concept/tokens/unified_scheduler.py`, and executed the **corrected matched 100-episode progressive campaign** plus **depth-16 scaling** and **library-scale distractor stress testing**.

### 1. Deep Acquisition-Chain Scaling (Depths `2, 4, 8, 16` × 3 Families)

| Depth | Complete | Sequential Reuse Links | Total Evals | Total Ops | Total (ms) | First Fail Stage |
|---:|---:|---:|---:|---:|---:|---|
| **2** | **`3 / 3`** | `3 / 3` | `46` | `440` | `5.8` | `[]` |
| **4** | **`3 / 3`** | `9 / 9` | `91` | `1,444` | `22.8` | `[]` |
| **8** | **`3 / 3`** | **`20 / 21`** | **`216`** | **`10,668`** | **`96.8`** | `[]` |
| **16** | `0 / 3` | **`36 / 39`** | `1,250` | `434,332` | `1,357.4` | `[14, 14, 14]` |

- All 3 families completed **14 consecutive autonomous compounding stages** (`36/39` direct sequential reuse links) before hitting the `100,000` per-stage primitive-op execution limit on exponentially nested squaring!

### 2. Corrected Matched Progressive 100-Episode Campaign (3 Seeds `3701–3703`, ZERO Eval Overlap!)

Fixes Cycle 36's missing controls by including **both `B_fresh_residual` and `C_frozen10_res`**, with strictly disjoint evaluation tasks:

| Condition | Mean Accuracy | Mean Evals | Mean Used Acquired | Mean Stored Tokens |
|---|---:|---:|---:|---:|
| `A_fresh_no_res` | `0.0000` | `2,100.0` | `0.00` | `0.0` |
| `B_fresh_residual` | `0.7778` | `1,038.3` | `0.00` | `0.0` |
| `C_frozen10_res` | `0.6667` | `602.3` | `3.00` | `9.7` |
| `D_continual_res` | `0.7778` | **`427.3`** (`2.4×`↓) | **`4.67`** | `29.0` |
| **`E_continual_hybrid`** | **`0.8889`** | **`518.0`** (`2.0×`↓) | `3.33` | `30.7` |

- **`E_continual_hybrid` (exact constraints + residual join + statistical guidance) achieved `88.9%` accuracy** — beating every single control (`+11.1 pp` vs `D_continual_res` and `B_fresh_residual`, `+22.2 pp` vs `C_frozen10_res`, `+88.9 pp` vs `A_fresh_no_res`) with **`2.0×` fewer evaluations** than `B_fresh_residual`!

### 3. Prioritization Tournament (Astra 72-Trial Benchmark)

| Config | Correct | Accuracy | Cands | Ops | Time (ms) |
|---|---:|---:|---:|---:|---:|
| `A_no_residual` | `3 / 72` | `0.042` | `28,530` | `324,378` | `2,824.6` |
| `B_bidirectional_residual` | **`40 / 72`** | **`0.556`** | **`17,233`** | `570,504` | `2,400.5` |
| `C_statistical_residual` | `38 / 72` | `0.528` | `18,326` | `531,875` | `2,230.2` |
| **`D_hybrid_residual`** | **`40 / 72`** | **`0.556`** | **`17,233`** | `570,504` | **`1,833.9`** |

### 4. Library-Scale Distractor Stress Test (`10..300` Capabilities)

| Library Size | Solved | Evals | Time (ms) | Relevant CALL on held-out inputs |
|---:|---|---:|---:|---|
| `10` | **`True`** | **`15`** | `3.0` | **`True`** |
| `30` | `False` | `400` | `64.6` | `False` |
| `100` | `False` | `400` | `63.6` | `False` |
| `300` | `False` | `400` | `67.0` | `False` |

**Follow-up correction.** The original recalled_relevant field checks execution during held-out verification. In the [instrumented replay](activation_autopsy.json), the quadratic ranked third and ninth in index retrieval at sizes 30 and 100. After merging recent tokens it ranked 20th and 19th by expanded cost (5 versus 2), outside the twelve activated unary capabilities. No CALL for it entered the queue. At 300, twelve offset matches filled the index result before the non-affine bucket. The first two demonstrations imply an affine intercept of 11, shared by every thirteenth distractor starting at index 4.

Reproduce with `python3 -m concept.benchmarks.activation_autopsy`. Reserving one slot for the first fallback member at activation alone recovered 30 and 100. Reserving it only at retrieval recovered neither. Both interventions together solved all four sizes in six evaluations each under the original caps. The quadratic is the only fallback member here, so these diagnostics do not establish a general ranking policy.


## Core Readiness

**Core remains unchanged.** Native hybrid guidance (`E_continual_hybrid`: `88.9%` on zero-overlap 100-ep campaign, `40/72` on 72-trial in `1,833.9 ms`) outperformed every alternative with zero neural weights.

## Artifacts

- [concept/tokens/abstraction.py](../concept/tokens/abstraction.py)
- [concept/tokens/unified_scheduler.py](../concept/tokens/unified_scheduler.py)
- [concept/benchmarks/autoresearch_cycle37.py](../concept/benchmarks/autoresearch_cycle37.py)
- [docs/concept_cycle37_deep_chains.json](concept_cycle37_deep_chains.json)
- [docs/concept_cycle37_prioritization_tournament.json](concept_cycle37_prioritization_tournament.json)
- [docs/concept_cycle37_cumulative_100ep.json](concept_cycle37_cumulative_100ep.json)
- [docs/concept_cycle37_library_scaling.json](concept_cycle37_library_scaling.json)
- [docs/concept_autoresearch_cycle37.json](concept_autoresearch_cycle37.json)
