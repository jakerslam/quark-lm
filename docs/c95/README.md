# Cycle 95 — Autonomous Relational Discovery

- **Branch:** `cycle95/autonomous-relational-discovery` (branched from `origin/astra/foundations95` at `5ea7491`; production `main` at `10ba197` **untouched**)
- **Preregistration commit:** `618d687` ([protocol.md](protocol.md), [math.md](math.md), [inventory_audit.md](inventory_audit.md))
- **Locked harness + independent review commit:** `41231f7` ([review.md](review.md) — `APPROVE_FOR_LOCK` on Pass 3)
- **Locked 32-seed SHA-256 commit:** `ae85b82` ([seeds.json](seeds.json))
- **Confirmatory data:** [confirmatory_results.json](confirmatory_results.json), `confirmatory_raw.jsonl.gz` (`1,536` rows / `393,216` verified episode traces, `0` invalid claims, `780.63 s` CPU)
- **Independent verifier:** [verify.py](verify.py) — `1,536 / 1,536` rows checked, `0` invalid claims, milestone formulas recomputed identically.

---

## 1. Executive Summary & Milestone Verdicts

| Milestone | Verdict | Key Confirmatory Evidence (`n = 32` SHA-256 seeds, `3` rotated reps, `5,000`-draw paired bootstrap) |
|---|---|---|
| **A — Autonomous relational acquisition** | **PASS** | `min_family_acc = 1.000` across `F1, F2, F5, F6, F7`; `0` invalid claims; `32/32` (`100%`) pass on `NC1–NC5` |
| **B — Recurrent reasoning** | **FAIL** *(strict coverage gate)* | `abl_no_recurrent` dropped coverage **`97.46 pp`**; `NC6` halted in `32/32`; **however**, `abl_no_feedback` dropped verified coverage **`0.0 pp`** (fallback rescues coverage on Suite 1). Diagnostic `F4` first-proposal dropped **`80.21 pp`** (`1.000 → 0.198`). No silent metric substitution. |
| **C — Scalable selection** | **PASS** | Across `N = 100 → 100,000` (`1,000×` growth, zero `cls` peeking): `concept_ard` inspected **`1.0` concept (`0.001%`)**, warm CPU grew **`1.07×`** (`0.000374 → 0.000400 ms`). Cold index build grew `141×` (`0.162 → 22.819 ms`). |
| **D — Cumulative discovery** | **PASS** | `Dep A` discovered in **`32/32`** seeds (`n_masks = 8`, exact `CPU + 1.0 * probes` pricing). Causal removal penalties: `drop_A = +43.92%` `[39.55, 47.22]`, `drop_B = +59.30%` `[53.94, 62.42]`, `drop_C = +39.41%` `[38.31, 40.99]`, `drop_unrelated = 0.000%` `[-0.001, 0.000]`, `raw_evidence_only = +67.75%`, `final_only = +58.58%`. |
| **E — Independent economic advantage** | **FAIL** | Exact coverage parity (`min=256/256`, `0` invalid) and valid transfer deletions (`del_relevant = +38.87%` CPU `[36.11, 41.27]`, `+96.85%` attempts; `del_unrelated = +0.23%` `[-1.13, 2.13]`, `0.00%` attempts), **but `concept_ard` lost to `state_refinement` (CEGAR) on BOTH `K=128` configs**: `-10.26%` CI `[-10.70, -9.58]` at `N=10,000` (`48.83 vs 44.22 ms`), `-11.41%` at `N=100` (`51.24 vs 47.64 ms`), and lost to `cue_last_winner` at `K=8` (`-183.04%` / `-179.69%`). |

**Bottom line:** Missing conditional relationships can be autonomously discovered, verified, revised, transferred, and causally chained — **and** local directional activation scales flatly (`1.07×`) to `100,000` concepts. **However**, once tested fairly against equally privileged conventional methods, **`concept_ard` is functionally equivalent to contradiction-triggered CEGAR partition refinement + sparse routing hints + verified fallback + (optional) distinguishing probes**, and its extra relational/probabilistic metadata layer **loses ~10% priced CPU** to plain `state_refinement` (CEGAR).

