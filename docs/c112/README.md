# Cycle 112 · Acquired Applicability & Intellectual Scalability

- **Branch:** `cycle112/acquired-applicability` (branched from Cycle 111 `a41f4fb`, incorporating evidence from `astra/activation109` `3f667ed`)
- **Strict lock chain:**
  1. `e0d5c37` — Preregistration ([autopsy.md](autopsy.md), [spec.md](spec.md), [protocol.md](protocol.md), [F112 protocol](../f112/protocol.md))
  2. `cbc5730` — Audited harness, pilot, and 3-round adversarial review ([independent-review.md](independent-review.md), [pilot_results.json](pilot_results.json), [applicability_lib.py](applicability_lib.py), [acquire_app.py](acquire_app.py), [catalog_scale.py](catalog_scale.py), [drift_and_transfer.py](drift_and_transfer.py), [recursive_c112.py](recursive_c112.py), [run_all.py](run_all.py), [verify.py](verify.py))
  3. `e8adfd5` — Separate fresh untouched SHA-256 seed lock ([seeds.json](seeds.json), `quark-c112-confirmatory-v1`, `n=16`, disjoint from pilot `range(6)` and train `quark-c112-train|{0..7}`)
- **Confirmatory archive:** [confirmatory_results.json](confirmatory_results.json) (`466.76 s` wall, `n=16` seeds, `reps=3`), [confirmatory_raw.jsonl.gz](confirmatory_raw.jsonl.gz) (`1,192` rows; decompressed JSONL SHA-256 `4b8de2ba0d04b4989ca0077f230b5aa6541f72f761d71a8d61e70635849b9d21`, compressed `.gz` SHA-256 `e1633cee46bbed282145333e7722a892446ee666914d825b9e4e604b21283f48`)
- **Companion report:** [Foundations 112 · Contextual Knowledge Activation Agenda](../f112/README.md)
- **Independent verification:** `python3 docs/c112/verify.py docs/c112/confirmatory_raw.jsonl.gz --results docs/c112/confirmatory_results.json --mode confirmatory` → exit `0` (`1,192` rows: `S1:480, S2_cegis:12, S2_ambig:6, S2_active:108, S3:96, S4:4, S5:11, S6:448, S7:5, S8:16, F112:6`; `s1_live_families_exact: 6/6`, `s2_active_identified: 108/108`, `s4_live_10k_unique_fps: 10000/10000 (7 families)`, `s3_unsafe: 0`, `s5_dist200_vs_app200_g3: ["1/3", "3/3"]`, `s6_unsafe: 0`, `s7_live_ok: true`, `s8_live_8gen_ok: true` incl. `from_json_bundle(skip_reverify=False)`, `f112_ok: 6/6`, `all_C1_C9_verified: true`, `hypotheses_pass_count: 4/9`).

## Executive Headlines

