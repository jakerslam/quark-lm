# Quark Concept — Cycle 78 Report
## Intellectual Economy & Computational Discrimination

**Production baseline:** `fdd8c6c` (`astra/polish78`, already fast-forwarded on `origin/main` — zero re-merge needed)  
**Independent research branches preserved untouched:** `origin/astra/dogfood76` (`ca3b648`), `origin/astra/sustained` (`c019254`), `origin/astra/polish78` (`fdd8c6c`)  
**Scope:** Pure Python only; zero Rust, zero PyTorch edits, zero Quark Core / LLM changes, zero new engines, zero new epistemic authorities.  
**Data artifact:** [concept_autoresearch_cycle78.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle78.json)  
**Benchmark script:** [autoresearch_cycle78.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle78.py)  
**Unit tests:** [test_autoresearch_cycle78.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tests/test_autoresearch_cycle78.py)

---

## 1. Executive Summary

Cycle 78 integrated Astra's `polish78` baseline (`fdd8c6c`) and resolved the two concrete preparation/rejection bottlenecks exposed by `astra/sustained` (`c019254`), then ran a **128-request equal-service intellectual economics tournament** across three distinct workload regimes.

1. **Gate 1 — Discovery Preflight & Semantic Helper Identity (`10/10` controls passed):**
   - Added `_goal_helper_sig()` (canonical SHA-256 over sorted authorized `(premise_id, premise_expr)` per goal), optional `proof_strategy` + `helper_sig` fields on `DependencyLedger.failed_proofs` (backwards-compatible with Cycle 77 snapshots; sanitized on load; **strictly scheduling metadata — never epistemic authority!**).
   - Added lightweight **metadata-only discovery preflight** + O(1) warm bitmask counterexample skip + **lazy signature evaluation** inside `discover_semantic_prerequisites()`.
   - Settled repeated discovery dropped from `121.54 ms / 11 calls` (`no_failed_memory`) to **`6.13–8.95 ms / 0 calls / 0 graph_sig_pairs`** (`combined_c78` / `preflight_only`), and **all 10 mandatory controls passed** (including same-cardinality helper replacement, strategy switch `direct_only → helper_first`, revoked/restored helpers, unrelated vs. relevant token acquisition, and fresh subprocess v32 restore).
   - *Autopsy insight:* During initial testing, our test caught why repeated calls still entered `_graph_signatures`: pairs ruled out by *observation counterexamples* never entered the proof loop and therefore weren't in `failed_proofs`. Checking warm `_rel_sig_cache` bitmasks in O(1) inside preflight eliminated those repeat graph evaluations entirely (`gs_calls = 0`, `preflight_skipped = true`).
2. **Gate 2 — Sound Early Negative-Observation Rejection & Witness Reuse (all controls passed):**
   - Integrated sound early negative-observation rejection (`early_neg_reject=True`) and bounded derived witness caching (`use_witness_cache=True`, auto-invalidated when any newly acquired atom falsifies the witness) into `_synthesize_conjunction_guided()`, plus explicit `failure_kind` classification (`conjunction_witness_impossible` vs. `no_positive_survivor` vs. `arity_or_search_unresolved`).
   - **`hard_sym_dense_even` (`sym ∧ dense ∧ even_edges`):** **`377 → 0` candidate exams**, **`2,943 → 356` repeat evals (`8.3×` fewer)**, **`200 → 1` neg graph evaluated** (`witness_cache_hit_last=true`), **`81.03 → 23.05 ms` (`3.5×` faster uncontended)**.
   - **`disj_sym_or_dense`:** **`14 → 0` exams**, **`1,517 → 865` evals**, **`164 → 1` neg graph evaluated**.
   - **Witness invalidation & arity controls:** Cached witness hit on repeat (`miss2_cache_hit=true`), automatically invalidated when `tok:b:sym` returned (`after_new_atom_invalidated=true`, `after_new_atom_solved=true`), and arity-limited failure stayed `arity_or_search_unresolved` (never mislabeled impossible).
3. **Gate 3 — Long-Stream (128-Request) Equal-Service Economics (first real break-even — *and* honest boundaries):**
   - Every arm received the **exact same** `pos_prefilter=True`, `early_neg_reject=True`, `use_witness_cache=True`, and `dedup_canonical=True` optimizations.
   - **High-Reuse (`128` reqs):** **Retained expressions achieved real, unextrapolated break-even!** Even with discovery & proof certification charged in full, `retained_plus_pruning` (**`4,062.90 ms`**, `331` exams) and `retained_selective_disc` (**`4,856.89 ms`**, `331` exams) beat equally optimized `primitive_only` (**`6,212.72 ms`**, `672` exams) with break-even at **requests 33–42** (`1.28×–1.53×` faster lifecycle).
   - **Honest attribution:** `total_pruned = 0` across all 3 workloads! The `high_reuse_128` win came from **retained compound expressions cutting candidate exams `672 → 331` (`2.03×`)** — *not* from semantic implication pruning, because `pos_prefilter` + `early_neg_reject` already stripped redundant atoms.
   - **Low-Reuse (`128` reqs) & Mixed (`128` reqs):** Retained expressions still cut candidate exams nearly in half (`1,504 → 786` and `992 → 535`), yet **lost in wall-clock CPU** (`7,896` vs `3,804 ms`, `2.08×` slower on low-reuse; `9,590` vs `5,881 ms`, `1.63×` slower on mixed) because evaluating newly added compound `INTER` expressions on every request's observation set costs more than the 2-atom combinations they eliminate.

