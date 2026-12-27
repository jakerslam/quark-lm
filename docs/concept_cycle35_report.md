# Quark Concept — AutoResearch Cycle 35 Report

**Title:** Intellectual Compounding and Progressive Intelligence Acquisition  
**Baseline:** `e60770a` (Cycle 34)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 35 directly tested the **intellectual compounding hypothesis** — `A, B → discover C → discover D → enable Stage 4` — and **proved it end-to-end in both arithmetic AND Boolean logic**, using only native `UnifiedScheduler` reasoning and zero neural weights.

### Root Cause Found & Fixed (2-Line Scheduling Priority Fix)

Initial Cycle 35 run verified `stage2_C_enabled_by_AB = True` (`295` evals vs fresh failed at `400`), but **stalled at `stage3_D`** (`C(x) + 2`). The exact cause was **cost-starvation of shallow acquired `CALL`s**: `C(x)` had `expanded_op_cost = 7`, pushing both `CALL(C, x)` and `ADD(CALL(C, x), 2)` to the back of the priority heap behind every raw primitive.

Fix in `concept/tokens/unified_scheduler.py` (while keeping `Term.cost = intrinsic_cost` intact!):
1. Direct `CALL(tok, leaf)` receives shallow priority `p = 1` so acquired abstractions can enter the forward bank promptly.
2. Primitive combinations over a shallow (`depth <= 1`) `CALL` use depth-based scheduling priority (`t.depth + other.depth + 1`) so newly acquired abstractions aren't starved behind raw primitives.

## 1. Verified 4-Stage Causal Compounding Chain (`compounding_chain_verified: True`, `max_lineage_chain_depth: 3`)

| Stage | Target | Full Learner (evals, live `_on_call`) | Fresh Control (evals) | Causal Check |
|---|---|---|---|---|
| **Stage 1** | `A(x) = 2x + 3`, `B(x) = x²` | Autonomously acquired | — | **`True` / `True`** |
| **Stage 2** | `C(x) = (2x + 3)²` | **`True` (`360` evals, `CALL A`)** | `False` (`400`) | **`True`** |
| **Stage 3a** | `D(x) = (2x + 3)² + 2` | **`True` (`80` evals, `CALL C → A`)** | `False` (`400`) | **`True`** |
| **Stage 3b** | `M(x, y) = (2x + 3)² + y` | **`True` (`124` evals, `CALL C → A`)** | `False` (`400`) | **`True`** |
| **Stage 4** | `2 · D(x)` | **`True` (`104` evals, `CALL D → C → A`)** | `False` (`400`) | **`True`** |

Every single link was verified via **actual runtime `_on_call` execution traces** and **selective ablation** (not syntactic AST inspection).

## 2. Autonomous Boolean Acquisition Chain (`xor_discovered: True`, `xor_enabled_downstream: True`)

`tok:xor` was autonomously discovered from its exhaustive truth table, promoted, saved via schema v32, restored, and reused on unfamiliar 3-variable Boolean targets:

| Budget | `(a ^ b) & ~c` w/ XOR | `(a ^ b) & ~c` Ablated | `parity3(a,b,c)` w/ XOR | `parity3(a,b,c)` Ablated |
|---:|---|---|---|---|
| `400` | `False` (400) | `False` (400) | `False` (400) | `False` (400) |
| `800` | `False` (800) | `False` (434) | **`True` (773)** | `False` (434) |
| `1500` | **`True` (889)** | `False` (434) | **`True` (773)** | `False` (434) |

Both targets are **unreachable without `tok:xor`** (the ablated bank exhausts at `434` evals) and **solved with live `CALL('tok:xor', ...)`**!

## 3. Curriculum Diversity @ 30 Episodes (3 Seeds `3501, 3502, 3503`, `budget=350`)

| Curriculum | Mean Accuracy | Mean Evals | Mean Used Acquired | Mean Tokens |
|---|---:|---:|---:|---:|
| `A_saturated` | `0.1111` | `1,728.7` | `0.67` | `6.0` |
| `B_progressive` | `0.1111` | **`1,601.0`** (`−7.4%`) | `0.67` | `7.0` |

*Honest limitation:* Under the tight `budget=350` on the harder frozen eval, `B_progressive` saved `127.7` evals (`−7.4%`) but did not yet raise raw accuracy over `A_saturated`.

## Core Readiness

**Core remains unchanged.** Both the 4-stage arithmetic compounding chain (`A, B → C → D, M → 2D`) and the Boolean compounding chain (`xor → parity3` and `(a^b)&~c`) succeeded purely with native deterministic mechanisms.

## Artifacts

- [concept/tokens/lineage.py](../concept/tokens/lineage.py)
- [concept/tokens/unified_scheduler.py](../concept/tokens/unified_scheduler.py)
- [concept/benchmarks/autoresearch_cycle35.py](../concept/benchmarks/autoresearch_cycle35.py)
- [docs/concept_cycle35_compounding_chain.json](concept_cycle35_compounding_chain.json)
- [docs/concept_cycle35_curriculum_diversity.json](concept_cycle35_curriculum_diversity.json)
- [docs/concept_cycle35_boolean_chain.json](concept_cycle35_boolean_chain.json)
- [docs/concept_autoresearch_cycle35.json](concept_autoresearch_cycle35.json)
