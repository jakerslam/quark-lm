# Quark Concept — Cycle 65 Report: Acquired Cognitive Selection, Applicability & Intelligence Noise

**Working branch baseline:** `main` (`33f4e7c`, Cycle 62)  
**Read-only reference branches audited:** `origin/codex/cycle64` (`f6c7082`), `origin/astra/applicability64` (`65f33e5`), `origin/astra/relevance64` (`5eb7760`).  
**Note on baselines:** Cycles 63–64 live on `codex/cycle63` / `codex/cycle64` and `applicability64` branches rather than `main`. All Astra artifacts remain completely untouched on their branches. Cycle 65 builds minimally on `main` (`+5` lines in `relations.py`, `+1` line in `recursive_library.py` adding standard Tarski constants `TOP` and `EMPTY`).  
**Raw Data:** [concept_autoresearch_cycle65.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle65.json)  
**Benchmark:** [autoresearch_cycle65.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle65.py)

---

## 1. Acceptance Levels Summary (Honest Assessment)

| Level | Objective | Result | Evidence |
|---|---|---|---|
| **A** | Autonomous applicability property acquisition | **PASS** | Autonomously discovered `SUBSET(COMP(R, COMP(TOP, R)), R)` (`sup=361`) and `SUBSET(R, EMPTY)` (`sup=76`) without any rectangularity or empty detector (`114.55 ms`, `877 B` v32 JSON) |
| **B** | Acquired applicability reasoning & persistence | **PASS** | Certified via sound universal algebraic proofs (`universal_algebraic_proof`), verified on `1,000` unseen `3–7`-node graphs, fresh-`subprocess` v32 restore parity, contradiction revocation & revalidation |
| **C** | Safe candidate elimination | **PASS** | **`0` incorrect hard exclusions** across all arms (`1,492–1,818` skipped); both sabotage controls (`unconditional_excl`, `random_excl`) caught |
| **D** | Wall-clock economic advantage vs. optimized primitive baseline | **FAIL (honest negative)** | At `512` cap, `lazy_cached_evidence_reuse` cut algebra ops **`25,744 → 22,740` (`−11.7%`, `+35.76` ops/task)** and built expressions **`7,481 → 5,663` (`−24.3%`)**, yet inner-loop Python overhead kept wall-clock slower (`786.09 ms` vs. `476.92 ms` for `partial_short_circuit`) |
| **E** | Intelligence noise resistance (`100×` scaling) | **PASS** *(via derived index)* | Across `N = 1,000 → 100,000` with all 7 noise categories, `hybrid_indexed_applicability` grew **`2.61×`** (`1` scanned, `recall=1.0`, `incorrect_excl=0`) vs. `full_scan` `104.85×`, `structural_index` `97.38×`, `behavioral_signature` `174.63×` |
| **F** | Recursive applicability acquisition | **PASS** | Gen 2 used acquired `P₂` to discover **`CONV`, `INTER`, and `COMP` preservation** (`3/3` vs. `0/3` without `P₂`), verified on `500` fresh random pairs |

---

## 2. Minimal Representational Counterexample (Why `TOP` Was Needed)

Before adding any primitive, we tested whether Cycle 62's `{REL, ID, CONV, COMP, INTER, SUBSET}` could express rectangularity:

- `R₁ = {(0,1), (2,3)}` (**not** a rectangle; missing `(0,3)` and `(2,1)`)
- `R₂ = {(0,1), (2,3), (0,3), (2,1)}` (complete rectangle `{0,2} × {1,3}`)
- Difunctional `R ∘ R⁻¹ ∘ R ⊆ R`: **`[True, True]`** (cannot separate!)
- Transitive `R ∘ R ⊆ R`: **`[True, True]`** (cannot separate!)
- Irreflexive `R ∩ ID ⊆ EMPTY`: **`[True, True]`** (cannot separate!)
- **Tarski `TOP`-sandwich `R ∘ TOP ∘ R ⊆ R`**: **`[False, True]`** (cleanly separates!)

Adding only the standard Boolean relation algebra constants `TOP` ($V \times V$) and `EMPTY` ($\emptyset$) to [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py) and [recursive_library.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/recursive_library.py) (6 lines total, zero specialized detectors) made both rectangularity and emptiness ordinary `ExprNode` formulas.

