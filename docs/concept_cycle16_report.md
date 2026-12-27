# Quark Concept — AutoResearch Cycle 16 Report: Selective Cognitive Activation & Intelligence Compounding

**Baseline:** `1412848` (Cycle 15)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)  
**Autopsy:** [concept_cycle15_evaluation_autopsy.md](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_cycle15_evaluation_autopsy.md)

## Summary of Executed Results

| Experiment | Metric | Result |
|---|---|---:|
| **3-Gen Recursive Recovery** | `G1 → G2 → G3` autonomous promotion | **`['tok:g1_0'] → ['tok:g2_1'] → ['tok:g3_2']`** (`depth=3`) |
| Unseen `color=8` depth-3 solve | Recursive vs fresh depth-3 (`b=500`) | **`True (1 cand)`** vs **`False (500 cands)`** |
| Cross-process JSON restore (`1,959 B`) | Integrity, unseen solve, cascade invalidation | **`ok=True`, `issues=[]`, `cascade=['tok:g1_0','tok:g2_1','tok:g3_2']`** |
| Selective Activation (`b=25`, `empty / unindexed / selective`) | Global cands / relevant cands (`tok_used`) | `42 / 120 / 77` global · `76 (0) / 12 (4) / 12 (4)` relevant |
| **Interference Scaling (`b=25`, `0 → 100` distractors)** | Unindexed vs Selective accuracy | **`1.0/1.0/1.0/0.0/0.0`** vs **`1.0/1.0/1.0/1.0/1.0`** |
| **Corrected Leak-Free ARC-AGI-1** (`b=1000`, 0 leakage) | Dev / V1 / V2 / V3 | **`7/50` / `1/50` / `3/50` / `6/50`** (`tok_used=0`) |
| Unseen-input guidance (40 genuinely unseen grids) | Blind / Effect-guided / Neural ranker | `39/40 (4,739)` / **`39/40 (2,871)`** / **`38/40 (1,839)`** |
| MacBook Profile V8 (3 fresh subprocesses) | `all_succeeded` / median solve / peak RSS | **`True` / `1.94ms` / `20.86 MiB` / `torch=False`** |

## Key Findings

### 1. Root Cause of Cycle 15's Gen-3 Regression Found & Fixed
`_infer_arg_type()` in [anti_unify.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/anti_unify.py) tagged `CALL('tok:g1_0', 4)`'s integer argument as `'int'` instead of `'color'`, causing descriptor probes and `synthesize_compositional` to skip `tok:g2_1`. Fixing that 2-line rule restored full **Gen 1 → Gen 2 → Gen 3** autonomous acquisition (`depth=3`, `1` cand vs `500` fresh-failed).

### 2. Selective Activation Eliminates Distractor Collapse Up to 100 Executable Distractors
Under a tight `25`-candidate budget with `0, 3, 10, 30, 100` supplied executable distractor tokens:
- **Unindexed** collapses from `1.000 → 0.000` at `30` and `100` distractors.
- **Selective (`SelectiveCognitiveIndex`)** stays at **`1.000`** across the entire `0 → 100` sweep while **still retrieving and exploiting relevant tokens** (`12` cands, `tok_used=4/4` vs `76` for empty = **`6.3×` fewer**).

### 3. External ARC Scores Confirmed Under Strictly Leak-Free Protocol
`solve_arc_task_leak_free(demos, test_inputs, ...)` in [selective_activation.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/selective_activation.py) **never receives hidden test outputs** and commits one program for all test inputs. All four historical scores held exactly: Dev `7/50 (14%)`, V1 `1/50 (2%)`, V2 `3/50 (6%)`, V3 `6/50 (12%)`. Protected by a mandatory regression test in [test_concept.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tests/test_concept.py).

### 4. Honest Remaining Bottleneck
Across all four ARC splits, `tok_used=0` — our acquired tokens remain color-masked grid rotations/shifts rather than general object-level relational rules. Unlocking real external acquired-intelligence benefit requires **relational abstraction acquisition over extracted objects** (moving, aligning, copying, and recoloring objects relative to reference entities).
