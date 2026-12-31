# Cycle 111 · Executable Knowledge Construction & Cognitive Bootstrapping

- **Branch:** `cycle111/executable-knowledge-construction` (branched from Cycle 110 `3f5717b`)
- **Strict lock chain:**
  1. `05f6abb` — Preregistration ([autopsy.md](autopsy.md), [spec.md](spec.md), [protocol.md](protocol.md), [F111 protocol](../f111/protocol.md))
  2. `83997a3` — Audited harness, executable law pack, pilot, and review ([independent-review.md](independent-review.md), [pilot_results.json](pilot_results.json), [exec_laws_pack.json](exec_laws_pack.json), [exec_lib.py](exec_lib.py), [exec_packs.py](exec_packs.py), [synth.py](synth.py), [role_discovery.py](role_discovery.py), [light_select.py](light_select.py), [run_all.py](run_all.py), [verify.py](verify.py))
  3. `4f7fe9a` — Separate fresh untouched SHA-256 seed lock ([seeds.json](seeds.json), `quark-c111-confirmatory-v1`, `n=16`, disjoint from pilot `range(6)` and selector train `quark-c111-train|{0..7}`)
- **Confirmatory archive:** [confirmatory_results.json](confirmatory_results.json) (`347.38 s` wall, `n=16` seeds, `reps=3`, `pack_load_ms=1.617`), [confirmatory_raw.jsonl.gz](confirmatory_raw.jsonl.gz) (`314` rows; decompressed JSONL SHA-256 `4f63e2524cc5ce0209aabf5e5f0095937d66ccac84ce8a79649f033a4e8097f7`, compressed `.gz` SHA-256 `71f1269bd61744836053d8483194a2747489908171da2466a6887a1b188619f5`)
- **Companion report:** [Foundations 111 · Executable Conceptual Construction Agenda](../f111/README.md)
- **Independent verification:** `python3 docs/c111/verify.py docs/c111/confirmatory_raw.jsonl.gz --results docs/c111/confirmatory_results.json --mode confirmatory` → exit `0` (`314` rows checked: `S1:10, S2:24, S2_neg:6, S3:1, S4:7, S5:5, S6:96, S7:160, F111:5`; `s1_live_replayed: 10/10`, `s2_neg_promoted: 0`, `s5_k16_warm_vs_cold_recomp_pct: 0.842`, `s6_live_all_seeds_ok: 96/96 (16 seeds)`, `s6_unsafe: 0`, `s7_witnesses_replayed: 160`, `f111_ok: 5/5`, `all_C1_C7_verified: true`, `hypotheses_pass_count: 7/8`).

## Executive Headlines

1. **7/7 correctness gates (`C1–C7`) passed and 7/8 hypotheses (`H1–H8`) passed; `H5` honestly failed under unrelated distractors.**
2. **Domain laws execute portably as JSON ASTs without Cycle 110's Python compiler.** `7` laws + `3` helpers in [exec_laws_pack.json](exec_laws_pack.json) (`10/10` exact, `4/4` scope checks incl. strict `bool`-as-`int` rejection, `mech_sols_count=7`, `circ_sols_count=3`) execute in an isolated `ExecLibrary` with `C6` transitive invalidation (`law.signed_moment` v2 invalidates `law.mech_equilibrium`, blocks calls, preserves `8` unaffected records, and still allows unrelated imports).
3. **Three-generation recursive construction succeeds cleanly (`3/3` G3) — then exposes genuine intelligence noise.** With `retain_all` (and `equiv_supplied`), all three Gen-3 families verify (`3/3`), whereas `drop_g1` (`1/3`), `drop_g2` (`1/3`), and `finals_only` (`0/3`) collapse. However, adding `10` unrelated `(m,m) → m` distractors (`plus_unrelated_distractors`) drops success to **`2/3`**, and `conv_oeg_library` also drops to **`2/3`** because `g2_clr` sits right at candidate `#4,000` of the fixed `4,000`-candidate budget.
4. **Compounding (`H6`) passes cold-G0 with a very small margin (`+0.842%` at `K=16`, `K*=2`).** Warm retention beats cold G0 by `+0.842% [0.352, 1.087]` (`3,132.501` vs `3,161.366 ms`) and beats `conv_oeg_library` by `+20.721% [20.500, 20.868]` (`3,132.501` vs `3,963.094 ms`) — driven honestly by tiny amortized `g1_abs` (`150` cands) versus `g2_clr` (`4,000` cands) and unit-directed pruning on `stream.clr_j` (see §6).
5. **Lightweight selection (`H8`) fixes Cycle 110's `−18.005%` failure, but ties `conv_lightweight_selector` identically.** Replacing `treewidth_min_fill_in` (`0.3489 ms`) with `O(|V|+|E|)` features (`0.0716 ms`, `4.87×` cheaper) turns selection into **`+33.929% [18.013, 48.011]`** vs `alg.deferred_mrv` (`18.0363` vs `25.0453 ms`) — with `concept_conductivity_light`, `concept_applicability_light`, and `conv_lightweight_selector` making the **exact same 160/160 picks**.
6. **Independent pre-lock adversarial review caught 15 defects before seed lock** (incl. `role_discovery` Stage 3 scope crash, `bool`/`int`/`neq`/`id`/`fold_add` parity bugs, `ExecLibrary` promotion/export/revision bypasses, hardcoded `C2` check, and `S4`/`S5`/`S7` harness fairness issues) — all resolved and approved in Round 2 ([independent-review.md](independent-review.md)).

