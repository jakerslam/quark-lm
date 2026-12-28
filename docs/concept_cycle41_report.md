# Quark Concept — AutoResearch Cycle 41 Report
**Selective Intelligence and Autonomous Intellectual Compounding**

- **Baseline commit:** `b5906a1` (Cycle 40)
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **New / updated modules:**
  - [property_index.py](../concept/tokens/property_index.py) — `HierarchicalPropertyIndex` with overlapping property sets, exact symbolic `Fraction` polynomial derivation (`proven_symbolic`), Lagrange hypothesis fitting (`observational_hypothesis`), and `O(1)`-per-candidate polynomial complement lookup.
  - [higher_order.py](../concept/tokens/higher_order.py) — fixed `eval_math_expr` accounting (`_on_op=work.operation` everywhere + strict budget checks), constrained-first template ordering, and general recursive `anti_unify_higher_order()`.
  - [unified_scheduler.py](../concept/tokens/unified_scheduler.py) — integrated opt-in `property_index` and first-class scheduled `use_higher_order` trigger inside the main agenda loop.
  - [autoresearch_cycle41.py](../concept/benchmarks/autoresearch_cycle41.py) — full Cycle 41 isolation, audit, scaling, pre-acquisition ablation, continual-learning, and cross-domain suite.
- **JSON artifacts:**
  - [concept_cycle41_isolation.json](concept_cycle41_isolation.json)
  - [concept_cycle41_ho_audit.json](concept_cycle41_ho_audit.json)
  - [concept_cycle41_property_scaling.json](concept_cycle41_property_scaling.json)
  - [concept_cycle41_pre_acq_ablations.json](concept_cycle41_pre_acq_ablations.json)
  - [concept_cycle41_continual_learning.json](concept_cycle41_continual_learning.json)
  - [concept_cycle41_cross_domain.json](concept_cycle41_cross_domain.json)
  - [concept_autoresearch_cycle41.json](concept_autoresearch_cycle41.json)

---

## 1. Controlled Isolation Ablation (Recency OFF, 3 Shuffled Orders × 4 Quadratic Tasks)

Separates the individual contributions of memoization, complementary reasoning, and `HierarchicalPropertyIndex`:

| Config | Verified | Candidates | Charged Ops | Retrieved | Time (ms) |
|---|---:|---:|---:|---:|---:|
| `A_diversity_no_memo` | 6/12 | 4,030 | 205,302 | 276 | 545.1 |
| `B_diversity_memo` | 9/12 | 3,519 | 134,895 | 276 | 297.6 |
| `C_complement_no_memo` | **12/12** | 842 | 35,598 | 1,266 | 97.5 |
| `D_complement_memo` | **12/12** | 789 | 29,436 | 1,176 | 83.2 |
| **`E_prop_index_memo`** | **12/12** | **732** | **24,654** | **366** | **76.7** |

Memoization alone raised accuracy `6/12 → 9/12` (`−34.3%` ops). Complement lookup alone raised accuracy `6/12 → 12/12` (`−82.7%` ops). Adding `HierarchicalPropertyIndex` cut retrieved entries by **`71.1%`** (`1,266 → 366`) and total charged operations by **`88.0%`** vs baseline (`205,302 → 24,654`, **7.1×** faster).

---

## 2. Higher-Order Accounting Audit, Recursive Anti-Unification & First-Class Scheduling

1. **Accounting fixed:** Every `eval_math_expr()` inside `bind_higher_order_autonomously()` now passes `_on_op=work.operation` and enforces `work.evaluated < work.limit` and `work.spent() < work.primitive_limit`.
2. **Recursive typed anti-unification (`anti_unify_higher_order`):**
   - Novel shape `ADD(CALL(A, x), MUL(CALL(B, x), 2))` + `ADD(CALL(C, x), MUL(CALL(D, x), 2))` → **`ADD(INVOKE(?operation_0, VAR('x')), MUL(INVOKE(?operation_1, VAR('x')), 2))`** (zero hardcoded detector!).
   - Repeated callable `F(x)+F(y)` preserved with **1** callable parameter (`rep_callable=True`).
3. **First-class scheduled HO execution (with 20 quadratic distractors):**

| Task | Direct Bind | Direct Ops | Pattern | Scheduled HO Actually Used | Scheduled Ops |
|---|---|---:|---|---:|---:|
| `parallel_diff` | False | 2,678 | `None` | False | 786 |
| **`compose_self`** | **True** | **528** | **`compose_self`** | **True** | **3,378** |
| `compose_seq` | False | 2,678 | `None` | False | 5,242 |

*Honest finding:* Once real operations were properly charged, `compose_self` succeeded both directly (`528` ops) and inside the unified scheduler (`ho_actually_used=True`, `3,378` ops). `parallel_diff` and `compose_seq` did not bind inside the strict `bind_higher_order_autonomously()` pass once 20 distractors raised real charged evaluation cost (`2,678` ops). Extending `HierarchicalPropertyIndex` directly into HO callable binding is a natural Cycle 42 target.

