# Cycle 95 — Independent Pre-Execution Review Record

An independent adversarial reviewer subagent audited `docs/c95/` across three passes **prior to confirmatory seed draw**.

## Pass 1 — Verdict: `FIX_BEFORE_LOCK`
Flagged 11 critical defects:
1. Non-deterministic `hash(family)` seeding in Suite 2 (`env.py`).
2. Ground-truth `cls` label peeking and missing learners (`cue_last_winner`, `decision_tree`) in Suite 5 (`env.py`, `run_all.py`).
3. Circular oracle verification and copied/hardcoded baselines in Suite 2 (`run_all.py`).
4. Stubbed/hardcoded algorithms in Suite 4 (`run_all.py`).
5. Standalone toy snippets instead of `PrimaryLearner` in Suite 6 (`run_all.py`, `oracle.py`).
6. Invented `0.01 * attempts` pricing, no-op `drop_unrelated`, hardcoded `shuffled_links` offset, and out-of-loop `Dep A` discovery in Suite 3 (`run_all.py`).
7. Broken/no-op/duplicate ablations (`abl_no_composed`, `abl_no_history`, `abl_no_discovery`, `abl_no_weights`/`abl_no_prob`, `del_unrelated`) and silent Milestone B substitution (`learners.py`, `run_all.py`).
8. Real bugs in `PrimaryLearner`: dead `alt_ops`, stale same-length guards & shadowed `rel_by_cue`, poisoned 14-attr revision eviction, dead cycle check, undercounted `serialized_bytes()` (`learners.py`).
9. Partially shadowed Suite 1 adaptation mutations (`cost_flip_stage` and `sub_stage` overlapped `withdraw_route`) (`env.py`).
10. Baseline fidelity gaps (`rule_induction`, `learned_policy`, `factor_bp`, `active_automata`) (`learners.py`).
11. `verify.py` blind spots (`seeds.json`, `chosen_cids`, `reported_flags`, phase counts, all 4 `(K, N)` configs, milestone recomputation).

All 11 defects were remediated before Pass 2.

## Pass 2 — Verdict: `FIX_BEFORE_LOCK`
Confirmed all 11 Pass-1 defects were substantially and honestly fixed; caught 3 remaining items:
1. Premature mutating tail truncation (`_handle_contradiction_window`) called on subset keys (`t_keys`, `prev_ks`, `cegis_shared_keys`) before `all_keys` fallback in `concept_ard` and `cegis_memo` (`learners.py`).
2. Suite 7 transfer perturbations ran `1 rep` while `base_tr_cpu` used `reps=3` (`run_all.py`).
3. Stale `factor_bp` forgetting comment and unused `pl_ard` / `c2r_tr` variables (`learners.py`, `run_all.py`).

All 3 items were fixed before Pass 3.

## Pass 3 — Verdict: `APPROVE_FOR_LOCK`
Verified every patched line directly:
- `learners.py:663–674` (`concept_ard`) and `learners.py:846–851` (`cegis_memo`): subset checks use non-mutating `_find_minimal_separator()`, reserving tail truncation exclusively for `all_keys` fallback.
- `run_all.py:1242–1261`: all 3 transfer perturbations run across `reps` matching `base_tr_cpu` / `base_tr_att`.
- Cleanup verified (`factor_bp` comment, unused vars removed).

## Methodological Caveats Required to Be Disclosed in Final Report
1. `abl_no_recurrent` passes unchained `public_ep["x"]` to both `make_obs_fn` and `step_fn`, so its coverage drop reflects verifying unchained proposals against the true chained trajectory in `verify_primary_episode`.
2. `abl_no_history` hides `c_key` cleanly while keeping `h_*` enabled; at stage 2, `h_op` (stage 1's winning op) still partially leaks `(prev_cue, prior_event)`.
3. `GuardedRelation.alt_ops` is never populated in Suite 1 (first-verified single-solution search stops at route 1); backup-justification rescue is evaluated in Suite 2 `F9_env_change`.
4. Baseline scope notes in Suite 1: `active_automata` spends `0` paid probes on Suite 1 because `prior_event` is passively observable (paid probing exercised in Suite 6 `NC5`); `learned_policy._pair_keys` pairs sorted neighbors `(i, i+1)` rather than all pairs; `factor_bp` uses unary attribute→op factors only (no attr–attr factors or cycle check).
5. Suite 2 notes: `F3_equiv` and `F5_composed_procedure` run identical inline finite-domain evaluations for `concept_ard`, `decision_tree`, and `state_refinement`; `F7_dormant_relevant` hands `decision_tree` the clean tail `stream[-32:]`; `F8`/`F9` share identical role projection / alt-justification logic for `state_refinement`; `F9` checks survival rather than post-reversal min cost; `invalid_claims` is only populated on `F3`/`F5`.
6. Suite 3 notes: `Dep A` (`sep_a`) is discovered outside the per-episode probe loop using `eps[:12]`'s `active_mask_idx` (discovery cost not folded into `full_chain`'s `ext_probes`); `final_only` is pre-seeded with `acq_C` and still runs `B`'s mask search; `drop_unrelated` queries an independent table with zero interference; `shuffled_links` uses an honest random shuffle (leaving a 2-entry `acq_B` unchanged 50% of the time).
7. Suite 5 notes: `active_bucket_ser_bytes` measures only the active bucket (not full `postings`/caches/tree); `concept_ard` and `cue_last_winner` benchmark 1,000 hits on one repeated query key; `dt_warm_inspected` counts only checks where the tree predicted `1` (though `dt_warm_cpu_ms` includes all calls).
8. `verify.py` verifies `seeds.json`, `r=0` across all 4 `(K, N)` Suite 1 configs (`1,536` confirmatory rows), and milestone recomputation — it does not re-verify `r=1,2`, Suite 7 transfer logs, or raw traces for Suites 2–6. Suite 7 transfer perturbations execute sequentially rather than rotated alongside `base`.
9. `serialized_bytes()` excludes derivable secondary index `rel_by_cue` and `self.rng`; `PrimaryWorld` transfer leaves `op_type`, `ast`, and `c_key` unchanged, and `port` is unused by env/learners.