1. **9/9 correctness gates (`C1–C9`) passed; 4/9 hypotheses passed (`H2`, `H5`, `H6`, `H7`) and 5/9 honestly failed (`H1`, `H3`, `H4`, `H8`, `H9`).** Zero threshold gaming after 3-round adversarial review.
2. **Cycle 111's `H5` intelligence-noise failure is decisively rescued when synthesis candidates are expensive.** Under `200` same-unit `(m,m) → m` distractors (fixed `4,000`-cand budget, zero budget bump), unfiltered construction collapses to **`1/3` G3 (`14,227` evals, `45,483.25 ms`, `1,381.4 KB` peak)**. Acquired behavioral applicability (`app.rel_coord_inv`, billed!) restores **`3/3` G3 (`7,794` evals, `−45.22%`, `797.41 ms` = `57.0×` faster CPU, `201.4 KB` peak = `6.9×` less memory, `0` false exclusions)**. It also rescues `plus_superficially_similar` (`2/3 → 3/3`) and `plus_stale_relevant` (`2/3 → 3/3`) while preserving `equiv.*` (`3/3`, `0` false exclusions).
3. **Probe reduction does NOT automatically equal CPU speedup (`H3` honest fail).** On `128` crowded same-scope executable concepts, acquired applicability cuts **probes by `74.02%` vs exact index (`9,852 → 2,560`) and `72.35%` vs last-success cache (`9,260 → 2,560`)** with `0` unsafe exclusions — **yet runs `15.8×` slower in CPU (`13.97 ms` vs `0.88 ms`)** because Python-interpreted `ExecLibrary.call` checks cost more than a 40 ns dict lookup. Compiled `DecisionTreeClassifier` (`conv_indexed_rule_engine`) also wins probes (`160` vs `2,560`).
4. **Full-history compounding beats cold reconstruction (`+98.452%` at `K=64`), but loses heavily to compiled Python memoization (`H8` honest fail).** With `sympy` algebraic/Piecewise proofs genuinely billed inside `acq_all_ms` (`761.46 ms`), `K=64` warm execution (`765.55 ms`) beats cold reconstruction (`49,239.24 ms`, **`+98.452% [98.369, 98.506]`**) and persisted round-trip (`767.07 ms`, **`+98.449% [98.366, 98.503]`**), **but loses `−1,845,336.7%` to direct compiled `conv_memo_lambda` (`0.0421 ms`)**.
5. **10,000 behaviorally distinct executable ASTs (`S4`, `H4` honest fail on balance).** Verified **`10,000/10,000` unique behavioral fingerprints** across 7 families (`530.4 ms` build/verify/index, `240.6 ms` idx-only restore, `1,051.2 ms` full-verify restore, `7.27 MB` JSON, `123.0 us` non-empty warm lookup returning `664` records, `27.6 MB` peak). Honestly missed `min_family_share_pct >= 5.0%` (`resource_budget = 133 = 1.33%`), and `100K` was deferred (`~15.8 s / 72.7 MB` projected).
6. **Concept's applicability learner beat all `4/4` conventional learners on pooled F1 (`0.8707`) under leak-free stratified splits, while honestly missing `0.95` (`H1` fail).** Active evidence acquisition achieved **`108/108`** exact identifications in **`7.5` median queries vs `15.0` random (`2.0×` fewer, `H2` pass)**.
7. **3-round adversarial pre-lock review caught and closed 14 blockers + 2 bundle edge cases** (incl. `S8` `scope_complete=False` bypass fixed with real `sympy.Piecewise` proofs, `bulk_load_fast` atomicity & O(1) `set`-backed indexes, `S1` train-into-test leak, `S2` `atom_masks[:8]` truncation, `S5` `stale` ID collision, `S7` hardcoded parity, and `F112` `pickle` timing hygiene) — see [independent-review.md](independent-review.md).

---

## 1. Gate & Hypothesis Scorecard

### Correctness Gates (`C1–C9`): **9/9 PASS**
| Gate | Status | Result |
|---|---|---|
| `C1` Zero invalid authoritative applicability certs | **PASS** | `observations_only`/`finite_spot_check` blocked in `register_applicability`, `bulk_load_fast`, `from_json_bundle`, and `revise` (`0` bad promotions) |
| `C2` Zero unsafe exclusions | **PASS** | `S3: 0`, `S5: 0` across all must-keep IDs, `S6: 0` across all 7 drift regimes |
| `C3` Zero unsupported impossibles | **PASS** | `0` unsafe drops across `S3`/`S6` + live valid-concept activation check |
| `C4` Zero invalid verified constructions | **PASS** | All `16/16` seeds passed `3/5/8`-gen `sympy.Piecewise` symbolic proofs + `S5` `acquired_app_on_200` `3/3` |
| `C5` Zero stale authoritative conclusions after revision | **PASS** | Dynamic `conv_deps` parity + `app.for_g2_signed_moment` invalidated, unrelated kept, **selective reverification restored to `active` & `by_verified_app`** |
| `C6` Exact downstream witnesses | **PASS** | `S7` `5/5` transfers + `8/8` parity + `F112` `6/6` |
| `C7` Low-ranked alternatives preserved | **PASS** | `adv.sole_valid` (`utility=-999`) preserved, never in `excluded_verified` |
| `C8` Ambiguity preserved | **PASS** | `6/6` families preserve `3–35` consistent hypotheses (`observational_applicability_hypothesis`) |
| `C9` Validity vs utility separated | **PASS** | `≥4/6` families have distinct truth vs utility labels; all 3 illegal `AppMetadata` role combos rejected |