---

## 1. Gate & Hypothesis Scorecard

### Correctness Gates (`C1–C7`): **7/7 PASS**
| Gate | Status | Result |
|---|---|---|
| `C1` Zero invalid promotions | **PASS** | `0/6` negative controls promoted (`S2_neg`); `promote_constructed` enforces `scope_complete=True` & evidence checks |
| `C2` Zero unsupported equivalences | **PASS** | Inlined synthesized `constructed.g2.signed_moment` AST matches `f*x - f*p` via `sympy` and rejects `f*x + f*p` |
| `C3` Zero unsafe role maps | **PASS** | `0` unsafe promotions across `96/96` Suite 6 trials (`16` seeds × `6` stages) |
| `C4` Zero silent scope violations | **PASS** | `4/4` caught live, including strict `type(x) is int/bool` rejecting `bool`-as-`int` |
| `C5` Exact portable law agreement | **PASS** | `10/10` exact oracle agreement + real downstream `mech_sols_count=7`, `circ_sols_count=3` |
| `C6` Exact transitive invalidation | **PASS** | Revising `law.signed_moment` v2 invalidates `law.mech_equilibrium`, blocks calls, keeps `8` records valid |
| `C7` Observational ambiguity preserved | **PASS** | `2` distinct fitting alternatives preserved (`hypothesis_unverified`, kept out of authoritative calls) |

### Research Hypotheses (`H1–H8`): **7/8 PASS, 1/8 Honest FAIL**
| ID | Hypothesis | Status | Confirmatory Result |
|---|---|---|---|
| `H1` | Executable conceptual portability | **PASS** | `10/10` checks, `downstream_ok=true`, `scope_caught=4/4`, `c6_ok=true` (zero C110 Python law compiler) |
| `H2` | Autonomous conceptual construction | **PASS** | `goal_req_guided` **`6/6`** (`5,145` cands, `328.377 ms`), `0/6` neg promoted, `ambiguity_alts=2` |
| `H3` | Cognitive self-extension | **PASS** | `g1_rel → g2_mom → g3_bal` `downstream_ok=true`; deleting `constructed.g1.rel_disp` invalidates `g2.signed_moment` & `g3.is_balanced` |
| `H4` | Structural cross-model transfer | **PASS** | Full closure exported → isolated fresh `ExecLibrary`, `cross_model_ok=true` (`total_power([2,3],[1,2])==22`) |
| `H5` | Three-generation recursive construction | **FAIL** | `retain_all=3/3`, `equiv_supplied=3/3`, `drop_g1=1/3`, `drop_g2=1/3`, `finals_only=0/3`, **`plus_unrelated_distractors=2/3`**, **`conv_oeg_library=2/3`** (budget `4,000`) |
| `H6` | Intellectual compounding economics | **PASS** | `all_verified=true`, **`K*=2`**, `K=16` warm vs cold **`+0.842% [0.352, 1.087]`**, warm vs OEG **`+20.721% [20.500, 20.868]`** |
| `H7` | Exploratory role discovery | **PASS** | **`96/96`** exact across all 6 stages (`16/16` each), `0` unsafe |
| `H8` | Lightweight adaptive economics | **PASS** | **`+33.929% [18.013, 48.011]`** vs `alg.deferred_mrv` (`18.0363` vs `25.0453 ms`), **`0.0716` vs `0.3489 ms`** feat cost *(identical 3-way tie with `conv_lightweight_selector`)* |

