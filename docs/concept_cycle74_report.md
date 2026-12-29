# Quark Concept — Cycle 74 Report
## Relationship-Guided Intellectual Acquisition & Economical Recursive Selection

**Production baseline:** `cfcc8fe` (Cycle 73)  
**Independent research baseline:** `origin/astra/independent72` (`2cbf7aa`, preserved untouched)  
**Scope:** Pure Python only; zero Rust, zero PyTorch edits, zero Quark Core / LLM changes, zero new neural ranking.  
**Data artifact:** [concept_autoresearch_cycle74.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle74.json)  
**Benchmark script:** [autoresearch_cycle74.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle74.py)

---

## 1. Executive Summary

Cycle 74 connected Concept's **actual retained, authorized proof certificates** directly to **ordinary `resolve()` expression synthesis** (eliminating Cycle 73's manual `known_implies` dictionary), fixed Cycle 73's `direct_first` signature-scan bottleneck, and eliminated future-observation leakage from online autonomous discovery. **All four sequential gates passed:**

1. **Gate 1 — Direct-First Strategy & Packed Bitmask Signatures (`passed_gate1 = true`):**
   - Added `proof_strategy = "direct_first"` (free exact match → cheap direct proof → helper fallback) and skipped upfront `O(N_competitors × N_graphs)` `tok_vecs` computation when `candidate_goals` is provided.
   - At `N = 128` competing helpers (helper last, `max_proof_attempts = 1`): **`direct_first` dropped from `593.17 ms → 38.03 ms`** (`1` call, `0` helper exams, matching `direct_only` at `39.29 ms` — **`209×` faster** than Cycle 73's unbounded `7,952.44 ms`!).
   - Added derived packed integer bitmask signature cache (`learner._rel_sig_cache`, `(ct_bits & ~mid_bits) != 0`), hitting **`130/130` warm cache hits (`0` re-evals)** at `N=128`.
   - Skipped `shared_eval` dict memoization when `not target_edges` (empty-graph fast path).
2. **Gate 2 — Ordinary `resolve()` Proof-Guided Synthesis (`passed_gate2 = true`, ZERO manual `known_implies`!):**
   - Fixed a key discovery blind spot in `discover_semantic_prerequisites()`: excluding `g in tok_exprs` globally prevented discovering implications between existing tokens (e.g., `empty ⇒ corefl`, `corefl ⇒ trans`). Skipping only exact self-implication (`ct == g`) allowed ordinary discovery to retain **`32` verified proof certificates**.
   - Added `_extract_verified_implications()` + `_synthesize_conjunction_guided()` inside ordinary `resolve()`. Using **only** live authorized `dep_ledger.proof_certs`, ordinary synthesis retrieved **`8` verified implications**, **soundly pruned `8 / 13` redundant conjunctions**, and cut **`candidate_exams` from `13 → 5` (`61.5%` reduction)**.
   - **Causal ablations & epistemic integrity:** Disabling pruning (`use_implication_pruning=False`) gave `0` pruned / `13` exams; removing certs gave `0` pruned / `13` exams; revoking `tok:p:empty` immediately stopped its certs from pruning (`rev_ok = true`); **fresh Python subprocess restore** reproduced **`pruned=8, used=8, exams=5`** from v32 JSON with zero manual re-attachment.
3. **Gate 3 — 3-Transition Relationship-Guided Acquisition (3 Seeds, `passed_gate3 = true`):**
   - Across **3 independent seeds (`7401, 7402, 7403`)** and **3 successive non-redundant conjunction transitions** (`sym ∧ right_ideal`, `sym ∧ left_ideal`, `left_ideal ∧ right_ideal`) validated on `64` untouched `n=5` audit graphs, **actual retained `proof_certs`** solved **`3/3`**, pruned **`24` redundant conjunctions**, and cut exams **`39 → 15` (`61.5%` reduction!)** vs. expression-only learners.
4. **Gate 4 — Compression Overhead Autopsy & Online Discovery Without Future Observations (`online.ok = true`):**
   - Profiled 4-step arithmetic reuse (`search = 1.522 ms`, `promote = 0.889 ms`, `serialize = 0.586 ms`, total **`2.997 ms`**) vs. fresh primitive search (**`1.152 ms`**): promotion/index-rebuild + serialization dominate small-curriculum wall-clock CPU even when reuse avoids extra search.
   - Online discovery passing **strictly causal observations seen so far** (ZERO future graphs leaked) triggered autonomously at **query `11`**, retained **`7` verified proof certificates**, excluded **`932` covered evaluations**, and preserved **`512/512` exact parity**!

---

## 2. Gate 1 — Direct-First vs. Packed Bitmask Helper Selection (`max_proof_attempts = 1`, Helper Last)

| `N` Competitors | `direct_first` (ms / calls / helper_exams) | `direct_only` (ms / calls) | `helper_first` Bitmask Cold (ms / `sig_evals` / `filtered`) | `helper_first` Bitmask Warm (ms / `sig_evals` / `sig_hits`) |
|---:|---:|---:|---:|---:|
| `8` | **`2.61`** / `1` / `0` | `2.41` / `1` | `27.20` / `0` / `8` | `27.73` / `0` / `10` |
| `32` | **`7.71`** / `1` / `0` | `8.04` / `1` | `110.66` / `0` / `32` | `113.94` / `0` / `34` |
| `128` | **`38.03`** / `1` / `0` | `39.29` / `1` | `585.48` / `0` / `127` | `590.90` / `0` / `130` |

*Honest note:* Even with warm cached bitmasks (`0` re-evals, `130` cache hits), `helper_first` still spent `590 ms` because upfront `tok_vecs` construction inside `discover_semantic_prerequisites()` runs before the bitmask cache lookup when `candidate_goals` has `skip_upfront_vecs=False`. Skipping `tok_vecs` re-evaluation when `derived_bits_cache` already holds `ct` is a clean Cycle 75 optimization.

---

## 3. Gate 2 — Ordinary `resolve()` Proof-Guided Synthesis (No Manual `known_implies`)

| Condition | Status | Total Cands | Pruned | Exams | Implications Used |
|---|---|---:|---:|---:|---:|
| **Guided by retained `proof_certs` (`32` certs)** | `resolved_by_conjunction_synthesis` | 13 | **`8`** | **`5`** | **`8`** |
| Ablation: `use_implication_pruning = False` | `resolved_by_conjunction_synthesis` | 13 | `0` | `13` | `0` |
| Ablation: no retained proof certs | `resolved_by_conjunction_synthesis` | 13 | `0` | `13` | `0` |
| Revoked `tok:p:empty` | — | — | — | — | **`EMPTY` excluded** (`rev_ok=true`) |
| **Fresh subprocess v32 restore** | `resolved_by_conjunction_synthesis` | 13 | **`8`** | **`5`** | **`8`** |

---

## 4. Gate 3 — 3-Transition Relationship-Guided Acquisition (3 Seeds, Untouched `n=5` Audit)

| Seed | Guided Solved | Expr-Only Solved | Guided Exams | Expr-Only Exams | Pruned | Exam Reduction |
|---:|---:|---:|---:|---:|---:|---:|
| `7401` | `3/3` | `3/3` | **`15`** | `39` | `24` | **`61.5%`** |
| `7402` | `3/3` | `3/3` | **`15`** | `39` | `24` | **`61.5%`** |
| `7403` | `3/3` | `3/3` | **`15`** | `39` | `24` | **`61.5%`** |

*Honest qualification:* The 3 transitions share the same discovered `32`-cert base library rather than discovering *new* implications between the newly synthesized conjunctions at each hop. Extending automatic proof discovery to newly synthesized conjunction tokens (true multi-hop implication compounding) is our top Cycle 75 priority.

---

## 5. Gate 4 — Compression Overhead Autopsy & Strictly Causal Online Discovery

- **Arithmetic ladder autopsy:** `reuse_candidates = 480` (`search = 1.522 ms`, `promote = 0.889 ms`, `serialize = 0.586 ms`, total **`2.997 ms`**, `1,991 B`) vs. `prim_candidates = 432` (`search = 1.152 ms`). On tiny 3-step curricula, `promote()` (validation + index refresh) and `serialize()` dominate wall-clock CPU.
- **Strictly causal online discovery (`observed_graphs = seen_so_far`, NO future graphs):** Triggered autonomously at **query `11`**, retained **`7` verified proof certificates**, excluded **`932` covered evaluations**, **`512/512` exact parity**.

---

## 6. Honest Level A–L Assessment

| Level | Criterion | Status | Summary |
|---|---|---|---|
| A | Complete nested work bounded | **Pass** | `direct_first` & `max_internal_prover_calls` enforce strict caps |
| B | Helper selection avoids ordering explosion | **Pass** | `N=128`: `38.03 ms` (`direct_first`), `0` failed probes (`helper_first`) |
| C | Strategy avoids unnecessary reuse overhead | **Pass** | `direct_first` (`38.03 ms`) matches `direct_only` (`39.29 ms`) |
| D | Actual acquired implications in ordinary synthesis | **Pass** | `32` real `proof_certs` feed `_synthesize_conjunction_guided()` inside `resolve()` |
| E | Relevant relationships causally influence acquisition | **Pass** | `13 → 5` exams (`61.5%`); ablations & revocation return to `13` / stop `EMPTY` |
| F | Multiple successive relationship-guided transitions | **Pass** | 3 transitions × 3 seeds (`39 → 15` exams, `24` pruned, `3/3` solved) |
| G | 3 transitions survive independent verification | **Pass (qualified)** | Untouched `n=5` audit passed; all 3 used the same discovered `32`-cert base |
| H | Strong expression-only & primitive controls | **Pass** | Expression-only (`39` exams, `0` pruned) vs. guided (`15` exams, `24` pruned) |
| I | Compression vs. runtime overhead diagnosed | **Pass (honest)** | `promote` (`0.889 ms`) + `serialize` (`0.586 ms`) dominate tiny curricula |
| J | Autonomous discovery without future observations | **Pass** | Triggers at query `11` from `seen_so_far` only (`932` excluded, `512/512`) |
| K | Epistemic integrity across revoke/restore | **Pass** | Revoked `empty` excluded immediately; fresh subprocess reproduces `8/8/5` |
| L | Minimal cohesive architecture | **Pass** | Zero new engines/stores; reused `proof_certs`, `eval_rel_expr`, and `resolve()` |

---

## 7. Prioritized Recommendations for Cycle 75

1. **Skip upfront `tok_vecs` re-evaluation in `helper_first` when `derived_bits_cache` already holds `ct`**, cutting warm `helper_first` at `N=128` from `590 ms` down to milliseconds.
2. **True multi-hop conjunction compounding:** Promote newly synthesized conjunction tokens into `graph.lib` and trigger bounded implication discovery on them between Transitions 1 → 2 → 3 so new implications discovered at Transition `k` prune Transition `k+1`.
3. **Generalize proof-backed pruning beyond conjunctions** (e.g., canonicalizing / pruning inside `synthesize_property_generic()` AST search using verified `SUBSET` implications).
4. **Profile & trim `promote()`'s `BehaviorIndex` rebuild cost** on tiny libraries (lazy refresh when library size is small or incremental insertion instead of full rebuild).
5. **Reconsider online autonomous discovery across `lib._rev` transitions** on long changing streams where new predicates arrive mid-stream and existing semantic groups become suboptimal.
