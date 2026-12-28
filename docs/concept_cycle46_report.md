# Quark Concept — AutoResearch Cycle 46 Report
**Unified Constraint Engine and Progressive Intelligence Isolation**

- **Baseline commit:** `86eb025` (Cycle 45)
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **Updated / new modules:**
  - [req_solver.py](../concept/tokens/req_solver.py) — consolidated symbolic & contextual recursive search into ONE shared engine (`_run_unified_core`) driven by pluggable `SemanticBackend`s (`PolyBackend`, `VectorBackend`). Added `NONZERO` partial-requirement sentinel (`0 / b = 0` → `NONZERO`, distinct from `0 * b = 0` → `UNCONSTRAINED`), explicit vector-length validation (`ValueError`), progressive `domain_snapshots`, MRV + occurrence-count variable selection, and `solve_unified_requirements()`.
  - [higher_order.py](../concept/tokens/higher_order.py) — `bind_higher_order_autonomously()` now invokes `solve_unified_requirements()`, seamlessly transitioning from `poly` → `vector` without manual benchmark selection.
  - [autoresearch_cycle46.py](../concept/benchmarks/autoresearch_cycle46.py) — Cycle 46 verification suite.
- **JSON artifacts:**
  - [concept_cycle46_mixed_evidence.json](concept_cycle46_mixed_evidence.json)
  - [concept_cycle46_domain_isolation.json](concept_cycle46_domain_isolation.json)
  - [concept_cycle46_live_dup_arg.json](concept_cycle46_live_dup_arg.json)
  - [concept_cycle46_nonzero_checks.json](concept_cycle46_nonzero_checks.json)
  - [concept_autoresearch_cycle46.json](concept_autoresearch_cycle46.json)

---

## 1. Unified Mixed-Evidence Reasoning (`p1(x) + 1/(x+20)`)

Through the **ordinary** `bind_higher_order_autonomously()` entry point:
- Automatically attempted `PolyBackend` first, detected unsupported rational target, and seamlessly transitioned to `VectorBackend` on the **exact same `_run_unified_core`**.
- **Solved:** **`True`** | **Backend:** `vector` | **Evals:** **`1`** | **Charged ops:** **`80`** | `propagations = 5, anchor_trials = 10`.

---

## 2. Progressive Candidate-Domain Isolation Trace

On `2F(x) − 3G(x)` over 25 competing quadratics (`backend = poly`):
- `initial_eligible`: **`25`**
- `index_lookup:operation_1` (successful anchor): **`1`** (`narrowed_to_one = True`, `ok = True`).

---

## 3. Live Duplicate-Argument Consistency Pruning

On `F(G(x))` with odd/asymmetric target `(2x+1)+3` and `sq` ($x^2$) in the eligible pool:
- `dup_arg_pruned = 1` (pruned `G=sq` immediately because `G(-2) == G(2) == 4` while `T(-2) ≠ T(2)`).
- **Solved:** **`True`** | **Evals:** **`1`** | **Charged ops:** **`44`**.

---

## 4. `NONZERO` Domain Restriction & Vector-Length Validation

All **`5/5`** checks passed:
- `0 / b = 0` → **`NONZERO`** (Cycle 45's `UNCONSTRAINED` tightened accurately; `autoresearch_cycle45.py` updated to match).
- `NONZERO` rejects `0` and accepts `3`; `UNCONSTRAINED` accepts `0`.
- Incompatible vector lengths raise explicit `ValueError` instead of truncating via `zip()`.

---

## 5. Honest Caveats

1. **Candidate-domain filtering in `VectorBackend`:** Currently scans eligible IDs directly when `lookup_for_req()` returns `None`. Adding contextual signature hashing for non-polynomial libraries remains open.
2. **Causal higher-order advantage:** As preserved in `c9be9f6`, testing coupled structures like `F(G(x)) + G(F(x))` under matched entry points remains the decisive open experiment for establishing a causal higher-order win over first-order search.
