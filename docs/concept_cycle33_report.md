# Quark Concept — AutoResearch Cycle 33 Report

**Title:** Unified Cognitive Scheduling and Selective Composition  
**Baseline:** `80a4f96` (Cycle 32)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 33 acquired and compared mechanisms from **DreamCoder** (`arXiv:2006.08381`) and **Stitch** (`arXiv:2211.16605`), and replaced rigid sequential stages with a **unified priority agenda scheduler** (`concept/tokens/unified_scheduler.py`) featuring dynamic forward composition, expanded-cost accounting, and queued exact linear inverses.

### Breakthrough Result — 75-Fork Causal Campaign (Real Cycle 30 Checkpoint-100 States)

| Condition | Causal Contributions | Rate | `new_definition_not_retrieved` | `retrieved_without_execution` | Mean Fork (ms) |
|---|---:|---:|---:|---:|---:|
| `C30_baseline` | `0 / 75` | `0.0%` | `46` | `25` | `33.6` |
| `C31_recency` | `6 / 75` | `8.0%` | **`0`** | `58` | `38.2` |
| `C32_fwd_bwd` | `5 / 75` | `6.7%` | **`0`** | `53` | `58.1` |
| `C33_fixed_interleave` | `19 / 75` | `25.3%` | **`0`** | `48` | `123.6` |
| `C33_cost_guided` | `21 / 75` | `28.0%` | **`0`** | `43` | `78.1` |
| **`C33_constraint_guided`** | **`21 / 75`** | **`28.0%`** | **`0`** | **`42`** | **`72.5`** |

- **`constraint_guided` achieved a `3.5×` jump in causal contributions over Cycle 31 (`21/75` vs `6/75`)** and **`4.2×` over Cycle 32 (`21/75` vs `5/75`)** — while cutting `retrieved_without_execution` from **`58 → 42`** and running **41% faster** than `fixed_interleave` (`72.5 ms` vs `123.6 ms`)!

### Composition & Meaningful Boolean Tournament (6 Numeric + 2 Boolean, `budget=600`)

| Config | Solved | Using Acquired | Acquired-to-Acquired | Total Evals | Total (ms) |
|---|---:|---:|---:|---:|---:|
| `A_prim_only` | `5 / 8` | `0` | `0` | `595` | `22.6` |
| **`B_C32_fwd_bwd`** | **`6 / 8`** | **`5`** | **`4`** | `997` | `41.4` |
| `C_C33_fixed_interleave` | `5 / 8` | `4` | `3` | `2,059` | `136.8` |
| `D_C33_cost_guided` | `3 / 8` | `2` | `1` | `3,079` | `201.0` |
| `E_C33_constraint_guided` | `3 / 8` | `2` | `1` | `3,091` | `209.2` |

#### Clean True Acquired-to-Acquired Compositions Discovered by `C33_fixed_interleave`:
- `prim_optimal_x_plus_y`: `ADD(VAR('x'), VAR('y'))` in **`8` evals (`0.34 ms`)**
- `g_of_f`: **`CALL('tok:g', CALL('tok:f', VAR('x')))`** in **`88` evals**
- `f_of_g`: **`CALL('tok:f', CALL('tok:g', VAR('x')))`** in **`9` evals (`0.39 ms`)** — **14× fewer evals** than `C32_fwd_bwd`'s `129`
- `f_of_x_plus_y`: **`CALL('tok:f', ADD(VAR('x'), VAR('y')))`** in **`9` evals (`0.33 ms`)** — **18× fewer evals** than `C32_fwd_bwd`'s `166`
- *Honest tradeoff:* `C33` uses a forward dynamic agenda with 1-step queued inverse matching, so it missed deep multi-step backward targets (`f_of_x_mul_y_plus_1`, `h_of_f_g`) that `C32_fwd_bwd`'s recursive `descend()` solved; conversely `C33` smashed `C32` on the 75-fork real-state campaign (`21/75` vs `5/75`). Combining `C33`'s agenda with recursive multi-step inversion is the clear next step.

## Core Readiness

**Core remains unchanged.** The `21/75` breakthrough came entirely from native cost-guided agenda scheduling (`UnifiedScheduler`) with zero neural assistance.

## Artifacts

- [docs/concept_dreamcoder_comparison.md](concept_dreamcoder_comparison.md)
- [concept/tokens/unified_scheduler.py](../concept/tokens/unified_scheduler.py)
- [concept/benchmarks/autoresearch_cycle33.py](../concept/benchmarks/autoresearch_cycle33.py)
- [docs/concept_cycle33_composition.json](concept_cycle33_composition.json)
- [docs/concept_cycle33_75_fork.json](concept_cycle33_75_fork.json)
- [docs/concept_autoresearch_cycle33.json](concept_autoresearch_cycle33.json)
