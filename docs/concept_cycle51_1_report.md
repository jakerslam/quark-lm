# Concept AutoResearch Cycle 51.1 — Persistent Requirement Resolution & Economical Organizational Intelligence

Baseline: `ee343b9` (Cycle 51) · Post-Cycle 51 preservation commit: `0807e56` · Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle51_1` · Raw data: [concept_autoresearch_cycle51_1.json](concept_autoresearch_cycle51_1.json) · [requirements](concept_cycle51_1_requirements.json) · [organization](concept_cycle51_1_organization.json) · [snowball](concept_cycle51_1_snowball.json).

## Summary

Cycle 51.1 closed every correctness defect identified in Astra's post-Cycle 51 audit ([post-51 requests](concept_post51_requests.md), [post-51 stream](concept_post51_stream.md)) and introduced minimal, unified persistent requirement resolution + passive organizational learning inside `concept/tokens/requirements.py`:

1. **Higher-order activation leakage eliminated** ([higher_order.py](../concept/tokens/higher_order.py), [unified_scheduler.py](../concept/tokens/unified_scheduler.py)): `bind_higher_order_autonomously()` now enforces transitive hard `excluded` AND non-transitive search `deactivated` on both HO templates and callable bindings (`all_ho_leaks_sealed=True`). Resumable expansion reopens HO discovery when newly activated tokens include HO templates or unary bindings (`ho_reopened >= 1`, `resumable_ho_reopened_ok=True`).
2. **Telemetry & delta frontier fixed** ([unified_scheduler.py](../concept/tokens/unified_scheduler.py)): Every exit of `UnifiedScheduler.solve()` now emits `activation_stats`; misleading `repeated_work_avoided = len(seen_exprs)` was replaced with distinct counters (`preserved_seen_exprs`, `evaluated_top_level`, `skipped_seen_after_expand`, `frontier_delta_queued`, `frontier_delta_skipped_depth`, `ho_reopened`); delta regeneration enforces `max_depth` and covers newly activated binary tokens.
3. **Persistent requirements, coordinate-safe incremental indexing & passive org learning** ([requirements.py](../concept/tokens/requirements.py)):
   - `Requirement` + `RequirementStore`: progressive constraint intersection trace (`indexed_domain_arity → behavior_prefix → domain → arity → validated → not_hard_excluded`), per-query dedup + negative-miss caching keyed by `(revision, domain, arity, coords, wanted, excluded, branch, allow_coord_fallback)`, and inverse-query deduplication.
   - `BehavioralPostingIndex`: incremental `add_token()` with explicit coordinate matching (honestly reports `incompatible_coords` on mismatched coordinates unless fallback is explicitly enabled).
   - `OrgStrategy` / `OrgStrategyStore`: extracts identity-independent request pathways passively from ordinary verified joins (rejecting any anchor containing `CALL`), JSON-serializable across runtimes, replayed under the same `Work` budget.

## 1. Activation Integrity & Requirement Intersection

| Check | Result |
|---|---|
| HO template deactivated (no expand) | `ok=False`, `executed=[]` (leak sealed) |
| HO bindings deactivated (no expand) | `ok=False`, `executed=[]` (leak sealed) |
| Both deactivated (no expand) | `ok=False`, `executed=[]` (leak sealed) |
| Both deactivated (`resumable_activation=True`) | `ok=True`, `ho_reopened>=1` |
| Hard `excluded={child}` | `parent_blocked=True` |
| Search `deactivated={child}` | `parent_used_and_child_executed=True` |
| `activation_stats` on all exits | `True` |
| Incremental `BehavioralPostingIndex.add_token()` | `True` (no full rebuild) |
| Progressive intersection trace | `[('indexed_domain_arity', 33), ('behavior_prefix', 1), ('domain', 1), ('arity', 1), ('validated', 1), ('not_hard_excluded', 1)]` |
| Coordinate mismatch safety (`allow_coord_fallback=False`) | `incompatible_coords` miss |
| Coordinate mismatch explicit fallback (`allow_coord_fallback=True`) | Recovered (`326` ops) |
| Repeated requirement dedup | `True` |

## 2. Passive Organizational Acquisition & Crossover Tournament (`n = 2, 8, 32`)

**Passive training** (3 ordinary episodes `k=12, 14, 16`, zero extra calibration solves):
- Cost: **`265` ops / `1.53 ms`** (vs. Astra's exhaustive calibration reference of **`41,760` ops / `146.90 ms`** — **`157×` cheaper**).
- Learned `1` identity-independent strategy: `org:1` (`MUL(x, x)`, `SUB`, `side=0`, `support=3`, `epistemic_status="supported"`).
- Rejected ID-bound anchor (`CALL("tok:bad", x)`): **`True`**.
- JSON round-trip persistence into fresh `OrgStrategyStore`: **`True`**.

**Matched crossover tournament** (8 tasks per size, disjoint `k=41..72`, `8/8` verified on every arm):

| Library `n` | `A_all_active` | `B_global_resumable` | `C_req_driven` | `D_passive_org` | `E_direct_plus_req` |
|---:|---:|---:|---:|---:|---:|
| 2 | 1,550 | 12,620 | 5,110 | 4,680 | **1,070** |
| 8 | 3,390 | 13,820 | 5,510 | 5,080 | **1,070** |
| 32 | 10,447 | 17,300 | 6,670 | 6,240 | **1,070** |

**Key findings (both positive and honest caveats):**
- Crossover reproduced: `C_req_driven` crosses `A_all_active` between `n=8` (`5,510` vs `3,390`) and `n=32` (`6,670` vs `10,447`, **`−36.2%`**).
- `D_passive_org` beats `C_req_driven` by **`430` ops** on the single `n=32` suite — **already exceeding its `265`-op passive acquisition cost (`+165` net ops)**. On `n=32`, `same_sub 41/72` dropped to **`40` ops each** via `org_strategy_replay`; `changed_add 41` incurred `+10` ops negative transfer (`190` ops via `residual_join_req`) and passively acquired the `ADD` strategy used by `changed_add 72` (`50` ops via `org_strategy_replay`).
- **Honest caveat:** Against `E_direct_plus_req` (`1,070` ops constant), direct whole-target posting lookup dominates whenever a target matches a single stored token.

## 3. Corrected Single-Solve Snowball Stream (`3 × 4` tasks, no duplicate solves)

| Arm | Verified | Search Ops | Prim | Inv | Held Ops | Promo Ops | Lifecycle (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_all_active` | 12/12 | **5,023** | 1,448 | 3,575 | 114 | 342 | **29.95** |
| `B_global_resumable` | 12/12 | 11,100 | 2,745 | 8,355 | 100 | 300 | 40.12 |
| `C_req_dedupe_inv` | 12/12 | **9,384** | 2,429 | **6,955** | 100 | 300 | 44.42 |
| `D_direct_req_dedupe` | 12/12 | **9,384** | 2,429 | **6,955** | 100 | 300 | 45.95 |

