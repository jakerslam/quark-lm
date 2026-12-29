# Quark Concept — Cycle 77 Report
## Intellectual Investment & Self-Regulating Knowledge Growth

**Production baseline:** `35e15c9` (Cycle 76)  
**Independent research baseline:** `origin/astra/dogfood76` (`ca3b648`, preserved untouched)  
**Scope:** Pure Python only; zero Rust, zero PyTorch edits, zero Quark Core / LLM changes, zero new neural ranking.  
**Data artifact:** [concept_autoresearch_cycle77.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle77.json)  
**Benchmark script:** [autoresearch_cycle77.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle77.py)

---

## 1. Executive Summary

Cycle 77 directly resolved the computational-debt bottlenecks exposed by Astra's `dogfood76` audit (`ca3b648`) with **zero new engines, zero second stores, and zero new epistemic authorities**. **All four gates passed:**

1. **Gate 1 — Persistent Failed-Investigation Memory (`passed_gate1 = true`):**
   - Added `DependencyLedger.failed_proofs` (omitted from `to_dict()` when empty; safely sanitized on `from_dict()`; **strictly scheduling metadata — never authorizes mathematical exclusion or falsity!**).
   - Across 8 repeated identical requests:
     - **Cycle 76 (no memory):** `[26, 11, 11, 11, 11, 11, 11, 11]` (**`77` wasted repeated failed prover calls!**).
     - **Cycle 77 (in-memory):** `[26, 6, 0, 0, 0, 0, 0, 0]` — request 2 reconsidered only the 6 goals that gained new helpers during request 1, then requests **3–8 issued `0` failed prover calls (`11/11` skipped!)**.
     - **Fresh Python subprocess v32 restore:** `[26, 6, 0, 0]` (**`0` calls, `11` skipped across fresh interpreters!**).
   - Selective reconsideration passed all controls: unrelated token kept skips (`true`), increased `max_direct_steps` triggered reconsideration (`true`), and corrupted `failed_proofs` records were safely dropped on restore (`true`).
2. **Gate 2 — Library-Growth Scaling & Canonical Deduplication (`passed_gate2 = true`):**
   - Added sound **positive-observation short-circuit pre-filtering** (`pos_prefilter=True`) inside `_synthesize_conjunction_guided()`: atoms failing any positive observation are dropped *before* evaluating `neg_graphs` or enumerating `C(N, k)` combinations.
   - On Astra's fixed unsuccessful disjunction probe (`sym ∨ dense`) from **`N = 15 → 64` competing expressions**:
     - At **`N = 32`**: **`5,488 → 14` exams (`392.0×` fewer)**, **`46.54 ms → 5.20 ms` (`9.0×` faster)**.
     - At **`N = 64`**: **`43,744 → 14` exams (`3,124.6×` fewer)**, **`236.62 ms → 7.87 ms` (`30.1×` faster!)**.
   - Added **canonical deduplication on promotion** (`dedup_canonical=True`): `dense ∧ r3` now reuses `tok:b:dense` (`resolved_by_reuse`) instead of registering a duplicate digest ID (`dedup_reused_tok_b_dense = true`).
3. **Gate 3 — Selective Investment (`passed_gate3_and_4 = true`, honest vs. `never_discover`):**
   - On an 8-request mixed stream with repeated reuse & distinct acquisitions:
     - `always_c76`: `33` prover calls, **`494.92 ms`**, `11` tokens, `15` certs.
     - **`selective_c77`** (skip reuse hits + `failed_proofs` memory): `31` prover calls, **`249.20 ms` (`1.99×` faster!)**, `11` tokens, **`15` certs (identical!)**.
     - `never_discover`: `0` prover calls, **`45.33 ms`**, `11` tokens, `0` certs.
   - *Honest economics note:* `selective_c77` cuts unconditional discovery cost in **half**, yet still trails `never_discover` (`249.20 ms` vs. `45.33 ms`) on short 8-request streams where the 15 certs haven't yet amortized across long selection streams.
