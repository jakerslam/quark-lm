# Quark Concept — Cycle 70 Report
## Acquired Economic Intelligence, Complete Predicate Coverage & Unified v32 Proof Retention

**Production baseline:** `abedaac` (Cycle 69)  
**Independent research reference:** `origin/astra/prerequisites69` (`5372d97`, preserved untouched)  
**Scope:** Pure Python only; zero Rust, zero PyTorch edits, zero Quark Core / LLM changes, zero new neural ranking.  
**Data artifact:** [concept_autoresearch_cycle70.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_autoresearch_cycle70.json)  
**Benchmark script:** [autoresearch_cycle70.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/benchmarks/autoresearch_cycle70.py)

---

## 1. Executive Summary

Cycle 70 resolved three concrete production defects surfaced by Astra's `prerequisites69` audit and ran an unannounced changing-workload **Adaptive Applicability Economics Tournament** (`3,600` tasks, `6` regimes × `200` graphs × `3` seeds, strict 7-bit parity, no counterfactual leakage):

1. **Exhaustive 7-predicate `resolve()` coverage fixed (`374/512 → 512/512`):** `build_prereq_index()` and `query_prereq_index()` in [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py) previously dropped predicates whose LHS was not a bare `REL(X)` (e.g., `SUBSET(COMP(R,R), R)`, `SUBSET(COMP(TOP,R), R)`, `SUBSET(CONV(R), R)`) and reused the first token's `lhs_var` across unrelated chain tokens. Adding `fallback_full`, per-token `own_lhs_var`, and scoping `common_guards` strictly to `same_lhs` entries achieved **`512/512` exact matches (`0` missing, `0` extra)** across all directed 3-node graphs.
2. **Cached derived prerequisite index with exact invalidation:** `get_cached_prereq_index(learner, scope)` caches the derived index on `ConsolidatingLearner`, keyed by an exact state fingerprint (`(scope, (tid, epistemic_status, authorized, template, param_names), ...)`). Cold build took **`0.086 ms`**; warm `512`-graph `resolve()` sweep took **`40.5 ms`**; revoking `tok:p:rect` immediately invalidated the cache (`rev_cache_ok = true`).
3. **Unified v32 proof certificate retention & re-verification:** `DependencyLedger` now retains verified proof certificates inside `dep_ledger.proof_certs` (omitted when empty; zero external `proofs.json` archive). Serialized v32 size with all 5 `TRANS` proofs was **`9,065 B`**. A fresh Python subprocess restored and independently re-verified **`5/5`** certificates (`0` dropped), dropped **`1/1`** tampered certificate (`rule = "BOGUS_RULE"`), and dropped `tok:p:rect`'s certificate immediately upon revocation.
4. **Adaptive Applicability Economics Tournament (honest mixed result on Level I):** From 5 opaque `(p, g, s) -> net_saving` observations, generic bottom-up synthesis discovered `SUB(MUL(VAR('p'), VAR('s')), VAR('g'))` ($p \cdot s - g$), which transferred cleanly to an unfamiliar `(g=25, s=200)` cost scale. On the 3,600-task stream, `acquired_cost_expr` scored **`482,820` ops** (beating `ewma_adaptive` at `492,494`, `never_guard` at `521,302`, `running_avg` at `531,050`, and `always_guard` at `666,078`), **but** did **not** beat the pilot-calibrated `fixed_threshold` (`p_rej > 0.65`), which scored **`469,121` ops**.

---

## 2. Coverage, Cached Index & Unified v32 Proof Retention

Tested against the 7 predicates from Astra's `prerequisites69` probe:
`tok:p:empty`, `tok:p:corefl`, `tok:p:rect`, `tok:p:left_ideal`, `tok:p:right_ideal`, `tok:p:sym`, `tok:p:func`.

