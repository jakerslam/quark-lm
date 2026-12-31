# Cycle 110 · Adaptive Algorithmic Cognition & Autonomous Model Formulation

- **Branch:** `cycle110/autonomous-formulation` (branched from Cycle 109 `80abe4a`)
- **Strict lock chain:**
  1. `894b254` — Preregistration ([autopsy.md](autopsy.md), [spec.md](spec.md), [protocol.md](protocol.md), [F110 protocol](../f110/protocol.md))
  2. `3b60243` — Audited harness, packs, pilot, and review ([independent-review.md](independent-review.md), [pilot_results.json](pilot_results.json), [laws_pack.json](laws_pack.json), [rewrite_pack.json](rewrite_pack.json), [algorithms_pack.json](algorithms_pack.json), [domains_pack.json](domains_pack.json))
  3. `6f9d0a5` — Separate fresh untouched SHA-256 seed lock ([seeds.json](seeds.json), `quark-c110-confirmatory-v1`, `n=16`, disjoint from pilot `range(6)` and train `quark-c110-train:*`)
- **Confirmatory archive:** [confirmatory_results.json](confirmatory_results.json) (`299.41s` CPU, `reps=3`, `n=16` core / `n=8` heavy topology & tournament / `n=12` circuits), `confirmatory_raw.jsonl.gz` (`661` rows; decompressed JSONL SHA-256 `f80e330d55450d03e15d4033e5a2ceb98a33768c628011246ff8af762c1c8b45`, compressed `.gz` SHA-256 `7b1e55c4b92deba47bc322504af3bae8b0c8c42acb9c4b77f0bad79866101b76`)
- **Companion report:** [Foundations 110 · Unified Relational Cognition v2](../f110/README.md)
- **Independent verification:** `python3 docs/c110/verify.py docs/c110/confirmatory_raw.jsonl.gz --results docs/c110/confirmatory_results.json --mode confirmatory` → exit `0` (`661` rows checked, `102` S1 witnesses replayed + `42` impossible oracle-verified, `168` S5 topology witnesses replayed, `48/48` S7 circuit cases exact, `20/20` F110, `0` mismatches).

## Executive Headlines

1. **7/7 correctness gates (`C1–C7`) passed and 7/8 hypotheses (`H1–H7`) passed; `H8` honestly failed its adaptive-selection bar.**
2. **Billing selector overhead flipped the verdict.** Once `compute_structural_features` (including `nx.approximation.treewidth_min_fill_in`) was honestly charged to feature-reading selectors, `concept_conductivity` (`17.532 ms`) **lost** to the train-selected fixed baseline `alg.deferred_mrv` (`15.179 ms`, **`−18.005% [−91.430, +23.712]`**) and tied conventional `conv_feature_selector` (`17.421 ms`). In pilot before billing, it looked like `+3.19%`; billing flipped pilot to `−71.19%` and confirmatory to `−18.01%`.
3. **Matched structural decomposition scales dramatically on identical separable graphs.** At `N=24` (`independent`), `decomp` (`0.628 ms`) beat matched `no_decomp` (`33.122 ms`) by **`+98.041% [97.158, 99.558]` (`52.8×`)** with `0` budget hits; at `N=32`, **`+99.674% [99.574, 99.748]` (`0.803 ms` vs `284.574 ms`, `354.3×`, `3` `no_decomp` budget hits)**.
4. **Formulation & binding moved from Cycle 109's human-wired compilers to neutral typed/unit/directed fact graphs.** `144/144` exact across 9 strata (including opaque-relabeled + 20-distractor mechanics, scheduling, and resource allocation), **`160/160`** adversarial role binding (`+100.0 pp` over `name_only` on relabeled worlds), `9/9` unsafe transitions rejected + `1/1` opaque refused + `1/1` hybrid split replayed, `5/5` equivalences verified + `6/6` unsound traps rejected, and **`48/48`** held-out DC circuits exact (`0` engine edits within C110's IR; see disclosures §6).
5. **Independent pre-lock review caught 28 defects** (including critical `unknown_obs` pruning in `propagate_ir`, silent `budget_hit` optimality claims, epistemic route `+1` cost omission, `fw.meta` leaks, double-counted fuel, and unbilled selector feature extraction) — all fixed prior to locking `3b60243` and `6f9d0a5` ([independent-review.md](independent-review.md)).

