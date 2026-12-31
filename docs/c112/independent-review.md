# Independent Pre-Lock Review — Cycle 112 & Foundations 112

Reviewed read-only across 3 adversarial rounds by dedicated research subagent (`b39712d3-0200-40d2-98b3-c1d8b9dde322`). Zero files edited by reviewer.

## Round 1 — `VERDICT: BLOCKED` (13 Blockers + Disclosures)

Critical live-reproduced defects caught & fixed before seed lock:
1. `IndexedExecStore.bulk_load_fast`: bypassed `_validate_record_meta`, allowed duplicates, partial state mutation on error, no `deepcopy`, O(N²) `list` indexing → switched to `set`-backed O(1) indexes, atomic staged validation with `_validate_record_meta`, duplicate rejection, `deepcopy`.
2. `from_json_bundle`: bypassed `AppMetadata.validate()` and `_validate_record_meta` → hardened unconditionally (even when `skip_reverify=True`).
3. `revise()`: left stale `by_signature`, allowed non-bool app revision, failed to re-index reverified predicates into `by_verified_app`/`pool_state="active"` → fixed & live-verified.
4. `register_applicability` / `AppMetadata.validate` / `classify_activation`: rejected `finite_spot_check` with `scope_complete=True`, blocked `(computational_utility, sufficient)` and `(observational_applicability_hypothesis, necessary)`, blocked `observations_only`/`finite_spot_check` from `excluded_verified`, honored `pool_state == "dormant"`, kept unverified hypotheses `"unresolved"` via `by_hyp_app` index.
5. `catalog_scale.py` / `recursive_c112.py`: strict `type is int/bool` evaluators (no `bool`-as-`int` or `int()` coercions).
6. `S1`: eliminated train-into-test leak (`te_x = dom`) and degenerate `F1=1.0` on all-negative sets via stratified 65/35 split (expanded `fam_electrical_milp` to 5 bools, `2/32` pos), pooled F1, restored strict preregistered `H1` (`>=0.95` + beat `>=2` learners).
7. `S2`: fixed `fam_spatial_clearance` missing true hypothesis (`atom_masks[:8]` truncation) + exact `identified_unique` check (`108/108`), added `sympy` check.
8. `S3`: checks all 8 valid concepts in `unsafe_excl`, adds `gc.collect()`, adds explicit `cpu_faster_than_exact` gate (honestly `false`).
9. `S4`: 24 probes + widened ranges, non-empty `spatial_l1` warm lookup (zero extra queries in loop), reports both `restore_index_only_ms` and `restore_full_verify_ms`, recomputes `unique_behavior_fps`, honest 100K deferral.
10. `S5`: distinct `stale.other_0..9` (fixed ID overwrite), added `acquired_app_on_stale`, billed `app.rel_coord_inv`, replaced ID-prefix checks with `provenance_class`, checked `must_keep_ids`, measured `tracemalloc` over real `synthesize()`, restored `s5_dist200_fail` + `total_evals` in `H5`.
11. `S6`: symmetric `unsafe_excl`, dynamic `conv_deps`, live selective reverification `reverify_ok`, `gc.collect()` + shuffled arms.
12. `S7`: real raw target-domain instances/extractors, real synthesized `parity.con` with separate `t.sup`/`t.con`, changed `and → or` revision, real verification & downstream checks.
13. `S8` / `S9` / `F112` / `verify.py`: honest `sympy` verification, removed duplicate comparator labels, added strong `conv_memo_lambda` comparator (`H8` honestly fails), seed-varied query streams, all-seed aggregation, `pickle` moved outside `F112` CPU span, all 4 stubbed ablations replaced with real executions, `verify.py` verifies `10,000/10,000` live + `S6 n_queries=64` + raw counts + `S5`/`S8` gates.

## Round 2 — `VERDICT: BLOCKED` (1 Remaining Blocker + 2 Edge Cases)

- **`S8` `_register_gen_honest` bypassed `C1`** (`constructed_verified` + `scope_complete=False`, crashing `from_json_bundle`) → fixed via `_inline_to_sympy` + `_sympy_verify_gen` proving all `gen1..gen8` ASTs symbolically over real/integer inputs (`method="symbolic_and_finite", scope_complete=True`), registered strictly via ordinary `register_concept`/`register_applicability`, and switched `load_ms`/`peak_mem_kb`/`verify.py` to full `from_json_bundle(skip_reverify=False)`.
- **`from_json_bundle` edge cases** → rejected `observational_applicability_hypothesis` inside authoritative `records`; normalized all `hypotheses` entries to `status="hypothesis_unverified"`.
- **`verify.py`** → added live `S8` `from_json_bundle(skip_reverify=False)` assertion and `plus_stale_relevant["total_evals"] != plus_unrelated_10["total_evals"]`.

## Round 3 — `VERDICT: APPROVED`

Live negative control confirmed `_sympy_verify_gen` rejected 5/5 mutated buggy ASTs (`gen1 +` vs `-`, `gen2` flipped `<=` / `<`, `gen4` flipped `<=`, `gen8` flipped `<=`). All `C1–C9` gates pass (`9/9`); `H1`, `H3`, `H4`, `H8`, `H9` honestly fail without threshold gaming.

### Mandatory Honest Disclosures Carried Into Final Reports
1. Honest failures on **`H1`** (`concept_pooled_f1 < 0.95`, though matches/beats `3/4` conventional learners; `conv_cegis_synth` slightly higher), **`H3`** (`cpu_faster_than_exact=false`; `conv_indexed_rule_engine` also wins probes `160` vs `2,560`), **`H4`** (`min_family_share_pct=1.33%` at `N=10,000`, `100K` deferred, warm lookup grows `2.47 → 121.87 us` as `spatial_scope_count` grows `14 → 664`), **`H8`** (with `sympy` proof billed: `K=64` warm vs `conv_memo_lambda` strongly negative; `break_even_K=1` vs `cold` reflects timing jitter on identical `acq_all` work), and **`H9`** (`abrupt_half` LSC beats `acquired_app_ctx`; `unseen_combo` trails `exact_index`/LSC/DT).
2. `S2` `sympy_verify_arith_rule` is a standalone 2-expression sanity check, distinct from `S8`'s real `_sympy_verify_gen` proofs; harmless redundant `atom_masks[:8]/[:12]` loops remain in `run_active_evidence_acquisition`.
3. `S5`: `app.rel_coord_inv` is domain-specific to relative-coordinate displacement (excludes valid non-shift-invariant `(m,m) → m` helpers like `x+p`); `stale.other_0..9` uses raw `ExecLibrary` records rather than `set_dormant()`; `H5` compares single deterministic runs (no 95% CI) against raw linear `ExecLibrary` scan.
4. `S7`: neutral target-domain instance extractors are explicitly supplied Python adapters (zero engine edits, zero target truth-table reuse).
5. `S8`: `H7` (`exec_defs_only`/`conv_indexed_no_app` short-circuiting via `require_app=False`) shows dependence on even-generation guard predicates within the disclosed guarded-template grammar; `critical_mass_threshold_detected = false`.