### Research Hypotheses (`H1–H9`): **4/9 PASS, 5/9 Honest FAIL**
| ID | Hypothesis | Status | Confirmatory Result |
|---|---|---|---|
| `H1` | Applicability acquisition (`≥0.95` F1, beat `≥2`) | **FAIL** | `6/6` full-domain exact; **`pooled_f1 = 0.8707`** (beat `4/4` conventional learners, missed `0.95` bar!) |
| `H2` | Applicability verification & active evidence | **PASS** | CEGIS `6/6` (`0/6` drop CE), `sympy_arith_ok=true`, `6/6` ambiguous preserved, **`108/108`** active (`7.5` vs `15.0` random queries) |
| `H3` | Contextual activation (`≥40%` probes + CPU win) | **FAIL** | Probes **`−74.02%` vs exact / `−72.35%` vs LSC** (`0` unsafe), **CPU `false`** (`13.97 ms` vs `0.88 ms`) |
| `H4` | Executable catalog scaling (unique + `≥5%` balance) | **FAIL** | **`10,000/10,000` unique** (7 families), missed balance (`min_family_share_pct = 1.33%`), `100K` deferred |
| `H5` | Knowledge interference mitigation (C111 `H5` revisit) | **PASS** | Unfiltered 200-dist **`1/3`** (`45.5 s`, `14,227` evals) → acquired app **`3/3`** (`0.80 s`, `7,794` evals, **`−45.22%`**, `0` false excl) |
| `H6` | Cross-domain applicability transfer | **PASS** | **`5/5`** (`4/4` each on raw target-domain instances) + **`8/8`** real synthesized constructed-vs-supplied parity |
| `H7` | Recursive intellectual construction (`3/5/8`-gen) | **PASS** | **`3/3`, `5/5`, `8/8`** across all `16/16` seeds (`sympy`-verified); `exec_defs_only` / `none` / `conv_indexed_no_app` stop at `1/8` |
| `H8` | Intellectual compounding (`≥20%` vs cold & memo) | **FAIL** | `K=64` warm vs cold **`+98.452% [98.369, 98.506]`** (`K*=1` jitter), **vs `conv_memo_lambda`: `−1,845,336.7%`** |
| `H9` | Contextual revision & drift | **FAIL** | `0` unsafe, `c5_ok=true`, beats LSC on `alternating` (`2,400` vs `18,047`) & `every_query` (`1,623.5` vs `11,835`), **loses on `abrupt_half` (`672` vs `233`)** |

---

## 2. Detailed Suite Results

### S1 — Applicability Acquisition & 5-Learner Comparator Tournament (`H1`, `480` trials = `6` fam × `16` seeds × `5` learners, leak-free stratified 65/35 split)
| Learner | Pooled Acc | Pooled F1 | Mean Seed F1 | Median Acq (ms) |
|---|---:|---:|---:|---:|
| **`concept_app_synth`** | `0.9307` | **`0.8707`** | **`0.7907`** | `0.2538` |
| `conv_rule_induction` | `0.9297` | `0.8686` | `0.7872` | `0.3453` |
| `conv_cegis_synth` *(restricted to `tr_x`)* | `0.9277` | `0.8659` | `0.7872` | `0.2883` |
| `conv_version_space` | **`0.9336`** | `0.8559` | `0.5632` | **`0.0691`** |
| `conv_decision_tree` (`sklearn` `max_depth=4`) | `0.9014` | `0.8098` | `0.7059` | `1.0197` |

Full-domain exactness for `concept_app_synth`: `6/6` families (`fam_linear_elim`, `fam_spatial_clearance`, `fam_resource_conservation`, `fam_electrical_milp` [5 bools, `2/32` pos], `fam_monotonic_bound`, `fam_zero_annihilation`).

### S2 — CEGIS Counterexample Refinement, Ambiguity & Active Evidence (`H2`)
- **CEGIS refinement:** retain counterexamples **`6/6` verified** (median `6.0` rounds) vs drop counterexamples **`0/6` verified** (hit `40.0`-round cap). Standalone `sympy_arith_ok=true` (see disclosures §6).
- **Ambiguity preservation (`C8`):** `fam_linear_elim: 5`, `fam_spatial_clearance: 6`, `fam_resource_conservation: 8`, `fam_electrical_milp: 9`, `fam_monotonic_bound: 35`, `fam_zero_annihilation: 3` distinct consistent hypotheses.
- **Active evidence acquisition (`108/108` exact unique identifications):** `active_version_split` **`7.5`**, `active_info_gain` **`7.5`**, `random_sampling` `15.0` median queries (`2.0×` fewer queries!).