Fixing duplicate solves confirms the exact Cycle 51 single-solve totals (`5,023` vs `11,100`), and `C_req_dedupe_inv` cuts `B_global_resumable` by **`−1,716` ops (`−15.5%`)**, with inverse work falling **`8,355 → 6,955` (`−1,400` ops)**. On tiny libraries, `A_all_active` remains cheapest (`5,023` ops).

## 4. Cross-Domain Check

Boolean `XNOR`: `logic_xnor_ok=True` (`272` ops, `stats_present=True`).

## 5. Gate Classification (Gates 1–18)

| Gate | Status | Evidence |
|---|---|---|
| 1 — Research preservation | **Passed** | Post-51 commit `0807e56` before engine edits |
| 2 — Activation integrity | **Passed** | All 3 HO leaks sealed; hard exclude & non-transitive deact verified |
| 3 — Requirement-driven retrieval | **Passed** | `RequirementStore` retrieves dormant matching reciprocals locally |
| 4 — Persistent constraints | **Passed** | 6-stage intersection trace (`33→1`); cache key isolates coord fallback |
| 5 — Frontier correctness | **Passed** | Delta unary + binary regeneration with `max_depth` guard & HO reopen |
| 6 — Requirement-local continuation | **Passed** | Local dormant activation without full-library expansion |
| 7 — Economical requirement generation | **Partially demonstrated** | Inverse ops `8,355→6,955` on stream; `inverse_deduped=0` on tested small bank |
| 8 — Incremental indexing | **Passed** | `BehavioralPostingIndex.add_token()` avoids full-library rebuild |
| 9 — Autonomous org extraction | **Passed** | `org:1` extracted passively from 3 ordinary joins; ID-bound anchors rejected |
| 10 — Organizational transfer | **Passed** | Disjoint `k=41..72` solved in `40` ops; online `ADD` transfer `190→50` ops |
| 11 — Causal org utility | **Partially demonstrated** | `D_passive_org` vs `C_req_driven` matched (`−430` ops at `n=32`), online learning confounded `changed_add 72` |
| 12 — Org acquisition economics | **Passed** | `265` ops / `1.53 ms` vs `41,760` ops / `146.90 ms` exhaustive calibration |
| 13 — Lifetime utility | **Partially demonstrated** | Repays `265` ops vs `C_req_driven` (`+165` net), trails `E_direct_plus_req` on direct hits |
| 14 — Adaptive activation | **Partially demonstrated** | Direct probe + req-driven implemented; dynamic mode selection deferred to Cycle 52 |
| 15 — Corrected snowball economics | **Passed** | Single-solve verified (`5,023` / `11,100` / `9,384` ops); full breakdown recorded |
| 16 — Adaptive acquisition capacity | **Not attempted** | Deferred to Cycle 52 (needs long randomized streams to locate breach) |
| 17 — Architectural generality | **Partially demonstrated** | Verified on numeric reciprocals, polynomials, and Boolean `XNOR`; non-numeric postings deferred |
| 18 — Correctness & persistence | **Passed** | `OrgStrategyStore` JSON round-trip + Concept/Core regression suites green |
