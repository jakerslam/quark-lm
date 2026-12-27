# Quark Concept — AutoResearch Cycle 31 Report

**Title:** Foundational Architecture Consolidation  
**Baseline:** `96f3e06` (Cycle 30)  
**Scope:** Pure Python, zero Rust, zero PyTorch, zero Core changes.

## Executive Summary

Cycle 31 audited and resolved the two foundational architectural flaws exposed in Cycle 30:

1. **Part A — Canonical Intelligence Storage (`concept/tokens/canonical_dag.py`):**
   - **Autopsy:** Cycle 30's `active`/`archive` split kept every byte inside the envelope, stored 24-hex-char SHA256 digests in every `{"ref": ...}`, duplicated `original` ASTs on every source (`12,791 B` @ 300), and inlined identical `validation` arrays (`53,291 B` @ 300 — 43.5% of total bytes!).
   - **Fix:** Unified content-addressed, integer-indexed DAG with string interning, shared evidence pool, and incremental history deltas — NO duplicate `original` ASTs, ALL metadata inside one serialized envelope.
   - **Result:** Exceeded the 50% reduction target by a massive margin across ALL redundant workloads with **100% lossless AST + evidence + history round-trip verification (`20/20` Tournament rows)**.

2. **Part B — Causal Cumulative Learning (`concept/tokens/constructive_reasoner.py`):**
   - **Autopsy:** On real saved Cycle 30 checkpoint-100 states (`75` forks across 3 suites × 3 seeds), **`46/75` (61.3%)** failures were `new_definition_not_retrieved` caused by `BehaviorIndex.retrieve(..., limit=12)` crowding out newly promoted tokens!
   - **Fix:** Added minimal opt-in `recent_reserve` parameter to `Constructor` (default `0`, preserving Cycle 30 baseline 100%) reserving slots for recently promoted same-domain tokens.
   - **Result:** Eliminated retrieval crowding completely (**`46/75 → 0/75`**) and lifted checkpoint-100 causal contributions from **`0/75` → `6/75`** (`3/18` on `confirmation` and `3/18` on `confirmation_v2`).

## Part A — Storage Autopsy & Tournament @ 300 Sources

| Workload | Naive | Cycle 30 Complete | **Cycle 31 Canonical DAG** | vs Cycle 30 | vs Naive | Gzip | Unique Nodes | Unique Evidences | Round-Trip |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **`repeated`** | `69,191 B` | `122,461 B` | **`9,616 B`** | **`−92.2%`** | **`−86.1%`** | `2,158 B` | `5` | `1` | `True` |
| **`parameterized`** | `71,273 B` | `127,799 B` | **`16,334 B`** | **`−87.2%`** | **`−77.1%`** | `3,025 B` | `48` | `35` | `True` |
| **`mixed`** | `69,160 B` | `149,138 B` | **`33,988 B`** | **`−77.2%`** | **`−50.9%`** | `4,762 B` | `331` | `120` | `True` |

### Byte-Level Breakdown of Cycle 30 `repeated` @ 300 (`122,461 B` Complete)

| Component | Bytes | Share |
|---|---:|---:|
| Inline `validation` arrays | `53,291 B` | 43.5% |
| Source `body` & `domain` | `20,891 B` | 17.1% |
| `events` log | `17,291 B` | 14.1% |
| Source `provenance` & evidence count | `15,191 B` | 12.4% |
| Duplicate `original` AST | `12,791 B` | 10.4% |
| Actual unique AST `nodes` | **`170 B`** | **0.1%** |

## Part B — Causal Learning Autopsy & Interventions (75 Real Checkpoint-100 Forks)

| Config | Contributions | `new_definition_not_retrieved` | `retrieved_without_execution` | `no_new_implementation` | `no_measured_gain_over_control` | `no_measured_gain_over_ablation` |
|---|---:|---:|---:|---:|---:|---:|
| `recent_reserve=0` (Cycle 30) | **`0 / 75`** | **`46`** | `25` | `3` | `0` | `1` |
| **`recent_reserve=8` (Cycle 31)** | **`6 / 75`** | **`0`** | `58` | `3` | `8` | `0` |
| **`recent_reserve=16` (Cycle 31)** | **`6 / 75`** | **`0`** | `58` | `3` | `8` | `0` |

### Honest Next Bottleneck

Eliminating retrieval crowding (`46/75 → 0/75`) immediately exposed **`retrieved_without_execution: 58/75`** as the dominant remaining bottleneck: newly acquired tokens are now retrieved on **100% (`72/72`)** of promoted forks, but `Constructor.solve()` only tries them via `CALL(tok, *leaves)` and never injects them as forward anchors/sub-goals inside `descend()`.

## Core Readiness

**Core remains unchanged.** The dominant failures were native architectural issues (retrieval crowding and missing candidate composition), NOT ranking failures over already-generated candidates.

## Acceptance Summary

| Gate | Status | Notes |
|---|---|---|
| Storage ≥50% reduction (`repeated @300`) | **Passed** | **`−92.2%` vs Cycle 30** (`−86.1%` vs Naive) |
| Lossless AST, evidence & history recovery | **Passed** | `20/20` Tournament rows verified |
| Retrieve newly promoted tokens @ ckpt-100 | **Passed** | `new_definition_not_retrieved`: `46 → 0` |
| Causal contribution improvement @ ckpt-100 | **Passed** | `0/75 → 6/75` (`3/18` confirmation, `3/18` confirmation_v2) |
| Composition of retrieved tokens (`58/75`) | **Open (Next)** | Primary remaining bottleneck |
| Concept & Core regression suites | **Passed** | See commit test run |

## Artifacts

- [concept/tokens/canonical_dag.py](../concept/tokens/canonical_dag.py)
- [concept/tokens/constructive_reasoner.py](../concept/tokens/constructive_reasoner.py)
- [concept/benchmarks/autoresearch_cycle31.py](../concept/benchmarks/autoresearch_cycle31.py)
- [docs/concept_canonical_architecture.md](concept_canonical_architecture.md)
- [docs/concept_cycle31_storage_autopsy.json](concept_cycle31_storage_autopsy.json)
- [docs/concept_cycle31_storage_tournament.json](concept_cycle31_storage_tournament.json)
- [docs/concept_cycle31_causal_autopsy.json](concept_cycle31_causal_autopsy.json)
- [docs/concept_cycle31_marginal_experiment.json](concept_cycle31_marginal_experiment.json)
- [docs/concept_autoresearch_cycle31.json](concept_autoresearch_cycle31.json)
