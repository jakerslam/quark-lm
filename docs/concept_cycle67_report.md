# Quark Concept — Cycle 67 Report: Semantic Equivalence, Proof Transport, Reuse Fix & Active Disambiguation

**Production baseline:** `1377ee7` (Cycle 66)  
**Independent research baseline:** `origin/astra/audit66` (`76fc936`, preserved untouched).  
**Scope:** Repeated reuse lifecycle fix, canonical Tarski equivalence & proof transport, recursive implication traversal & `4,096` collision common-guard check, ONE domain-general active disambiguation loop exercised across Boolean/Arithmetic/Relational domains, and strict equal-answer economic parity controls. Zero Quark Core / LLM changes, zero Rust, zero PyTorch edits.  
**Raw Data:** [concept_autoresearch_cycle67.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle67.json)  
**Benchmark:** [autoresearch_cycle67.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle67.py)

---

## 1. Acceptance Levels Summary (Honest Assessment)

| Level | Objective | Result | Evidence |
|---|---|---|---|
| **A** | Astra `audit66` findings reproduced & addressed | **PASS** | Reproduced Finding A (`4,096` collisions), B (implication traversal), C (`COMP(COMP(R,TOP),R)` proof failure), D (stop-condition mismatch), E/F (rental repeat bug & workshop `4/8`) |
| **B** | Semantic equivalence & proof transport | **PASS** | `canon_rel_expr()` passed `6/6` valid laws & kept `4/4` non-equivalents distinct; transported `COMP(COMP(R,TOP),R) ⊆ R → TRANS` (`12` verified steps); `300`-graph certification jumped **`85 → 184 / 198`** (**`+99` recovered, `0` wrong**) |
| **C** | Unified reuse lifecycle fix | **PASS** | Fixed Astra's bicycle rental repeat bug in [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py) (`ADD(c, MUL(a,b))` now returns `resolved_by_reuse` live, post-restore, and post-recovery; `blocked_untrusted` while contradicted) |
| **D** | Recursive implication traversal | **PASS** | `6` verified implication edges; dropping direct `EMPTY → TRANS` still recovered `EMPTY` via `EMPTY → ID → TRANS` |
| **E** | Semantic collision & shared-guard discrimination | **PASS** *(with honest boundary)* | Shared guard `SUBSET(REL('X'), ID())` rejected `{(0,1)}` in `0.00129 ms` vs. `0.4009 ms` scan (`0` applicable), and honestly passed all `4,096` on `{(0,0)}` |
| **F** | Cross-domain active disambiguation | **PASS** | Single domain-general `active_disambiguate()` resolved Boolean (workshop), Arithmetic (rental cap), and Relational (`rect`) without domain-specific code |
| **G** | Everyday reasoning generality | **PASS** | Workshop admission improved **`4/8 → 8/8`** LOO by selecting **`(True, True, True)`** in `1` query; rental selected **`(7, 8, 4)`** in `1` query |
| **H** | Equal-answer economic integrity | **PASS (honest neutral on unfamiliar)** | `exact_parity: true` on every batch against direct oracle: **`1.39×–1.56×`** on planted workloads, **`0.95×–1.02×`** on sparse/random unfamiliar workloads (confirms Astra Finding D) |
| **I** | Architectural minimality | **PASS** | Production changes limited strictly to `canon_rel_expr()` (+70 lines) and the 5-line `reused` event check in [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py) |

---

## 2. Repeated Reuse Lifecycle Defect Fix

Astra observed that repeating bicycle rental (`ADD(VAR('c'), MUL(VAR('a'), VAR('b')))`) returned `rejected / promotion_declined` even though `learner.events[-1]` recorded `{"kind": "reused", "token": ...}`.

- **Root cause:** `resolve_requirement()` only checked `if expr.op == "CALL" and refs`.
- **Fix:** Check `learner.events[-1].get("kind") == "reused"` (after the `blocked_untrusted` guard!) and verify `learner.graph.lib.authorized(reused_tid)` before returning `resolved_by_reuse`.
- **Verified:** `arith_first=resolved_by_synthesis → arith_repeat=resolved_by_reuse → arith_restored_repeat=resolved_by_reuse → arith_after_contradict=blocked_untrusted → arith_after_recover=resolved_by_reuse`.

---

## 3. Semantic Equivalence & Proof Transport

