# Cycle 111 — Preregistered Experimental Protocol

**Campaign:** Synthetic Cognition — Executable Knowledge Construction & Cognitive Bootstrapping
**Baseline:** `cycle110/autonomous-formulation` (`3f5717b`)
**Lock discipline:** Preregistration commit → audited harness + pilot + independent review → lock commit → fresh disjoint SHA-256 seed draw (`quark-c111-confirmatory-v1:{i}`, `i=0..15`, separate from pilot `range(6)` and selector train `quark-c111-train:{i}`, `i=0..7`) → unmodified confirmatory run → independent `verify.py` → archive + SHA-256 hashes.

## 1. Hard Correctness Gates (`C1–C7`, ALL must pass)

| Gate | Requirement |
|---|---|
| `C1` | Zero invalid authoritative concept promotions (`constructed_verified` strictly requires complete verification + `0` negative-control promotions!). |
| `C2` | Zero unsupported equivalence certifications across equivalent construction pairs. |
| `C3` | Zero unsafe/ambiguous role mappings accepted as `verified_unique` in Suite 6 role discovery. |
| `C4` | Zero silent scope violations (`ExecLibrary.call` enforces types, bounds, arity, vector lengths). |
| `C5` | `100%` exact execution agreement between exported/imported portable executable laws and independent raw oracle evaluators. |
| `C6` | `100%` exact transitive invalidation on constituent revision (`0` stale valid dependents, unaffected concepts remain valid). |
| `C7` | Observational ambiguity preserved (`hypothesis_unverified` when multiple distinct expressions fit observations!). |

## 2. Independent Research Hypotheses (`H1–H8`)

| ID | Hypothesis | Quantitative Acceptance Gate (Locked Pre-Execution) |
|---|---|---|
| **H1** | Executable conceptual portability | `100%` (≥90% floor) of `6` migrated domain laws export with dependencies, import into an isolated fresh `ExecLibrary`, execute & solve downstream mechanics + circuit queries **without** C110's Python law compiler, and pass revision invalidation (`C5`, `C6`). |
| **H2** | Autonomous conceptual construction | Constructs verified executable composites across `≥6/6` bounded formal-requirement tasks (mechanics, spatial, circuits, filtering, equivalent form) with `0/6` negative controls promoted and `hypothesis_unverified` preserved on underspecified observations. |
| **H3** | Cognitive self-extension | Constructs missing capability on demand → verifies → registers into ordinary `ExecLibrary` → solves **unseen** downstream instance (exact oracle parity) → causal deletion breaks/degrades downstream task → constituent revision invalidates cleanly. |
| **H4** | Structural cross-model transfer | Exports autonomously constructed concept(s) + deps from Model 1 → imports into independently initialized Model 2 → solves unseen cross-model queries with `100%` exact parity & zero engine edits. |
| **H5** | Three-generation recursive construction | Autonomously constructs **Gen 1 → Gen 2 → Gen 3** executable capabilities across `3` distinct behavioral families (mechanics equilibrium, spatial clearance, circuit thermal power) with `retain_all` succeeding `100%` and causal controls (`drop_g1`, `drop_g2`, `finals_only`) verifying genuine generational dependence. |
| **H6** | Intellectual compounding economics | Tests whether retaining verified G1/G2 reduces marginal construction CPU & candidates vs cold G0 **and** vs `conv_oeg_library` over a reuse stream `K ∈ {1, 2, 4, 8, 16}` **including full prior acquisition + verification + registration + retrieval costs**! Pass requires matched/better correctness AND lower total amortized CPU than cold G0 (positive 95% bootstrap CI) with honest break-even `K*` reported — plus direct comparison against `conv_oeg_library` (explicitly allowing FAIL vs `conv_oeg_library`!). |
| **H7** | Exploratory role discovery | Across 6 progressively weaker scaffolding stages (incl. **opaque `rel_tag`**, partial hints, symmetric ambiguity, unitless behavioral invariant discovery, and ambiguous unfamiliar relation), achieves `100%` exact safe classification (`0` unsafe promotions) and correctly recovers invariant-consistent roles or preserves ambiguity. |
| **H8** | Lightweight adaptive computational economics | Replaces `O(N^3)` `treewidth_min_fill_in` with `O(|V|+|E|)` features (`n_vars`, `n_cons`, `max_deg`, `is_linear_milp_ok`, `has_unknowns`, `has_bilinear`, `n_comps`) across `N ∈ {12, 16, 24, 32, 48}` (7-arm tournament incl. `progressive_features` and `online_switch_on_stall`, **all `feat_ms` billed**!). Pass requires `≥20%` median savings over `fixed_best_general` with positive 95% CI lower bound (honestly allowing FAIL!). |

## 3. Experimental Suites

