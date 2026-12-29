# Quark Concept — Cycle 75 Report
## Semantic Relevance & Intellectual Discrimination

**Production baseline:** `e691c1f` (Cycle 74)  
**Independent research baseline:** `origin/astra/loop74` (`115d721`, preserved untouched)  
**Scope:** Pure Python only; zero Rust, zero PyTorch edits, zero Quark Core / LLM changes, zero new neural ranking.  
**Data artifact:** [concept_autoresearch_cycle75.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle75.json)  
**Benchmark script:** [autoresearch_cycle75.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle75.py)

---

## 1. Executive Summary

Cycle 75 directly tested Astra's `loop74` challenge — isolating **semantic applicability** and **requirement-conditioned relevance** from **structural substitution** — and repaired all three concrete production gaps Astra identified (`multi-relation` persistence, bounded longer proofs, and `k=1` accessible representatives). **All three production/discrimination gates passed, with an explicitly honest distinction between Outcome A and Outcome B:**

1. **Gate 1 — Semantic Applicability Catches Unsound Transfers Beyond Structural & Biased-Obs Controls (`passed_gate1 = true`, Outcome B):**
   - Noncommutative direction witness (`a ∘ b ∘ X` vs. identically shaped `c ∘ b ∘ X`) verified cleanly (`direction_witness_ok = true`).
   - On a biased diagonal/empty training set, finite observations **wrongly accepted** `TRANS` (`biased_obs_fooled_accepts_invalid_trans = true`). Verified semantic applicability **accepted** `corefl ⇒ TRANS` while **rejecting** `injective (R⁻¹ ∘ R ⊆ ID) ⇒ TRANS` and `injective ⇒ SYM`, confirmed by the concrete counterexample `{(0, 1), (1, 2)}`!
   - Verified three **pairwise semantically distinct** targets (`trans`, `sym`, `corefl`) with concrete distinguishing witnesses (fixing Cycle 74's equivalent-targets flaw).
2. **Gate 2 — Mixed 24-Task Transfer Stream (`fixed_negative = true`, honest Outcome A on obs-separable tasks):**
   - Adding observation-conditioned relevance **completely eliminated** the transfer-negative penalty: `harmful_vs_lexical: 4 → 0`, `wasted: 4 → 0`, `exams: 372 → 368` (vs. `structural_substitution` `378` / `4` harmful / `10` wasted, `primitive_lexical` `428`).
   - **Honest control result:** On observation-separable tasks, proof-free **`obs_conditioned_structural`** tied `semantic_plus_relevance` exactly (`368` exams, `0` harmful, `0` wasted) at **`0.09 ms` vs. `3.41 ms` (`38×` faster)**! Use observation filtering for relevance; reserve verified proof checks for universal validity/soundness where finite observations can be fooled (Gate 1).
3. **Gate 3 — All Three Astra `loop74` Production Defects Fixed (`passed_gate3 = true`):**
   - **6-role multi-relation v32 fresh subprocess restore:** Fixed `role, = token.param_names` → `*token.param_names` in [constructive_reasoner.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/constructive_reasoner.py) (**`multi_rel = true`**, 100% backward-compatible with single-role IDs).
   - **Bounded longer native proofs:** Added goal-directed `max_rhs_size = min(12, max(6, _rel_ast_size(goal.args[1]) + 2))` and skipped irrelevant `TOP`/`EMPTY` seeding when absent from `premise` & `goal` in [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py). Native `derive_implication_proof()` now proves and independently verifies **`H(ce)` (8 steps)**, **`H(ceb)` (10 steps)**, and **`H(ceba)` (12 steps)**! *(Also sped up Gate 2's proof-guided arms by `2.7×–3.2×`!)*
   - **Accessible `k=1` representative:** `_synthesize_conjunction_guided()` now checks single-atom representatives (`k=1`) before `k ≥ 2`, ensuring pruning `A ∧ B` never hides `A` (`k1_rep = true`).
4. **Gate 4 — Warm Bitmask Cache Cleanup (`N = 128`):**
   - Skipping `tok_vecs` re-evaluation when `derived_bits_cache` already holds `ct` dropped warm `helper_first` latency at `N=128` from **`574.01 ms → 44.58 ms` (`12.88×` speedup, `0` re-evals, `130` cache hits, `1` verified composed reuse)!**

---

## 2. Gate 2 — Mixed 24-Task Transfer Stream (8 Valid+Relevant, 8 Valid-Irrelevant, 8 Unrelated)

| Arm | Total Exams | Harmful vs. Lexical | Irrelevant Wasted | CPU (ms) |
|---|---:|---:|---:|---:|
| `primitive_lexical` | `428` | `0` | `0` | `0.02` |
| `structural_substitution` *(Astra baseline)* | `378` | `4` | `10` | `0.07` |
| `verified_proof_only` *(Cycle 74 blind proof)* | `372` | `4` | `4` | `8.93` |
| **`obs_conditioned_structural`** *(proof-free)* | **`368`** | **`0`** | **`0`** | **`0.09`** |
| **`semantic_plus_relevance`** | **`368`** | **`0`** | **`0`** | `3.41` |

**Scientific interpretation (clear separation of two roles):**
- **Relevance** (eliminating valid-but-irrelevant transfers): inexpensive **observation compatibility** solves this cleanly (`0.09 ms`, `0` harmful transfers, ties proof-backed relevance).
- **Universal validity / soundness** (rejecting structurally plausible rewrites that accidentally pass biased training sets): **verified semantic proofs** catch what both structural substitution and finite observations miss (Gate 1, Outcome B).

---

## 3. Gate 3 — Native Bounded Proof Search (Astra's `loop74` Obligations)

| Obligation | Proved | Independently Verified | Steps |
|---|---|---|---:|
| `H(ce)` | **`true`** | **`true`** | `8` |
| `H(ceb)` | **`true`** | **`true`** | `10` |
| `H(ceba)` | **`true`** | **`true`** | `12` |

---

## 4. Honest Level A–L Assessment

| Level | Criterion | Status | Summary |
|---|---|---|---|
| A | Distinguishes structural similarity from semantic applicability | **Pass** | Noncommutative witness + `corefl` vs. `injective` counterexample `{(0,1),(1,2)}` |
| B | Distinguishes mathematical validity from requirement relevance | **Pass** | Mixed 24-task stream exposes `verified_proof_only` `4` harmful transfers |
| C | Strong structural & behavioral controls | **Pass** | `structural_substitution` and `obs_conditioned_structural` matched |
| D | Acquired semantic relationship contributes beyond controls | **Pass (Outcome B: soundness) / Tie (Outcome A: obs-separable)** | Catches unsound biased-obs transfer; ties obs filter on obs-separable relevance |
| E | Causal ablations isolate contribution | **Pass** | Biased train fooled; concrete counterexample separates `corefl` vs. `injective` |
| F | Selectively avoids irrelevant prior intelligence | **Pass** | `harmful_vs_lexical: 4 → 0`, `wasted: 4 → 0` |
| G | Operates through ordinary production reasoning | **Pass** | `k=1` rep, `6`-role restore, and `derive_implication_proof` all in production |
| H | Newly acquired expressions enter discovery | **Pass** | `H(ce)`, `H(ceb)`, `H(ceba)` proved & verified natively |
| I | Multiple genuine distinct transitions | **Partial** | Distinct targets verified; full autonomous mixed-stream feedback loop remains Cycle 76 |
| J | Complete economics vs. strong alternatives | **Pass (honest)** | `obs_conditioned_structural` (`0.09 ms`) beats `semantic_plus_relevance` (`3.41 ms`) on obs-separable tasks |
| K | Multi-relation persistence & epistemic integrity | **Pass** | `6`-role `tok:rel:` fresh subprocess restore passed (`multi_rel = true`) |
| L | Minimal cohesive architecture | **Pass** | Zero new engines/stores; 3 small fixes in existing `relations.py` & `constructive_reasoner.py` |

---

## 5. Prioritized Recommendations for Cycle 76

1. **Two-tier transfer policy in ordinary `resolve()`:** Run cheap `obs_conditioned_structural` filtering FIRST to establish **relevance** (`0.09 ms`), then invoke verified proof checks **only** for surviving candidates where universal soundness is required!
2. **Close full autonomous promotion inside `_synthesize_conjunction_guided()`** (promote `combined_expr` directly as a `tok:rel:` multi-role token, leveraging Cycle 75's fixed 6-role v32 persistence!).
3. **Active disambiguation trigger for biased-training soundness traps:** When a candidate matches training graphs without a universal proof, automatically query `active_disambiguate()` for a counterexample witness before promotion.
4. **Integrate `H(ce)`-style mixed-transfer curricula into an automated fresh-process multi-generation test** measuring end-to-end CPU (incl. promotion, discovery, verification, serialization, restore).