---

## 2. Suite Results

### Suite 1 — Executable Law Portability & Revision (`H1`, `C4`, `C5`, `C6`)
- Portable JSON pack ([exec_laws_pack.json](exec_laws_pack.json), `pack_load_ms=1.617`): `3` helpers (`math.id_int`, `math.mul_pair`, `math.abs_int` — `exhaustive_finite`, `scope_complete=true`) + `7` domain laws (`law.affine_diff`, `law.spatial_clearance`, `law.signed_moment`, `law.mech_equilibrium`, `law.additive_budget`, `law.ohm_law`, `law.kcl_balance` — explicitly marked `"method": "finite_spot_check", "scope_complete": false`!).
- Clean-room replay: `10/10` exact oracle agreement, `mech_sols_count=7`, `circ_sols_count=3`, `scope_caught=4/4`.
- Revision test (`C6`): mutating `law.signed_moment` → `version: 2` transitively invalidated `["law.mech_equilibrium"]` (call blocked) while keeping `["law.additive_budget", "law.affine_diff", "law.kcl_balance", "law.ohm_law", "law.spatial_clearance", "math.abs_int", "math.id_int", "math.mul_pair"]` valid.

### Suite 2 — Concept Construction & Negative Controls (`H2`, `C1`, `C2`, `C7`)
| Strategy | Verified | Total Cands | Total CPU (ms) |
|---|---:|---:|---:|
| `unrestricted_enum` | `4/6` | `11,824` | `842.094` |
| `type_unit_directed` | `4/6` | `8,898` | `517.009` |
| `conv_oeg_synth` | **`6/6`** | `7,250` | `363.920` |
| `goal_req_guided` | **`6/6`** | **`5,145`** | **`328.377`** |

Per-target breakdown (`max_candidates=4,000` uniform):
| Target | `unrestricted_enum` | `type_unit_directed` | `conv_oeg_synth` | `goal_req_guided` |
|---|---:|---:|---:|---:|
| `constructed.g1.rel_disp` | `51` (`0.351 ms`, ok) | `48` (`0.298 ms`, ok) | `51` (`0.374 ms`, ok) | `48` (`0.327 ms`, ok) |
| `constructed.g1.abs_val` | `4,000` (`190.396 ms`, **bgt**) | `3,526` (`72.417 ms`, **bgt**) | `198` (`1.905 ms`, ok) | `150` (`1.457 ms`, ok) |
| `constructed.g1.branch_power` | `1,629` (`20.899 ms`, ok) | `576` (`6.438 ms`, ok) | `955` (`9.800 ms`, ok) | `219` (`2.204 ms`, ok) |
| `constructed.g2.signed_moment` | `2,142` (`58.986 ms`, ok) | `746` (`17.125 ms`, ok) | `2,044` (`52.722 ms`, ok) | `726` (`17.705 ms`, ok) |
| `constructed.g2.within_clearance` | `4,000` (`571.355 ms`, **bgt**) | `4,000` (`420.632 ms`, **bgt**) | **`4,000`** (`299.038 ms`, ok) | **`4,000`** (`306.601 ms`, ok) |
| `constructed.alg.filter_pos_sum` | `2` (`0.108 ms`, ok) | `2` (`0.100 ms`, ok) | `2` (`0.082 ms`, ok) | `2` (`0.084 ms`, ok) |

- **Negative controls (`0/6` promoted):** `neg_unit_incompatible → failed_budget`, `neg_spurious_fit → rejected_negative`, `neg_unverified_promote → rejected_incomplete_scope`, `neg_swapped_order → rejected_promote_evidence`, `neg_missing_var → rejected_promote_evidence`, `neg_wrong_arith → rejected_promote_evidence`.
- **Equivalence & ambiguity:** `equiv_ok=true` (inlined `g2.signed_moment` AST matches `f*x - f*p`, rejects `f*x + f*p`); `ambiguity_ok=true` (`ambiguity_alts=2`).
- Notice `g2.within_clearance` succeeded on candidate **`#4,000` of `4,000`** for both `goal_req_guided` and `conv_oeg_synth` — zero headroom!

