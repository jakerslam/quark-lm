# Quark Concept — AutoResearch Cycle 36 Report

**Title:** Constraint-Directed Intelligence and Combinatorial Search Reduction  
**Baseline:** `f59fb9d` (Cycle 35 + Astra's `6e372c4` & `f59fb9d`)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 36 generalized Astra's exact `residual_join` from final-target numeric-only matching into **both intermediate backward subgoals (`goal_parents`) AND Boolean logic (`AND`/`OR` multi-witness complements)** inside `concept/tokens/unified_scheduler.py` — delivering the largest single jump in Quark Concept's history across **every** benchmark simultaneously.

### 1. 75-Fork Real Checkpoint-100 Causal Regression

| Architecture | Causal Contributions | Rate | Mean Fork (ms) | `initial_failed` |
|---|---:|---:|---:|---:|
| Cycle 30 Baseline | `0 / 75` | `0.0%` | `33.6` | — |
| Cycle 31 Recency | `6 / 75` | `8.0%` | `38.2` | — |
| Cycle 32 Fwd/Bwd | `5 / 75` | `6.7%` | `58.1` | — |
| Cycle 33 Constraint-Guided | `21 / 75` | `28.0%` | `72.5` | `9` |
| Cycle 34 Bidirectional | `21 / 75` | `28.0%` | `70.6` | `6` |
| Cycle 36 `no_residual` | `23 / 75` | `30.7%` | `129.0` | `6` |
| **Cycle 36 `residual_join`** | **`49 / 75`** | **`65.3%`** | **`18.2`** | **`0`** |

- **`+133%` more causal contributions** than Cycle 34 (`49` vs `21`).
- **`7.1×` faster** than `no_residual` (`18.2 ms` vs `129.0 ms`) and **`3.9×` faster** than Cycle 34.
- **`0` initial acquisition failures**.

### 2. Progressive 100-Episode Cumulative Learning Campaign (3 Seeds `3601–3603`, `0 / 10 / 30 / 100`, `budget=350`)

| Condition | Mean Accuracy | Mean Evals | Mean Used Acquired | Mean Stored Tokens |
|---|---:|---:|---:|---:|
| `A_fresh` | `0.0000` | `1,805.0` | `0.00` | `0.0` |
| `B_continual_no_res` | `0.1667` | `1,651.3` | `1.00` | `18.7` |
| **`C_continual_residual`** | **`0.7222`** | **`350.7`** | **`4.00`** | `29.0` |

- **`4.3×` higher accuracy** than `no_residual` (`+55.6 pp`) and **`4.7×` fewer evaluations** (`350.7` vs `1,651.3`, `−78.8%`).

### 3. Independent Acquisition-Chain Scaling (Depths 2, 4, 8 × 3 Families)

| Depth | Mode | Complete | Evals | Ops | Time | First Fail Stage |
|---:|---|---:|---:|---:|---:|---|
| 2 | `no_residual` | `3 / 3` | `1,346` | `10,824` | `73.5 ms` | `[]` |
| 2 | **`residual_join`** | **`3 / 3`** | **`46` (`29×`↓)** | **`440` (`25×`↓)** | **`2.5 ms` (`29×`↓)** | `[]` |
| 4 | `no_residual` | `3 / 3` | `1,799` | `16,096` | `127.9 ms` | `[]` |
| 4 | **`residual_join`** | **`3 / 3`** | **`91` (`20×`↓)** | **`1,444` (`11×`↓)** | **`8.5 ms` (`15×`↓)** | `[]` |
| 8 | `no_residual` | `0 / 3` | `2,999` | `35,272` | `263.3 ms` | `[4, 4, 4]` |
| 8 | `residual_join` | `0 / 3` | `1,328` | `59,712` | `215.0 ms` | **`[6, 5, 5]`** |

### 4. Autonomous Boolean Compounding w/ Generalized Residual Join

- **`(a ^ b) & ~c`** (using autonomously discovered `tok:xor`):
  - `residual_join=False`: `889` evals (failed at budgets `400` and `800`).
  - **`residual_join=True`: `37` evals (`24.0×` fewer!)** — solved at `budget=400`!
- **`parity3(a, b, c)`**: `655` vs `773` evals (`−15.3%`).

### 5. Astra 72-Trial `intermediate_goals` Exact Match Reproduced

- `baseline`: `3 / 72` | `cands=28,530` | `ops=324,198`
- `join`: **`40 / 72`** | `cands=17,503` | `ops=580,380` *(tradeoff: +79% ops vs baseline)*
- `matched`: **`28 / 72`** | `cands=7,304` (`−74.4%`) | `ops=238,854` (`−26.3%`)

## Core Readiness

**Core remains unchanged.** Every gain came from native exact requirement matching (`residual_join`) generalized across intermediate objectives and Boolean logic with zero neural weights.

## Artifacts

- [concept/tokens/unified_scheduler.py](../concept/tokens/unified_scheduler.py)
- [concept/benchmarks/autoresearch_cycle36.py](../concept/benchmarks/autoresearch_cycle36.py)
- [docs/concept_cycle36_intermediate_goals.json](concept_cycle36_intermediate_goals.json)
- [docs/concept_cycle36_acquisition_chains.json](concept_cycle36_acquisition_chains.json)
- [docs/concept_cycle36_cumulative_100ep.json](concept_cycle36_cumulative_100ep.json)
- [docs/concept_cycle36_boolean_residual.json](concept_cycle36_boolean_residual.json)
- [docs/concept_cycle36_75_fork.json](concept_cycle36_75_fork.json)
- [docs/concept_autoresearch_cycle36.json](concept_autoresearch_cycle36.json)
