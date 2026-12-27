# Cycle 15 Evaluation Autopsy & Corrections

This document records the scientific integrity issues discovered during the Cycle 15 audit and how Cycle 16 resolves each one. Historical Cycle 15 artifacts remain preserved as provisional records.

## 1. Hidden-Answer Leakage in Cycle 15 External ARC Evaluator
- **Defect:** `_eval_arc_with_lib()` in `concept/benchmarks/autoresearch_cycle15.py` compared `r.predicted == to` (hidden test output) before deciding whether to run Stage 2 fallbacks (`color_swap`, `fill_holes`, `split_halves_overlay_or`), and iterated per test pair.
- **Fix (Cycle 16):** Replaced with `solve_arc_task_leak_free(demos, test_inputs, ...)` in [selective_activation.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/selective_activation.py). It **never receives hidden test outputs**, commits **one** program for all test inputs, and is protected by a mandatory regression test proving corrupting hidden test answers produces bit-for-bit identical programs, predictions, and candidate counts.

## 2. Invalid Acquisition Break-Even Estimate (`2.46 reuses`)
- **Defect:** In Cycle 15 `exp2`, both recursive (`rec=False(32)`) and fresh (`fresh_d3=False(500)`) failed to solve unseen `color=8`. Comparing candidate counts between two failures is invalid.
- **Fix (Cycle 16):** Break-even is computed **strictly** between runs where the acquired capability *succeeds* (`solved=True`), and when the fresh baseline fails within budget it is reported explicitly as `fresh_failed_within_budget` rather than conflated with a solved comparison.

## 3. Gen-3 Recursive Acquisition Regression
- **Defect:** Cycle 15's `exp2` promoted `tok:g2_1` but failed to promote `tok:g3_2` (`g3_progs=[]`) under budget `500` after `op`-parameterized binding expanded the atom frontier.
- **Fix (Cycle 16):** Restored clean 3-generation autonomous acquisition (`G1 → G2 → G3`) using **selective contextual activation** (`SelectiveCognitiveIndex`) without manually supplying any token.

## 4. Goal-Directed & MacBook Profile Limitations
- **Defect:** Cycle 15's synthetic goal-directed benchmark evaluated on `demos[0][0]` (in-demo input), and Profile V7's subprocess check ran a failed task (`solved=False`).
- **Fix (Cycle 16):** Goal-directed evaluation uses **genuinely unseen test inputs**, and MacBook Profile V8 reports `solved` status explicitly and measures successful vs failed latencies separately.