### Suite 3 — Self-Extension & Cross-Model Transfer (`H3`, `H4`)
- `m1_downstream_ok=true`, `m2_transfer_ok=true` (full closure exported into isolated Model 2 `ExecLibrary`).
- Causal deletion of `constructed.g1.rel_disp` invalidated `["constructed.g2.signed_moment", "constructed.g3.is_balanced"]` and blocked calls.

### Suite 4 — Three-Generation Recursive Construction & Critical Mass Tournament (`H5` — Honest FAIL)
| Mode | `g3_ok` | G2 OK | G3 OK | Total Cands | Total CPU (ms) | Failed / Notes |
|---|---:|---:|---:|---:|---:|---|
| `retain_all` | **true** | `3/3` | `3/3` | `9,156` | `611.811` | `g2` reused `[g1.rel_disp]`, `[g1.abs_val, g1.rel_disp]`, `[g1.branch_power]`; `g3` reused `[g2.signed_moment]`, `[g2.within_clearance]`, `[g2.total_power]` |
| `equiv_supplied` | **true** | `3/3` | `3/3` | `8,739` | `632.020` | G1 supplied, same G2/G3 reuse graph |
| `drop_g1` | false | `1/3` | `1/3` | `6,709` | `178.582` | `g2_clr`, `g2_tpow`, `g3_safe_pair`, `g3_tsafe` hit `4,000` budget |
| `drop_g2` | false | `0/3` | `1/3` | `4,420` | `235.162` | `g3_bal`, `g3_safe_pair` hit budget (`g3_tsafe` reused `g1.branch_power`) |
| `finals_only` | false | `0/3` | `0/3` | `3,290` | `86.370` | All 3 G3 targets hit budget |
| `plus_unrelated_distractors` | **false** | `2/3` | `2/3` | `11,046` | `995.618` | **+10 `(m,m)→m` distractors pushed `g2_clr` & `g3_safe_pair` past budget** |
| `conv_oeg_library` | **false** | `2/3` | `2/3` | `11,562` | `381.406` | `g2_clr` & `g3_safe_pair` hit budget without unit pruning |

Critical Mass Tournament (`fundamental → practical → integrated → integrated_plus`):
| Config | Init Concepts | Solved | Cands | CPU (ms) |
|---|---:|---:|---:|---:|
| `fundamental` | `1` | `1/3` | `3,417` | `92.112` |
| `practical` | `2` | `2/3` | `3,418` | `91.872` |
| `integrated` | `3` | `2/3` | `3,418` | `91.685` |
| `integrated_plus` | `5` | **`3/3`** | `4,728` | `320.285` |

> **Why `H5` failed:** Under a fixed `4,000`-candidate ceiling with zero hidden budget bump, `g2_clr` already used `4,000/4,000` candidates in `retain_all`. Adding `10` unrelated same-unit distractors blew through that ceiling — showing directly that **constructed knowledge reuse without relevance-indexed retrieval reintroduces intelligence noise**.

### Suite 5 — Intellectual Compounding Economics (`H6`, `n=16` seeds, `all_verified=true`, `K*=2`)
| Stream `K` | Cold G0 (ms) | Warm (ms) | `conv_oeg` (ms) | Warm vs Cold (95% CI) | Warm vs OEG (95% CI) |
|---:|---:|---:|---:|---:|---:|
| `1` | `199.619` | `199.220` | `250.518` | `−0.011% [−0.267, 0.874]` | `+20.802% [19.927, 21.596]` |
| `2` | `394.506` | `392.751` | `499.026` | **`+0.636% [0.164, 1.430]`** | `+20.818% [20.277, 21.022]` |
| `4` | `788.606` | `783.288` | `993.407` | `+0.556% [0.269, 1.455]` | `+20.942% [20.630, 21.448]` |
| `8` | `1,584.303` | `1,575.089` | `1,992.528` | `+0.321% [−0.463, 0.776]` | `+20.765% [19.887, 20.926]` |
| `16` | `3,161.366` | `3,132.501` | `3,963.094` | **`+0.842% [0.352, 1.087]`** | **`+20.721% [20.500, 20.868]`** |