---

## 3. Autonomous Applicability Discovery & Epistemic Safety

Reproducing Astra's transition pool (all `256` pairs of `2`-node relations + `1,000` sampled `3–6`-node pairs), evaluating generic `SUBSET(lhs, rhs)` expressions over `{REL, ID, TOP, EMPTY, CONV, COMP}` recovered the exact support counts of Astra's handcrafted features:

- **`COMP` → `SUBSET(COMP(REL('R'), COMP(TOP(), REL('R'))), REL('R'))`** (`support = 361`, `certified: true` — universal proof: $(L \circ R) \circ \top \circ (L \circ R) \subseteq L \circ (R \circ \top \circ R) \subseteq L \circ R$, and $R \circ R = R \circ \mathrm{ID} \circ R \subseteq R \circ \top \circ R \subseteq R$).
- **`CONV` → `SUBSET(REL('R'), EMPTY())`** (`support = 76`, `certified: true` — universal proof: $L \circ \emptyset = \emptyset \circ L = \emptyset^{-1} = \emptyset$).
- Unseen verification: **`1,000/1,000`** `3–7`-node graphs matched both pure `ExprNode` semantics and derived `O(|E|)` checks with zero implication violations.
- Persistence & revision: Stored as ordinary `CognitiveToken(domain="relation")` inside schema v32 (**`877 B`**, zero separate applicability store), verified identical in a fresh Python `subprocess`, revoked cleanly on contradiction (invalidating `claim:prune_comp_by_rect` while keeping `CONV` active), and restored cleanly via `revalidate()`.

---

## 4. Elimination & Evidence-Reuse Tournament (84 Opaque 2-Role Tasks, `n=4..6`)

| Cap | Arm | Solved | Built | Skipped | Algebra Ops | App Checks | Wrong Excl | Wall-Clock |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `128` | `completed_primitive` | `16/84` | `5,211` | `0` | `40,672` | `0` | `0` | `472.98 ms` |
| `128` | `partial_short_circuit` | `16/84` | `5,211` | `0` | `19,012` | `0` | `0` | **`336.78 ms`** |
| `128` | `eager_applicability` | `17/84` | `4,646` | `1,680` | `20,223` | `3,016` | `0` | `506.23 ms` |
| `128` | `empty_only_lazy` | `16/84` | `5,156` | `128` | `18,905` | `24,646` | `0` | `574.86 ms` |
| `128` | `lazy_evidence_reuse` | `17/84` | `4,775` | `1,492` | `19,554` | `24,363` | `0` | `759.16 ms` |
| `128` | `lazy_cached_evidence_reuse` | `17/84` | `4,775` | `1,492` | `19,554` | **`2,275`** | `0` | `660.63 ms` |
| `512` | `partial_short_circuit` | `19/84` | `7,481` | `0` | `25,744` | `0` | `0` | **`476.92 ms`** |
| `512` | `empty_only_lazy` | `19/84` | `7,299` | `182` | `25,289` | `33,162` | `0` | `786.55 ms` |
| `512` | `lazy_evidence_reuse` | `19/84` | `5,663` | `1,818` | `22,740` | `28,283` | `0` | `893.56 ms` |
| `512` | `lazy_cached_evidence_reuse` | `19/84` | `5,663` | `1,818` | **`22,740`** | **`2,290`** | `0` | `786.09 ms` |

- **Why caching fixed `app_checks` but not wall-clock:** Caching `(env, pref)` cut applicability checks by **`12.4×`** (`28,283 → 2,290`), saved **`3,004` ops (`−11.7%`)** and **`1,818` built expressions (`−24.3%`)** at cap `512`. Yet at tiny `n=4..6` graphs, the extra Python loop/dict overhead inside the lazy arm exceeded the cost of a small `_join()`, yielding `−3.681 ms/task`. **Level D is reported honestly as FAIL.**
- **Baseline cross-reference (`origin/astra/applicability64`):** Astra reported `9 → 12/84` solved (refill), `7,948 → 6,237` built, `115,753 → 112,006` ops, `1,059 → 1,123 ms` (fixed reach) / `1,243 ms` (refill), and `3/84` with distractors. Our Cycle 65 finding confirms the same core tension: **safe pruning cuts constructions and ops, but Python-level check overhead dominates small graphs.**