---

## 1. Gate & Hypothesis Scorecard

### Correctness Gates (`C1–C7`): **7/7 PASS**
| Gate | Status | Result |
|---|---|---|
| `C1` Zero invalid witnesses | **PASS** | `0` invalid (`S1` `102` replayed, `S5` `168` replayed, `S7` `48` checked) |
| `C2` Zero unsafe lowering certifications | **PASS** | `9/9` unsafe rejected; `1/1` opaque refused (`insufficient_evidence`) |
| `C3` Zero unsupported impossibles | **PASS** | `0` mismatches (`42` S1 impossibles oracle-verified) |
| `C4` Zero invalid equivalence certifications | **PASS** | `0` invalid certs; `6/6` traps rejected with counterexamples |
| `C5` Exact settled optima agreement | **PASS** | `0` mismatches across S1 (`144/144`), S1 HiGHS (`128/128`), S5, S7 (`48/48`) |
| `C6` `unknown_obs` never conflated with `decision_var` | **PASS** | `0` conflations (`ablation 1` confirms removal conflates `f:u0`) |
| `C7` Alternative pathways preserved | **PASS** | `0` lost routes (`mech_alternatives` `16/16` exact, `15/16` feasible) |

### Research Hypotheses (`H1–H8`): **7/8 PASS, 1/8 Honest FAIL**
| ID | Hypothesis | Status | Confirmatory Result |
|---|---|---|---|
| `H1` | Autonomous formulation (`≥90%`) | **PASS** | **`144/144` (`100.0%`)** exact via same `shared_csp` backend as human oracle (`128/128` HiGHS linear parity) |
| `H2` | Role binding (`100%` & `≥+50 pp` relabel) | **PASS** | **`160/160`** exact; relabeled `100.0%` vs `name_only` `0.0%` (**`+100.0 pp`**) |
| `H3` | Verified lowering & hybrid | **PASS** | `9/9` unsafe rejected, `2/2` safe certified, `1/1` opaque refused, hybrid replayed (`cost=4`) |
| `H4` | Equivalence derivation | **PASS** | `5/5` valid derived (`sympy`-verified), `6/6` traps rejected, **`16/16`** runtime moment-cert reuse parity |
| `H5` | Algorithmic cognition (`≥95%`, `0` ineligible) | **PASS** | **`100.0%`** verified sound eligibility, **`0`** ineligible dispatches |
| `H6` | Procedure composition & online adaptation | **PASS** | **`5/5`** multi-stage pipelines exact (`mech_indep_2` rewrote `eq_sum_moment → eq_sum_weighted`), **`4/4`** forced-stall online switches verified & matching HiGHS |
| `H7` | Cross-model portability (`dc_circuits.v1`) | **PASS** | **`12/12`** on ALL 4 relabeled variants (`linear_kcl_kvl` `12/12` MILP-eligible; `bilinear_var_r` `0/12` MILP-eligible; `unknown_fault` `12/12`; `unknown_fault_robust` `12/12`), `3/3` deletion controls degraded |
| `H8` | Adaptive economics (`≥20%` & CI>0) | **FAIL** | `conductivity_vs_fixed`: **`−18.005% [−91.430, +23.712]`** (FAIL); `ind_decomp_vs_nodecomp_N24`: **`+98.041% [97.158, 99.558]`** (PASS) |

---

## 2. Suite Results

### Suite 1 — Autonomous Formulation & Lifecycle (`H1`, `C6`)
| Stratum | Exact | Feasible | `indexed` vs `full_scan` Savings (95% CI) | Median Irr. Props (idx / scan) |
|---|---:|---:|---:|---:|
| `mech_indep_2` | 16/16 | 13/16 | −7.13% [−10.77, −3.16] | 0 / 0 |
| `mech_indep_2_relabeled_d20` | 16/16 | 13/16 | **+24.81% [23.55, 27.36]** | 7 / 27 |
| `mech_shared_comp` | 16/16 | 10/16 | −2.35% [−8.62, +0.79] | 0 / 0 |
| `mech_shared_res` | 16/16 | 13/16 | −8.20% [−11.98, −3.63] | 0 / 0 |
| `mech_coupled_eq` | 16/16 | 4/16 | +0.34% [−4.17, +7.27] | 0 / 0 |
| `mech_alternatives` | 16/16 | 15/16 | −4.07% [−16.19, +8.89] | 0 / 0 |
| `mech_unknown_force` | 16/16 | 16/16 | −5.55% [−13.37, −0.95] | 0 / 0 |
| `scheduling_budget` (d=15, relab) | 16/16 | 10/16 | −1.66% [−6.42, +5.75] | 5 / 20 |
| `resource_alloc_budget` (d=20, relab) | 16/16 | 8/16 | +2.12% [−3.53, +5.36] | 7 / 27 |

