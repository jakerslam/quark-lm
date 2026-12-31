# Independent Pre-Lock Review — Cycle 110 & Foundations 110

Reviewed read-only by dedicated adversarial research subagent (`65a3b43d-ba53-4ce1-a923-202ffa5d9d43`).

## Round 1 — `VERDICT: BLOCKED` (28 Findings, All Resolved)

Critical live-reproduced defects caught & fixed before confirmatory seed lock:
1. **`propagate_ir` pruned `unknown_obs` domains** (critical C1/C6 soundness bug) → fixed via `_shrink()` guard preserving all `unknown_obs` domains intact.
2. **`_solve_single_comp` claimed `"solved"` after `budget_hit`** (also fixed silent `budget_hit` omission inside branch loop) → now always returns `("budget", best_cost, best_assign)`.
3. **`_solve_epistemic_robust` omitted `limit - 1` / `+1` pass cost with routes** → fixed & live-verified.
4. **`solve_highs_milp` skipped `unknown_vars()` guard when `structural_features` was empty, lacked `time_limit`, and skipped post-rounding constraint verification** → fixed.
5. **`run_composed_pipeline` dropped `routes` (violating C7)** → fixed via `_with_routes(...)`.
6. **Double-counted fuel (`effects` `add 2` + `resource_delta=2`)** → fixed (`effects=()`, `resource_delta` single source of truth + guard in `lowering.py` & `oracle.py`).
7. **`binder.py` error-classification masking & KCL one-sided acceptance** → fixed (`vector_bindings`, non-empty inflows & outflows, distractor-aware `kind_mismatch` priority).
8. **`formulator.py` `KeyError` on deleted primary law & silent swallowing of `ambiguous` on extra laws** → fixed (`missing_law`, surface `ambiguous`).
9. **`equiv.py` hardcoded `A/B`, `Symbol("p")`, bundled `trap_check`, and fabricated `rw.sub_zero_move_rhs` chains** → fixed (dynamic noncommuting symbols, dynamic shared factor, independent counterexample search, honest AST/string rule detection).
10. **`oracle.py` omitted `minimize_moves`, checked only 4/11 IR ops, and skipped `opaque`/`disables`/`in`/`neq`/`lt`** → fixed across all 11 ops & predicates.
11. **`knowledge.py` `sys.path` shadowing (`docs/c109`)** → removed.
12. **`solve_sequential_search` ignored `disables` / `cost_depends_on`** → enforced & refused respectively.
13. **`fw.meta` leaks into `lowering.py` and `compose.py`** → completely removed (`goal_preds` passed explicitly).
14. **Fake reuse/budget items (`f105::Search` claim, `solve_hybrid_world` dummy model, discarded rewrite cert, unbilled `budget_remaining_nodes`, dead `ScopedMemo`)** → fixed and/or honestly disclosed.
15. **Timing/fairness issues (salted `hash`, per-seed-only order, mixed C++/Python loop, unbilled `compute_structural_features`, slowest-2 portfolio, hardcoded `p_fix`, pseudo-replicated `S5` pooling, un-relabeled S7 variants, thin `verify.py`)** → fixed! Billing `compute_structural_features` flipped pilot `H8` `conductivity_vs_fixed` honestly from **`+3.19%`** to **`−71.19%`**!

## Round 2 — `VERDICT: APPROVED` (Cleared for Confirmatory Seed Lock)

Re-audited all updated `docs/c110/` modules read-only, re-ran live edge-case repros for all 12 soundness bugs, and ran `docs/c110/verify.py` on `pilot_raw.jsonl` (`exit 0`, `383` rows verified).

### Mandatory Honest Disclosures (Carried into Final Reports)
1. **Sequential backend** is standalone `heapq` Dijkstra (`backends.py::solve_sequential_search`), **not** `docs/f105/planner.py::Search`. (Stale docstring line corrected pre-lock.)
2. **SymPy executes algebraic normalization** in `equiv.py`; `rewrite_pack.json` supplies guard metadata & rule IDs rather than an executed AST rewriting engine. (`rw.group_additive_terms` added to `rewrite_pack.json` pre-lock; `_search_counterexample` uses bounded `eval` on controlled task strings.)
3. **Hybrid split scope:** `hybrid_config_plus_transport` splits a disjoint parallel config variable (`cfg_y`, unconstrained) from the sequential tail (`cfg_x` remains sequential due to ordering precondition on `prep_ramp`).
4. **Relabeling boundary:** `relabel_world` randomizes entity IDs, property IDs, `schema_tag`, and `type_tag`, while preserving ontology edge `rel_tag` tokens (`has_origin`, `member_of`, `flows_into`, `flows_out_of`, `in_loop`, `exclusive_with`, `coupled_with`), units (incl. disambiguating `m_bound`, `V_src`), and `kind` flags; `obj.rel_vocab` is unused.
5. **Law extensibility:** `laws_pack.json` carries metadata/role schemas rather than an executable algebraic AST; the 8 constraint ops compile in Python (`formulator.py`). `domains_pack.json` is declarative metadata; `dc_circuits.v1` needed 0 edits because `kcl_balance`, `bilinear_eq`, and `eq_linear_sum` already existed in C110 IR.
6. **Epistemic semantics (`S7`):** `unknown_fault -> impossible` is exact under *no-recourse universal robustness* (`I_sup + I_flt == 3` for all `I_flt in {0,1,2}`), paired with positive `unknown_fault_robust` (`I_flt * 0 == 0`).
7. **Unexercised catalog entries:** `alg.dep_invalidation` (`DepCache`) is unimplemented and `alg.goal_regression` is uncalled in C110 benchmarks; `ScopedMemo` is wired into `run_composed_pipeline` (`memo_hits: 0` on distinct graphs).
8. **Selector economics (`H8`) & textbook credit:** Billing `compute_structural_features` (`nx.approximation.treewidth_min_fill_in`) makes adaptive selectors **slower** than `fixed_best_general` (`alg.deferred_mrv`) on `N <= 32`, while `decomp` crushes `no_decomp` on separable `independent` graphs. Core gains come from HiGHS (`scipy.optimize.milp`), `sympy`, `networkx`, and textbook CSP/DP/bucket-elim/Dijkstra.
9. **`F110 RelationalThreadV2` scope:** 4-stage serializable sequential task agenda (no branching or mid-search suspension; tested on mechanics + linear/bilinear/robust-unknown circuits, not S3 hybrid or S6 online adaptation).
10. **Residual notes:** `verify.py` reads certain secondary flags (`unk_conflated`, `milp_parity`, `equiv_reuse_ok`, `S6_compose`/`S6_adapt`/`F110` booleans) from JSONL and replays `assign_dc` (not `nd`/`dp`/`ve`/`milp`) in S5, echoing `results.json` summary CIs; `conv_portfolio` is not billed `feat_ms` (conservative against Concept); `S8` ablation 6 tests HiGHS internal refusal rather than disabling `selector.py`; protocol drift noted (`0/15/20` distractors, `S1` arms `B/F/G` omitted, `S5` `shared_resource` omitted, `S7` `W` power budget omitted, `S7` `n=12` seeds, `S6` 4-bool bucket selector).