4. **Gate 4 — Representation-Independent Converse Orientation (`conv_sym = true`):**
   - With `match_live_atoms_only=True` and `include_converse_orientations=True`, original orientation (`SUBSET(R, CONV(R))`) autonomously discovered the converse-flipped symmetry goal **`SUBSET(CONV(R), R)`** without external orientation selection or exploding the goal grammar.

---

## 2. Gate 2 — Library-Growth Scaling (`sym ∨ dense` Unsuccessful Probe)

| Library Size (`N`) | Cycle 76 Exams (ms) | Cycle 77 Exams (ms) | Exam Reduction | Speedup |
|---:|---:|---:|---:|---:|
| `15` | `575` (`9.77 ms`) | **`7`** (`2.23 ms`) | `82.1×` | `4.4×` |
| `20` | `1,350` (`18.66 ms`) | **`7`** (`2.87 ms`) | `192.9×` | `6.5×` |
| `24` | `2,324` (`24.25 ms`) | **`7`** (`3.23 ms`) | `332.0×` | `7.5×` |
| `28` | `3,682` (`33.49 ms`) | **`14`** (`4.04 ms`) | `263.0×` | `8.3×` |
| `32` | `5,488` (`46.54 ms`) | **`14`** (`5.20 ms`) | `392.0×` | `9.0×` |
| `64` | **`43,744`** (`236.62 ms`) | **`14`** (`7.87 ms`) | **`3,124.6×`** | **`30.1×`** |

---

## 3. Honest Level A–L Assessment

| Level | Criterion | Status | Summary |
|---|---|---|---|
| A | Identical unsuccessful investigations recognized | **Pass** | `dep_ledger.failed_proofs` persists in v32 JSON |
| B | Redundant investigation expenditure eliminated | **Pass** | Repeats 3–8 drop `11 → 0` calls (in-memory & fresh subprocess) |
| C | Relevant changes trigger reconsideration | **Pass** | New helper (call 2: `6` calls) & increased `max_direct_steps` reconsider |
| D | Irrelevant changes do not wipe history | **Pass** | Unrelated token retains existing skips (`unrel_kept_skips=true`) |
| E | Requirement-conditioned construction cuts growth | **Pass** | `43,744 → 14` exams (`3,124.6×`), `236.62 → 7.87 ms` (`30.1×`) at `N=64` |
| F | Useful intelligence & generalization preserved | **Pass** | Positive-obs filter is 100% sound for conjunctions; `tok:b:dense` deduped |
| G | Investment declines unproductive opportunities | **Pass** | Skips reuse hits & known-failed pairs (`494.92 → 249.20 ms`, `1.99×`) |
| H | Ordinary reasoning triggers justified discovery | **Pass** | Cycle 73–74 `auto_discover_on_cost` preserved & regressed |
| I | Acquired relationships beyond conventional caching | **Partial** | Exact `failed_proofs` memory is conventional caching; generalized applicability-based failure skipping remains Cycle 78 |
| J | Equivalent representations accessible | **Pass** | `include_converse_orientations=True` discovers `CONV(R) ⊆ R` from `R ⊆ CONV(R)` |
| K | History & integrity survive restoration | **Pass** | Subprocess `[26, 6, 0, 0]`; corrupted entries safely dropped |
| L | Expenditure improves vs. retained-expr baseline | **Partial (honest)** | Beats `always_c76` by **`1.99×`**, still trails `never_discover` (`249.20` vs `45.33 ms`) on short streams |

---

## 4. Prioritized Recommendations for Cycle 78

1. **Generalize `failed_proofs` beyond exact `(premise_key, goal_key)` pairs** using verified implication/applicability families (e.g., if `A` fails to prove `G` and `B` is weaker than `A`, skip attempting `B ⇒ G`!).
2. **Integrate demand-driven `match_live_atoms_only` + `include_converse_orientations` into `auto_discover_on_cost`** so ordinary cost-triggered discovery focuses exclusively on consequences that can actually prune live atoms.
3. **Evaluate cumulative amortization on long 32–128 request mixed streams** combining Cycle 77's `pos_prefilter` + `dedup_canonical` + `failed_proofs` against `never_discover`.
4. **Extend `pos_prefilter` / dual synthesis to disjunctions and same-RHS conjunctions** (`(A ⊆ R) ∧ (B ⊆ R)`).
