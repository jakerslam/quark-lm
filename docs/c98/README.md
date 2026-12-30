# Cycle 98 — Topology-First Compositional Relevance

- **Branch:** `cycle98/topology-first-relevance` (branched from `origin/astra/topology97` `b7362c1`)
- **Production baseline (untouched):** `main` at `10ba197`
- **Commit chain:** `7bbb914` (preregistration) → `05ff05a` (audited harness) → `eadc52b` (aborted `v1` seeds) → `fbfaf9f` (repeated-bigram fix) → `fd94a5a` (locked `v2` seeds, 32 SHA-256 streams)
- **Confirmatory archive:** `docs/c98/confirmatory_results.json` (`32.88s`), `docs/c98/confirmatory_raw.jsonl.gz` (`25 KB`, SHA-256 `03f01c5d2917565b8bf12d6d6214e247affc3a2a6319e5c8e96328ad7cf05420`)
- **Independent verification:** `verify.py` passed across all 7 suites (`S1:256, S2:160, S3:288, S4:672, S5:11, S6:32, S7:64` = `1,483` rows), re-executed `745/745` discovered Suite 3 programs against target behaviors via `eval_seq`, verified graph hygiene & non-identity Maslov–Sneppen rewiring on all `32/32` seeds, and independently recomputed all 8 milestones (`A–H`) with zero imports from `run_all.py`.

---

## Executive Summary

**6 of 8 preregistered milestones passed (`A, B, C, E, F, H`); 2 failed (`D, G`).**

1. **Pure Level-0 topology genuinely improves *discovery*, not merely rejection speed.** Matched strictly to `E=2,048` edges and identical degree sequences (Maslov–Sneppen rewiring), `hierarchical_comp` reduced equalized `proposals_to_first_verified` by **`+46.84% [38.88, 48.87]`** over `degree_matched_random` (`132.52` vs `253.43`), and `shared_subexpr` by **`+39.05% [36.62, 43.92]`** (`149.74`).
2. **Acquired composites causally drive 3-generation discovery (`A → B → C`).** Under equalized cap `600`, `full_acquired_topology` solved `32/32` across all three generations; dropping `A` (`−79.01%`), dropping `B` (`−82.25%`), or dropping priority edges while keeping compiled execution (`B: −74.40%`, `C: −64.79%`) each caused large, CI-separated regressions. `drop_exec_keep_topology` cleanly isolated execution consolidation (`670.5` vs `309.0` vector steps, `+53.95%`, zero proposal change).
3. **Level 0 loses decisively (`−402.57%`) to an equally privileged conventional inverted bigram index on total lifecycle economics (Milestone G failed).** Materializing an eager pairwise `d=8` adjacency list cost `11.10 ms` to build, `13,653 B`, and `9,542` proposals over 64 related tasks, whereas querying the unprojected bigram posting dict directly cost `0.11 ms` to build, `4,496 B`, and `2,119` proposals. **Concept's own winning topology (`hierarchical_comp`) is mathematically a projection of that same bipartite concept↔fragment relation.**
4. **Level 3 explicit applicability schemas did not pay for themselves over Level 2 (Milestone D failed, `mode="L2_best_no_L3"`).** Fair `O(1)` `L3` cut proposals `+55.31%` over `L2` (`2.03` vs `4.55`), yet lost `−0.90%` CPU vs `L2` (`0.225` vs `0.224 ms`) at `2.85×` the memory.

---

## 1. Preregistered Milestones (A–H, Locked `v2` Confirmatory Results)

