# Quark Concept — AutoResearch Cycle 32 Report

**Title:** Recursive Composition of Acquired Intelligence  
**Baseline:** `9fcef2c` (Cycle 31.1)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 32 extended `Constructor` so acquired capabilities participate in **recursive forward composition** over non-leaf bank terms and **derived exact backward inversion** inside `descend()` (using the existing `linear_form()` — zero hardcoded inverses), and resolved all remaining Cycle 31.1 Fortify items.

### Headline Results

1. **Composition Suite (5 numeric + 1 Boolean):**
   - `C31_no_compose`: `4/6` solved, **`0`** using acquired tokens.
   - `C32_forward`: `4/6` solved, **`0`** using acquired tokens.
   - **`C32_fwd_bwd`:** **`5/6` solved, `4` using acquired `tok:f`!**
     - Solved previously unreachable **`g_of_f` (`(2x+3)²`)** via **nested acquired inversion**:
       `CALL('tok:f', CALL('tok:f', MUL(VAR('x'), ADD(VAR('x'), CONST(3)))))`
       (`2*(2*(x²+3x)+3)+3 = 4x²+12x+9 = (2x+3)²`).
     - Solved previously unreachable **`f_of_x_mul_y_plus_1` (`2(xy+1)+3`)** cleanly as `CALL('tok:f', ADD(1, MUL(x, y)))`.
     - Rewrote `f_of_g` and `f_of_x_plus_y` into clean `CALL('tok:f', ...)` expressions.
     - *Honest miss:* `h_of_f_g` (`(2x+3) - y²`) timed out at `w.goals > 180` because greedy linear inversion fired before trying foundational `ADD`.

2. **75-Fork Causal Campaign (Real Saved Cycle 30 Checkpoint-100 States):**
   | Condition | Causal Contributions | `new_definition_not_retrieved` | `retrieved_without_execution` | Mean Fork (ms) |
   |---|---:|---:|---:|---:|
   | `C30_baseline` | `0 / 75` | `46` | `25` | `33.6` |
   | `C31_recency` | **`6 / 75`** | **`0`** | `58` | `38.2` |
   | `C32_forward` | `4 / 75` | **`0`** | `58` | `54.0` |
   | **`C32_fwd_bwd`** | `5 / 75` | **`0`** | **`53`** (`−5`) | `58.1` |

   - `C32_fwd_bwd` reduced `retrieved_without_execution` from **`58 → 53`** while keeping `new_definition_not_retrieved` at **`0/75`**.
   - `C31_recency` still edged `C32_fwd_bwd` on raw fork count (`6` vs `5`) due to eager inversion budget spend — showing that **cost-aware interleaving of acquired inversion vs primitive `descend()`** is the next crisp improvement target.

3. **Part E — Canonical Architecture Fortify (`passed: True`):**
   - Runtime interning added to `factor()`, `undo()`, and `promote()` (**`0` duplicate runtime objects**).
   - Nonempty multi-source recursive `factor()` journal verified across schema v32 save → restore → `undo()` → exact historical execution!
   - Explicit `acquisition_order` persisted losslessly in schema v32 field `o`, guaranteeing identical recency ordering across save/restore.
   - `prune_intern_pool()` accounting added.
   - Autonomous `discover → promote → consolidate → save → restore → reuse` verified end-to-end.

## Core Readiness

**Core remains unchanged.** The `h_of_f_g` miss and `53/75` `retrieved_without_execution` cases reflect native scheduling between acquired inversion and foundational refinement, not neural ranking over already-generated candidates.

## Artifacts

- [concept/tokens/constructive_reasoner.py](../concept/tokens/constructive_reasoner.py)
- [concept/tokens/recursive_library.py](../concept/tokens/recursive_library.py)
- [concept/tokens/canonical_dag.py](../concept/tokens/canonical_dag.py)
- [concept/benchmarks/autoresearch_cycle32.py](../concept/benchmarks/autoresearch_cycle32.py)
- [docs/concept_cycle32_causal_campaign.json](concept_cycle32_causal_campaign.json)
- [docs/concept_cycle32_composition_suite.json](concept_cycle32_composition_suite.json)
- [docs/concept_cycle32_fortify.json](concept_cycle32_fortify.json)
- [docs/concept_autoresearch_cycle32.json](concept_autoresearch_cycle32.json)