### S3 — Contextual Activation Tournament (`128` competing same-scope executable concepts, `160` queries × `16` seeds, `H3` honest fail)
| Arm | Median Probes | Median CPU (ms) | Unsafe Excl |
|---|---:|---:|---:|
| `conv_indexed_rule_engine` (`sklearn` DT, `fit=1.012 ms`) | **`160.0`** | `6.3349` | `0` |
| `contextual_ranking_only` | `1,371.5` | `4.1761` | `0` |
| `acquired_app_filter` *(build `693.693 ms`)* | `2,560.0` | `14.8862` | `0` |
| `acquired_app_plus_rank` | `2,560.0` | `13.9679` | `0` |
| `exact_index_last_success` | `9,260.0` | **`0.8538`** | `0` |
| `exact_index_only` | `9,852.0` | `0.8813` | `0` |

`low_ranked_preserved=true`, `c9_guard_blocked=true`. Probe reduction vs exact index: **`−74.02%`**, vs LSC: **`−72.35%`**; CPU is **`15.8×` slower** than exact dict lookup because Python AST checks exceed a 40 ns set lookup!

### S4 — Behaviorally Diverse Executable Catalog Scaling (`H4` honest fail on balance)
| `N` | Unique FPs | Families | Min Share | Gen (ms) | Build/Verify/Idx (ms) | JSON (B) | Save (ms) | Idx-Only Restore (ms) | Full-Verify Restore (ms) | Warm Lookup (us) | Spatial Count | Peak (KB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `100` | `100` | `7` | `14.0%` | `47.1` | `3.6` | `75,985` | `1.0` | `0.9` | `5.2` | `2.53` | `14` | `388.6` |
| `1,000` | `1,000` | `7` | `13.3%` | `993.9` | `46.9` | `762,396` | `8.7` | `8.6` | `61.1` | `22.30` | `143` | `2,788.0` |
| `10,000` | `10,000` | `7` | **`1.33%`** | `94,867.1` | `530.4` | `7,268,890` | `71.8` | `240.6` | `1,051.2` | `122.99` | `664` | `27,592.9` |
| `100,000` | *(skip)* | — | — | — | — | — | — | — | — | — | — | Projected `~15.8 s / 72.7 MB` |

`N=10,000` family counts: `math_affine: 5,195`, `conditional_piecewise: 1,428`, `alt_competing_variant: 1,428`, `constraint_range: 849`, `spatial_l1: 664`, `arith_relation: 303`, `resource_budget: 133` (`1.33% < 5.0%`). Warm lookup grew `2.53 → 122.99 us` (`48.6×`) as `spatial_scope_count` grew `14 → 664` (`47.4×`).

### S5 — Knowledge Interference Siege: Cycle 111 `H5` Revisit (`H5` PASS, uniform `4,000`-cand budget)
| Mode | `g2_ok` | `g3_ok` | Cands | Evals | Activations | Excl | False Excl | Retr (ms) | Total (ms) | Peak (KB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `minimal_relevant` | `3/3` | **`3/3`** | `9,156` | `7,794` | `63` | `0` | `0` | `0.0` | `689.5` | `90.8` |
| `plus_unrelated_10` | `2/3` | `2/3` | `11,046` | `11,046` | `148` | `0` | `0` | `0.0` | `1,069.3` | `210.0` |
| `plus_unrelated_50` | `1/3` | `1/3` | `12,877` | `12,877` | `501` | `0` | `0` | `0.0` | `2,861.2` | `487.6` |
| `plus_unrelated_200` | `1/3` | **`1/3`** | `14,227` | `14,227` | `1,851` | `0` | `0` | `0.0` | **`45,483.3`** | `1,381.4` |
| `plus_superficially_similar` | `2/3` | `2/3` | `12,136` | `12,136` | `238` | `0` | `0` | `0.0` | `1,093.2` | `271.2` |
| `plus_competing_valid` | `3/3` | `3/3` | `9,152` | `7,790` | `81` | `0` | `0` | `0.0` | `1,096.8` | `135.4` |
| `plus_stale_relevant` | `2/3` | `2/3` | `11,046` | `11,026` | `148` | `0` | `0` | `0.0` | `2,150.2` | `214.9` |
| **`acquired_app_on_200`** | `3/3` | **`3/3`** | **`9,156`** | **`7,794`** | `63` | `1,800` | **`0`** | `54.2` | **`797.4`** | `201.4` |
| **`acquired_app_on_similar`** | `3/3` | **`3/3`** | `9,156` | `7,794` | `63` | `180` | **`0`** | `6.9` | `720.5` | `142.4` |
| `acquired_app_on_competing` | `3/3` | `3/3` | `9,152` | `7,790` | `81` | `0` | **`0`** | `1.1` | `1,044.7` | `149.2` |
| **`acquired_app_on_stale`** | `3/3` | **`3/3`** | `9,156` | `7,794` | `63` | `90` | **`0`** | `3.5` | `689.2` | `134.5` |

### S6 — 7 Drift Regimes & Context-vs-Knowledge Revision (`192` queries × `16` seeds, `H9` honest fail)
| Regime | `exact_index` | `last_success_cache` | `acquired_app_ctx` | `conv_rule_engine` (DT) |
|---|---:|---:|---:|---:|
| `stable` | `14,016.0` | `264.0` | `1,920.0` | **`192.0`** |
| `slow_every_32` | `10,176.0` | `509.0` | `1,440.0` | **`192.0`** |
| `periodic_16` | `11,712.0` | `923.0` | `1,632.0` | **`192.0`** |
| `abrupt_half` | `4,032.0` | `233.0` | `672.0` | **`192.0`** |
| `alternating` | `17,856.0` | `18,047.0` | **`2,400.0`** | **`192.0`** |
| `every_query` | `11,644.0` | `11,835.0` | **`1,623.5`** | **`192.0`** |
| `unseen_combo` *(train 12)* | **`8,640.0`** | `8,831.0` | `10,944.0` | `8,832.0` |

`unsafe_excl=0`, `ctx_preserves_general=true`, `c5_ok=true` (incl. selective reverification!), `rev_median_ms=0.3033`.

### S7 — Cross-Domain Applicability Transfer & 8-Property Parity (`H6` PASS)
`5/5` transfers `4/4` exact on raw target-domain instances via supplied neutral extractors (zero engine edits): `is_linear_scalable` (`mechanics → electrical`), `is_nonneg_conservative` (`mechanics → objects`), `has_zero_annihilation` (`mechanics → electrical`), `is_separable_additive` (`math → temporal`), `is_monotonic_bound` (`math → spatial`). Real synthesized constructed-vs-supplied parity: **`8/8`** (`execution`, `retrieval`, `applicability`, `composition`, `portability`, `revision` [changed `and → or`], `verification`, `downstream`).

### S8 — 3/5/8-Gen Recursive Construction, Full-History Compounding & Critical Mass (`H7` PASS, `H8` honest fail)
- **Horizons (`16/16` seeds, `sympy.Piecewise` verified, `from_json_bundle(skip_reverify=False)` round-tripped):**
  - `3_gen`: `3/3`, `5` cands, `222.575 ms`, `1` odd gen guarded by acquired app
  - `5_gen`: `5/5`, `26` cands, `378.715 ms`, `2` odd gens guarded by acquired app
  - `8_gen`: `8/8`, `42` cands, `759.359 ms`, `3` odd gens guarded by acquired app
- **7 distinct controls (all 16 seeds):** `none: 1/8` (`71.1 ms`), `exec_defs_only: 1/8` (`72.9 ms`), `conv_indexed_no_app: 1/8` (`72.5 ms`), `supplied_app: 8/8` (`6` cands, `732.0 ms`), `acquired_app: 8/8` (`42` cands, `733.6 ms`), `plus_unrelated: 8/8` (`642` cands, `921.8 ms`), `equiv_supplied: 8/8` (`0` cands, `716.7 ms`).
- **Full-history break-even (`acq_all=761.46 ms`, `save=0.16 ms`, `load=1.54 ms`, `cold_unit=769.36 ms`, `warm_unit=0.0659 ms`, `memo_unit=0.0007 ms`, `peak=167.5 KB`, `dormancy_ok=true`):**
  - `K=1`: cold `769.36`, warm `761.52`, persisted `763.04`, `conv_memo_lambda` `0.0007 ms`.
  - `K=64`: cold `49,239.24`, warm `765.55` (**`+98.452% [98.369, 98.506]`**), persisted `767.07` (**`+98.449% [98.366, 98.503]`**), `conv_memo_lambda` **`0.0421 ms` (`−1,845,336.7%`)**.
- **Critical Mass (`critical_mass_threshold_detected: false`):** `init_gens 0 → 2 → 4 → 6`: `marginal_cands/gen = 5.25 / 6.33 / 4.50 / 4.50`, `median_marginal_ms/gen = 94.101 → 103.740 → 117.026 → 156.471 ms` (monotonically *rising* because deeper odd/even generations carry larger `sympy` proof trees!).

### S9 — Foundations 112 & 12 Real Executed Causal Ablations
- `ContextualActivationThread` (`6` stages, `pickle` timed outside CPU span): **`6/6` parity**, **`6/6` genuinely suspended**, **`6/6` resume ok**, `imp=0.6379 ms`, `thr=1.5463 ms` (`2.424×`), `pickle=0.0659 ms`. See [docs/f112/README.md](../f112/README.md).
- **12 real ablations:** `1_no_acquired_app` (`1/3 → 3/3`), `2_no_supplied_app` (`1/8`), `3_no_exact_index` (`1` vs `20`), `4_no_contextual_activation` (`9,852 → 2,560` probes), `5_no_last_success_feedback` (`14,016 → 264`), `6_no_ce_refinement` (`6` vs `0` verified), `7_no_active_evidence` (`7.5` vs `15.0` queries), `8_no_verified_exclusions` (`excluded_verified` vs `unresolved`), `9_no_dep_revision` (`["ab.dep"]` invalidated), `10_no_prior_constructed` (`1/8` vs `8/8`), `11_no_economic_pref` (`2,560` vs `2,560` probes), `12_no_cross_domain_knowledge` (`unresolved` vs `true`).

---

## 3. Complexity & Provenance Ledgers

- **Code footprint (`docs/c112/`):** `3,501` Python lines (`applicability_lib.py` `449`, `acquire_app.py` `621`, `catalog_scale.py` `275`, `drift_and_transfer.py` `644`, `recursive_c112.py` `690`, `run_all.py` `634`, `verify.py` `188`). Zero edits to `main`, `docs/synthetic/library.py`, `docs/c109/`, `docs/c110/`, `docs/c111/`, `docs/f110/`, or `docs/f111/`.
- **Provenance ledger:** Uses all 7 applicability provenance classes (`supplied_semantic_restriction`, `verified_generalized_applicability`, `derived_applicability`, `observational_applicability_hypothesis`, `empirical_economic_preference`, etc.) inside the **single** `ExecLibrary` store. `verified_general_knowledge` outside bounded family/sympy domains remains `0`.
- **External libraries:** `sklearn.tree.DecisionTreeClassifier` (`1.8.0`), `sympy` (`1.14.0`).

---

## 4. Updated Cognitive Capability Ladder (§62)

| Capability | Research Objective | Post-Cycle 112 Evidence-Based Classification |
|---|---|---|
| Direct and inverse reasoning | Preserve | **Preserved** (`C6`, `S1–S8` exact) |
| Computational formulation | Preserve | **Preserved** (`ExecLibrary` single store, zero C110 compiler) |
| Executable conceptual construction | Extend | **Extended** (8-gen `sympy.Piecewise` verified ASTs + `S4` `10,000` unique) |
| Verified cognitive self-extension | Extend | **Extended** (`C1–C9` `9/9`, full `from_json_bundle(skip_reverify=False)`) |
| Recursive construction | Extend | **Demonstrated (guarded template)** (`3/3`, `5/5`, `8/8` across `16/16` seeds) |
| Selective activation | Strengthen | **Strengthened (probes, not CPU)** (`−74.02%` probes, `15.8×` slower AST CPU) |
| Contextual relational activation | Investigate | **Mixed** (beats LSC `7.5×` on `alternating`/`every_query`; trails LSC on `abrupt_half` and DT on all 6 seen regimes) |
| Acquired applicability knowledge | Primary objective | **Demonstrated (bounded)** (`6/6` exact full-domain, `pooled_f1=0.8707` beating `4/4` comparators, `<0.95`) |
| Verified relevance filtering | Primary objective | **Demonstrated** (`C1`/`C2`/`C9`, `0` unsafe exclusions, `sympy` proofs on `S8`) |
| Knowledge interference mitigation | Primary objective | **Confirmed (`H5` PASS)** (`1/3 → 3/3`, `45.5 s → 0.80 s`, `−45.22%` evals, `0` false excl) |
| Large executable model scalability | Primary objective | **Demonstrated to `10K` (unbalanced)** (`10,000/10,000` unique; `1.33%` min share; `100K` deferred) |
| Cross-domain applicability transfer | Investigate | **Demonstrated (supplied extractors)** (`5/5` transfers `4/4`, `8/8` real parity) |
| Marginal knowledge utility | Quantify | **Quantified** (positive in `S5` synthesis; negative vs `conv_memo_lambda` in `S8`) |
| Intellectual compounding | Primary economic objective | **Negative vs compiled baseline (`H8` FAIL)** (`+98.45%` vs cold; `−1,845,337%` vs `conv_memo_lambda`) |
| Sustained autonomous intellectual growth | Unestablished | **Unestablished** (`critical_mass_threshold_detected=false`) |

---

## 5. Answers to the 20 Final Research Questions (§63)

1. **Can Concept acquire knowledge about when its knowledge is applicable?** Yes — `concept_app_synth` recovers `6/6` exact full-domain applicability predicates and achieved `pooled_f1=0.8707` on leak-free stratified splits (beating all `4/4` conventional learners).
2. **Can acquired applicability be represented through ordinary executable concepts?** Yes — stored verbatim as `bool`/`bool` JSON AST records inside Cycle 111's `ExecLibrary`, round-tripping cleanly through `from_json_bundle(skip_reverify=False)`.
3. **Can Concept derive necessary or sufficient applicability conditions?** Yes — `necessary` predicates safely authorize `excluded_verified` when `scope_complete=True`; `sufficient` predicates authorize activation without exclusion.
4. **Can it distinguish semantic validity from economic usefulness?** Yes (`C9`: `AppMetadata.validate()` blocks `computational_utility` from holding any exclusion/validity role; `adv.sole_valid` at `utility=-999` is never excluded).
5. **Can it refine applicability using counterexamples?** Yes — retaining counterexamples hits `6/6` CEGIS verified (median `6.0` rounds) vs `0/6` when dropping them.
6. **Can acquired conditions reduce work beyond exact indexing?** On **probes** (`−74.02%`, `9,852 → 2,560`) and **expensive synthesis** (`−45.22%` evals, `57.0×` faster CPU on `S5`), **yes**; on cheap 40 ns dict lookups (`S3`), **no** (`15.8×` slower).
7. **Can acquired conditions outperform conventional contextual caching?** Yes under high drift (`alternating`: `2,400` vs `18,047`, `every_query`: `1,623.5` vs `11,835`); **no** under `stable`, `slow_every_32`, `periodic_16`, or single-switch `abrupt_half` (`672` vs `233`).
8. **Can activation remain efficient among diverse executable concepts?** `O(min-bucket)` set-backed indexing handles `10,000` unique ASTs (`530 ms` build, `241 ms` idx restore), while linear bucket scanning inside a 664-item bucket scales linearly (`2.5 → 123 us`).
9. **Can knowledge interference be mitigated?** Yes — `H5` rescued Cycle 111's distractor failure completely (`1/3 → 3/3`, `45.5 s → 0.80 s`, `0` false exclusions across `200` unrelated, `20` similar, and `10` stale helpers).
10. **Can the architecture preserve legitimate alternative pathways?** Yes (`C2`: `0` unsafe exclusions across `S3`/`S5`/`S6`, `equiv.*` preserved, `C7`: low-ranked sole valid preserved).
11. **Can it adapt when relevance changes?** Safely (`0` unsafe exclusions across all 7 drift regimes, safe fallback on `unseen_combo`), though `unseen_combo` probes (`10,944`) exceed exact scan (`8,640`).
12. **Can it selectively revise acquired applicability?** Yes (`C5`: transitive invalidation removes invalidated app predicates from `by_verified_app`, keeps unrelated and independent alternates valid, and selective reverification restores `active` + `by_verified_app`).
13. **Can applicability knowledge transfer across domains?** Yes (`5/5` transfers `4/4` on raw target-domain instances), with explicitly supplied neutral Python feature extractors.
14. **Can constructed applicability participate in further intellectual construction?** Yes (`S8`: even-gen applicability predicates directly guard odd-gen composite procedures across `3/5/8` generations, `16/16` seeds, `sympy`-proved).
15. **Does retained applicability knowledge reduce later construction expenditure?** Yes dramatically vs cold reconstruction (`+98.452%` at `K=64`) and in `S5` synthesis (`45.5 s → 0.80 s`).
16. **Do cumulative benefits exceed acquisition and maintenance costs?** Vs cold reconstruction: **yes** (`765.55` vs `49,239.24 ms`). Vs compiled direct Python `conv_memo_lambda`: **no** (`−1,845,337%`).
17. **Is there evidence of intellectual compounding beyond conventional library reuse?** **Not yet** — `conv_memo_lambda` crushes AST-interpreted execution, and `S8` used a supplied guarded-template grammar.
18. **Is there evidence of a critical mass effect?** **No** (`critical_mass_threshold_detected=false`: marginal ms/gen rose `94.1 → 156.5 ms`).
19. **Which mechanisms are explained entirely by established computational methods?** `concept_app_synth` is sequential covering/set-cover DNF synthesis; `S2` active evidence is Query-by-Committee/entropy splitting; `S3`/`S6` indexing is set intersection + DecisionTree; `S8` proofs are `sympy.Piecewise`.
20. **What is the next fundamental obstacle to a self-constructing Concept model?** **Compiling verified `ExecLibrary` ASTs to native/bytecode callables** (closing the `1000×` interpretation penalty revealed in `H3`/`H8`!) and **automatically discovering invariant predicates (`app.rel_coord_inv`) and feature extractors without supplied domain tables.**

---

## 6. Mandatory Honest Disclosures (Round-3 Review)

Carried verbatim from [independent-review.md](independent-review.md):
1. **Honest failures (`H1`, `H3`, `H4`, `H8`, `H9`):** `H1` (`0.8707 < 0.95`, though beats all `4/4` learners); `H3` (`cpu_faster_than_exact=false`, `conv_indexed_rule_engine` wins probes `160` vs `2,560`); `H4` (`min_family_share_pct=1.33%`, `100K` deferred, warm lookup grows `2.53 → 122.99 us` as bucket grows `14 → 664`); `H8` (`K=64` warm vs `conv_memo_lambda = −1,845,336.7%`, `break_even_K=1` vs cold reflects jitter on identical `acq_all` work); `H9` (`abrupt_half` LSC `233` vs `672`, `unseen_combo` `10,944` vs `8,640` exact / `8,832` DT).
2. **`S2` `sympy_verify_arith_rule`:** standalone 2-expression sanity check (`r-x` vs `-(x-r)`), distinct from `S8`'s real `_sympy_verify_gen` proofs. Harmless redundant `atom_masks[:8]/[:12]` loops remain in `run_active_evidence_acquisition`.
3. **`S5` scope & baselines:** `app.rel_coord_inv` is acquired from a supplied invariant truth table (billed, but domain-specific to relative-coordinate displacement — would exclude valid non-shift-invariant `(m,m) → m` helpers like `x+p`); `stale.other_0..9` uses distinct raw `ExecLibrary` records rather than `IndexedExecStore.set_dormant()`; `H5` compares single deterministic runs (no 95% CI) against raw linear `ExecLibrary` scan.
4. **`S7` feature extractors:** neutral target-domain instance extractors (`_extract_elec_linear_features`, etc.) are explicitly supplied Python adapters (zero engine edits, zero target truth-table reuse).
5. **`S8` `H7` & Critical Mass:** `exec_defs_only` / `conv_indexed_no_app` short-circuit via `require_app=False`, showing dependence on even-generation guard predicates within the disclosed guarded-template grammar; `critical_mass_threshold_detected = false`.

---

## 7. Recommended Minimum Architecture & Proposed Cycle 113

**Minimum retained architecture:** `IndexedExecStore` (`449` lines, O(1) `set`-backed indexes over `ExecLibrary`) + `acquire_app.py` (minimal covering + active splitting) + `sympy` symbolic verification + `DecisionTreeClassifier` for static low-cost routing.

**Proposed Cycle 113 — Compiled Executable Concepts & Autonomous Invariant Discovery:**
1. **JIT/bytecode compilation of verified `ExecLibrary` ASTs** into native Python callables (eliminating the `~100×–1000×` interpretation gap exposed in `H3` & `H8`, re-running `S3` and `S8` vs `conv_memo_lambda` and `DecisionTreeClassifier`!).
2. **Autonomous invariant discovery for `S5`** (learning `app.rel_coord_inv` from behavioral probe contrast between accepted and rejected syntheses instead of a supplied truth table).
3. **Hybrid `last_success_cache` + compiled applicability index** to win `stable`, `abrupt_half`, `alternating`, AND `every_query` drift simultaneously (`H9`), plus **balanced `10,000`–`100,000` catalog generation** with sub-linear hash/range indexing inside crowded buckets (`H4`).