| Milestone | Verdict | Key Confirmatory Metric (`n=32`, 5,000-draw paired bootstrap) |
|---|---|---|
| **A — Topological relevance** | **PASS** | `hierarchical_comp` vs `degree_matched_random`: **`+46.84% [38.883, 48.870]`** (`132.52` vs `253.43` equalized proposals; `exact_degree_match_verified: true`) |
| **B — Compositional acquisition** | **PASS** | `inherited_topology_L0` vs `no_inherited_links`: **`+93.937% [93.677, 94.188]`** (`15.50` vs `255.67` equalized proposals) |
| **C — Intrinsic selection** | **PASS** | `bidir_topo_intersection` inspects **`2.29%`** of `K=1,024` (`23.41`), `100%` solved; **`+95.753%`** vs `unindexed_rotating_excl`, **`+93.265%`** vs zero-oracle `boltzmann_exp_R_T` |
| **D — Architectural efficiency** | **FAIL** (`L2_best_no_L3`) | `L3` vs `L0`: `+86.882%` prop, `+18.315%` CPU; `L3` vs `L2`: `+55.314%` prop, **`−0.901%` CPU** (neither `L0_sufficient` nor `L3_justified`) |
| **E — Autonomous discovery** | **PASS** | Gen 1 `A`: `32/32` raw autonomous discovery; `NC4/NC5/NC6`: `32/32` (`0` false claims, raw-verified) |
| **F — Cumulative 3-gen** | **PASS** | `A/B/C`: `32/32` each; `drop_A`: `+79.01%`, `drop_B`: `+82.25%`, `drop_edges_B`: `+74.403%`, `drop_edges_C`: `+64.787%` (strict `B AND C` conjunction) |
| **G — Economic advantage** | **FAIL** | `topo_L0` vs `conv_ngram` (`persistent_related_64`): **`−402.573% [−423.235, −378.474]`** (`110.074` vs `22.150` priced; `−1,456.386%` pure CPU) |
| **H — Scalable maintenance** | **PASS** | `N=100 → 100,000` at `d=16`: `cap_med_deg = 16.0`, `cap_hot_deg = 16`, `warm_trav_growth = 1.038×`, `lower_mem_than_uncapped = true`, `rare_pinned = true` |