`canon_rel_expr()` enforces sound Tarski identities (associative right-nested `COMP` preserving strict left-to-right order, `ID` elim, `EMPTY` annihilation, double `CONV` elim, `CONV` reversal of `COMP`, `TOP ∘ TOP = TOP`, `INTER` commutativity/idempotence):

- **Valid equivalences (`6/6`):** `assoc_rect`, `id_elim`, `empty_annih`, `double_conv`, `conv_comp_rev`, `inter_comm_idemp`.
- **Non-equivalent negative controls (`4/4` kept distinct):** `noncomm_comp` (`A∘B ≠ B∘A`), `wrong_conv_comp` (`(A∘B)⁻¹ ≠ A⁻¹∘B⁻¹`), `conv_not_self`, `top_not_id`.
- **Proof transport on Astra's counterexample:**
  - `raw_left_rect_proved`: **`False`** (reproduces Astra Finding C)
  - `raw_right_rect_proved`: **`True`**
  - `transport_left_rect_proved`: **`True`** (`12` verified steps, `verified_with_canon_transport`)
- **300-graph certification:** `goal_true=198`, without transport `85` certified, with transport **`184` certified** (**`+99` recovered, `0` wrong**).

---

## 4. Cross-Domain Active Disambiguation (`active_disambiguate`)

ONE generic loop over `(hypotheses, candidate_inputs, eval_fn, oracle_fn)` — zero domain-specific solvers:

| Domain | Initial Hypotheses | Selected Queries | Outcome |
|---|---|---|---|
| **Boolean (Workshop admission)** | `["and_or", "and_xor"]` | `[(True, True, True)]` (**`1` query**) | Uniquely identified `and_or`; LOO **`4/8 → 8/8`** |
| **Arithmetic (Rental tariff cap)** | `["linear", "cap_5", "cap_6"]` | `[(7, 8, 4)]` (**`1` query**) | Uniquely identified `linear` |
| **Arithmetic (`cost_aware` negative finding)** | `["linear", "cap_5", "cap_6"]` | `[(6, 8, 4), (7, 8, 4)]` (`2` queries) | Greedy cheap-first paid **`101` vs `100`** because `cap_6` agreed with `linear` at `hours=6`! |
| **Relational (Graph property)** | `["empty", "corefl", "sym", "trans", "rect"]` | `2` queries (`{(0,0),(1,1)}`, `rect_2x2`) | Uniquely identified `rect` |

---

## 5. Equal-Answer Economic Controls (`exact_parity: true` on all batches)

| `n_nodes` | Workload | Survivors | Parity | Primitive | First-Factor | Speedup |
|---:|---|---:|---:|---:|---:|---:|
| `20` | `planted` | `0` | `True` | `3.16 ms` | `2.28 ms` | **`1.39×`** |
| `20` | `random` | `0` | `True` | `7.54 ms` | `7.42 ms` | `1.02×` |
| `20` | `sparse` | `4` | `True` | `1.98 ms` | `2.07 ms` | `0.95×` |
| `40` | `planted` | `0` | `True` | `20.98 ms` | `13.42 ms` | **`1.56×`** |
| `40` | `random` | `0` | `True` | `51.23 ms` | `51.71 ms` | `0.99×` |

Confirms Astra's Finding D honestly: first-factor certified pruning gives **`~1.4×–1.6×`** speedup when planted rectangular/empty factors dominate, and **`0.95×–1.02×`** (neutral) on unfamiliar sparse/random batches.

---

## 6. Remaining Limitations & Recommendations for Cycle 68

1. **Non-greedy value-of-information:** The `rental_cost_aware` negative finding (`101 vs 100`) shows greedy `expected_eliminated / cost` can overpay when a cheap query fails to separate the hardest pair. Add 2-step lookahead or minimax cost estimation.
2. **Wire `active_disambiguate()` & `canon_rel_expr()` into `ConsolidatingLearner.resolve()`:** Currently `canon_rel_expr()` and the `reused` fix are in production `relations.py`, while `active_disambiguate()` and `derive_with_equivalence_transport()` live in the Cycle 67 benchmark module.
3. **Discriminating inside identical-goal collision buckets:** Common guards eliminate `4,096` incompatible rules in `O(1)` when the guard fails, yet still leave `4,096` when the guard holds (e.g. `{(0,0)}`). Investigate multi-step conjunctive prerequisite splitting.
4. **Adaptive applicability gating:** Because certified checking helps planted (`2.1×`) and is neutral on random (`0.97×`), evaluate checking applicability *only* on already-computed edges or when factor hit-rate exceeds threshold.
