# Concept AutoResearch Cycle 51 — Minimum Sufficient Activation & Organizational Intelligence

Baseline: `d89b203` (Cycle 50) · Pre-Cycle 51 preservation commit: `04b8e25` · Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle51` · Raw data: [concept_autoresearch_cycle51.json](concept_autoresearch_cycle51.json).

## Summary

Cycle 51 resolved three foundational defects and mechanisms identified in Astra's pre-Cycle 51 Siege ([pre-51 activation](concept_pre51_activation.md), [pre-51 executable](concept_pre51_executable.md)):

1. **Verified rewritten deduplication alias persistence** in [`constructive_reasoner.py`](../concept/tokens/constructive_reasoner.py): `_restore_verified_original_aliases()` recovers original canonical signature keys after executable restructuring + native `restore()`, verified by persisted `"promoted"` events and exact `expand()` equality (never provenance strings). Result: **`0` missing aliases** across both exact (`4/4`) and parameterized (`6/6`) rewritten cohorts (down from `3/4` and `6/6` missing).
2. **Three-way exclusion separation** in [`unified_scheduler.py`](../concept/tokens/unified_scheduler.py): hard `excluded` (blocks token and transitive dependents) vs. search `deactivated` (excludes from exploratory candidate generation only; keeps token executable as a dependency of active parents). `property_index.find_poly_pair()` also respects `search_eligible`.
3. **In-place resumable requirement-driven activation** in [`unified_scheduler.py`](../concept/tokens/unified_scheduler.py): `resumable_activation=True` preserves `bank_by_vals`, `seen_exprs`, `goal_parents`, `prim_heap`, `acq_heap`, `_memo`, and remaining `Work` budget across expansion rather than restarting search.

## 1. Activation Tournament (6 arms × 7 tasks, matched budgets)

Identical 5 demonstrations, 2 held-out rows, 400 evals, and 100,000 charged operations per task. `rare_shift_recovery` (`1/(x+17)+1`) requires recovering an initially deactivated capability.

| Arm | Verified | Evals | Charged Ops | Expansions | Preserved `seen_exprs` | Rare Recovery |
|---|---:|---:|---:|---:|---:|---|
| `A_all_active` | 6/7 | 635 | 31,171 | 0 | 0 | Pass (165 ops) |
| `B_static_filter` | 5/7 | 984 | 23,435 | 0 | 0 | **Fail** (9,816 ops) |
| `C_goal_no_expand` | 5/7 | 984 | 23,440 | 0 | 0 | **Fail** (9,816 ops) |
| `D_restart_expand` (pre-51) | 6/7 | 672 | 25,813 | 2 | 0 | Pass (2,151 ops) |
| `E_resumable_expand` (**Cycle 51**) | **6/7** | **666** | **24,824** | 2 | **160** | **Pass (2,016 ops)** |
| `F_oracle` (ceiling reference) | 6/7 | 591 | 14,380 | 0 | 0 | Pass (30 ops) |

`E_resumable_expand` preserves full `6/7` accuracy (including rare recovery), cuts charged ops by **`−20.4%`** vs. `A_all_active`, and cuts charged ops by **`−3.8%`** vs. `D_restart_expand` while preserving **`160`** already-explored expressions. All arms missed `(x³+x)²` within 400 evals.

## 2. Rewritten Alias Persistence & Exclusion Separation

| Audit | Result |
|---|---|
| `exact` rewritten executable (`4` roots) | `native_missing_after_restore = []` (`ok=True`, `35` helper hits, rollback verified) |
| `parameterized` rewritten executable (`6` roots) | `native_missing_after_restore = []` (`ok=True`, `30` helper hits, rollback verified) |
| Hard `excluded={child}` | `parent_blocked_on_hard_exclude = True` |
| Search `deactivated={child}` | `parent_used_and_child_executed_when_deactivated = True` |

## 3. Scaling Probe (exact hit across `n = 10, 100, 1,000` offsets)

| `n` | Verified | Ops | Evals | Expansions | Query Median (ms) | Incremental Batch Build (ms) |
|---:|---|---:|---:|---:|---:|---:|
| 10 | True | 10 | 5 | 0 | 0.203 | 1.04 |
| 100 | True | 10 | 5 | 0 | 0.318 | 38.21 |
| 1,000 | True | 10 | 5 | 0 | 2.794 | 4,528.70 |

Query work stays constant at `10` ops / `5` evals on warm exact hits. Batch build cost grows superlinearly (dominated by repeated `BehaviorIndex` refresh during `promote()`), and query wall-clock reflects `set(all_ids)` construction over `n`.

## 4. Snowball Stream (3 × 4 tasks — negative result preserved)

| Arm | Verified | Block Ops | Total Ops | Lifecycle (ms) |
|---|---:|---|---:|---:|
| `A_all_active` | 12/12 (`[4,4,4]`) | `[770, 3418, 835]` | 5,023 | 61.98 |
| `E_resumable_expand` | 12/12 (`[4,4,4]`) | `[720, 5098, 5282]` | 11,100 | 120.53 |

Reproducing Astra's pre-51 finding honestly: on tiny libraries where all-active search succeeds cheaply, deferring tokens behind an 80-eval slice pays an overhead tax in later blocks. Minimum sufficient activation yields savings when distractors inflate exploratory search, not when libraries are already tiny.

## 5. Gate Classification

| Gate | Status | Evidence |
|---|---|---|
| Pre-51 artifact preservation | **Passed** | Separate commit `04b8e25` before engine edits |
| Rewritten dedup alias persistence | **Passed** | `0` missing across exact (`4/4`) and parameterized (`6/6`) |
| Hard exclusion vs. search deactivation | **Passed** | Transitive block on `excluded`; dependency execution preserved on `deactivated` |
| Resumable in-place expansion | **Passed** | `6/7`, `24,824` ops (`−20.4%` vs all-active, `−3.8%` vs restart), `160` seen exprs preserved |
| Rare capability recovery | **Passed** | `B_static`/`C_goal` fail `rare_shift_recovery`; `E_resumable` recovers in `2,016` ops |
| Exact-hit query scaling | **Partially demonstrated** | Constant `10` ops / `5` evals; build cost still superlinear (`4.53s` at `n=1000`) |
| Cumulative snowball stream gain | **Failed (negative result)** | `E_resumable` (`11,100` ops) > `A_all_active` (`5,023` ops) on tiny 3×4 stream |
| Learned organizational routing | **Not attempted** | Deferred to Cycle 52 (requires causal replay over matched streams) |
