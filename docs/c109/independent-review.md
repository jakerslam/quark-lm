# Cycle 109 & Foundations 109 — Independent Pre-Execution Review

- **Reviewer:** Independent read-only `research` subagent (`303b5cfe-9fe4-42df-80e2-c34b049b8d8d`)
- **Branch:** `cycle109/factored-relational-cognition` (from `origin/astra/cycle108` `a5d6714`, preregistration `99d186a`)
- **Seed hygiene:** Round-1/Round-2 diagnostics peeked at `quark-c109-confirmatory-v1` in memory only; final confirmatory lock bumped to fresh untouched **`quark-c109-confirmatory-v2:{i}`** (`24` SHA-256 streams in separate commit).

## 1. Round 1 Verdict: `BLOCKED` (8 Defects Found & Remediated)

1. **Suite 6 revisions:** Replaced whole-world hash with per-constraint/component hashes (`dep_invalidation`), implemented real `local_invalidation`, removed the oracle peek (`c0 == exp1[1]`) from `selective_revalidation` (replays `tr0` inside timer and searches `limit = len(tr0) - 1`), and dynamically verified `stale_reused` via `verify_witness`.
2. **H2 double-pickle handicap:** Removed `pre.serialized_bytes()` from `solve_lifted_regression` and `solve_with_decomposition`; all arms now size serialized state strictly outside `t1..t2`. Disclosed `lifted_regression` uses `no_decomposition`.
3. **H1 accounting:** Separated `eval_cands` from `leaf_bindings`; switched `pre.serialized_bytes()` to full `len(pickle.dumps(self))`.
4. **Protocol gates & budget safety:** `decompose.py` no longer falls back to `best_route` on `"budget"`; `run_all.py` treats `"budget"` as a mismatch; `C2` checks S1 and S3 zero-budget; `C3` checks S1/S2/S6; `C7` checks `dep_invalid==0`, 100% partition match, and Stratum C `false_independent` invalid > 0; Suite 2 includes `B_shared_resource`.
5. **H5 / Suite 7 transfer:** Implemented data-driven `instantiate_template`, isolated `_validate_requirements_pack_isolated` (all 5 entries), genuine `weights, positions, origin=2` mapping on `resource_allocation`, brute-force optimality checks, and executed deletion controls.
6. **H6 / Suite 6 equivalence:** Implemented distinct expanded `eq_sum_weighted` propagation (`sum F*x == p*sum F`) with exact integer `_fdiv`/`_cdiv` arithmetic (zero float division loss) and validated `requirements.moment_equiv_cert.v1` at runtime.
7. **C5 / Suite 5 engine classifier:** Implemented oracle-free `classify_epistemic_engine(w)` using factored `pre.unknown_vars` + zero-arm annihilation, graded against `oracle.classify_completions(w)`. Renamed `robust_nonzero_shared_plan` → `robust_via_bypass`.
8. **`verify.py` & minor fixes:** Hardened `verify.py` across all 7 suites and both JSON packs; fixed `oracle.py` `rcost==1` and `wait` range, `factored.py` converse zero-arm, `bool_and` `r=0, a=1 ⇒ b=0`, signed `le_linear_sum`, and Suite 3 separate `tracemalloc` pass recording `peak_alloc_bytes`.

## 2. Round 2 Verdict: `BLOCKED` (2 Remaining Defects Found & Remediated)

1. **Suite 1 cyclic-shift GC/allocator pollution (`run_all.py:260-263`):** Cyclic shift placed `grounded_regression` directly before `lifted_regression` in 6/7 shifts, creating a phantom `+23.586%` `H2` pass (clean isolated timing was `−4.10%`).
   - *Fix applied:* Separated heavy ground arms (`indexed_forward`, `demand_forward`, `grounded_regression`) from sub-ms symbolic arms with per-rep randomized shuffling and `gc.collect()` before every timed arm. Pilot reproduced the clean true `H2` **`−4.364% [−11.975, +2.727]`** (matching reviewer's `−4.10%`).
2. **Suite 6 `local_invalidation` (`run_all.py:648-654`):** Previously reused unbilled `pre1` from `dep_invalidation` and filtered all keys (not just `x:*`) by `clearance`.
   - *Fix applied:* Builds `pre_loc_raw` inside `t2`, restricts clearance domain reuse strictly to `k.startswith("x:") and k in pre0.domains`, preserving `pre_loc_raw.domains[k]` elsewhere.

*(Note: Post-Round-2 edits were restricted strictly to these two exact fixes, verified on pilot via `verify.py --mode pilot`, prior to locking code and drawing fresh `v2` confirmatory seeds.)*

## 3. Verified Invariants & Non-Blocking Disclosures

- `propagate` soundness verified across 800+450 randomized fuzz trials (0 violations); exact integer `_fdiv`/`_cdiv` verified on signed operands; sequential additive budget in `decompose.py` proven exact for disjoint non-negative costs; `RelationalThread` verified genuine mid-search `pickle` suspend/resume (`18/24` suspended with `0` mismatches); `C105/C107/C108` adapters match oracle with `0` mismatches and `0` budget hits.
- Disclosures carried into `README.md` and `docs/f109/README.md`:
  - `classify_epistemic_engine` returns `"robust_valid"` immediately if `route_ok` (whereas `oracle` prefers `"zero_arm_irrelevant"` if strictly cheaper).
  - `dep_invalidation` omits `w1.limit` from cache check (safe while `revise_world` keeps `limit` fixed).
  - `bool_and` `r=0` subtracts `{1}` (exact for binary `{0, 1}`).
  - Suite 3 `c103_syntax_mask_est_bytes` is a theoretical reference formula (not executed C103 `Masks`), and Suite 6 revisions run on `A_independent_2`.
  - `A_independent_3_holdout` skips the 3 heavy grounded arms (`>3k` ground space); `lifted_regression` shares `no_decomposition` mode with `factored_deferred`.
  - `verify.py` verifies S1 witness replay/optima, S2 `dep_derived` partitions, S3 zero-budget, S4 raw ok, S5 engine-vs-oracle epistemic labels, S6 revisions & `stale_reused==0`, S7 optimality & deletion parity, and independent H1–H6 / C1–C7 checks (S2/S6/S7 full traces not archived in JSONL).