*(No milestone definition or threshold was relaxed after viewing results. Both Round-1 and Round-2 pre-execution audit fixes hardened Milestones C, D, F, and H prior to locking `seeds.json`; see [review.md](file:///Users/jay/Document%20%28Lcl%29/Coding/tiny-llm/docs/c98/review.md).)*

---

## 2. Suite-by-Suite Confirmatory Tables

### Suite 1 — Topology-Only Tournament (`M=512`, `d=8`, `E=2,048`, `reps=3`)

| Topology | Median edges | Isolated nodes | Sibling proposals | Mislead proposals | Sibling CPU (ms) | Standalone build (ms) |
|---|---:|---:|---:|---:|---:|---:|
| `no_topology` | 0 | 512 | 251.23 | 256.02 | 5.081 | 0.011 |
| `verified_experience` *(directed)* | 0 *(grows online)* | 512 | 251.29 | 256.08 | 5.064 | 0.010 |
| `random_edges` | 2,048 | 0 | 249.77 | 256.58 | 5.530 | 1.139 |
| `degree_matched_random` | 2,048 | 1 | 253.43 | 258.19 | 5.510 | 17.992 |
| `functional_equiv` | 2,048 | 2 | 243.28 | 266.88 | 5.228 | 23.333 |
| `shared_primitive` | 2,048 | 42 | 210.76 | 283.70 | 4.715 | 9.933 |
| `shared_subexpr` | 2,048 | 1 | 149.74 | 280.55 | 3.498 | 10.122 |
| **`hierarchical_comp`** | 2,048 | 2 | **132.52** | 272.53 | **3.150** | 8.005 |

- **Paired savings vs `degree_matched_random`:** `hierarchical_comp` **`+46.84% [38.883, 48.870]`**, `shared_subexpr` **`+39.05% [36.624, 43.923]`**, `shared_primitive` **`+15.882% [13.264, 20.152]`**.
- **Sample trace (seed 0, `anchor=364 → target=460`):** `degree_matched_random` took `338` proposals (`1,352` vec steps, hop 2); `shared_subexpr` took `8` proposals (`32` steps, hop 1); `hierarchical_comp` took `2` proposals (`8` steps, hop 1).
- **Equal-cost check:** Note `mislead_proposals` rises slightly on structured topologies (`272.5–283.7` vs `256.0`) because exploring the anchor's sibling cluster happens before falling back to rotating search when the target shares zero primitives.

### Suite 2 — Compositional Relevance: Levels 0 vs 2 vs 3 vs `conv_ngram` (`30` unfamiliar targets, `2` Phase-1 anchors)

| Arm | Equalized proposals | Vec steps | Lifecycle CPU (ms) | State bytes (full) | State bytes (C1 scope) |
|---|---:|---:|---:|---:|---:|
| `no_inherited_links` | 255.67 | 323.67 | 2.223 | 5 | 5 |
| `inherited_topology_L0` | 15.50 | 19.50 | 0.276 | 103 | 103 |
| `conv_ngram_posting` | 15.50 | 19.50 | 0.279 | 9,412 | 103 |
| **`comp_derived_applicability_L2`** | 4.55 | 8.55 | **0.223** | 116 | 116 |
| `explicit_applicability_L3` | **2.03** | **6.03** | 0.225 | 331 | 331 |

- **Key finding:** `L0` ties `conv_ngram_posting` identically (`15.50` proposals, `0.0% [0.0, 0.0]`) at identical C1-scope size (`103 B`; full-catalog posting dict is `9,412 B`). Adding **one composition-derived probe (`L2`)** cuts proposals **`+70.645%`** and CPU **`+18.987%`**. Explicit schema `L3` cuts proposals another `+55.314%` but ties/loses CPU (`−0.901% [−1.798, 0.000]`).

### Suite 3 — 3-Generation Causal Cumulative Acquisition (`A → B → C`, `cap=600`)

| Arm | Gen A (solved / prop / steps) | Gen B (solved / prop / steps / hits) | Gen C (solved / prop / steps / hits) |
|---|---|---|---|
| **`full_acquired_topology`** | 32/32 / 25.5 / 51.0 | **32/32 / 76.5 / 229.5 / 76.5** | **32/32 / 103.0 / 309.0 / 103.0** |
| `drop_exec_keep_topology` | 32/32 / 25.5 / 51.0 | 32/32 / 76.5 / 314.5 / 0.0 | 32/32 / 103.0 / **670.5** / 0.0 |
| `drop_strength_keep_conn` | 32/32 / 25.5 / 51.0 | 31/32 / 321.5 / 963.5 / 101.0 | 31/32 / 172.5 / 441.5 / 131.0 |
| `drop_edges_keep_exec` | 32/32 / 25.5 / 51.0 | 31/32 / 321.5 / 963.5 / 101.0 | 25/32 / 223.0 / 495.5 / 127.5 |
| `degree_matched_random_repl` | 32/32 / 25.5 / 51.0 | 31/32 / 321.5 / 963.5 / 101.0 | 25/32 / 223.0 / 495.5 / 127.5 |
| `conventional_lib_grammar` *(freq PCFG)* | 32/32 / 25.5 / 51.0 | 32/32 / 76.5 / 229.5 / 76.5 | 32/32 / 317.0 / 805.5 / 317.0 |
| `drop_composite_A` *(no A leak in C)* | 32/32 / 25.5 / 51.0 | 17/32 / 400.5 / 1,602.0 / 0.0 | 17/32 / 178.5 / 535.5 / 7.0 |
| `drop_composite_B` | 32/32 / 25.5 / 51.0 | 32/32 / 76.5 / 229.5 / 76.5 | 4/32 / 600.0 / 3,600.0 / 0.0 |
| `raw_obs_only` | 32/32 / 25.5 / 51.0 | 17/32 / 400.5 / 1,602.0 / 0.0 | 4/32 / 600.0 / 3,600.0 / 0.0 |

- **Causal ablations (paired bootstrap):** `drop_A` B: **`+79.01% [74.33, 87.08]`**; `drop_B` C: **`+82.25% [76.92, 87.50]`**; `drop_edges` B: **`+74.403% [63.94, 80.45]`**; `drop_edges` C: **`+64.787% [54.29, 77.32]`**; `drop_exec` C vector steps: **`+53.954% [53.85, 54.24]`** (0% proposal delta!); `conv_lib` C: **`+64.988% [55.93, 74.46]`** (caveat below: reflects recency matching the chained curriculum).

### Suite 4 — Dense Unfamiliar Competition & Bidirectional Intersection (`16` queries/seed: `8` hop-1, `4` hop-2, `4` shift)

| Arm (`K=1,024`) | Solved | Median proposals | `%` of `K` | Median CPU (ms, incl. build) | `K=64` prop | `K=256` prop |
|---|---:|---:|---:|---:|---:|---:|
| **`bidir_topo_intersection`** | 32/32 | **23.41** | **2.29%** | 2.943 | 2.22 | 5.78 |
| `backward_only_excl` | 32/32 | 33.47 | 3.27% | 1.298 | 2.81 | 8.62 |
| `boltzmann_exp_R_T` *(no oracle)* | 32/32 | 335.03 | 32.72% | 3.949 | 21.06 | 80.12 |
| `forward_only_excl` | 32/32 | 350.88 | 34.27% | 1.318 | 19.44 | 77.94 |
| `conv_ngram_index_excl` | 32/32 | 350.88 | 34.27% | 1.359 | 19.44 | 77.94 |
| `unindexed_rotating_excl` | 32/32 | 516.38 | 50.43% | **0.487** | 31.41 | 123.94 |
| `sparse_local_pref_excl` | 32/32 | 516.69 | 50.46% | 1.080 | 31.97 | 124.41 |

- At `K=1,024`, `bidir_topo_intersection` beats `unindexed_rotating_excl` (**`+95.753%`**), `conv_ngram_index_excl` (**`+93.515%`**), `boltzmann_exp_R_T` (**`+93.265%`**), and `backward_only_excl` (**`+33.711% [31.552, 36.079]`**). However, per-batch index construction makes `bidir` slower on wall CPU (`2.943 ms`) than `backward_only_excl` (`1.298 ms`) and `unindexed_rotating_excl` (`0.487 ms`).

### Suite 5 — Dense Scaling, Proliferation & Retirement (`N = 100 → 100,000`, `d_max = 16`)

| Scale | Uncap peak (B) | Cap peak (B) | Uncap edges | Cap edges | Uncap hot deg | Cap hot deg | Uncap trav (µs) | Cap trav (µs) | `conv_ngram` bucket len / scan (µs) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `N100_d4` | 7,168 | 9,920 | 600 | 412 | 204 | 16 | 0.10 | 0.08 | 3 / 0.06 |
| `N100_d16` | 21,096 | 14,992 | 1,800 | 1,600 | 216 | 16 | 0.27 | 0.26 | 3 / 0.05 |
| `N1,000_d64` | 1,932,032 | 525,192 | 64,200 | 16,000 | 264 | 16 | 1.08 | 0.35 | 31 / 0.42 |
| `N10,000_d64` | 23,537,484 | 6,323,904 | 640,200 | 160,000 | 264 | 16 | 0.95 | 0.27 | 312 / 4.54 |
| `N100,000_d4` | 22,370,784 | 22,364,352 | 400,200 | 400,012 | 204 | 16 | 0.11 | 0.09 | 3,125 / 39.86 |
| `N100,000_d16` | 67,078,064 | 67,071,384 | 1,600,200 | 1,600,000 | 216 | 16 | 0.36 | 0.27 | 3,125 / 44.90 |
| `N100,000_d64` *(extrapolated)* | *~235.4 MB* | *~67.1 MB* | *6,400,200* | *1,600,000* | — | — | — | — | — |

- Theoretical vs measured: `cap_warm_trav_us` stays `Θ(d_max)` (`0.26 → 0.27 µs`, **`1.038×`** across `1,000×` growth in `N`), while unprojected bigram buckets grow `Θ(N)` (`3 → 3,125` entries, `0.05 → 44.90 µs`, **`898×`** growth). At `d=64`, capping cuts peak memory **`3.72×`** (`6.32 MB` vs `23.54 MB` measured at `N=10,000`). Rare pinned edge retained `11/11` cells.

### Suite 6 — Eight Negative Controls (`n=32`, `16` queries/seed for `NC1/NC2/NC8`)

- `NC1` (`random_edges` vs `no_topology`): `−3.231% [−9.190, +3.448]` (**PASS**, zero spurious lift).
- `NC2` (`shared_subexpr` misleading similarity): `32/32` recovered; **`−23.009% [−29.291, −19.924]`** (penalty confirms decoys mislead before fallback recovers).
- `NC3` (16 distractor nodes added): `32/32` sound.
- `NC4` (bijective depth-8 behavior absent from catalog): `32/32` abstained (`0` false claims).
- `NC5` (conflicting observations via `check_obs_consistent`): `32/32` abstained.
- `NC6` (non-bijective `x & 1` outside basis): `32/32` abstained.
- `NC7` (`verify_behavior` noncommutative swap): `32/32` distinguished.
- `NC8` (uniform i.i.d. targets): `32/32` sound; **`+9.566% [+0.415, +12.740]`** (below the `25%` guard — honest note: small `M=128` random depth-4 catalogs share bigrams slightly above zero, creating mild residual lift!).

### Suite 7 — Complete Lifecycle Economics & Obsolescence Horizon (`n=32`, `reps=3`)

| Horizon | `no_K` priced / CPU / prop | `topo_L0` priced / CPU / acq / prop / B | `conv_ngram` priced / CPU / acq / prop / B | `U(topo_L0)` | `U(conv_ngram)` | `topo_L0` vs `conv_ngram` |
|---|---:|---:|---:|---:|---:|---|
| **`persistent_related_64`** | 172.353 / 5.354 / 16,700 | 110.074 / 14.709 / 11.096 / 9,542 / 13,653 B | **22.150 / 0.951 / 0.114 / 2,119 / 4,496 B** | +61.979 | **+150.065** | **`−402.573% [−423.235, −378.474]`** |
| **`obsolete_shift_12_plus_12`** | 62.988 / 2.236 / 6,074 | 64.640 / 13.206 / 11.080 / 5,129 / 13,653 B | **39.432 / 1.315 / 0.114 / 3,813 / 4,496 B** | **−1.383** | **+23.645** | **`−64.469% [−70.124, −54.002]`** |

- Pure CPU comparison (`persistent_related_64`): `topo_L0` loses **`−1,456.386% [−1,478.571, −1,407.395]`** to `conv_ngram`. `topo_L0` beats `no_K` by `+34.886% [32.866, 38.088]` on persistent tasks, and flips negative (`U = −1.383`, `−2.481%`) when the motif turns obsolete at task 12!

---

## 3. Disclosures, Caveats & Aborted `v1` Run

1. **Aborted `v1` confirmatory run (`eadc52b`):** Crashed on seed 0 (`391119811`), Suite 1, `qi=10` (`a=t=277`) before emitting output due to repeated-bigram duplication in `_generate_sibling_queries`. Fixed in `fbfaf9f` (`by_sub2` deduplicated per program + `assert u != v`), stress-tested on `100` synthetic seeds, and re-locked on fresh untouched `quark-c98-confirmatory-v2` seeds (`fd94a5a`). Full record in [review.md](file:///Users/jay/Document%20%28Lcl%29/Coding/tiny-llm/docs/c98/review.md).
2. **Suite 4 disclosures:** `forward_only_excl` and `conv_ngram_index_excl` are identical (1-hop `idx_s2` postings). `backward_only_excl`/`bidir_topo_intersection` legitimately use observable query output `y0 = t_beh[0]` while `boltzmann_exp_R_T` is goal-blind; `sparse_local_pref_excl` and `boltzmann_exp_R_T` exclude `tidx` only when choosing the single misleading decoy.
3. **Suite 3 disclosures:** `degree_matched_random_repl` (random matched-cardinality subset + rest) is algebraically equivalent to `drop_edges_keep_exec`. `drop_strength_keep_conn` equals `drop_edges_keep_exec` in Gen B and differs in Gen C. `conventional_lib_grammar` favors reuse frequency over recency, so its Gen C deficit (`+64.99%`) reflects the chained `A → B → C` curriculum rather than a universal win over PCFGs on repeated-motif workloads.
4. **Suite 2 disclosure:** `explicit_applicability_L3`'s `(pm & rm) == rm` check is always true over the already motif-filtered bucket.
5. **Suite 5 disclosures:** `N100_d4` shows slight `tracemalloc` overhead (`9,920` vs `7,168 B`); `N100,000_d64` is linearly extrapolated (`"measured": false`).
6. **Suite 6 disclosures:** `NC3` appends 16 isolated distractor nodes (no proposal-inflation gate); `NC2` does not assert exact `3/3` decoy overlap; `NC8` exhibits mild `+9.566%` lift on `M=128` i.i.d. targets (see above).
7. **Suite 7 & general:** Suite 7 measures a static catalog (maintenance/retirement in Suite 5). Suites 3, 5, and 6 run `reps=1` (proposals/degrees deterministic; Suite 5 traversal runs `3` reps). `verified_experience` records directed edges (`directed_flag=1`).

---

## 4. Answers to the 12 Final Research Questions

1. **Does pure Level-0 topology reduce discovery cost beyond degree-matched random edges?** **Yes.** `hierarchical_comp` cuts equalized `proposals_to_first_verified` by `+46.84% [38.88, 48.87]` (`shared_subexpr` `+39.05%`) under exact degree-sequence preservation (Maslov–Sneppen).
2. **Are those gains discovery (selection) rather than execution savings on rejected candidates?** **Yes.** Every candidate is charged strictly `1.0` equalized unit; Cycle 97's `97.51%` rejected-step artifact is eliminated completely.
3. **Which Level-0 topology performed best?** **`hierarchical_comp`** (rarity-weighted bipartite parent↔fragment projection), beating `shared_subexpr` (`132.52` vs `149.74`), `shared_primitive` (`210.76`), `functional_equiv` (`243.28`), and `verified_experience` (`251.29`, cold/sparse repeated anchors).
4. **Does inherited compositional connectivity help unfamiliar targets?** **Yes.** `+93.937% [93.677, 94.188]` in Suite 2 (`15.50` vs `255.67`), tying `conv_ngram_posting` identically (`0.0%`).
5. **Can pure topology support autonomous 3-generation cumulative acquisition (`A → B → C`)?** **Yes** (`32/32` across A, B, C under cap `600`). Deleting `A`, `B`, or priority edges severely degrades discovery (`+64.8%` to `+82.3%`).
6. **Is execution consolidation cleanly separable from topology routing?** **Yes.** In Suite 3 Gen C, `drop_exec_keep_topology` leaves proposals identical (`103.0 == 103.0`) while more than doubling execution steps (`670.5` vs `309.0`, `+53.95%`).
7. **Is Level 3 explicit applicability metadata justified over Levels 0 and 2?** **No.** Once `L3` is fairly implemented as an `O(1)` dict, it cuts proposals over `L2` (`+55.31%`) yet **fails to beat `L2` on lifecycle CPU (`−0.901%`)** while using `2.85×` more bytes. `L2` (single composition-derived probe) is the sweet spot.
8. **Does bidirectional topology intersection beat unindexed search, Boltzmann scoring, and one-way search?** **Yes on proposals, mixed on CPU.** At `K=1,024`, `bidir_topo_intersection` inspects `2.29%` (`+95.75%` vs unindexed, `+93.27%` vs zero-oracle Boltzmann, `+33.71%` vs `backward_only_excl`), though per-batch build time makes it slower on CPU (`2.943` vs `1.298` / `0.487 ms`).
9. **Does Level 0 outperform equally privileged conventional baselines on total lifecycle economics?** **No (decisive negative result).** `topo_L0` loses **`−402.573%`** priced (`−1,456.386%` pure CPU) to `conv_ngram` on `persistent_related_64` and `−64.469%` on `obsolete_shift_12_plus_12`.
10. **Why did `topo_L0` lose Milestone G so badly?** Because Cycle 98 materialized an eager `O(bucket²)` capped (`d=8`) pairwise graph (`11.10 ms` build, `13.6 KB`, truncated recall) and competed it against the unprojected bipartite posting dict (`0.11 ms` build, `4.5 KB`, complete recall).
11. **Does bounded-degree LRU retirement scale to `N=100,000` dense concepts without losing rare capabilities?** **Yes.** Active degree stayed `≤ 16`, traversal scaled `1.038×` (`0.26 → 0.27 µs`) vs `898×` bucket scan growth for flat bigram postings (`0.05 → 44.90 µs`), peak memory dropped `3.72×` at `d=64`, and pinned rare edges stayed `100%` intact.
12. **What is the clearest next research direction (Cycle 99)?** **Unprojected bipartite concept↔fragment topology + amortized L2 probe routing + persistent compiled preimages.** Keep one single canonical bipartite structure (giving `conv_ngram`'s `0.11 ms` build cost AND `hierarchical_comp`'s rarity weighting AND Suite 5's `d_max`-capped rare-pinned local view), eliminate eager `O(bucket²)` pairwise projection, attach `L2` 1-probe behavior buckets directly onto composite nodes, amortize `bwd2_pre` across queries, and test **repeated-motif + shifting + out-of-distribution** workloads against equally privileged `conv_ngram` and frequency-weighted PCFG baselines!