---

## 2. Suite 1 — Primary Confirmatory Tournament (`K × N` Grid)

All 12 arms solved `256/256` episodes on all 32 seeds (`32,768` total per arm, `0` invalid claims, all state `< 8 MiB`). Primary price = `setup_ms + Σ(ep_cpu_ms + 1.0 * probes) + book_ms`.

### `K = 128, N = 10,000` (strongest conventional = **`state_refinement`**, `44.224 ms`)

| Arm | Price (ms) | Acq Att | Tr Att | Ad Att | Rec Ep | Feat Scans | State (B) | Peak (B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`state_refinement` (CEGAR)** | **`44.224`** | `1,111.5` | `288.0` | **`527.0`** | **`2.0`** | `3,796` | `24,043` | `6,433,545` |
| `cue_last_winner` | `47.925` | `7,154.0` | `4,421.5` | `4,256.0` | `None` | **`0`** | **`305`** | `6,234,024` |
| `cegis_memo` | `48.296` | `1,248.5` | `288.0` | `924.5` | `13.0` | `7,944` | `23,264` | `6,383,235` |
| **`concept_ard`** | `48.825` | `1,112.5` | `288.0` | `654.0` | `4.0` | `3,318` | `26,146` | `6,407,420` |
| `active_automata` | `48.883` | `1,227.5` | `288.0` | `924.5` | `13.0` | `8,949` | `23,290` | `6,428,403` |
| `decision_tree` | `49.547` | `1,254.5` | `288.0` | `1,348.0` | `16.5` | `10,389` | `22,870` | `6,371,246` |
| `history_cache` | `71.895` | `20,507.0` | `9,681.0` | `10,890.0` | `None` | `16,128` | `83,620` | `7,420,713` |
| `indexed_ref` | `72.932` | `23,221.0` | `11,792.0` | `14,605.5` | `None` | `0` | `255` | `6,237,688` |
| `rule_induction` | `84.921` | `1,462.0` | `288.0` | `2,064.0` | `26.0` | `21,242` | `23,745` | `6,375,697` |
| `prob_strength` | `119.394` | `8,369.5` | `4,406.0` | `4,552.0` | `45.0` | `146,884` | `5,586` | `6,307,665` |
| `learned_policy` | `548.731` | `2,481.5` | `392.5` | `2,698.0` | `30.5` | `3,965,855` | `81,882` | `6,809,842` |
| `factor_bp` | `949.827` | `2,495.0` | `352.0` | `4,442.0` | `0.0` | `16,128` | `5,670` | `6,405,544` |

### Summary Across All 4 Grid Configs (`concept_ard` vs. Strongest Conventional & `cue_last_winner`)

| Config | Strongest Conv | `concept_ard` (ms) | Strongest (ms) | Savings vs Strongest (95% CI) | Savings vs `cue_last_winner` (95% CI) | Break-Even vs `cue` |
|---|---|---:|---:|---|---|---|
| `K=8, N=100` | `cue_last_winner` | `14.431` | **`5.087`** | **`-183.04%`** `[-194.54, -172.18]` | `-183.04%` `[-194.54, -172.18]` | Never |
| `K=8, N=10,000` | `cue_last_winner` | `15.701` | **`5.110`** | **`-179.69%`** `[-192.18, -172.74]` | `-179.69%` `[-192.18, -172.74]` | Never |
| `K=128, N=100` | `state_refinement` | `51.243` | **`47.639`** | **`-11.41%`** `[-12.46, -8.97]` | `-3.87%` `[-8.30, -1.74]` | Never |
| `K=128, N=10,000` | `state_refinement` | `48.825` | **`44.224`** | **`-10.26%`** `[-10.70, -9.58]` | `-3.35%` `[-4.45, +0.54]` | Never |

> **Cumulative checkpoints (`K128, N=10,000`, eps `[16, 32, 64, 128, 192, 256]`):**
> `state_refinement`: `[3.107, 5.681, 11.078, 22.392, 31.656, 44.224]`
> `cue_last_winner`: `[3.135, 5.919, 11.658, 23.156, 35.127, 47.925]`
> `concept_ard`: `[3.503, 6.288, 12.145, 24.424, 34.187, 48.825]`
> Notice `concept_ard` actually pulled **ahead** of `cue_last_winner` at transfer end (ep 192: `34.187` vs `35.127 ms`), before adaptation revision overhead put it back behind by `0.90 ms`! It achieved **`6.4×` fewer acquisition attempts**, **`15.4×` fewer transfer attempts** (`288` exact 1-per-stage), and **`6.5×` fewer adaptation attempts** than `cue_last_winner`.

### Sample Acquired Relations & Provenance (`K=128, N=10,000`, Seed 0)
```json
{"stage": 0, "guard": [["s_cue", 0]], "target_op": 93, "status": "verified", "cause": "contradiction_partition", "pos": 199}
{"stage": 0, "guard": [["s_cue", 1]], "target_op": 66, "status": "verified", "cause": "contradiction_partition", "pos": 183}
{"stage": 1, "guard": [["a7", 0], ["h_mod", 1]], "target_op": 60, "status": "verified", "cause": "contradiction_partition", "pos": 106}
{"stage": 1, "guard": [["a7", 1], ["h_mod", 0]], "target_op": 92, "status": "verified", "cause": "contradiction_partition", "pos": 98}
{"stage": 1, "guard": [["a7", 1], ["h_mod", 1]], "target_op": 38, "status": "verified", "cause": "contradiction_partition", "pos": 90}
{"stage": 1, "guard": [["a7", 0], ["h_mod", 0]], "target_op": 95, "status": "verified", "cause": "schema_fast_path", "pos": 21}
{"stage": 2, "guard": [["h_mod", 3]], "target_op": 56, "status": "verified", "cause": "contradiction_partition", "pos": 163}
{"stage": 2, "guard": [["h_mod", 1]], "target_op": 58, "status": "verified", "cause": "contradiction_partition", "pos": 191}
```
Notice the authentic emergent representation: `h_mod` (output mod 4 of stage `t-1`) functionally encodes `s_cue`, and on stage 2 `h_mod` (or `h_op` on other seeds) acts as a real proxy alongside the discovered causal earlier-event key `a7`!

---

## 3. Suite 2 — Nine Heterogeneous Relational Discovery Families

| Family | `concept_ard` Acc | Causal-Key Acc | `cue` / Literal | `decision_tree` | `state_refinement` | Invalid |
|---|---:|---:|---:|---:|---:|---:|
| `F1_history_dep` | **`1.000`** | `1.000` | `0.500` | `1.000` | `1.000` | `0` |
| `F2_conjunction` | **`1.000`** | `1.000` | `0.475` | `0.642` | `1.000` | `0` |
| `F3_equiv` | **`1.000`** | `1.000` | `0.429` | `1.000` | `1.000` | `0` |
| `F4_intermediate_result` | **`1.000`** | `1.000` | `1.000` | `0.000` *(unrevised misleading prior)* | `1.000` | `0` *(no-fb: **`0.198`**)* |
| `F5_composed_procedure` | **`1.000`** | `1.000` | `0.750` | `1.000` | `1.000` | `0` |
| `F6_context_applicability` | **`1.000`** | `1.000` | `0.331` | `1.000` | `1.000` | `0` |
| `F7_dormant_relevant` | **`1.000`** | `1.000` | `0.500` | `1.000` | `1.000` | `0` |
| `F8_structural_transfer` | **`1.000`** | `1.000` | `0.000` *(literal IDs)* | `1.000` | `1.000` | `0` |
| `F9_env_change` | **`1.000`** | `1.000` | `0.917` | `0.917` | `1.000` | `0` |

Note: `decision_tree` fails on `F2_conjunction` (`0.642`) because greedy ID3 splits arbitrarily on zero-MI XOR attributes!

---

## 4. Suite 3 — Cumulative 3-Link Discovery Chain (`A → B → C`, Milestone D)

Exact preregistered price: `process_cpu_ms + 1.0 * external_probes`. Zero hardcoded penalties.

| Arm (`n_masks = 8`, `Dep A` discovered **`32/32`**) | Solved | Probes | CPU (ms) | Priced (ms) | Savings of `full_chain` vs Arm (95% CI) |
|---|---:|---:|---:|---:|---|
| **`full_chain`** | `64` | **`141.0`** | `0.088` | **`141.09`** | — |
| `drop_unrelated` | `64` | `141.0` | `0.088` | `141.09` | **`0.000%`** `[-0.001, 0.000]` |
| `drop_C` | `64` | `233.0` | `0.062` | `233.06` | **`+39.41%`** `[38.31, 40.99]` |
| `drop_A` | `64` | `251.5` | `0.087` | `251.59` | **`+43.92%`** `[39.55, 47.22]` |
| `shuffled_links` | `64` | `273.5` | `0.102` | `273.60` | **`+49.71%`** `[43.15, 64.45]` |
| `final_only` | `64` | `339.5` | `0.073` | `339.57` | **`+58.58%`** `[53.01, 61.81]` |
| `drop_B` | `64` | `345.5` | `0.078` | `345.58` | **`+59.30%`** `[53.94, 62.42]` |
| `raw_evidence_only` | `64` | `436.0` | `0.050` | `436.05` | **`+67.75%`** `[64.96, 69.87]` |

**Sensitivity (`n_masks = 4`, `Dep A` `32/32`):** `drop_A = +27.69%` `[24.01, 29.37]`, `drop_B = +39.50%` `[31.98, 43.37]`, `drop_C = +38.46%` `[37.88, 39.45]`, `drop_unrelated = -0.001%`, `raw_evidence_only = +56.62%`, `final_only = +37.85%`.

---

## 5. Suite 4 — Path of Least Resistance & 7 Search Algorithms

| Algorithm | Solved | Invalid Accepted | Cycle Halts | Median Cost | Mean Cost |
|---|---:|---:|---:|---:|---:|
| `greedy_local_resistance` ($R_i = c_i/p_i$) | `32/32` | `0` | `0` | `24.0` | `29.28` |
| `cost_sensitive_search` (Dijkstra / UCS) | `32/32` | `0` | `0` | `24.0` | `29.28` |
| `beam_search` (width 4) | `32/32` | `0` | `0` | `26.5` | `33.47` |
| `recurrent_message_passing` | `32/32` | `0` | **`32`** | `26.5` | `33.47` |
| **`multi_step_utility` (VOI)** | `32/32` | `0` | `0` | **`11.0`** | **`11.34`** |
| **`constraint_propagation`** | `32/32` | `0` | `0` | **`11.0`** | **`11.34`** |
| `energy_relaxation` *(verified fallback!)* | `32/32` | **`0`** | `0` | `2.0` | `2.0` |

Naive local $R_i = c_i / p_i$ skipped the `cost=10` diagnostic ($p^{\text{direct}} = 0 \Rightarrow R = \infty$), whereas `multi_step_utility` and `constraint_propagation` paid `10` upfront to cut `64 → 2` choices (`mean 11.34` vs `29.28`). `energy_relaxation` proposed the deceptive lowest-energy invalid assignment (`E = 0.01`) first, which the independent verifier rejected (`invalid_accepted = 0`).

---

## 6. Suite 5 — Library Selection Scaling (`100 → 100,000` Concepts, Zero `cls` Peeking)

All 6 distractor classes included; 3-seed medians; **theoretical vs. measured vs. extrapolated** separated explicitly:

| `N` | Active Bkt | Full Scan (ms / insp) | Cold Build (ms / peak B) | Maint (ms) | `type_guard` (ms / insp) | `cue_last` (ms) | **`concept_ard` (ms / insp / %)** | `prob_strength` (ms) | `dt` (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `100` | `34` | `0.0110` (`78`) | `0.162` (`8,280`) | `0.001` | `0.0049` (`27`) | `0.000335` | **`0.000374` (`1`, `1.000%`)** | `0.00440` | `0.01220` |
| `1,000` | `304` | `0.0400` (`338`) | `0.413` (`20,272`) | `0.001` | `0.0183` (`105`) | `0.000338` | **`0.000381` (`1`, `0.100%`)** | `0.03852` | `0.04695` |
| `10,000` | `3,004` | `0.4930` (`4,127`) | `1.901` (`94,888`) | `0.003` | `0.2352` (`1,248`) | `0.000353` | **`0.000401` (`1`, `0.010%`)** | `0.42084` | `0.55675` |
| `100,000` | `30,004` | `10.2950` (`64,492`) | `22.819` (`875,592`) | `0.007` | `3.6555` (`19,308`) | `0.000354` | **`0.000400` (`1`, `0.001%`)** | `5.16920` | `8.83705` |

- **Theoretical:** `concept_ard` warm hit $\Theta(d)$, `type_guard` $\Theta(K)$, `prob_strength` $\Theta(K \log K)$, `full_scan` $\Theta(N)$, cold build $\Theta(N)$.
- **Measured (`1,000×` growth):** `concept_ard` warm **`1.07×`**, `cue_last` **`1.06×`**, `cold build` **`141×`**, `full_scan` **`936×`**, `type_guard` **`750×`**, `prob_strength` **`1,175×`**, `dt` **`724×`**.
- **Extrapolation (unmeasured):** At `N = 1,000,000`, linear cold build extrapolates to `~228 ms` (`~9 MB` index dict overhead), while `concept_ard` warm hit stays `O(d) ≈ 0.4 µs` — assuming no cache miss! On uncached cold misses, cost falls back to `type_guard` (`~36 ms`).

---

## 7. Suite 6 — Negative Controls (`PrimaryLearner` Directly)

`NC1_random`, `NC2_insufficient`, `NC3_irrelevant_history`, `NC4_unrepresentable`, `NC5_obs_equiv_conflict` (with real paid probe separating `a0` vs `a1`), and `NC6_cyclic_deadend` all achieved **`32/32` (`100.0%`)** pass rate.

---

## 8. Suite 7 — Component Ablations & Architectural Subtraction (`K=128, N=10,000`)

`concept_ard` base: `256/256` solved, `1,112.5` acq / `288.0` tr attempts, **`50.549 ms`** priced, `9.994 ms` transfer CPU.

| Ablation | Solved | Drop (pp) | Acq / Tr Att | Price (ms) | `base` Savings vs Abl (95% CI) | Subtraction Verdict |
|---|---:|---:|---:|---:|---|---|
| `abl_no_history` | `256` | `0.00` | `5,036 / 3,091` | `84.407` | **`+40.51%`** `[37.30, 44.59]` | **KEEP** (critical signal) |
| `abl_no_conditional` | `256` | `0.00` | `13,829 / 7,084` | `59.785` | **`+12.98%`** `[11.39, 16.29]` | **KEEP** |
| `abl_no_revision` | `256` | `0.00` | `1,313 / 391` | `55.472` | **`+10.42%`** `[7.40, 13.99]` | **KEEP** |
| `abl_no_composed` | `256` | `0.00` | `3,277 / 1,385` | `57.403` | **`+9.41%`** `[0.40, 12.50]` | **KEEP** |
| `abl_no_recurrent` | `6.5` | **`97.46`** | `1,555 / 288` | `51.315` | `+1.91%` `[-0.08, 3.53]` | **KEEP** (correctness) |
| `abl_no_feedback` | `256` | `0.00` | `1,217 / 288` | `53.054` | `+1.26%` `[-0.40, 2.41]` | **KEEP** (first-proposal accuracy) |
| `abl_no_discovery` | `256` | `0.00` | `7,154 / 4,422` | `50.350` | `-1.04%` `[-3.09, 1.58]` | Cost-bound (saves `6.4×–15.4×` attempts) |
| **`abl_no_prob`** | `256` | `0.00` | `1,113 / 288` | `50.620` | **`-1.56%`** `[-2.00, -0.91]` | **REMOVE** (zero benefit) |
| **`abl_no_weights`** | `256` | `0.00` | `1,113 / 288` | `49.539` | **`-1.81%`** `[-2.14, -1.55]` | **REMOVE** (zero benefit) |
| `abl_no_direction` | `256` | `0.00` | `1,372 / 477` | `39.004` | **`-27.32%`** `[-29.03, -25.66]` | Cheap only because primitive exec is ~1 µs |

**Transfer deletions (`K=128, N=10,000`):**
- `del_relevant`: `9,339.5` tr att (`+96.85%`), `15.727 ms` (`+38.87%` CI `[36.11, 41.27]`)
- `del_unrelated`: `288.0` tr att (`0.00%`), `10.148 ms` (`+0.23%` CI `[-1.13, 2.13]`)
- `shuffled_weights`: `11,754.0` tr att (`+97.53%`), `19.457 ms` (`+46.67%` CI `[43.85, 48.49]`)

---

## 9. Disclosed Methodological Caveats (from Independent Review)

1. `abl_no_recurrent` passes unchained `public_ep["x"]` to both `make_obs_fn` and `step_fn`, so its `97.46 pp` drop reflects verifying unchained proposals against the true chained trajectory in `verify_primary_episode`.
2. `abl_no_history` hides `c_key` cleanly while keeping `h_*` enabled; at stage 2, `h_op` (stage 1's winning op) still partially leaks `(prev_cue, prior_event)`.
3. `GuardedRelation.alt_ops` is never populated in Suite 1 (first-verified search stops at route 1); backup-justification rescue is evaluated in Suite 2 `F9_env_change`.
4. Baseline scope notes in Suite 1: `active_automata` spends `0` paid probes on Suite 1 because `prior_event` is passively observable (paid probing exercised in Suite 6 `NC5`); `learned_policy._pair_keys` pairs sorted neighbors `(i, i+1)` rather than all pairs; `factor_bp` uses unary attribute→op factors only (no attr–attr factors or cycle check).
5. Suite 2 notes: `F3_equiv` and `F5_composed_procedure` run identical inline finite-domain evaluations for `concept_ard`, `decision_tree`, and `state_refinement`; `F7_dormant_relevant` hands `decision_tree` the clean tail `stream[-32:]`; `F8`/`F9` share identical role projection / alt-justification logic for `state_refinement`; `F9` checks survival rather than post-reversal min cost; `invalid_claims` is only populated on `F3`/`F5`.
6. Suite 3 notes: `Dep A` (`sep_a`) is discovered outside the per-episode probe loop using `eps[:12]`'s `active_mask_idx` (discovery cost not folded into `full_chain`'s `ext_probes`); `final_only` is pre-seeded with `acq_C` and still runs `B`'s mask search; `drop_unrelated` queries an independent table with zero interference; `shuffled_links` uses an honest random shuffle (leaving a 2-entry `acq_B` unchanged 50% of the time).
7. Suite 5 notes: `active_bucket_ser_bytes` measures only the active bucket (not full `postings`/caches/tree); `concept_ard` and `cue_last_winner` benchmark 1,000 hits on one repeated query key; `dt_warm_inspected` counts only checks where the tree predicted `1` (though `dt_warm_cpu_ms` includes all calls).
8. `verify.py` verifies `seeds.json`, `r=0` across all 4 `(K, N)` Suite 1 configs (`1,536` confirmatory rows), and milestone recomputation — it does not re-verify `r=1,2`, Suite 7 transfer logs, or raw traces for Suites 2–6. Suite 7 transfer perturbations run sequentially rather than rotated alongside `base`.
9. `serialized_bytes()` excludes derivable secondary index `rel_by_cue` and `self.rng`; `PrimaryWorld` transfer leaves `op_type`, `ast`, and `c_key` unchanged, and `port` is unused by env/learners.

---

## 10. Answers to the Eight Final Questions

1. **Can Concept recognize when its existing relational structure is insufficient?** Yes — outcome contradiction on an active guard/hint reliably detects aliasing (`100%` across `F1–F9` and `Suite 1`), and `NC1–NC5` cleanly detect unlearnable/ambiguous/insufficient regimes (`32/32`).
2. **Can it autonomously discover the relationships it needs?** Yes — without supplied feature subsets, it discovers minimal conjunctive guards (`1.000` causal-key accuracy in `F1, F2, F6, F7, F8`) and derived intermediate distinctions (`Dep A` in `32/32`).
3. **Can those relationships guide computation through repeated cognitive iterations?** Yes — intermediate outputs redirect downstream selection (`F4`: `1.000` vs `0.198` without feedback), and `NC6` / self-loop checks halt cyclic traps cleanly (`32/32`).
4. **Does relational strength contribute beyond simple contextual applicability?** **No.** Consistent with Plasticity93 and Foundations95, removing Wilson probabilities (`abl_no_prob`: `-1.56%`) and weights (`abl_no_weights`: `-1.81%`) **improved CPU with zero attempt or accuracy loss**.
5. **Can accumulated knowledge become easier to navigate rather than harder?** Yes on warm hits (`1.07×` CPU growth from `100 → 100,000`, `1.0` inspected = `0.001%`), while cold index build still scales linearly (`141×` for `1,000×` growth) and wide uncached misses scale with active bucket size `K`.
6. **Can discovering one relationship enable further intellectual discovery?** Yes in the controlled 3-link chain (`drop_A = +43.92%`, `drop_B = +59.30%`, `drop_C = +39.41%`, `drop_unrelated = 0.000%`), though open-ended autonomous multi-family synthesis without predefined feature grammars remains unproved.
7. **Is the resulting mechanism distinguishable from established conventional methods?** **No.** `concept_ard`'s winning behavior is functionally equivalent to **CEGAR partition refinement + sparse contextual routing hints + verified fallback + (optional) entropy-guided version-space probing**. Plain `state_refinement` (CEGAR) beat `concept_ard` by **`10.26%`** (`44.22` vs `48.83 ms`) at `K=128, N=10,000`.
8. **What is the smallest architectural foundation supported by the evidence?**
   1. Immutable typed executable concepts with derived input/output/guard postings.
   2. A verified state-transition loop with cycle detection (`visited`) and exact fallback.
   3. A **disposable sparse contextual hint** (last verified op per local state).
   4. **Contradiction-triggered CEGAR partition refinement** (no weights, no Wilson scores, no dense policy arrays, no loopy BP) that stores **only minimal verified conjunctive guards** with explicit scope & revision on contradiction.
   5. Paid distinguishing probes **only** when a surviving version space disagrees on the next action.

---

## 11. Recommended Next Research Direction

Do **not** invest further cycles building a bespoke relational-weight/message-passing cognitive engine around Concept's symbolic prover. Adopt **CEGAR partition refinement + sparse routing hints + derived type/guard postings + explicit verification/revocation** as the clean, minimal authoritative substrate — and focus Cycle 96 on the **only** remaining genuine open problem that conventional CEGAR does *not* already solve: **autonomous invention of new executable intermediate features/abstractions (program synthesis) under realistic expensive verification costs** where raw attributes cannot separate the task without composing new functions.

---

## 12. Reproduction

```bash
gunzip -k docs/c95/confirmatory_raw.jsonl.gz
python3 docs/c95/verify.py docs/c95/confirmatory_raw.jsonl --results docs/c95/confirmatory_results.json --mode confirmatory
```
To re-run from scratch into a separate directory, delete nothing from the locked record; copy the scripts to a temporary directory and run `python3 run_all.py --mode confirmatory`.
