# Concept AutoResearch Cycle 55 — Adaptive & Recursive Procedural Intelligence

Baseline: `3953537` (preserving `78bb21c`, `844b591`, `16ba670`, and `post54_requirements`) · Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Note on referenced files: `post54_requirements.py`, `concept_post54_requirements.md`, and `concept_post54_requirements.json` were already committed at `3953537`. The additional files listed in §2 (`concept_post54_followup.md`, `post54_procedures.py`, `post54_costs.py`, `concept_post54_procedures.json`, `concept_post54_costs.json`, `test_post54_procedures.py`) were not present in this working tree.

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle55` · Raw data: [concept_autoresearch_cycle55.json](concept_autoresearch_cycle55.json).

## Summary

Cycle 55 cured the post-Cycle 54 longitudinal collapse through deduplicated interleaved scheduling, fixed alpha-normalized shape transfer across renamed variables, implemented autonomous acquired reasoning procedures with revision-aware applicability guards, and added opt-in lazy `BehaviorIndex` refresh:

1. **New module [`concept/tokens/procedures.py`](../concept/tokens/procedures.py):** `ApplicabilityGuard`, `ReasoningProcedure`, `extract_procedure_from_verified()`, `ProcedureStore` (autonomous selection + persistence), and `interleaved_candidate_stream()` (`frontloaded | interleaved_50_50 | reserved_foundational`).
2. **Alpha-normalized shape transfer in [`concept/tokens/hierarchical.py`](../concept/tokens/hierarchical.py):** `structural_shape_key()` (`scope_math()` → `canonical()`) + `ContextualRelevanceStore.shape_stats` (safe handling for leaf `ParamVar`).
3. **Opt-in lazy index refresh in [`concept/tokens/constructive_reasoner.py`](../concept/tokens/constructive_reasoner.py):** `ConsolidatingLearner(..., lazy_index=True)` + `ensure_index()` (`lazy_index=False` default preserves full backward compatibility).

## 1. Alpha-Normalization & Shape Transfer

| Check | Result |
|---|---|
| `cube_s_shape` / `cube_a_shape` | `MUL(?p0, MUL(?p0, ?p0))` == `MUL(?p0, MUL(?p0, ?p0))` (**`True`**) |
| `sq` (`s*s`) distinct from `prod` (`s*a`) | **`True`** |
| `SUB(s,a)` distinct from `ADD(s,a)` | **`True`** |
| `SUB(s,a)` vs `SUB(a,s)` (free alpha vars) | `True` (equivalent under free renaming; role-binding preserves distinction) |
| Unseen `cube_a` relevance score without vs with `shape_stats` | `0.500 → 0.667` (**`transfer_positive=True`**) |
| JSON persistence round-trip | **`True`** |

## 2. Scheduling Tournament & Longitudinal Compounding (Apples-to-Apples!)

**`100 × 3 = 300` tasks (`limit=96`, `budget=4,500`, `k_cap=8`):**

| Arm | Solved | Acc | Work | Disc/1k | Q1 → Q5 | ms |
|---|---:|---:|---:|---:|---|---:|
| `A_stateless` | 62/300 | 0.207 | 49,122 | 1.262 | `0.00, 0.183, 0.350, 0.283, 0.217` | 173 |
| `B_frontloaded_hier` | 64/300 | 0.213 | 62,652 | 1.022 | `0.00, 0.283, 0.267, 0.267, 0.250` | 239 |
| `C_interleaved_50_50` | **68/300** | **0.227** | 52,403 | 1.298 | `0.00, 0.217, 0.333, 0.300, 0.283` | 212 |
| `D_reserved_foundational` | **68/300** | **0.227** | **52,245** | **1.302** | `0.00, 0.217, 0.333, 0.300, 0.283` | 212 |
| `E_interleaved_ctx_alpha` | **68/300** | **0.227** | 52,771 | 1.289 | `0.00, 0.217, 0.350, 0.300, 0.267` | 229 |

**`300 × 2 = 600` tasks (longitudinal collapse cured!):**

| Arm | Solved | Acc | Work | Disc/1k | Q1 → Q5 | ms |
|---|---:|---:|---:|---:|---|---:|
| `A_stateless` | 113/600 | 0.188 | 98,123 | **1.152** | `0.00, 0.242, 0.233, 0.250, 0.217` | 342 |
| `B_frontloaded_hier` | 100/600 | 0.167 | 128,235 | 0.780 | `0.00, 0.167, 0.192, 0.233, 0.242` | 470 |
| `C_interleaved_50_50` | 117/600 | 0.195 | 105,175 | 1.112 | `0.00, 0.208, 0.225, 0.283, 0.258` | 424 |
| `D_reserved_foundational` | 113/600 | 0.188 | 104,915 | 1.077 | `0.00, 0.208, 0.225, 0.275, 0.233` | 424 |
| **`E_interleaved_ctx_alpha`** | **`120/600`** | **`0.200`** | 105,583 | 1.137 | `0.00, 0.208, 0.217,` **`0.308, 0.267`** | 471 |

**Key findings (positive + honest caveats):**
- **Longitudinal collapse cured:** `E_interleaved_ctx_alpha` beats `A_stateless` (**`120/600` vs `113/600`**) and crushes `B_frontloaded_hier` (`+20` solved, **`−22,652` less work**!), with the strongest gains in **Q4 (`0.308` vs `0.250`) and Q5 (`0.267` vs `0.217`)** — *improving as the library grows*.
- **Honest nuance:** On the 600-task stream, `E`'s discoveries per 1k work (`1.137`) and wall-clock (`471 ms`) remain slightly behind `A_stateless` (`1.152`, `342 ms`), though on 300 tasks `D` (`1.302`) and `C` (`1.298`) beat `A_stateless` (`1.262`) on **both** accuracy and disc/1k work.
- Note on `B_frontloaded_hier`: deduplication inside `interleaved_candidate_stream` already raised `B` relative to Cycle 54's un-deduped `post54_campaign.py` (`44/300 → 64/300`, `42/600 → 100/600`), showing how much of the original collapse came from duplicate evaluations + slot starvation!

## 3. Acquired Reasoning Procedures, Guards, Autonomous Selection & Recursion

| Check | Result |
|---|---|
| Autonomously derived transform from `s + a*(a*a)` | `DIV(SUB(VAR('g'), VAR('s')), VAR('a'))` |
| Derived guard | `['nonzero:a']` |
| Singularity rejection (`a = 0`) | **`True`** (cleanly blocked, no crash) |
| Zero-goal recovery (`g = 0, a ≠ 0`) | **`True`** |
| Overrestrictive guard revision (`nonzero:g` relaxed) | **`True`** |
| Autonomous top pick among 13 procedures (12 distractors, zero hints) | **`proc:peel_s_div_a`** (`True`) |
| Recursive `P_add = a + P` held-out accuracy | **`110/110`** |
| Recursive `P_sub = s - P` held-out accuracy | **`110/110`** |
| `ProcedureStore` JSON persistence round-trip | **`True`** |

## 4. Infrastructure Profile (12-Generation Recursive Chain)

| Mode | Promote (12 gens) | `BehaviorIndex` Rebuild | Serialize | Restore | Bytes | Parity |
|---|---:|---:|---:|---:|---:|---|
| `eager_index` | 1.639 ms | 0.099 ms | 2.970 ms | 0.872 ms | 4,507 B | Pass |
| **`lazy_index`** | **1.076 ms (`−34.3%`)** | **0.000 ms** | **0.906 ms** | **0.689 ms** | 4,490 B | Pass |

## 5. Production Integration Audit & Cycle 56 Recommendations

- **In production modules now:** `interleaved_candidate_stream`, `structural_shape_key` + `shape_stats`, `ApplicabilityGuard`, `ReasoningProcedure`, `ProcedureStore`, `extract_procedure_from_verified`, `ConsolidatingLearner(lazy_index=True)`.
- **Still experimental / not yet default inside `UnifiedScheduler.solve()`:** `ProcedureStore` automatic invocation inside ordinary numeric `solve()`, cross-domain non-arithmetic procedure extraction (Boolean/state-transition).
- **Cycle 56 recommendations (awaiting review):**
  1. Wire `ProcedureStore` + `ApplicabilityGuard` directly into `UnifiedScheduler.solve()` as an opt-in additive requirement transformer (no hard gating!).
  2. Test `procedures.py` + `interleaved_candidate_stream` on **Boolean circuits** and **deterministic discrete state transitions** (`concept_state_transition_spec.md`).
  3. Run a **fresh, independently generated** longitudinal workload (beyond the 300/600 historical stream) measuring total lifecycle ms including persistence, checking whether `E` beats `A_stateless` on *both* accuracy and disc/1k work!