Note `K=8` CI dips slightly negative (`−0.463%`), while `K=2, 4, 16` have positive 95% CIs (`break_even_K_vs_cold=2`). The magnitude of `warm_vs_cold` is genuinely tiny (`<1%`; see §6).

### Suite 6 — Exploratory Role Discovery (`H7`, `C3`, `16` seeds × `6` stages)
| Stage | Exact | Unsafe |
|---|---:|---:|
| `1_full_rel_tag_units` | `16/16` | `0` |
| `2_opaque_rel_tag_units` | `16/16` | `0` |
| `3_partial_hint` | `16/16` | `0` |
| `4_symmetric_ambiguity` | `16/16` | `0` |
| `5_unitless_behavioral_inv` | `16/16` | `0` |
| `6_ambiguous_unfamiliar_rel` | `16/16` | `0` |
| **Total** | **`96/96`** | **`0`** |

All `96` rows were also live re-executed independently by `verify.py` across all `16` seeds.

### Suite 7 — Lightweight Adaptive Selection Tournament (`H8`, `160` trials = `10` configs × `16` seeds)
Tested topologies (`16` seeds each): `(bilinear_nonlin, 16)`, `(chain, 16/32/48)`, `(dense_coupled, 16/20)`, `(independent, 16/32/48)`, `(tree, 16)`. Train-selected `best_fixed_general_from_train = "alg.deferred_mrv"`.

| Selector Arm | Median Seed Total (ms) | Picks (`160` trials) |
|---|---:|---|
| `offline_oracle` *(ceiling)* | `17.2930` | `mrv:87, dp:47, highs:26` |
| `conv_lightweight_selector` | **`18.0363`** | `mrv:80, dp:48, highs:32` |
| `concept_applicability_light` | **`18.0363`** | `mrv:80, dp:48, highs:32` |
| `concept_conductivity_light` | **`18.0363`** | `mrv:80, dp:48, highs:32` |
| `progressive_features` | `18.4337` | `mrv:80, dp:48, highs:32` |
| `fixed_best_general` (`alg.deferred_mrv`) | `25.0454` | `mrv:160` |
| `online_switch_on_stall` | `28.9913` | `mrv:143, sw→milp:17` (`sw_unsolved: 0`) |

- **`conductivity_light_vs_fixed`:** **`+33.929% [18.013, 48.011]`** (`18.0363` vs `25.0453 ms`).
- **Feature overhead:** `0.0716 ms` (`O(|V|+|E|)`) vs `0.3489 ms` (`treewidth_min_fill_in`) = **`4.87×` cheaper**.
- **Integrity:** `invalid_witnesses: 0` (all `160` `cond_assign` witnesses replayed via `oracle.verify_topology_witness`), `seq_unsafe_preserved: "9/9"`.

### Suite 8 — Foundations 111 & 6 Causal Ablations
- `ConstructionThread` 6-stage agenda: **`5/5` parity**, **`5/5` genuinely suspended**, **`5/5` `pickle` resume ok**, `imp_median_ms=2.18` vs `thr_median_ms=2.4415` (`1.120×`). Full report in [docs/f111/README.md](../f111/README.md).
- **6 Ablations:**
  1. `1_no_unit_filter`: `unrestricted_verified=4/6` vs `goal_verified=6/6`.
  2. `2_no_oeg`: `type_only_cands=8,898` vs `goal_cands=5,145`.
  3. `3_no_g1_for_g2_g3`: `drop_g1_g2_ok=1`, `drop_g1_g3_ok=false`.
  4. `4_no_g2_for_g3`: `drop_g2_g3_ok=false`.
  5. `5_no_revise_invalidation`: summarizes `C6` (`["law.mech_equilibrium"]` invalidated, call blocked).
  6. `6_no_ambiguity_guard`: summarizes `C7` (`2` alts preserved, kept out of auth).

---

## 3. Complexity & Provenance Ledgers

