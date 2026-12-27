# Quark Concept — AutoResearch Cycle 14 Report: Recursive Compositional Intelligence

**Baseline:** `80c5226` (Cycle 13)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)  
**Manifests:**
- [arc_dev_manifest_v1.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/arc_dev_manifest_v1.json) (50 dev-visible tasks, `seed=2026`)
- [arc_heldout_manifest_v1.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/arc_heldout_manifest_v1.json) (50 Cycle 13 held-out tasks, `seed=2027`)
- [arc_heldout_manifest_v2.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/arc_heldout_manifest_v2.json) (**NEW** 50 disjoint frozen held-out tasks, `seed=2028`, 0 overlap with all 100 prior IDs, never inspected)

## Summary of Executed Results

| Experiment | Metric | Result |
|---|---|---:|
| Compositional synthesis ([compositional_solver.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/compositional_solver.py)) | 2-step `SEQ(PRIM('rot90'), PRIM('extract_largest'))` | **`True`** (`34` cands) |
| Strict `InvalidOperation` propagation | Rectangular masked `rot90` inside `SEQ` | **`True`** (never masks as identity) |
| **3-Gen Recursive Cognitive Acquisition** | Gen 1 → Gen 2 → Gen 3 (autonomous, zero oracle!) | **`g1_0` → `g2_1` → `g3_2`** (`depth=3`, `expanded=3`) |
| Unseen `color=8` depth-3 solve | Recursive token library vs fresh depth-3 primitive search | **`True (1 cand)`** vs **`False (500 cands)`** |
| Cross-process JSON restore (`1,955 B`) | Fresh subprocess, zero PyTorch, integrity, cascade | **`ok=True`, `issues=[]`, `cascade=['tok:g1_0','tok:g2_1','tok:g3_2']`** |
| Object correspondence ([relational_ops.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/perception/relational_ops.py)) | Disconnected same-color objects matched / unmatched | **`2` matched, `1` unmatched_in** |
| ARC-AGI-1 Dev 50 (`b=100` → `b=1000`) | Unified compositional solver | `4/50 (8%)` → **`7/50 (14%)`** |
| ARC-AGI-1 Historical V1 Held-Out 50 | Unified compositional solver (`b=1000`) | `1/50 (2%)` |
| ARC-AGI-1 **NEW Disjoint Held-Out V2 50** | Unified compositional solver (`b=1000`, never inspected) | **`3/50 (6%)`** (`2` are multi-step `SEQ`!) |
| MacBook Profile V6 (active reasoning, 3 runs) | Median solve / peak RSS / PyTorch | **`16.53ms` / `20.45 MB` / `False`** |

## Key Scientific Milestones

### 1. Genuine 3-Generation Recursive Cognitive Acquisition
Each generation was autonomously discovered from raw input/output demonstrations (zero oracle), clustered by AST skeleton, generalized via **typed anti-unification**, verified against all supporting programs, and promoted only with strictly positive AST description-length savings (`MDL > 0`):
- **Gen 1 (`tok:g1_0`):** `APPLY(PRIM('rot90'), SELECT_COLOR(?v0))` (`MDL=+4`)
- **Gen 2 (`tok:g2_1`):** `SEQ(CALL('tok:g1_0', ?v0), PRIM('shift_right_1'))` (`deps=['tok:g1_0', 'prim:shift_right_1']`, `MDL=+2`)
- **Gen 3 (`tok:g3_2`):** `SEQ(CALL('tok:g2_1', ?v0), PRIM('flip_v'))` (`dependency_depth=3`, `expanded_prim_cost=3`)

On unseen **`color=8`**, the restored recursive library solved the 3-step task in **1 candidate**, while the fresh depth-3 primitive solver **failed after exhausting 500 candidates**. Transitive cascade invalidation of `prim:rot90` removed all three dependent generations cleanly.

### 2. Multi-Step Compositional Generalization on Brand-New Held-Out ARC-AGI-1 V2
On the newly frozen, never-inspected **50-task Held-Out V2** sample, the unified compositional solver solved **`3/50 (6%)`** — **two of which were genuine 2-step compositions discovered automatically**:
- `4c4377d9`: `SEQ(PRIM('flip_v'), PRIM('concat_v_flip'))`
- `67e8384a`: `SEQ(PRIM('concat_h_flip'), PRIM('concat_v_flip'))`
- `9dfd6313`: `PRIM('transpose')`

And unlike Cycle 13 (where `b=100` and `b=1000` tied), compositional synthesis now **scales with budget** on Dev 50 (`4/50` at `b=100` → `7/50` at `b=1000`). On Held-Out V2, `11/50` tasks hit `budget_exhausted`, `21/50` hit `unsupported_dim_change`, and `15/50` hit `missing_primitive_or_composition`.

### 3. Next Bottleneck for Cycle 15
The clearest remaining ceiling is **object-level relational program synthesis** (mapping extracted objects from input → output scenes and synthesizing per-object/conditional rules with goal-directed constraints so search doesn't burn 1,000 candidates blindly on `budget_exhausted` tasks).