| Metric | Cycle 69 (`prerequisites69`) | Cycle 70 (`main`) |
|---|---:|---:|
| Exact matches on 512 3-node graphs | `374 / 512` | **`512 / 512`** |
| Missing matches | `194` | **`0`** |
| Extra matches | — | **`0`** |
| Cold index build | rebuilt per query | **`0.086 ms`** (cached) |
| Warm 512-graph `resolve()` sweep | — | **`40.5 ms`** |
| Revocation invalidates cache immediately | — | **`true`** |
| `TRANS` proof certs retained in v32 JSON | external archive | **`5 / 5`** (`9,065 B` total) |
| Fresh subprocess re-verified | — | **`5 / 5`** (`0` dropped) |
| Tampered cert (`BOGUS_RULE`) dropped | — | **`1 / 1`** |
| Revoked premise (`tok:p:rect`) cert dropped | — | **`true`** |

**Implementation changes in [relations.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/relations.py):**
- `DependencyLedger.record_proof_cert(premise_id, goal, steps, verify_fn)` verifies before storing canonicalized `premise_id`, `goal`, and step tuples inside `self.proof_certs` (omitted from `to_dict()` when empty).
- `DependencyLedger.verify_proof_certs(verify_fn, step_cls)` checks authorization in `_authority_lib` and re-verifies every certificate step-by-step after `restore()`, returning `valid_premises` and `dropped` and pruning invalid certs.
- `_prereq_index_fingerprint()` + `get_cached_prereq_index()` wired into `resolve_requirement()` Branch 4.
- `build_prereq_index()` / `query_prereq_index()` partition tokens into `same_lhs`, `other_lhs`, and `fallback_full` so `common_guards` only guard `same_lhs` entries and non-`SUBSET(REL(X), ...)` predicates are never silently dropped.

---

## 3. Adaptive Applicability Economics Tournament

**Workload:** 6 unannounced regimes `("sparse_0", "rich_60", "rich_100", "sparse_0", "mixed_12", "sparse_0")` × `200` graphs × `3` seeds (`7001, 7002, 7003`) = **`3,600` tasks**, `n = 10` nodes.  
**Controls:** Exact 7-bit match bitmap parity enforced on every graph (`parity_ok = true` for all 7 arms). No regime labels exposed, no free counterfactual costs (each adaptive arm observes only the cost of the path it chose), `eps = 0.05`, `alpha = 0.12`.  
**Synthesized expression:** `SUB(MUL(VAR('p'), VAR('s')), VAR('g'))` from 5 opaque rational examples; **unfamiliar-scale transfer (`g=25, s=200`):** `p=1/10 → -5` (skip), `p=1/2 → +75` (guard) — **`transfer_unfamiliar_scale_ok = true`**.

| Arm | Total Ops | Regret vs. Oracle | Guard Used | `mixed_12` | `sparse_0` | `rich_60` | `rich_100` | Parity |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `offline_oracle` | `404,451` | `0` | `0`* | `57,229` | `137,392` | `80,650` | `129,180` | `true` |
| **`fixed_threshold`** (`p_rej > 0.65`) | **`469,121`** | **`64,670`** | `1,805` | `72,960` | `163,371` | `97,138` | `135,652` | `true` |
| **`acquired_cost_expr`** (`p·s - g`) | `482,820` | `78,369` | `1,276` | `80,311` | `168,081` | `97,373` | `137,055` | `true` |
| `ewma_adaptive` | `492,494` | `88,043` | `967` | `81,278` | `180,209` | `95,187` | `135,820` | `true` |
| `never_guard` | `521,302` | `116,851` | `0` | `82,436` | `217,444` | `92,242` | `129,180` | `true` |
| `running_avg` | `531,050` | `126,599` | `1,034` | `81,343` | `188,306` | `119,411` | `141,990` | `true` |
| `always_guard` | `666,078` | `261,627` | `3,600` | `70,377` | `137,392` | `146,511` | `311,798` | `true` |

*\*Note: `offline_oracle` did not increment `guard_used` in the benchmark loop; its `ops` sum `min(ops_no, ops_yes)` per graph.*

### Honest Analysis of the Result
- **Why `fixed_threshold` won on total ops (`469,121` vs. `482,820`):** Two concrete reasons:
  1. `fixed_threshold` used a pilot-calibrated cutoff (`p_rej > 0.65`) matched to this workload's predicate cost ratio, so it guarded `1,805` times (capturing far more savings during `sparse_0` and `mixed_12`) without having to track shifting `g_cost` / `d_cost` ratios.
  2. `acquired_cost_expr` (and `ewma_adaptive`) fed **total** path costs (`g_cost = ops_yes`, `d_cost = ops_no`, both including the 2 uncovered predicates and non-rejected covered checks) into `p * s - g`, which is a biased proxy for the **isolated marginal** guard cost vs. marginal saving. That conservatism caused it to under-guard (`1,276` vs. `1,805` uses), especially in `mixed_12` (`80,311` vs. `72,960`) and `sparse_0` (`168,081` vs. `163,371`).