---

## 5. Intelligence Noise Scaling (`N = 10 → 100,000`, All 7 Noise Categories)

Target placed **last** (adversarial insertion order) among irrelevant, superficially similar, partially applicable, deceptively applicable, contradicted/refuted, redundant, and context-dependent items:

- `full_scan` (`1k → 100k` = `100×`): **`104.85×`** time growth (`O(N)`)
- `structural_index`: **`97.38×`** (`SUBSET/COMP` bucket fills with superficially similar distractors)
- `behavioral_signature`: **`174.63×`** (contradicted/wrong-context items share the signature)
- **`hybrid_indexed_applicability`** (`(ctx, op, sig)` restricted to `status == "validated"`): **`2.61×`**, **`1` scanned** at both `1k` and `100k`, **`recall = 1.0`**, **`incorrect_excl = 0`**

*Honest qualification:* This `2.61×` result reflects derived multi-key indexing incorporating `epistemic_status` and `context`, NOT an independent claim that unindexed learned applicability alone yields `O(1)` lookup.

---

## 6. Recursive Applicability Acquisition (Level F)

- **Gen 1:** Acquires `P₂ = SUBSET(COMP(R, COMP(TOP, R)), R)`.
- **Gen 2 (with `P₂`):** Tests unary/binary combinators and autonomously discovers all 3 preservation laws: `P₂(R) ⇒ P₂(CONV(R)) ⇒ TRANS(CONV(R))`, `P₂(R) ∧ P₂(S) ⇒ P₂(INTER(R, S)) ⇒ TRANS(INTER(R, S))`, and `P₂(R) ∧ P₂(S) ⇒ P₂(COMP(R, S)) ⇒ TRANS(COMP(R, S))` (`500/500` fresh random pairs verified).
- **Ablation (without `P₂`):** **`0/3` discovered**.

---

## 7. Capability Matrix

| Capability | Status |
|---|---|
| `TOP` / `EMPTY` Tarski relation algebra constants in `graph.lib` | **Production** (6 lines) |
| Autonomous discovery of `R ∘ TOP ∘ R ⊆ R` & `R ⊆ EMPTY` without detectors | **Demonstrated (Cycle 65 experiment)** |
| Algebraic proof certificate verification (`universal_algebraic_proof`) | **Isolated experimental** (covers `EMPTY` & `TOP`-sandwich; not yet a general proof tactic engine) |
| Zero-incorrect-exclusion candidate elimination (`lazy_cached_evidence_reuse`) | **Demonstrated** (`−11.7%` ops, `−24.3%` built) |
| Wall-clock speedup over `partial_short_circuit` at `n=4..6` | **Failed experiment** (`786 ms` vs. `477 ms`) |
| `100×` noise resistance via `(ctx, op, sig)` + status derived index | **Demonstrated** (`2.61×`, `1` scanned) |
| Recursive `P₂ → {CONV, INTER, COMP}` preservation discovery | **Demonstrated** (with `P₂` ablation) |
| General autonomous proof synthesis without researcher-supplied rewrite rules | **Unresolved limitation** |

---

## 8. Recommendations for Cycle 66

1. **Test `lazy_cached_evidence_reuse` at larger graph sizes (`n=20..50`) & deeper words (`length 6..10`)** where `_join()` dominates Python loop overhead to locate the exact wall-clock crossover point!
2. **Integrate `(ctx, op, sig)` + `epistemic_status` derived indexing** directly into `ConsolidatingLearner` (derived, rebuildable, zero extra authority) so `100k`-scale retrieval works through `resolve()`.
3. **Generalize the symbolic certificate verifier** into a tiny monotone-rewrite prover over `{ID, TOP, EMPTY, CONV, COMP, INTER, SUBSET}` so newly discovered applicability formulas can be certified automatically without per-formula templates.
4. **Reconcile `codex/cycle63`, `codex/cycle64`, and `main`** if desired so checked unary links (`eval_rel_token`) and Cycle 65's `TOP`/`EMPTY` constants share one branch cleanly.