- **Lifecycle median CPU breakdown:** `pack_load 0.172 ms`, `retrieve 0.060 ms`, `bind 0.106 ms`, `lower 0.006 ms`, `equiv 0.000 ms` (when disabled), `execute 0.106 ms`, `verify 0.031 ms`, `cold_pickle_roundtrip 0.081 ms`. **On small worlds, formulation (`~0.172 ms`) exceeds solving (`0.106 ms`) by `1.6×`.**
- Notice `indexed` retrieval only beats full scan when distractor count is large (`+24.81%` at `d=20` on `mech_indep_2_relabeled_d20`), and retains `5–7` irrelevant properties attached directly to live entities.

### Suite 2 — Adversarial Role Binding (`H2`)
Overall exact classification across `160` trials (`10` classes × `16` seeds):
- **Concept relational binder:** **`160/160` (`100%`)**
- `dir_blind` ablation: `144/160` (failed `direction_mismatch` `0/16`)
- `name_only` baseline: `96/160` (failed `renamed_reordered` `0/16`, `unfamiliar_count` `0/16` due to opaque `z_*` tags, `unit_mismatch` `0/16`, `kind_mismatch` `0/16`)
- `unit_blind` ablation: `64/160` (failed all 6 unit-reliant classes `0/16`)

### Suite 3 — Verified Lowering, Interference & Hybrid (`H3`, `C2`)
- **Safe:** `safe_small_commuting` (`exhaustive_small`, `4` states, `26` steps) & `safe_large_16` (`symbolic_sufficient`, `1,320` steps).
- **Unsafe negative controls (`9/9` rejected):** `noncommuting_writes`, `destructive_interference`, `resource_replenish`, `temp_config`, `irreversible`, `safety_invariant`, `time_expiring`, `state_dep_cost`, `route_prep_interference`. (Ablating lowering verification lets **all `9/9`** pass falsely as `verified_factored`!)
- **Insufficient evidence:** `insufficient_opaque` → `insufficient_evidence` (`opaque_refusal`).
- **Hybrid:** `hybrid_config_plus_transport` → `hybrid_split`, factored `cfg_y=1` (`cost=0`), sequential trace `['set_cfg_x_-1', 'refuel_cart', 'prep_ramp', 'deliver_eq']` (`cost=4`, `43` expanded, oracle replay `ok`). *(Disclosed: `cfg_y` is a disjoint parallel config variable; `cfg_x` stays inside sequential search due to ordering precondition on `prep_ramp`.)*

### Suite 4 — Autonomous Equivalence Derivation (`H4`, `C4`)
- **Valid (`5/5`, all `sympy`-verified):** `eq.centered_to_expanded_moment` (`17.35 ms`, `rw.distribute_mul_sub → rw.factor_const_from_sum → rw.factor_common_mul`), `eq.cost_factoring` (`6.06 ms`), `eq.ohm_power_substitution` (`2.01 ms`), `eq.kcl_rearrangement` (`3.75 ms`, `rw.group_additive_terms`), `eq.add_sub_cancel` (`2.46 ms`, `rw.add_sub_cancel`).
- **Invalid-generalization traps (`6/6` `rejected_guard`, all with live-searched counterexamples):** `zero_factor_cancel` (`nonzero_factor`), `noninvertible_sq_root` (`same_sign_domain`), `int_floor_div_roundtrip` (`divisible_by_k`), `noncommuting_swap` (`commutative_ring`), `domain_sign_flip` (`nonneg_domain`), `feas_not_opt_cost_drop` (`preserves_optimality`).