- **Why `acquired_cost_expr` still matters:** It beat `never_guard` (`−38,482` ops), `always_guard` (`−183,258` ops), `running_avg` (`−48,230` ops), and `ewma_adaptive` (`−9,674` ops, with separate exploration RNG seeds `i=4` vs. `i=5` accounting for part of the gap), and unlike a hardcoded probability threshold it **transfers automatically** when the underlying cost scale changes (`g=25, s=200`).
- **Important limitation:** The online state estimator (`ewma`, `alpha=0.12`, `eps=0.05`) itself is still conventional harness code; only the decision inequality `SUB(MUL(VAR('p'), VAR('s')), VAR('g'))` was autonomously synthesized as an `ExprNode`.

---

## 4. Honest Level A–K Assessment

| Level | Area | Status | Notes |
|---|---|---|---|
| A | Fix `resolve()` 7-predicate coverage | **Pass** | `512/512` exact, `0` missing, `0` extra |
| B | Binding correctness (`own_lhs_var`, `fallback_full`) | **Pass** | `common_guards` restricted strictly to `same_lhs` |
| C | Cached derived index with live invalidation | **Pass** | `0.086 ms` cold build, immediate revocation invalidation |
| D | Unified v32 proof retention & subprocess re-verification | **Pass** | `5/5` re-verified, `1/1` tampered dropped, revoked `rect` dropped |
| E | Equal-answer parity under adaptive economics | **Pass** | 7-bit bitmap parity `true` on all `3,600` tasks × 7 arms |
| F | Autonomous economic expression synthesis | **Pass (narrow)** | Synthesized `p·s - g` from 5 opaque observations over depth-2 `{SUB, ADD, MUL}` ASTs |
| G | Unfamiliar cost-scale transfer | **Pass** | Exact rational predictions on `(g=25, s=200)` |
| H | Beat both fixed policies & running average | **Pass** | `482,820 < {521,302, 531,050, 666,078}` |
| I | Beat pilot-calibrated `fixed_threshold` | **Fail (honest)** | `482,820` vs. `469,121` (`+13,699` ops; `+2.9%`) due to marginal-vs-total cost proxy and under-guarding |
| J | Match or beat conventional `ewma_adaptive` | **Pass** | `482,820` vs. `492,494` (`−9,674` ops; `-2.0%`), same estimator family |
| K | Fully autonomous online estimator (no harness EWMA) | **Open** | EWMA tracking (`alpha=0.12`, `eps=0.05`) remains benchmark code, not yet an acquired token |

---

## 5. Unresolved Limitations & Cycle 71 Recommendations

1. **Separate marginal guard cost from marginal savings:** Track `g_marginal` (guard check ops only) and `s_marginal` (skipped covered-predicate ops only) instead of total `ops_yes`/`ops_no`, and re-test against `fixed_threshold` across **varying cost scales** in the same stream (where a single probability cutoff cannot adapt).
2. **Eliminate harness-side `ewma` estimation:** Investigate whether Concept can synthesize/update its own compact online estimator token (and adapt `alpha` / exploration rate when regret spikes) rather than relying on fixed `alpha=0.12`, `eps=0.05`.
3. **Sub-prefix / shared-suffix discrimination:** Pure shared suffixes remain outside Cycle 69–70's prefix trie and still fall through to `fallback` / `fallback_full`.
4. **Proof certificate auto-attachment in ordinary `resolve()`:** Today `record_proof_cert()` is called explicitly by the harness; wiring automatic proof attachment and `verify_proof_certs()` into `ConsolidatingLearner.restore()` would close the loop.
5. **Minor instrumentation fix:** Increment `offline_oracle["guard_used"]` when `ops_yes < ops_no`, and share identical paired exploration draws across `ewma_adaptive` and `acquired_cost_expr` for tighter variance control.