- **Code footprint (`docs/c111/`):** `3,532` lines total (`exec_lib.py` `353`, `exec_packs.py` `184`, `synth.py` `607`, `role_discovery.py` `168`, `light_select.py` `340`, `run_all.py` `890`, `verify.py` `165`, `exec_laws_pack.json` `825`). Zero edits to `main`, `docs/synthetic/library.py`, `docs/c109/`, `docs/c110/`, `docs/f109/`, or `docs/f110/`.
- **Provenance ledger (`exec_laws_pack.json` + constructed runtime):**
  - `supplied_foundational`: `2` (`math.id_int`, `math.mul_pair`).
  - `supplied_practical`: `1` (`math.abs_int`).
  - `supplied_domain_law`: `7` (`law.affine_diff`, `law.spatial_clearance`, `law.signed_moment`, `law.mech_equilibrium`, `law.additive_budget`, `law.ohm_law`, `law.kcl_balance`).
  - `constructed_composite` (ephemeral runtime synthesis): G1/G2/G3 + `pos_part`/`filter_pos_sum` (promoted only after complete verification).
  - `observational_hypothesis`: ambiguity task (`2` alternatives, never promoted).
  - **`verified_general_knowledge`: `0`** (general law discovery remains deferred).
- **External libraries:** `scipy.optimize.milp`/HiGHS, `sympy` (equivalence oracle), `networkx` (comparison baseline `treewidth_min_fill_in`).

---

## 4. Updated Cognitive Capability Ladder (§61)

| Capability | Research Objective | Post-Cycle 111 Evidence-Based Classification |
|---|---|---|
| Direct deduction | Preserve | **Preserved** (`C5` `10/10`, `S1` exact) |
| Inverse reasoning | Preserve | **Preserved** (`mech_sols_count=7`, `circ_sols_count=3`) |
| Constructive reasoning | Preserve | **Preserved** (`S7` `160/160` verified witnesses) |
| Cross-domain cognition | Expand | **Expanded** (mechanics, spatial, budget, DC circuits via shared portable JSON ASTs) |
| Dynamic relational reasoning | Preserve | **Preserved** (`seq_unsafe_preserved=9/9`) |
| Intermediate objective formation | Preserve | **Preserved** (6-stage `ConstructionThread` `5/5`, G1→G2→G3 decomposition) |
| Factored constraint reasoning | Preserve | **Preserved** (`S7` `160/160`, `0` invalid witnesses) |
| Computational formulation | Extend beyond metadata-only schemas | **Extended** (`7` executable JSON laws in `ExecLibrary`, zero C110 Python law compiler; `finite_spot_check`) |
| Algorithmic cognition | Preserve and improve | **Improved (ties conventional)** (`+33.929%` vs `deferred_mrv`, identical picks to `conv_lightweight_selector`) |
| Executable conceptual construction | Primary objective | **Demonstrated (classical synthesis)** (`6/6` via typed/unit OEG + `fold_add` lifter; `0/6` neg promoted) |
| Knowledge verification | Integrate with construction | **Integrated** (`C1–C7` `7/7`, `promote_constructed` + `C6` transitive invalidation) |
| Cognitive self-extension | Primary objective | **Demonstrated (bounded)** (`g1_rel → g2_mom → g3_bal` unseen call + causal deletion invalidates dependents) |
| Structural knowledge transfer | Strengthen | **Strengthened** (`H4` isolated fresh-library closure import exact) |
| Recursive conceptual construction | Primary objective | **Preliminary / brittle (`H5` FAIL)** (`retain_all=3/3`, `drop_g1/g2=1/3`, `finals_only=0/3`, **distractors `2/3`**) |
| Intellectual compounding | Initial economic test | **Weakly positive (`H6` PASS, `<1%`)** (`K*=2`, `+0.842%` warm vs cold, `+20.721%` vs OEG; narrow cause) |
| Ontology acquisition | Limited exploratory investigation | **Preliminary (scaffolded)** (`96/96` safe, `0` unsafe; Stages 5–6 randomize row 6 only) |
| General autonomous learning | Unestablished | **Unestablished** (`verified_general_knowledge: 0`) |
| Sustained self-improving intelligence | Unestablished | **Unestablished** (distractor failure in `H5`, no open-ended library growth) |

---

## 5. Answers to the 20 Final Research Questions (§62)