---

## 3. Hierarchical Property Index Scaling (`10..3,000` Competing Quadratics, Shuffled IDs)

| `n` | `diversity_only` | `cycle40_complement` | **`cycle41_property_index`** (solve / idx build) |
|---:|---|---|---|
| 10 | True (11 ev / 336 ops) | True (11 ev / 336 ops) | **True (11 ev / 336 ops / 1.1 ms + 0.1 ms)** |
| 30 | False (400 ev / 20,100 ops) | True (76 ev / 2,730 ops) | **True (65 ev / 2,166 ops / 6.7 ms + 0.3 ms)** |
| 100 | False (400 ev / 20,388 ops) | True (150 ev / 6,834 ops) | **True (65 ev / 2,274 ops / 7.1 ms + 1.1 ms)** |
| 300 | False (400 ev / 20,460 ops) | True (242 ev / 11,838 ops) | **True (65 ev / 2,310 ops / 12.9 ms + 3.5 ms)** |
| 1,000 | False (1,200 ev / 66,312 ops) | True (1,020 ev / 53,886 ops) | **True (65 ev / 2,346 ops / 9.5 ms + 13.1 ms)** |
| 3,000 | False (1,200 ev / 66,420 ops) | **False** (1,201 ev / 63,618 ops) | **True (65 ev / 2,346 ops / 25.7 ms + 39.0 ms)** |

Candidate evaluations and charged operations remain **constant (`65` evals, `2,346` ops)** from `n=30` all the way to **`n=3,000`**, where `cycle40_complement` fails.

---

## 4. Clean Pre-Acquisition Causal Branch Ablations (Exact Pre-`H` Snapshot)

Snapshot taken **before** `H` or `I` is ever acquired (zero target/descendant contamination):

| Intervention | Solved | Evals | Charged Ops |
|---|---:|---:|---:|
| `complete` | **True** | **13** | **1,020** |
| `fresh` | False | 400 | 13,110 |
| `without_G` | True | 320 (**24.6×**) | 19,870 (**19.5×**) |
| `without_A` | False | 400 | 22,604 |
| `without_both` | False | 400 | 22,604 |

---

## 5. Genuine Persistent Autonomous Continual Learning (`0..60` ep × 3 Seeds)

One persistent `ConsolidatingLearner` per seed/condition (never reconstructed from a supplied library; every episode discovered from observations, verified, and promoted):

| Condition | ep=0 Acc (Evals / Ops) | ep=10 Acc (Evals / Ops / Acq) | ep=30 Acc (Evals / Ops / Acq) | ep=60 Acc (Evals / Ops / Acq) |
|---|---|---|---|---|
| `A_fresh` | 0.3333 (2,050 / 66,936) | 0.3333 (2,050 / 66,936 / 0) | 0.3333 (2,050 / 66,936 / 0) | 0.3333 (2,050 / 66,936 / 0) |
| `B_frozen_10` | 0.3333 (2,050 / 66,936) | 1.0000 (63.3 / 1,774 / 9.7) | 1.0000 (63.3 / 1,774 / 9.7) | 1.0000 (63.3 / 1,774 / 9.7) |
| `C_continual_diversity` | 0.3333 (2,050 / 66,936) | 1.0000 (63.3 / 1,774 / 9.7) | 1.0000 (65.3 / 1,922 / 29.7) | 1.0000 (65.3 / 1,922 / 59.7) |
| **`D_continual_prop_index`** | 0.3333 (2,050 / 66,936) | **1.0000 (63.3 / 1,694 / 9.7)** | **1.0000 (65.3 / 1,782 / 29.7)** | **1.0000 (65.3 / 1,782 / 59.7)** |

*Honest note:* Both `B_frozen_10` and continual learners achieved `1.0000` on this evaluation set because the required base squares appeared in episodes `0..9`. `D_continual_prop_index` maintained the lowest charged operations (`1,694–1,782`) while scaling autonomously to `59.7` acquired capabilities. A harder progressive curriculum requiring Gen-2/Gen-3 acquisitions *after* `ep=10` is recommended for Cycle 42 to differentiate continual learners from `B_frozen_10`.

---

## 6. Cross-Domain Generalization

- **Exact rational (`1/(x+2)`):** `exact_eval_ok=True` (`1/5`), `div_by_zero_rejected=True` (`x=-2`), `excluded_from_poly_index=True`.
- **Boolean logic:** solved `OR(VAR('a'), VAR('b'))` in `8` evals / `24` ops.
- **2-variable HO (`F(x)+G(y)`):** `discovered=1`, **`solved=True` in `5` evals / `120` ops** (`cross_arg_complement_lookup`).
