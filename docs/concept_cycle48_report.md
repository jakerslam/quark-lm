# Quark Concept — AutoResearch Cycle 48 Report
**Autonomous Structural Factorization and Compiled Intelligence**

- **Engine baseline:** `b805527` (Cycle 47)
- **Research baseline:** `ff4a45f` (Astra's pre-Cycle 48 Siege artifacts, preserved untouched: [concept_pre48_astra_siege.md](concept_pre48_astra_siege.md), [concept_pre48_controls.md](concept_pre48_controls.md), [pre48_factor.py](../concept/benchmarks/pre48_factor.py), [concept_pre48_factor.json](concept_pre48_factor.json))
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **Updated / new modules:**
  - [higher_order.py](../concept/tokens/higher_order.py) — fixed abstraction-specific `min_support` counting in `discover_recursive_abstractions()` (two-pass aggregation per generalized template, deduplicating identical source expressions, removing premature `seen_tpls` poisoning).
  - [compile_ho.py](../concept/tokens/compile_ho.py) — minimal verified compilation (`compile_bound_ho`, `verify_compiled_parity`) lowering bound `INVOKE` calls directly to first-order `CALL`s without primitive expansion.
  - [autoresearch_cycle48.py](../concept/benchmarks/autoresearch_cycle48.py) — Cycle 48 verification suite.
- **JSON artifacts:**
  - [concept_cycle48_min_support.json](concept_cycle48_min_support.json)
  - [concept_cycle48_compilation.json](concept_cycle48_compilation.json)
  - [concept_autoresearch_cycle48.json](concept_autoresearch_cycle48.json)

---

## 1. Abstraction-Specific `min_support` Fix

Fixed Astra's confirmed defect in `discover_recursive_abstractions()`:

| Test Case (`min_support = 3`) | Expected | Result |
|---|---|---:|
| 2 reciprocal + 3 unrelated `ADD` neighbors | Rejected (`0` promoted) | **`True`** |
| 2 distinct reciprocal + 1 duplicate copy | Rejected (`0` promoted) | **`True`** |
| 3 genuinely distinct reciprocal supports | Accepted (`support_count = 3`) | **`True`** |

---

## 2. Minimal Verified Compiled Intelligence (`compile_ho.py`)

Lowers bound `tok:ho:recip` (`F(G(x)) + G(F(x))`) directly to:

`ADD(CALL(sq, CALL(a1, VAR('x'))), CALL(a1, CALL(sq, VAR('x'))))`

without expanding `sq` or `a1` into primitives:
- **Differential parity (poly, incl. `0`, `-7`, `1/3`):** **`6/6` OK (`0` mismatches)**.
- **Differential parity (rational `1/(x+20)`, incl. `x=-20` `division_by_zero`):** **`5/5` OK (`1` error matched, `0` mismatches)**.
- **Safety refusal on excluded binding:** **`True`** (`invalid_callable_binding`).
- **Warm median execution (3 batches × 100 reps, no memo):** HO wrapper **`35.71 µs`** → compiled first-order **`25.10 µs`** (**`1.42×` faster**); compile time **`10.67 µs`**.

---

## 3. Preserved Astra Factorization & Planning Controls (`ff4a45f`)

- Supplied supporting programs (Stage B): `learned repeated slots` **`8/8`** (`28,846` ops / `52.04 ms`) vs `independent slots` **`4/8`** (`136,315` ops / `201.22 ms`) vs `no template` **`3/8`** (`167,939` ops / `225.05 ms`).
- Shape-informed direct pair bank (supplied decomposition): `free complement` `8/8` (`15.05 ms`) vs `reversed pair` `8/8` (`14.86 ms`).
- Negative control (simple additive `F(x)+G(x)` from `c9be9f6`): preserved; first-order matches HO under matched entry points.

---

## 4. Honest Caveats

1. **Bootstrap gap for coupled structures (Stage C):** Fully autonomous discovery of `F(G(x))+G(F(x))` *without* supplied supporting compositions remains open — ordinary search must first construct multiple reciprocal solutions before `discover_recursive_abstractions()` can mine their repeated-slot constraint.
2. **Test governance:** Per Cycle 48 Section 39, relaxed Cycle 47's unit test so it no longer requires `A_scheduler_without_H` to fail; it now checks correctness, actual execution of `H`, and lower `ops` for `B_scheduler_with_H`.