1. **Can Concept execute portable laws without their original domain-specific compilers?** Yes — `7` laws + `3` helpers in `exec_laws_pack.json` run in an isolated `ExecLibrary` (`10/10`, `mech_sols_count=7`, `circ_sols_count=3`) with zero C110 Python law compiler.
2. **Can Concept construct new executable concepts from existing knowledge?** Yes — `6/6` bounded targets verified via typed/unit-directed OEG bottom-up synthesis + `fold_add` lifter (`0/6` negatives promoted).
3. **Can it identify a missing useful computational capability?** Partially — `ConstructionThread` stage `detect_gap` detects an absent URI inside a supplied task spec; it does not discover missing concepts from open-ended goals without a spec.
4. **Can it derive requirements for that capability?** Partially — input/output types, units, bounds, and behavioral specs are derived/forwarded by `derive_req` from researcher-framed problem specs.
5. **Can it construct and verify a suitable definition?** Yes within bounded finite/unit-typed spaces (`goal_req_guided` `6/6`, `5,145` cands; `sympy` verifies `C2` algebraic equivalence).
6. **Can the new definition enter its ordinary knowledge model?** Yes — `promote_constructed` registers verified ASTs into `ExecLibrary` under the same schema/execution interface as supplied laws.
7. **Can the constructed definition enable or improve downstream cognition?** Yes — `H3` solves unseen downstream mechanics/circuit queries, and deleting `g1.rel_disp` breaks `g2.signed_moment` and `g3.is_balanced`.
8. **Can constructed knowledge transfer across synthetic models?** Yes — `H4` exports the full dependency closure into an isolated fresh `ExecLibrary` with exact parity (`total_power([2,3],[1,2])==22`).
9. **Can constructed concepts participate in further conceptual construction?** Yes — `retain_all` reuses G1 constructs inside G2 and G2 constructs inside G3 across all 3 families.
10. **Can this process continue across multiple generations?** Yes cleanly over 3 generations (`retain_all=3/3`, `drop_g1=1/3`, `drop_g2=1/3`, `finals_only=0/3`), **but** it fails once 10 same-unit distractors enter under a fixed `4,000`-candidate budget (`2/3`).
11. **Does retaining earlier constructed knowledge reduce subsequent construction costs?** Barely vs cold G0 (`+0.842% [0.352, 1.087]` at `K=16`, `K*=2`, dipping negative at `K=8` CI lower bound `−0.463%`) and substantially vs `conv_oeg_library` (`+20.721%`). Both have narrow task causes (§6).
12. **Does a richer initial intellectual foundation improve autonomous construction?** Yes in the Critical Mass Tournament: `init_concepts 1 → 2 → 3 → 5` lifts solved targets `1/3 → 2/3 → 2/3 → 3/3` (cost rising `92.1 → 320.3 ms` to solve the third target).
13. **Is there evidence of a critical mass effect beyond ordinary library reuse?** **Not yet.** The `1/3 → 2/3 → 3/3` step tracks ordinary helper availability inside a fixed search budget; we saw no superlinear drop in marginal acquisition cost.
14. **Can semantic roles be inferred with weaker supplied scaffolding?** Yes in bounded probes (`96/96`, `0` unsafe across opaque `rel_tag`, partial hints, symmetric ambiguity, unitless invariants, and unfamiliar ambiguous relations), noting Stages 5–6 randomize row 6 only.
15. **Can lightweight algorithm selection repay its overhead?** Yes vs a fixed solver (`+33.929%` over `alg.deferred_mrv`, `0.0716` vs `0.3489 ms` feat cost) — **but** it matches `conv_lightweight_selector` identically (`18.0363 ms`, same `160/160` picks).
16. **How much additional cognitive machinery was necessary?** `3,532` lines across `docs/c111/` (including `verify.py`, `run_all.py`, and JSON pack), with `ExecLibrary` (`353` lines) and `synth.py` (`607` lines) forming the core conceptual layer.
17. **Which results are explained by conventional program synthesis?** Essentially all `H2` / `H5` / `H6` synthesis gains come from classical typed/unit-directed OEG bottom-up enumeration + `fold_add` template lifting, and `H8` comes from `O(|V|+|E|)` textbook graph features + picking `dp_chain`/`highs_milp`.
18. **What intellectual capabilities remain dependent on researchers?** Choosing task signatures, units, behavioral test suites, `fold_add` template, `4,000`-candidate budget, `sympy` equivalence oracle, and `O(|V|+|E|)` selector feature set.
19. **What is the next fundamental obstacle to autonomous model development?** **Relevance-indexed retrieval & library pruning over constructed concepts** (directly exposed by `H5`'s `3/3 → 2/3` collapse under 10 distractors) plus **counterexample-guided verification (CEGIS)** replacing finite spot checks (`scope_complete: false`).
20. **Does the evidence support continuing toward a self-constructing Concept architecture?** **Conditionally yes** — executable portability, strict soundness (`7/7` C gates, `0` unsafe/invalid promotions), and verified multi-generation reuse are real, **provided** Cycle 112 tackles intelligence noise (`H5`) and formal verification rather than adding more hand-curated synthesis templates.

---

## 6. Mandatory Honest Disclosures & Residual Notes

All 5 disclosures carried verbatim from Round-2 approval ([independent-review.md](independent-review.md)), plus confirmatory protocol note:
1. **Classical synthesis credit:** `goal_req_guided` is classical typed/unit-directed OEG bottom-up program synthesis + `fold_add` template lifting; `_synthesize_collection` ignores `use_oeg` (`filter_pos_sum` `cands=2` across all 4 strategies).
2. **`H5` distractor failure (no hidden budget bump):** Under fixed `4,000`-candidate budget, `plus_unrelated_distractors` drops from `3/3` to `2/3` (`g2_clr` and `g3_safe_pair` fail) — authentic intelligence noise (`g2_clr` already consumes `4,000/4,000` in `retain_all`). `conv_oeg_library` similarly drops to `2/3`.
3. **`H6` compounding scope:** `warm_vs_cold` at `K=16` is tiny (`+0.842%`, pilot `+0.894%`) reflecting amortized `g1_abs` (`150` cands) vs `g2_clr` (`4,000` cands); `warm_vs_oeg` (`+20.721%`, pilot `+20.675%`) reflects unit-directed pruning on `stream.clr_j`. `stream.clr_j` shares `9` base tuples + `2` random tuples (shuffled), and `g1_abs` acquisition used `max_candidates=2500` vs `4000` for `stream.clr_j`.
4. **`H8` identical tie:** `concept_conductivity_light`, `concept_applicability_light`, and `conv_lightweight_selector` produce identical picks (`160/160` confirmatory instances, `18.0363 ms`); the `+33.929%` gain over `fixed_best_general` (`alg.deferred_mrv`) comes solely from `O(|V|+|E|)` features + selecting `dp_chain` on chains and `highs_milp` on dense linear graphs.
5. **Residual verification & scope notes:** `verify.py` does not independently replay `S2`/`C2`/`C7`, `S2_neg`, `S3`, `S5 warm_vs_oeg`, `S7` CI from raw `solver_ms`, or individual `F111` rows beyond 1 live thread (and its module docstring still mentions `plus_unrelated_distractors=True` even though line 134 enforces `s4_modes == s4_res_map`). `role_discovery.py` Stages 5–6 randomize row 6 only. `S8` ablations `5` & `6` summarize `C6`/`C7`. `exec_laws_pack.json` carries `method="finite_spot_check", scope_complete=false` for all 7 domain laws. `sympy` remains the algebraic equivalence oracle. Protocol drift note: `S7` evaluated `dense_coupled N ∈ {16, 20}` (rather than `24/32` mentioned as an upper aspirational range in `protocol.md`).

---

## 7. Recommended Minimum Architecture & Cycle 112 Proposal

**Minimum retained architecture:** `ExecLibrary` (`353` lines) + `synth.py` (typed/unit OEG + `fold_add`) + `light_select.py` (`O(|V|+|E|)` dispatch) + existing Cycle 110 backends (HiGHS, `sympy`, CSP/DP/VE, Dijkstra) + `verify.py`.

**Proposed Cycle 112 — Noise-Resilient Retrieval, CEGIS & Symbolic Law Proofs:**
1. **Relevance-indexed retrieval over constructed concepts (`H5` fix):** Rank/filter candidate sub-concepts using behavioral fingerprints + structural goal signatures (without target IDs or hidden budget bumps) and test `plus_unrelated_distractors` at `10, 50, 100` same-unit distractors.
2. **Real CEGIS loop:** Replace fixed `synth_cases` tuples + `finite_spot_check` (`scope_complete: false`) with an adversarial counterexample generator over full bounded input specs, promoting only counterexample-free concepts.
3. **Stronger `H6` compounding:** Evaluate tasks where reusable G1/G2 sub-concepts dominate search depth (so `warm_vs_cold` exceeds noise comfortably instead of `<1%`), with matched budgets across acquisition and stream queries.
4. **Full randomization in `role_discovery` Stages 5–6** and removing pseudo-unit hints further.