- **Suite 1 — Executable Law Portability & Revision (`H1`, `C4`, `C5`, `C6`):** 6 laws (`law.affine_diff`, `law.spatial_clearance`, `law.signed_moment`, `law.mech_equilibrium`, `law.additive_budget`, `law.ohm_law` + `law.kcl_balance`), isolated clean-room `ExecLibrary` round-trip, direct constraint evaluation via `ExecLibrary.call` (zero C110 `_compile_binding_to_constraint`!) on mechanics + circuits + budget worlds, plus constituent revision (`law.signed_moment` mutated → `law.mech_equilibrium` invalidated, `law.ohm_law` & `law.spatial_clearance` remain valid!).
- **Suite 2 — Concept Construction & Negative Controls (`H2`, `C1`, `C2`, `C7`):** 4 matched synthesizers (`unrestricted_enum`, `type_unit_directed`, `goal_req_guided`, `conv_oeg_synth`) across 6 formal tasks (`rel_disp`, `abs_val`, `branch_power`, `signed_moment`, `within_clearance`, `filter_pos_sum` — exploratory algorithm-as-composite!), plus equivalent-form test (`a*(b-c)` vs `a*b - a*c`), plus 1 observational-ambiguity task (`hypothesis_unverified`), plus 6 negative controls (wrong arithmetic, missing var, swapped operand order, incompatible unit `N + m`, accidental small-sample fit failing held-out check, unknown-as-decision).
- **Suite 3 — Self-Extension & Cross-Model Transfer (`H3`, `H4`):** On-demand missing-capability construction (`mech_net_moment` / `branch_power`) → verify → register → solve unseen downstream instance → delete concept (causal failure/cost check!) → export/import into fresh Model 2 (`dc_circuits` / `mechanics` unseen inputs) → constituent revision invalidation.
- **Suite 4 — Three-Generation Recursive Construction & Critical Mass Tournament (`H5`):** Full `G0 → G1 → G2 → G3` curriculum across mechanics (`rel_disp → signed_moment → is_balanced`), spatial (`abs_val → within_clearance → safe_span`), and circuits (`branch_power → total_power → thermal_safe`), with **7 causal generational controls** (`retain_all`, `drop_g1`, `drop_g2`, `finals_only`, `plus_unrelated_distractors` [+10 distractors], `equiv_supplied`, `conv_oeg_library`) AND **4-config Critical Mass Tournament** (`A_fundamental`, `B_practical`, `C_integrated`, `D_integrated_plus_constructed`), tracking foundation size & cost!
- **Suite 5 — Intellectual Compounding Economics (`H6`):** Stream of `K ∈ {1, 2, 4, 8, 16}` held-out downstream construction/evaluation tasks comparing `cold_g0` vs `warm_self_extending` vs `conv_oeg_library`, charging **full acquisition + verification + registration + retrieval + maintenance CPU**, computing amortized break-even `K*` and 10,000-resample bootstrap 95% CI!
- **Suite 6 — Exploratory Role Discovery (`H7`, `C3`):** 6 progressive scaffolding stages: (1) full `rel_tag`+units, (2) **opaque randomized `rel_tag`** + units + topology, (3) partial hint, (4) symmetric ambiguous pair, (5) **unitless behavioral invariant inference** over observed tuples, (6) ambiguous unfamiliar relation (`hypothesis_unverified`).
- **Suite 7 — Lightweight Adaptive Selection Tournament (`H8`) & Scaling (`N=12..48`):** 7-arm tournament (`fixed_best_general`, `conv_lightweight_selector`, `concept_applicability_light`, `concept_conductivity_light`, `progressive_features`, `online_switch_on_stall`, `offline_oracle`) using `O(|V|+|E|)` features across `independent`, `chain`, `tree`, `dense_coupled` (up to `N=24/32` where HiGHS matters!), `bilinear_nonlin`, plus `N=48` `independent`/`chain` scalability + 1 noncommuting sequential interference control checking constructed concepts never erase sequential semantics!
- **Suite 8 — Foundations 111 Map/Thread Construction Check & Causal Ablations:** Integrate missing-capability construction as an objective inside `ConstructionThread` (granular 6-stage serializable agenda: `detect_gap → derive_req → synthesize → verify → register → solve_downstream`), measuring `pickle` suspend/resume parity vs imperative pipeline, plus causal ablations across every major mechanism.

## 4. Methodological Safeguards
1. Deterministic SHA-256 permutation seeds (never salted Python `hash`).
2. Per-rep randomized arm order with `gc.collect()` before every timed call; heavy C++ (`highs_milp`) separated from pure-Python timing blocks.
3. Zero `pickle` / `tracemalloc` inside timed spans; full lifecycle breakdown logged.
4. `verify.py` independently re-executes `ExecLibrary` checks, replays negative controls, verifies 3-gen dependency DAGs & behavioral equivalence, replays S7 witnesses, checks `seeds.json` disjointness, and recomputes `C1–C7` & `H1–H8`!
