# Quark Concept — AutoResearch Cycle 39 Report
**Canonical DAG Execution & Incremental Intellectual Compounding**

- **Baseline commit:** `ee45472` (Astra's dependency-replay autopsy & opt-in `CALL` memoization prototype)
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **Benchmark harness:** [autoresearch_cycle39.py](../concept/benchmarks/autoresearch_cycle39.py)
- **JSON artifacts:** [concept_cycle39_depth32.json](concept_cycle39_depth32.json), [concept_cycle39_promotion_profile.json](concept_cycle39_promotion_profile.json), [concept_cycle39_memo_diff.json](concept_cycle39_memo_diff.json), [concept_autoresearch_cycle39.json](concept_autoresearch_cycle39.json)

---

## 1. Root Cause Diagnosis (Eliminating All `O(2^depth)` Bottlenecks)

Astra's `ee45472` autopsy (`docs/dependency_replay.md`) established that at depth 14, `186,060` `CALL` visits contained only `2,173` distinct calls (`98.8%` redundant), and `285,096` arithmetic visits contained only `5,118` distinct operations (`98.2%` redundant). While `CALL` memoization cut depth-16 search ops from `212,932 → 4,328` (`−97.97%`), runs still timed out at depth 21 (>5s/stage).

Cycle 39 profiled and eliminated **five** distinct `O(2^depth)` bottlenecks via **opt-in** flags (preserving all existing defaults for backwards compatibility):

1. **`ConsolidatingLearner.promote(..., incremental=True)`** ([constructive_reasoner.py](../concept/tokens/constructive_reasoner.py)): replaced `self.graph.expand(body)` in `implementation_key()` and `digest()` with an `O(|body|)` canonical DAG signature (`_canonical_dag_key`).
2. **`RecursiveLibrary.add_source(..., skip_expand_check=True, eval_max_depth=..., memo=...)`** ([recursive_library.py](../concept/tokens/recursive_library.py)): skips redundant `normalize()`, `reuse()`, and double `self.expand()` verification while preserving `validate_tree()`, canonical `intern()`, provenance, evidence, and event logging.
3. **`validate_and_register_token(..., memo=...)`** ([bottom_up_synth.py](../concept/quantitative/bottom_up_synth.py)): passes a **fresh** per-validation memo dict (never shared with pre-registration library state) into `eval_math_expr`.
4. **`UnifiedScheduler(..., memoize_calls=True, eval_max_depth=...)`** ([unified_scheduler.py](../concept/tokens/unified_scheduler.py)): creates a fresh private `_memo` dict and `_cost_memo` dict **per `solve()` call** (never shared across library mutations or searches), memoizing both `eval_math_expr` and `expanded_op_cost()`.
5. **`unpack_recursive_library(..., incremental=True, eval_max_depth=...)` & `ConsolidatingLearner.restore(..., incremental=True, eval_max_depth=...)`** ([canonical_dag.py](../concept/tokens/canonical_dag.py)): replaces `graph.expand(body)` with an `O(|body| + |tokens|)` DAG acyclicity + arity check and memoized evidence verification, reducing depth-24 `restore()` from **`8.35s` → milliseconds**.

---

## 2. Experiment 1 — Full Persistent Depth-2..32 Acquisition Scaling

Three Cycle 37 families `(2, 3), (3, 1), (2, 1)`, `budget=400`, `op_cap=100,000`, `eval_max_depth=128`, schema v32 serialize → restore → verify **all** stages on held-out `x=5` → continued learning (stage `d+1`).

| Config | Depth | Completed | Seq Reuse Links | Total Evals | Total Ops | Search (ms) | Promo (ms) | Restore OK | Continued OK | Statuses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `diversity_memo_inc` | 2 | 3/3 | 3 | 46 | 412 | 2.5 | 1.5 | True | 3/3 | `registered` ×3 |
| `diversity_memo_inc` | 4 | 3/3 | 9 | 91 | 1,196 | 6.8 | 3.3 | True | 3/3 | `registered` ×3 |
| `diversity_memo_inc` | 8 | 3/3 | 20 | 216 | 5,592 | 34.3 | 13.5 | True | 3/3 | `registered` ×3 |
| `diversity_memo_inc` | 16 | **3/3** | 36 | 1,818 | 83,040 | 583.8 | 53.7 | **True** | 2/3 | `registered` ×3 |
| `diversity_memo_inc` | 32 | **0/3** | 37 | 2,308 | 106,752 | 776.6 | 68.8 | False | 0/3 | `search_failed` ×3 |
| `recent_first_memo_inc` | 2 | 3/3 | 3 | 46 | 412 | 2.3 | 1.3 | True | 3/3 | `registered` ×3 |
| `recent_first_memo_inc` | 4 | 3/3 | 9 | 82 | 668 | 5.9 | 3.1 | True | 3/3 | `registered` ×3 |
| `recent_first_memo_inc` | 8 | 3/3 | 21 | 154 | 1,540 | 18.2 | 11.8 | True | 3/3 | `registered` ×3 |
| `recent_first_memo_inc` | 16 | **3/3** | 45 | 298 | **4,364** | 87.3 | 40.6 | **True** | 3/3 | `registered` ×3 |
| `recent_first_memo_inc` | 32 | **3/3** | **93** | **586** | **14,692** | **343.2** | **182.6** | **True** | **3/3** | `registered` ×3 |

Key observations:
- **Without `recent_first`**, pure general `diversity_memo_inc` now passes **depth 16 at 3/3 (`83,040` ops)** — previously Cycle 37/38 failed at stage 14 after `434,332` ops.
- **With `recent_first`**, all three families complete **full persistent depth 32 (96 registered stages, 93/93 direct sequential reuse links)** in **0.53s total** (`343.2ms` search + `182.6ms` promo), restore **100% losslessly** under schema v32, verify all 96 stages on held-out inputs, and complete **stage 32 continued learning (`3/3`)**.

---

## 3. Experiment 2 — Incremental vs Full Promotion Profiling (`(2, 3)`)

| Depth | `incremental` | Stages | Status | Promo (ms) | Total (ms) | Speedup (Promo) | Serialized Bytes | Restored OK |
|---:|---|---:|---|---:|---:|---:|---:|---|
| 8 | `False` | 8 | `registered` | 11.4 | 18.1 | 1.0× | 4,687 | True |
| 8 | `True` | 8 | `registered` | 3.4 | 10.3 | **3.4×** | 4,658 | True |
| 16 | `False` | 16 | `registered` | 319.8 | 346.4 | 1.0× | 9,546 | True |
| 16 | `True` | 16 | `registered` | 13.2 | 40.2 | **24.2×** | 9,525 | True |
| 20 | `False` | 20 | `registered` | 2,224.1 | 2,267.9 | 1.0× | 13,234 | True |
| 20 | `True` | 20 | `registered` | **21.1** | **66.2** | **105.4×** | **13,223** | True |

---

## 4. Experiment 3 — Memoization Differential Verification

Compared `eval_math_expr(..., _memo=shared_memo)` against unmemoized `_memo=None` across linear, nested quadratic, duplicated branches, rational fractions, division-by-zero errors, mixed scopes, and depth limits `(1, 4, 16)`:
- **Checks:** `72` (`34` error cases)
- **Mismatches:** `0`
- **Fresh-memo mutation isolation verified:** `True` (a stale dict intentionally keeps pre-mutation `11`, while a fresh dict returns post-mutation `21`, confirming why `_memo` must never be shared across mutations).

---

## 5. Experiment 4 — Cycle 38 Diversity Regression Check (`10..1000`)

| Library Size | Solved | Evals | Ops | Time (ms) | Used Target |
|---:|---|---:|---:|---:|---|
| 10 | True | 15 | 1,020 | 4.46 | True |
| 30 | True | **6** | **124** | 1.78 | True |
| 100 | True | **6** | **124** | 1.75 | True |
| 300 | True | **6** | **124** | 1.85 | True |
| 1,000 | True | **6** | **124** | 2.17 | True |

---

## 6. Honest Caveats & Next Bottleneck

1. **`recent_first` vs unguided `diversity_memo_inc` at depth 32:** `recent_first` is a strong sequential prior that demonstrates the **execution, promotion, and persistence** stack cleanly scales to depth 32 (`3/3`, `14,692` ops, `182.6ms` promo). Without it, unguided `diversity_memo_inc` reaches `3/3` at depth 16 (`83,040` ops) and fails at depth 32 (`search_failed` — **retrieval/activation**, not execution or promotion, is now the bottleneck).
2. **`eval_max_depth=128`:** The default recursion guard remains `64`. Depth-32 chains pass `eval_max_depth=128` explicitly because the registered `CALL` wrapper reaches evaluator depth `65–66` (matching Astra's finding).
3. **Opt-in scope:** All Cycle 39 fast paths (`memoize_calls`, `incremental`, `skip_expand_check`) default to `False`, keeping historical behavior and tests intact.
4. **Sequential depth vs general DAG reasoning:** These benchmarks measure repeated single-variable linear chains. General multi-argument branching and cross-domain retrieval at depth 32 remain open for Cycle 40.
