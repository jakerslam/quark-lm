# Independent Pre-Lock Review — Cycle 111 & Foundations 111

Reviewed read-only by dedicated adversarial research subagent (`21d752ad-a1fe-45e3-a896-3f8a0bef1066`).

## Round 1 — `VERDICT: BLOCKED` (15 Findings, All Resolved)

Critical live-reproduced defects caught & fixed before confirmatory seed lock:
1. **`role_discovery.py` Stage 3 scope crash** (`4/100` random seeds exceeded `law.signed_moment` `[-16, 16]`, plus unshuffled `keys3`) → fixed (`[-12, 12]` range, `(ValueError, TypeError)` guards, shuffled columns, `true3 in valid3`; `0/100` crashes/fails!).
2. **`exec_lib.py` / `synth.py` `bool`/`int`/`neq`/`id`/`fold_add` parity bugs** → strict `type(x) is int`/`bool` kernels, fixed `eq`/`neq`, added `"id"` to `_eval_ast_fast`, equal-length/non-empty/strict-`int` `fold_add` checks on both evaluators.
3. **`exec_lib.py` soundness bypasses** (`checked_cases=True`, `observations_only`, `output_type` mismatch, `version=True`, bool bounds, `export` of invalidated records, `revise` missing metadata validation, unrelated imports blocked after invalidation) → all fixed & live-verified.
4. **`role_discovery.py` dummy Stages 1 & 4** → replaced with real `_match_props_by_unit_and_edge`; randomized Stage 5/6 row 6 & verified `true6 in valid6`.
5. **`C2` hardcoded `sympy` check** → now inlines the synthesized `constructed.g2.signed_moment` AST and checks `f*x - f*p` vs `f*x + f*p`.
6. **`S2_neg` 4–6 bypassed `promote_constructed` & mismatched budgets** → routed through `promote_constructed`, matched `max_candidates=4000`.
7. **`S4` missing `g3_safe_pair` & weak `H5` gate** → added `g3_safe_pair` (3 Gen-3 behavioral families); strict `H5` gate requires `retain_all=3/3`, `drop_g1/drop_g2/finals_only` failing `g3_ok`, and `plus_unrelated_distractors=3/3` (honestly reports `2/3` intelligence-noise drop under fixed `4,000` budget!).
8. **`S7` seed truncation (`seeds[:8]` & `train range(6)`)** → uses ALL `16` confirmatory seeds & `train range(8)`.
9. **`S1` & `F111` scope** → `exec_laws_pack.json` accurately records 7 laws with honest `"method": "finite_spot_check", "scope_complete": false`; `S1` runs real downstream equilibrium & circuit query search via isolated `ExecLibrary`; `F111` adds G2 `g2_mom`, live `verify` stage, and 6 ablation entries.
10. **`S2` helper-library confound & `synth.py` Layer-0 duplicate `0`** → each strategy builds its own helpers; single Layer-0 literal `0` (`g1_abs`: `1,017 → 150` cands for `goal_req_guided`, `229 → 198` for `conv_oeg_synth`); non-const bools + bool-first ordering.
11. **`S5` compounding fairness** → randomized `(cold, warm, oeg)` order per `(seed, j)`, distinct shuffled `synth_cases`, `s5_all_verified` gated.
12. **`S7` timing/witness hygiene** → per-rep randomized feature & pure-Python arm order (HiGHS separate), real `progressive_features` timing, `sw_unsolved` tracked, `oracle.verify_topology_witness` checked on every solved arm (`invalid_witnesses: 0`).
13. **`verify.py` read-only & completeness** → NEVER overwrites `exec_laws_pack.json`; validates `seeds.json` length/uniqueness/SHA-256/disjointness; live-replays `S1`, `C4`, `C6`, `S4` vs `results.json`, `S5 K=16`, ALL `S6` seeds, ALL `S7` `cond_assign` witnesses, and 1 live `ConstructionThread` pickle suspend/resume.

## Round 2 — `VERDICT: APPROVED` (Cleared for Confirmatory Seed Lock)

Mandatory honest disclosures carried into final reports:
1. `goal_req_guided` is classical typed/unit-directed OEG bottom-up program synthesis + `fold_add` template lifting; `_synthesize_collection` does not differentiate `use_oeg` (`filter_pos_sum` `cands=2` across all 4 strategies).
2. `H5` sensitivity to distractors: under fixed `4,000`-candidate budget, `plus_unrelated_distractors` drops from `3/3` to `2/3` (`g2_clr` and `g3_safe_pair` fail) — authentic intelligence noise, no hidden budget bump. Same for `conv_oeg_library` (`2/3`).
3. `H6` compounding scope: `warm_vs_cold` at `K=16` is tiny (`+0.894%` in pilot) reflecting amortized `g1_abs` (`150` cands) vs `g2_clr` (`4,000` cands); `warm_vs_oeg` (`+20.675%` in pilot) reflects unit-directed pruning on `stream.clr_j`. `stream.clr_j` shares 9 base tuples + 2 random tuples (shuffled), and `g1_abs` acq used `max_candidates=2500` vs `4000` for `stream.clr_j`.
4. `H8` identical tie: `concept_conductivity_light`, `conv_lightweight_selector`, and `concept_applicability_light` produce identical picks (`60/60` pilot instances, `17.342 ms`); gain over `fixed_best_general` (`alg.deferred_mrv`) comes solely from `O(|V|+|E|)` features + picking `dp_chain` on chains and `highs_milp` on dense linear `N>=16`.
5. Residual notes: `verify.py` does not independently replay `S2`/`C2`/`C7`, `S2_neg`, `S3`, `S5 warm_vs_oeg`, `S7` CI from raw `solver_ms`, or individual `F111` rows beyond 1 live thread; `role_discovery.py` Stages 5–6 randomize row 6 only; `S8` ablations `5` & `6` summarize `C6`/`C7`; `exec_laws_pack.json` carries `method="finite_spot_check", scope_complete=false`; `sympy` remains the algebraic equivalence oracle.