### Suite 5 — Larger-Scale Structural Topologies (`N=8..32`, `n=8` seeds)
| Topology | `N` | `tw` | `decomp` (ms) | `no_decomp` (ms) | `dp_chain` (ms) | `var_elim` (ms) | `highs_milp` (ms) | Peak DC (B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `independent` | 8 | 1 | **0.269** | 0.404 | — | 0.341 | 1.342 | 15,864 |
| `independent` | 12 | 1 | **0.379** | 1.300 | — | 0.497 | 1.526 | 21,928 |
| `independent` | 16 | 1 | **0.478** | 3.606 | — | 0.615 | 1.547 | 26,840 |
| `independent` | 24 | 1 | **0.628** | 33.122 | — | 0.909 | 1.989 | 37,224 |
| `independent` | 32 | 1 | **0.803** | 284.574 *(3 bgt)* | — | 1.270 | 1.873 | 48,272 |
| `chain` | 8 / 16 / 32 | 1 | 0.266 / 0.512 / 0.719 | 0.222 / 0.384 / — | **0.185 / 0.282 / 0.397** | 0.423 / 0.762 / 1.613 | 1.294 / 1.436 / 1.775 | 8K–26K |
| `tree` | 12 / 24 | 1 | 0.720 / 1.058 | 0.602 / — | — | 1.665 / 2.841 | 4.077 / 4.581 | 11K–20K |
| `bounded_tw_ladder` | 8 / 12 / 16 | 2 | 0.250 / 0.305 / 0.422 | 0.210 / 0.235 / 0.338 | — | 0.544 / 0.757 / 0.991 | 1.574 / 1.420 / 1.492 | 8K–14K |
| `sparse_cycle` | 12 / 24 | 2 | 0.271 / 0.456 | 0.204 / — | — | 0.636 / 1.377 | 1.398 / 1.537 | 11K–20K |
| `dense_coupled` | 8 / 12 / 16 | 4 | 0.891 / 2.495 / 7.495 | 0.883 / 2.367 / 7.431 | — | — | 1.895 / **2.301 / 7.188** | 14K–28K |
| `bilinear_nonlin` | 8 / 16 / 24 | 1 | **0.284 / 0.466 / 0.584** | 0.499 / 2.035 / — | — | 0.387 / 0.666 / 0.929 | — *(inelig)* | 15K–33K |

Matched `independent` savings per size (`decomp` vs `no_decomp`, 10K bootstrap): `N=8` `+33.334% [6.992, 48.212]`, `N=12` `+71.773% [61.402, 85.373]`, `N=16` `+85.885% [76.833, 90.669]`, `N=24` **`+98.041% [97.158, 99.558]`**, `N=32` **`+99.674% [99.574, 99.748]`** (`3` `no_decomp` budget hits).

### Suite 6 — 7-Arm Selection Tournament, Composition & Online Adaptation (`H5`, `H6`, `H8`)
| Selector Arm (11 tasks × 8 seeds) | Median Seed Total (ms) | Ratio vs `offline_oracle` |
|---|---:|---:|
| `offline_oracle` *(ceiling)* | 11.859 | 1.00× |
| `fixed_best_general` (`alg.deferred_mrv`, from train) | **15.179** | **1.28×** |
| `conv_feature_selector` *(billed `feat_ms`)* | 17.421 | 1.47× |
| `concept_conductivity` *(billed `feat_ms`)* | 17.532 | 1.48× |
| `concept_applicability` *(billed `feat_ms`)* | 19.257 | 1.62× |
| `researcher_domain_dispatch` (naive HiGHS) | 22.455 | 1.89× |
| `conv_portfolio` (`k * min`, not billed `feat_ms`) | 23.792 | 2.01× |

- **Composition (`5/5` verified):** `independent N=12`, `chain N=16`, `bounded_tw_ladder N=12`, `bilinear_nonlin N=12`, and `mech_indep_2` (which derived & applied `eq.centered_to_expanded_moment_n2` directly into `eq_sum_weighted` before propagation → decomposition → `var_elim`).
- **Online adaptation (`4/4` verified):** `dense_coupled N=12` stalled at `deferred_mrv(budget=3)`, deducted `50` switch-penalty nodes + consumed nodes from one `40,000`-node budget (`39,946` left), switched online to verified eligible `alg.highs_milp` preserving propagated domains (`0, 0, 3, 6` narrowed), and matched HiGHS optima (`4/4`).

### Suite 7 — Held-Out DC Electrical Circuits (`H7`)
All 4 variants relabeled + `10` distractors (`n=12` seeds each): `linear_kcl_kvl` (`12/12` exact, `12/12` MILP-eligible), `bilinear_var_r` (`12/12` exact, `0/12` MILP-eligible), `unknown_fault` (`12/12` exact impossible under no-recourse robustness, `12/12` `unknown_obs` intact), `unknown_fault_robust` (`12/12` exact solved via `R_sw=0` annihilating unknown `I_flt`, `12/12` `unknown_obs` intact). Deletion controls via `formulate_problem`: stripping KCL → `missing_law` (`0/4` constraints), Ohm → `2/4`, KVL → `3/4`.

### Suite 8 — 11 Causal Ablations
`1_no_var_id`: conflates `f:u0` as `decision_var` (`True`). `2_no_relational_binding`: `name_only` returns `missing_role` on relabeled. `3_no_indexed_retrieval`: `27` vs `7` irrelevant props. `4_no_lowering_verif`: `9/9` unsafe certified factored. `5_no_equiv_derivation`: `failed_derive`. `6_no_applicability_rules`: HiGHS backend itself refuses bilinear (`ineligible`). `7_no_adaptive_selection`: `fixed_vs_oracle = 1.28×`. `8_no_procedure_composition`: bare `chain16` hits `budget`. `9_no_partial_result_reuse`: `reused=5 ("solved")` vs `dropped=40000 ("budget")` *(narrowed=0 on seed 0)*. `10_no_dep_decomp`: `ind16` `25` vs `57` nodes. `11_no_portable_knowledge`: KCL `missing_law`, Ohm & KVL degraded.

---

## 3. Complexity, Marginal Engineering & Provenance Ledgers

- **Portable packs (`docs/c110/`):** `laws_pack.json` (`8` law schemas, `supplied_domain_law`), `rewrite_pack.json` (`11` guard specs, `supplied_rewrite_rule`), `algorithms_pack.json` (`12` Concept Algorithms, `supplied_algorithm` / `supplied_applicability_rule`), `domains_pack.json` (`dc_circuits.v1` declarative metadata).
- **Mature acquired backends:** `scipy.optimize.milp`/HiGHS `1.17.1` (BSD-3/MIT), `sympy 1.14.0` (BSD-3), `networkx 3.6.1` (BSD-3), `numpy 2.4.2` (BSD-3). Absent offline: `z3`, `ortools`, `pysat`, `pulp`.
- **Provenance ledger:** `supplied_*` (`laws`, `rewrites`, `algorithms`, `applicability`) vs `derived_*` (`role_binding`, `formulation`, `equivalence`, `lowering`) vs `selected_procedure` / `composed_pipeline` vs **`newly_acquired_general_law: 0` (deferred)**.
- **Credit where due:** Solver performance comes from classical HiGHS one-hot MILP, `sympy`, `networkx`, CSP bounds propagation, DP, bucket elimination, and `heapq` Dijkstra. Concept's genuine added layer is typed/unit/direction relational binding, epistemic `unknown_obs` preservation, static transition-interference checking, declarative applicability gating, and provenance tracking.

---

## 4. Updated Cognitive Capability Ladder

| Capability | Post-Cycle 110 Status |
|---|---|
| Direct / Inverse / Constructive / Dynamic relational / Intermediate objectives / Factored CSP | **Preserved** (`C1–C7` all pass) |
| Cross-domain cognition | **Expanded** (mechanics, scheduling, resource allocation, **DC electrical circuits**) |
| Structural decomposition | **Confirmed at scale** (`+98.04%` at `N=24`, `+99.67%` at `N=32`, matched control) |
| Unified relational cognition | **Preliminary** (`F110` `20/20` parity & suspend/resume; 4-stage serializable task agenda) |
| Autonomous variable identification | **Demonstrated** (`0` `unknown_obs` conflations; ablation breaks) |
| Autonomous role binding | **Demonstrated (within ontology `rel_tag` + units)** (`160/160`, `+100 pp` vs `name_only`) |
| Autonomous computational formulation | **Demonstrated (supplied law schemas)** (`144/144` exact) |
| Verified computational lowering | **Demonstrated (static sufficient + small exhaustive)** (`9/9` unsafe rejected, `1/1` opaque refused, disjoint parallel hybrid) |
| Equivalence derivation | **Preliminary (`sympy`-backed guarded checks)** (`5/5` valid, `6/6` traps, `16/16` reuse) |
| Algorithmic knowledge & applicability | **Established (`12`-alg pack, `100%` sound, `0` ineligible)** |
| Adaptive selection economics | **Negative result (`H8` fail)** (`−18.01%` vs `deferred_mrv` when `treewidth_min_fill_in` billed) |
| Computational procedure composition | **Demonstrated** (`5/5` pipelines, `4/4` forced-stall online switches) |
| Autonomous law / algorithm discovery & recursive compounding | **Deferred / Unproven** |

---

## 5. Answers to the 20 Final Research Questions

1. **Can Concept formulate unfamiliar computational problems from supplied conceptual knowledge?** Yes (`144/144` exact across 9 strata from raw typed/unitized `FactWorld`s).
2. **Can it independently identify relevant variables?** Yes (`0` missed, `0` conflated across `144` worlds).
3. **Can it distinguish controllable variables from unknown observations?** Yes (`0` conflations; `propagate_ir` never prunes `unknown_obs`; `unknown_fault` & `unknown_fault_robust` both exact).
4. **Can it derive correct role bindings?** Yes (`160/160`, `+100.0 pp` over `name_only` on relabeled entity/prop/schema names; ontology `rel_tag` & units still preserved — see §6).
5. **Can it construct valid constraints from ordinary computational laws?** Yes (within the 8 compiled Python op schemas matching `laws_pack.json`).
6. **Can it determine when factored lowering is justified?** Yes (`safe_small_commuting` exhaustive + `safe_large_16` symbolic sufficient).
7. **Can it reject invalid lowering?** Yes (`9/9` unsafe negative controls rejected + `1/1` opaque refused).
8. **Can it preserve noncommuting sequential semantics?** Yes (standalone `heapq` Dijkstra enforcing `disables`, `available_steps`, `resource_slot >= 0`, and `safety_invariants`, refusing `cost_depends_on`).
9. **Can it derive verified algebraic equivalences?** Yes with `sympy` performing algebraic normalization (`5/5` valid, `6/6` traps rejected, `16/16` runtime reuse parity).
10. **Can it choose applicable computational algorithms?** Yes (`100.0%` sound, `0` ineligible dispatches across `88` tournament tasks).
11. **Can it distinguish applicable procedures from economical procedures?** Partially — `concept_conductivity` beat naive `researcher_domain_dispatch` (`17.53` vs `22.46 ms`) and `conv_portfolio` (`23.79 ms`), **but lost** to `fixed_best_general` (`15.18 ms`) once feature extraction was billed!
12. **Can it compose multiple algorithms during one investigation?** Yes (`5/5` pipelines including `symbolic_rewrite → propagate → decomp → var_elim`, plus `4/4` online stall switches).
13. **Can computational knowledge transfer across synthetic models?** Yes (`dc_circuits.v1` reused `laws_pack.json` + `algorithms_pack.json`, `3/3` deletion controls degraded).
14. **Can new domains be introduced with less task-specific formulation engineering?** Yes once required IR ops (`kcl_balance`, `bilinear_eq`, `eq_linear_sum`) exist; genuinely new operator algebra still requires Python IR additions.
15. **Which capabilities are conventional equivalents?** Solver backends (HiGHS, `sympy`, `networkx`, CSP/DP/VE/Dijkstra), feature-bucket selection (`conv_feature_selector` matched `concept_conductivity`), and 4-stage task agenda (`F110`).
16. **What additional capability arises from Concept's representation and relational organization?** Unified typed/unit/directed fact binding with epistemic `unknown_obs` safety, declarative applicability gating preventing illegal solver calls (e.g., HiGHS on bilinear Ohm), static lowering refusal, and full provenance ledgers.
17. **How much computational expenditure is attributable to formulation itself?** `0.172 ms` (`retrieve 0.060 + bind 0.106 + lower 0.006`) vs `0.106 ms` solve (`1.6×` solve cost on small worlds); `compute_structural_features` (`treewidth_min_fill_in`) cost enough to invert `H8`!
18. **Does the approach remain viable on larger and more structurally difficult problems?** Strongly on separable/chain/tree/bilinear graphs (`0.803 ms` at `N=32` `independent`, `0.397 ms` `chain N=32`); dense coupled `N=16` hits `7.2–7.5 ms` for both HiGHS and CSP.
19. **What architectural machinery remains necessary?** `ir.py`, `binder.py`, `lowering.py`, `formulator.py`, `selector.py` applicability gate, `backends.py` (HiGHS + CSP/DP/VE + Dijkstra), `oracle.py`, and JSON packs.
20. **What serves as the best future autonomous learning target?** Learning (a) cheap linear-time structural features/cost models (replacing expensive `treewidth_min_fill_in`), (b) law AST compilation from data instead of Python `_compile_binding_to_constraint`, and (c) candidate rewrite rules & `rel_tag` ontology mappings from examples.

---

## 6. Mandatory Disclosures, Negative Results & Next Protocol

All 10 disclosures from [independent-review.md](independent-review.md):
1. Sequential backend is standalone `heapq` Dijkstra (`backends.py::solve_sequential_search`), **not** `docs/f105/planner.py::Search`.
2. `sympy` executes algebraic normalization in `equiv.py`; `rewrite_pack.json` provides guard metadata & IDs, not an AST term-rewriter (`_search_counterexample` uses bounded `eval` on controlled task strings).
3. `hybrid_config_plus_transport` separates a disjoint parallel config var (`cfg_y`, unconstrained) from the sequential tail (`cfg_x` stays sequential due to `prep_ramp` ordering precondition).
4. `relabel_world` randomizes entity IDs, property IDs, `schema_tag`, and `type_tag`, while **preserving** ontology edge `rel_tag` tokens, units (incl. pseudo-units `m_bound`, `V_src`), and `kind` flags; `obj.rel_vocab` is unused.
5. `laws_pack.json` carries schemas/metadata rather than executable algebraic ASTs; the 8 ops compile in Python (`formulator.py`). `domains_pack.json` is declarative metadata; `dc_circuits.v1` needed 0 edits because `kcl_balance`, `bilinear_eq`, and `eq_linear_sum` already existed in C110 IR.
6. `S7 unknown_fault -> impossible` is exact under *no-recourse universal robustness*, paired with positive `unknown_fault_robust` (`I_flt * 0 == 0`).
7. `alg.dep_invalidation` (`DepCache`) is unimplemented; `alg.goal_regression` is uncalled in C110; `ScopedMemo` is wired (`memo_hits: 0` on distinct graphs).
8. `H8` **failed** (`−18.005%`) once `compute_structural_features` was billed; textbook/library algorithms account for raw solver speed.
9. `F110 RelationalThreadV2` is a 4-stage serializable task agenda (no branching or mid-search suspension; tested on mechanics + circuits, not S3 hybrid or S6 online adaptation).
10. Minor residual notes: `verify.py` reads secondary JSONL flags (`unk_conflated`, `milp_parity`, `equiv_reuse_ok`, `S6_compose`/`S6_adapt`/`F110` booleans), replays `assign_dc` only in S5, and echoes summary CIs; `conv_portfolio` is unbilled `feat_ms` (conservative against Concept); `S8` ablation 6 tests HiGHS internal refusal; protocol drift (`0/15/20` distractors, `S1` arms `B/F/G` omitted, `S5` `shared_resource` omitted, `S7` `W` power budget omitted, `S7` `n=12` seeds, `S6` 4-bool bucket selector).

**Next protocol (Cycle 111):** Replace `O(N^3)` `treewidth_min_fill_in` with `O(|V|+|E|)` degree/cycle/component checks so selection stays cheaper than solving (`H8`), scale dense coupled graphs to `N ∈ {24, 32, 48}` where HiGHS truly pulls ahead of branching, compile laws from actual JSON expression ASTs (removing Python `_compile_binding_to_constraint` cases), test real coupled balance→transport hybrids, and move to **autonomous ontology/law-role discovery** (eliminating preserved `rel_tag` reliance).
