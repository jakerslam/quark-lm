# Independent Pre-Lock Review — Cycle 113 & Foundations 113

Reviewed read-only across 2 adversarial rounds by dedicated research subagent (`f4c6b8f9-e249-48ab-b8fe-f1aeb163c19d`). Zero files edited by reviewer.

## Round 1 — `VERDICT: BLOCKED` (4 Blockers + Disclosures)
1. `compiler.py`: non-strict `bool`-as-`int` / non-bool `if`/`and`/`or`/`not` inside `_ast_compile_expr`, missing literal type check & empty-`vecs` guard in `_fold_add_strict`, and missing freshness check on `CompiledExecStore.call()` cache hits → **ALL FIXED**: wrapped every internal node with `_req_int`/`_req_bool`, validated literal types, guarded empty `vecs`, added O(1) `(rec_version, body_obj_id, AUTH_STATUSES)` freshness guard on `call()`, added proactive `evict_dormant()`.
2. `comp_verify.py`: `ProofStore.can_reuse()` missing transitive `constituent_certs`/version/non-scalar assumption checks; `from_json_verified()` missing integrity digest over all fields → **ALL FIXED**: SHA-256 `cert_digest` covering all `ProofCert` fields + transitive `constituent_certs` verification with `_seen` cycle guard.
3. `catalog_and_activation.py` (`S5`): apples-to-oranges `sub_index_us` vs `linear_bucket_us` (`1,427` vs `1,429`) & `dormant_evict` reporting `evicted: 0` → **ALL FIXED**: matched `assert lin_got == sub_got` (`1,427 == 1,427`, both checking `pool_state == "active"` and sorting identically → `2.4×`), and `dormant_evict` warms cold concepts first before marking dormant & calling `evict_dormant()` (`evicted: 20`).
4. `protocol.md:12`: updated `C3` wording from `8` to `9` adversarial scope-violation cases.

## Round 2 — `VERDICT: APPROVED`
All Round-1 blockers verified FIXED live (`add(True,1)`, `if(1,1,2)`, `and(1,2)`, and empty-`vecs` all raise `ValueError`; pilot `22.38×` fused vs interpreted; `10/10` C gates; `8/10` H gates with `H5` and `H7` honestly `false`).

### Mandatory Honest Disclosures Carried Into Final Report
1. **`S2` / `H3` verification framing:** `_verify_single_layer_opaque()` is a hardcoded structural single-layer contract check (not a general SMT/algebraic solver); report `incremental_sympy` separately alongside `comp_cert_reuse`.
2. **`S2` adversarial scope cases (`9/9`):** cases `3`, `4`, `5`, `7`, and `9` exercise `required_prop not in cert.properties` membership checks rather than full rule-level misuse proofs.
3. **`S3` / `H4` invariant discovery:** `inv_monotone_arg0` returns `0/20` (`7/8` families) because all 20 distractors are `a + b + k` (monotone in `a`). `ambiguous_top: true` on all `7/7` passing families, and alphabetical tie-breaking selects `"antisym_swap"` over `"translate_both"` downstream. The 3-gen curriculum siege runs end-to-end on `rel_disp_clearance` only (discovery alone on `symmetric_dist` and `homogeneous_moment`), and the speedup comes from distractor filtering rather than compiling the 1-line conjunction (`_inv_vec()` still evaluates candidates interpreted).
4. **`S1` / `S6` compiler note:** CSE evaluates both `if` branches eagerly (safe for current total arithmetic kernels, revisit for partial ops like division); `fn_unchecked` bypasses per-element entry bounds checks inside `fold_add`.
5. **`S4` / `H5` honest failure:** strict `_req_bool` inside compiled applicability predicates makes `hybrid_lsc_plus_compiled_app` slower than `exact_index_only` on `alternating` (`-59.22%`) and `every_query` (`-70.14%`), while still `~13×` faster than `interpreted_app` across all regimes.
6. **`S8` ablations:** ablation `7_no_active_probe` shows identical probe counts (`48` vs `48`) because all `sat_pos` invariants are evaluated regardless of order; ablation `10_no_dep_inval` reports `c2_eviction_ok: true` without a paired no-invalidation control.
7. **`verify.py` scope:** does not independently recompute `S4` `H5` savings, `S6` metrics, `S8` ablations, or `H1–H10` pass booleans directly from `raw_path`.