---

## 2. Gate 3 — 128-Request Equal-Service Tournament

| Workload | Arm | Exams | Pruned | Prover Calls | Certs | Total ms | Break-even vs `primitive_only` |
|---|---|---:|---:|---:|---:|---:|---:|
| **`high_reuse_128`** | `primitive_only` | `672` | `0` | `0` | `0` | `6,212.72` | baseline |
| **`high_reuse_128`** | `retained_no_discovery` | **`331`** | `0` | `0` | `0` | **`4,117.98`** (`1.51×`) | **req 1** |
| **`high_reuse_128`** | `retained_selective_disc` | **`331`** | `0` | `16` | `4` | **`4,856.89`** (`1.28×`) | **req 33** |
| **`high_reuse_128`** | `retained_plus_pruning` | **`331`** | `0` | `16` | `4` | **`4,062.90`** (`1.53×`) | **req 42** |
| **`low_reuse_128`** | `primitive_only` | `1,504` | `0` | `0` | `0` | **`3,803.73`** | baseline |
| **`low_reuse_128`** | `retained_no_discovery` | `786` | `0` | `0` | `0` | `7,896.49` (`0.48×`) | none |
| **`low_reuse_128`** | `retained_selective_disc` | `786` | `0` | `144` | `17` | `17,849.19` (`0.21×`) | none |
| **`low_reuse_128`** | `retained_plus_pruning` | `786` | `0` | `144` | `17` | `16,575.96` (`0.23×`) | none |
| **`mixed_128`** | `primitive_only` | `992` | `0` | `0` | `0` | **`5,881.16`** | baseline |
| **`mixed_128`** | `retained_no_discovery` | `535` | `0` | `0` | `0` | `9,590.30` (`0.61×`) | none |
| **`mixed_128`** | `retained_selective_disc` | `535` | `0` | `96` | `12` | `9,678.71` (`0.61×`) | none |
| **`mixed_128`** | `retained_plus_pruning` | `535` | `0` | `96` | `12` | `8,322.96` (`0.71×`) | none |

---

## 3. Honest Level A–L Assessment

| Level | Criterion | Status | Summary |
|---|---|---|---|
| A | Astra's Polish improvements integrated & verified | **Pass** | `fdd8c6c` on `main`; `test_polish78.py` 3/3 passed |
| B | Redundant discovery preparation substantially eliminated | **Pass** | Settled repeat: `0` prover calls, `0` graph_sig_pairs, `preflight_skipped=true` (`6.13–8.95 ms` vs `121.54 ms`) |
| C | Relevant helper changes trigger reconsideration | **Pass** | `10/10` controls incl. same-cardinality helper swap, strategy change, revocation |
| D | Irrelevant changes avoid unnecessary recomputation | **Pass** | Unrelated scoped token keeps skips (`0` calls) |
| E | Early negative rejection integrated with sound semantics | **Pass** | Exact answer parity across all workloads; `0` candidate exams on witnessed failures |
| F | Rejection remains economical across mixed workloads | **Pass** | `hard_sym_dense_even`: `81.03 → 23.05 ms` (`3.5×` faster); `solvable`: `76.83 → 68.02 ms` w/ cache |
| G | Newly acquired intelligence invalidates failure witnesses | **Pass** | `miss2_cache_hit=true` → restore `tok:b:sym` → `witness_invalidated=true`, solved |
| H | Retained-expression overhead reduced on repeated tasks | **Pass** | `high_reuse_128`: `6,212.72 → 4,117.98 ms` (`1.51×`) |
| I | Net lifecycle advantage in a credible workload | **Pass (regime-conditional)** | Real break-even on `high_reuse_128` (req 33–42 vs equal-service `primitive_only`); honestly loses on `low_reuse_128` & `mixed_128` |
| J | Acquired semantic relationships beat optimized structural reuse | **Not Yet Proven (honest)** | `total_pruned = 0` on all 3 workloads; `high_reuse_128` win came from retained compound expressions, not implication pruning |
| K | Ordinary reasoning selectively initiates useful discovery | **Partial** | `match_live_atoms_only` + `include_converse_orientations` wired into `discover_after_promote`, still opt-in |
| L | Persistence, authorization, held-out accuracy intact | **Pass** | Subprocess restore + corruption sanitization + arity control all pass |

---

## 4. Prioritized Recommendations for Cycle 79

1. **Lazy / selective activation of retained compound expressions during `pos_prefilter`:** On `low_reuse_128`, evaluating 9 extra compound `INTER` expressions on every observation made retention `2.08×` slower despite cutting exams `1,504 → 786`. Only score compound expressions *when primitive atoms leave ambiguity* or evaluate each primitive atom ONCE and derive compound bitmasks via bitwise `&` (zero extra `eval_rel_expr` calls!).
2. **Test `discover_after_promote` on workloads where implication pruning actually fires (`total_pruned > 0`)** — i.e. tasks where biased/incomplete observations do NOT already eliminate redundant atoms.
3. **Generalize beyond Tarski relation algebra** (Boolean/arithmetic long-stream amortization under the exact same equal-service protocol).
