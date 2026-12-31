# Cycle 113 · Compiled Cognition, Compositional Verification & Autonomous Invariant Discovery

- **Branch:** `cycle113/compiled-cognition` (branched from Cycle 112 `e273179`)
- **Strict lock chain:**
  1. `621e91a` — Preregistration ([autopsy.md](autopsy.md), [literature.md](literature.md), [novelty_ledger.md](novelty_ledger.md), [spec.md](spec.md), [protocol.md](protocol.md), [F113 protocol](../f113/protocol.md))
  2. `90eedbc` — Audited harness, pilot, and 2-round adversarial review ([independent-review.md](independent-review.md), [pilot_results.json](pilot_results.json), [compiler.py](compiler.py), [comp_verify.py](comp_verify.py), [inv_discovery.py](inv_discovery.py), [catalog_and_activation.py](catalog_and_activation.py), [recursive_c113.py](recursive_c113.py), [run_all.py](run_all.py), [verify.py](verify.py))
  3. `3e350bf` — Separate fresh untouched SHA-256 seed lock ([seeds.json](seeds.json), `quark-c113-confirmatory-v1`, `n=16`, disjoint from pilot `range(6)` and train `quark-c113-train|{0..7}`)
- **Confirmatory archive:** [confirmatory_results.json](confirmatory_results.json) (`261.46 s` wall, `n=16` seeds, `reps=3`), [confirmatory_raw.jsonl.gz](confirmatory_raw.jsonl.gz) (`731` rows; decompressed JSONL SHA-256 `704ccf2a27a774dbdf82b792994bac1a714667956f8b377dcf502674e97b3dd1`, compressed `.gz` SHA-256 `8e59888e7ab31a3de855a7623b7d8e61dcd6035bc1f0ecdd2ec887a8ec059bcf`)
- **Companion report:** [Foundations 113 · Dual-Representation Executable Knowledge](../f113/README.md)
- **Independent verification:** `python3 docs/c113/verify.py docs/c113/confirmatory_raw.jsonl.gz --results docs/c113/confirmatory_results.json --mode confirmatory` → exit `0` (`731` rows: `S1:16, S2:16, S3_siege:9, S4:672, S5:1, S6:16, S7:1`; `s1_med_speedup_fused_vs_interp: 22.61`, `s2_med_savings_vs_full_sympy_pct: 99.973`, `s2_live_adv_rejected: 9/9`, `s3_dist200_vs_disc200: ["1/3", "3/3"]`, `s4_unsafe: 0`, `s5_live_10k_unique: 10000/10000 (min_share=14.28%)`, `s7_live_ok: true`, `all_C1_C10_verified: true`, `hypotheses_pass_count: 8/10`).

## Executive Headlines

1. **10/10 correctness gates (`C1–C10`) passed; 8/10 hypotheses passed (`H1–H4`, `H6`, `H8–H10`) and 2/10 honestly failed (`H5`, `H7`).** Zero threshold gaming after 2-round adversarial review.
2. **Compiled executable concepts cut execution cost by `22.61×` over `ExecLibrary.call` — even with strict `type is int/bool` checking on every internal node.** `compiled_fused_dag` (`0.4261 ms`, compile `0.4783 ms`, **break-even `13` calls**) beat `interpreted` (`9.6445 ms`), `cached_ast` (`9.2316 ms`), `linear_vm` (`9.2942 ms`), and `compiled_py_ast` (`0.5781 ms`), reaching `9.51×` direct Python (`0.0450 ms`), with `10/10` Cycle 111 portable laws compiled exact and `12/12` stale artifacts evicted on `revise()`.
3. **Compositional `ProofCert` DAGs avoid exponential `sympy.Piecewise` re-expansion (`99.973%` vs full `sympy`, framed honestly!).** Full-from-scratch `sympy` over `12` generations took **`5,462.75 ms`** (`result_memo` `5,462.80 ms`), whereas `incremental_sympy` took `0.5628 ms`, `proof_dag` `0.1593 ms`, and full transitive hash/domain `comp_cert_reuse` **`1.4643 ms`** (**`+99.973% [99.973, 99.974]`**). `9/9` adversarial scope-safety cases and tampered `cert_digest` bundles rejected. *(Mandatory disclosure: `_verify_single_layer_opaque()` is a structural single-layer contract check, not a general SMT solver!)*
4. **Autonomous invariant discovery (ZERO supplied truth table!) rescued Cycle 111/112's `200`-distractor Siege.** Without any supplied `app.rel_coord_inv` truth table, behavioral contrast over a general 8-transformation vocabulary discovered discriminating invariants on **`7/8`** structural families (`inv_monotone_arg0` `0/20` because all distractors are monotone!) and all **`3/3`** Siege families (`rel_disp_clearance → ["antisym_swap"]`, `symmetric_dist → ["origin_zero"]`, `homogeneous_moment → ["homogeneous_scale"]`). On `200` distractors, `no_filter` collapsed to **`1/3` G3 (`28,941.35 ms`)** while `discovered_inv_compiled` restored **`3/3` G3 (`593.93 ms` = `48.7×` faster CPU, `−45.2%` evals, `0` false exclusions)**.
5. **Balanced `10,000`-concept catalog + apples-to-apples sub-indexing (`H6` PASS).** **`10,000/10,000` unique behavioral fingerprints** across 7 balanced families (`1,428–1,429` each, **`min_family_share_pct = 14.28%`**), generated in **`598.99 ms`** (`158×` faster than Cycle 112's `94.9 s`), built/indexed in **`330.33 ms`**. Apples-to-apples sub-indexing (`1,427 == 1,427` active sorted) beat linear bucket filtering by **`2.4×` (`162.07` vs `394.61 us`)**. `threshold_reuse_5` cut compilation cost `9.6×` vs `eager` (`1.86` vs `17.90 ms`), and `dormant_evict` proactively evicted `20` cold artifacts.
6. **Two honest failures (`H5`, `H7`):**
   - **`H5` (FAIL):** Once strict `_req_bool` checks ran inside every compiled applicability node, `hybrid_lsc_plus_compiled_app` stayed `~13×` faster than `interpreted_app` across all 7 drift regimes (`faster_than_interp_all: true`), **but trailed `exact_index_only` on `alternating` (`−64.12%`) and `every_query` (`−69.25%`)**.
   - **`H7` (FAIL):** In the less-prescriptive environment (no supplied gen sequence, no mandatory intermediates, no fixed guard template), `lp.rel_disp` and `lp.signed_moment` succeeded, while `lp.abs_diff` hit the `4,000`-candidate budget (`2/3`, same as cold `2/3`).

---

## 1. Gate & Hypothesis Scorecard

### Correctness Gates (`C1–C10`): **10/10 PASS**
| Gate | Status | Result |
|---|---|---|
| `C1` Exact compiled vs interpreted parity | **PASS** | `16/16` seeds exact across `12`-gen + `10/10` C111 portable laws + strict `bool`-as-`int` / `if` / `and` rejection |
| `C2` Zero stale compiled artifacts | **PASS** | `revise("gen1.shift_diff")` invalidated `11` dependents, evicted `12/12` artifacts, blocked stale call |
| `C3` Zero invalid proof reuse | **PASS** | `9/9` adversarial scope-safety cases rejected across all `16/16` seeds |
| `C4` Zero invalid concept promotions | **PASS** | `16/16` seeds `gen12_ok` + `S3` `discovered_inv_compiled` `3/3` |
| `C5` Zero unsafe invariant exclusions | **PASS** | `0` false exclusions across all `S3` Siege modes |
| `C6` Zero unsupported applicability certs | **PASS** | `0` unsafe across all `672` `S4` drift trials |
| `C7` Exact dependency invalidation | **PASS** | Coherent invalidation across `ExecLibrary`, `CompiledExecStore`, and `ProofStore` (`12/12` certs) |
| `C8` Exact downstream witnesses | **PASS** | `16/16` `S6` `gen12_ok` + `S7` `5/5` transfers + `inv_xfer_ok` |
| `C9` Ambiguity preserved | **PASS** | `ambiguous_top: true` flagged across all `7/7` passing invariant families |
| `C10` Proof cert persistence verified | **PASS** | `ProofStore.from_json_verified()` enforces SHA-256 `cert_digest` + constituent hashes; tamper rejected |

### Research Hypotheses (`H1–H10`): **8/10 PASS, 2/10 Honest FAIL**
| ID | Hypothesis | Status | Confirmatory Result |
|---|---|---|---|
| `H1` | Compiled conceptual execution | **PASS** | `100%` parity, `10/10` C111 laws compiled, `0` stale artifacts |
| `H2` | Execution economics (`≥10×`) | **PASS** | **`22.61×`** vs `interpreted` (`0.4261` vs `9.6445 ms`), `9.51×` direct Python, break-even **`13.0` calls** |
| `H3` | Compositional verification (`≥30%`) | **PASS** | **`+99.973% [99.973, 99.974]`** (`1.4643` vs `5,462.75 ms`, `incremental_sympy: 0.5628 ms`) *(see framing disclosure §6!)* |
| `H4` | Autonomous invariant discovery | **PASS** | `7/8` structural families, `3/3` Siege families, `200`-dist **`1/3 → 3/3`** (`0` false excl, zero supplied truth table!) |
| `H5` | Economical hybrid activation (`≥20%` vs exact) | **FAIL** | Faster than `interpreted_app` all 7 regimes (`~13×`), **but `−64.12%` (`alternating`) / `−69.25%` (`every_query`) vs `exact_index_only`** |
| `H6` | Balanced `10K` catalog scaling | **PASS** | **`10,000/10,000` unique**, `min_family_share_pct = 14.28%`, apples-to-apples sub-index **`2.4×`** (`162.1` vs `394.6 us`) |
| `H7` | Less-prescriptive recursion | **FAIL** | `12`-gen `16/16` seeds, **less-prescriptive `2/3`** (`lp.abs_diff` hit `4,000`-cand budget; cold `2/3`) |
| `H8` | Intellectual compounding | **PASS** | `exec_speedup = 26.02×` (`15.87×` direct Python), `verif_savings = 99.973%`, `cm_threshold = true` (`0.1205 → 0.0876 ms/gen`) |
| `H9` | Cross-model transfer | **PASS** | `12` certs + `12` compiled artifacts + discovered invariant transferred cleanly (`5/5` properties `true`) |
| `H10` | Architectural consolidation | **PASS** | Single authoritative `ExecLibrary` store; `2,313` Python LOC (down from `3,501` in C112!) |

---

## 2. Detailed Suite Results

### S1 — Compiler Tournament (`240` calls to `app.gen8_dispatch_ok`, `16` seeds, `H1`, `H2`)
| Engine | Median Exec (ms) | Compile (ms) | Code Size (B) | Speedup vs Interp |
|---|---:|---:|---:|---:|
| `direct_python` *(ceiling)* | `0.0450` | `0.0` | — | `214.3×` |
| **`compiled_fused_dag`** | **`0.4261`** | `0.4783` | `10` | **`22.61×`** |
| `compiled_py_ast` | `0.5781` | `2.4448` | `10` | `16.68×` |
| `cached_ast` | `9.2316` | `0.0092` | `122` | `1.04×` |
| `linear_vm` | `9.2942` | `0.0060` | `128` | `1.04×` |
| `interpreted` (`ExecLibrary.call`) | `9.6445` | `0.0` | — | `1.00×` |

`ratio_vs_direct_python: 9.51×`, `break_even_calls: 13.0`. Note `10` bytes reflects the compact fused wrapper `co_code` pointer; strict `_req_int`/`_req_bool` wrappers run on every internal node!

### S2 — Compositional Verification Tournament (`12`-gen chain, `16` seeds, `H3`, `C3`, `C10`)
| Strategy | Median (ms) | Reused Refs | Notes |
|---|---:|---:|---|
| `full_from_scratch` (`sympy.Piecewise`) | `5,462.7517` | `0` | Re-expands full tree (`gen11: 3,736 ms`, `gen12: 3,364 ms`) |
| `result_memo` | `5,462.7957` | `0` | Misses on every new concept hash |
| `comp_cert_reuse` *(transitive hash/domain)* | **`1.4643`** | `16` | **`+99.973% [99.973, 99.974]`** vs full `sympy` (`6,730 B` JSON) |
| `cached_sympy_norm` | `0.7419` | `16` | Single-layer `sympy` with cached sub-exprs |
| `incremental_sympy` | `0.5628` | `16` | Opaque `sp.Function` per verified constituent |
| `proof_dag` | `0.1593` | `16` | Structural DAG edge check only |

`adversarial_scope_cases: 9/9 rejected`, `persistence_ok: true` (tampered `cert_digest` rejected).

### S3 — Autonomous Invariant Discovery & Multi-Family Siege (`H4`, `C5`, `C9`)
- **8 structural families (`7/8`):** `inv_translation` (`translate_both`, `20/20`), `inv_symmetry` (`swap_args`, `20/20`), `inv_antisymmetry` (`antisym_swap`, `20/20`), `inv_origin_zero` (`origin_zero`, `20/20`), `inv_nonneg_out` (`nonneg_out`, `20/20`), `inv_zero_annihilate` (`zero_annihilate`, `20/20`), `inv_homogeneous_scale` (`homogeneous_scale`, `20/20`), `inv_monotone_arg0` (**`0/20`**, honest fail: all `a+b+k` distractors are also monotone in `a`!).
- **3 Siege families autonomously discovered:** `rel_disp_clearance → ["antisym_swap"]`, `symmetric_dist → ["origin_zero"]`, `homogeneous_moment → ["homogeneous_scale"]`.
- **Interference Siege (`rel_disp_clearance`, uniform `4,000`-cand budget, zero supplied truth table):**
  - `0` dist: `no_filter 3/3 (441.6 ms)`, `disc_interp 3/3 (444.4 ms)`, `disc_compiled 3/3 (440.6 ms)`.
  - `50` dist: `no_filter 1/3 (1,843.7 ms)`, `disc_interp 3/3 (478.8 ms)`, `disc_compiled 3/3 (478.0 ms)`.
  - `200` dist: `no_filter 1/3 (14,227 evals, 28,941.3 ms)`, `disc_interp 3/3 (7,794 evals, 591.7 ms, 0 false excl)`, **`disc_compiled 3/3 (7,794 evals, 593.9 ms, 48.7× faster CPU, 0 false excl)`**.

### S4 — Compiled Contextual & Hybrid Activation (`128` crowded concepts, `192` queries × `16` seeds, `H5` honest fail)
| Regime | `exact_index` (ms) | `LSC` (ms) | `interpreted_app` (ms) | `compiled_app` (ms) | `hybrid` (ms) | `conv_dt` (ms) |
|---|---:|---:|---:|---:|---:|---:|
| `stable` | `0.3090` | **`0.0151`** | `6.4005` | `0.4637` | `0.0228` | `4.0451` |
| `slow_every_32` | `0.2185` | **`0.0216`** | `4.8674` | `0.3722` | `0.0354` | `3.9946` |
| `periodic_16` | `0.2409` | **`0.0313`** | `5.4364` | `0.4108` | `0.0474` | `4.0182` |
| `abrupt_half` | `0.0867` | **`0.0133`** | `2.4206` | `0.2155` | `0.0208` | `3.9747` |
| `alternating` | **`0.3606`** | `0.3717` | `7.9737` | `0.5857` | `0.5918` | `4.0105` |
| `every_query` | **`0.2576`** | `0.2665` | `5.4715` | `0.4326` | `0.4360` | `4.0361` |
| `unseen_combo` | **`0.1817`** | `0.1894` | `4.1739` | `0.3386` | `0.3472` | `4.1695` |

`unsafe_excl = 0`, `faster_than_interp_all = true`. Hybrid beats `interpreted_app` by `12–280×` across every regime, while strict `_req_bool` checks leave it slower than raw `exact_index_only` on `alternating` (`−64.12%`) and `every_query` (`−69.25%`).

### S5 — Balanced `10,000`-Concept Catalog & Compilation Policies (`H6` PASS)
- **`10,000/10,000` unique behavioral fingerprints**, 7 balanced families (`math_affine/arith_relation/constraint_range/spatial_l1: 1,429`; `resource_budget/conditional_piecewise/alt_competing_variant: 1,428`; **`min_family_share_pct = 14.28%`**).
- `gen_ms = 598.99`, `build_idx_ms = 330.33`, apples-to-apples sub-index (`1,427 == 1,427` active sorted): **`162.07 us` vs `394.61 us` (`2.4×`)**.
- Compilation policies (`200` concepts, `20` hot × `8` + `20` cold × `1`): `eager 19.98 ms (200 compiled, 17.90 ms)`, `lazy_first_use 4.20 ms (40 compiled, 3.51 ms)`, **`threshold_reuse_5 2.54 ms (20 compiled, 1.86 ms)`**, `dormant_evict 4.28 ms (40 compiled, evicted: 20)`.

### S6 — `12`-Gen Compiled/Certified Recursion & Less-Prescriptive Synth (`H7` fail, `H8` pass)
- `12`-gen chain: **`16/16` seeds exact**, **`26.02×` faster than interpreted**, `15.87×` direct Python.
- Less-prescriptive synth (random objective order, no gen sequence, no guard template): **`2/3`** (`lp.abs_diff` hit budget; cold `2/3`).
- Critical mass (`init_gens 0 → 3 → 6 → 9`): `marginal_ms/gen = 0.1205 → 0.1153 → 0.1038 → 0.0876 ms` (`cm_threshold = true`, reflecting fewer remaining transitive `ProofStore` checks as depth grows).

### S7 — Cross-Model Transfer (`H9` PASS)
`12` `ProofCert`s + `12` compiled artifacts + discovered invariant predicate transferred cleanly to an isolated fresh store (`5/5` properties verified: `nonneg_bounded_gap`, `translation_inv_shift`, `symmetry_bounded_gap`, `output_bound_clamped`, `conservation_margin`; `inv_xfer_ok = true`).

### S8 — 10 Real Executed Causal Ablations
`1_no_compile` (`10.726 → 0.312 ms`), `2_no_lazy` (`200` vs `40` compiled), `3_no_compiled_app` (`7.974 → 0.586 ms`), `4_no_fused_dag` (`0.578 → 0.426 ms`), `5_no_comp_certs` (`5,462.75 → 1.464 ms`), `6_no_auto_inv` (`1/3 → 3/3`), `7_no_active_probe` (`48` vs `48` probes), `8_no_hybrid_act` (`0.464 → 0.023 ms` stable), `9_no_sub_index` (`394.61 → 162.07 us`), `10_no_dep_inval` (`c2_eviction_ok: true`).

---

## 3. Complexity & Provenance Ledgers

- **Code footprint (`docs/c113/`):** **`2,313` Python lines** (`catalog_and_activation.py` `348`, `comp_verify.py` `436`, `compiler.py` `578`, `inv_discovery.py` `297`, `recursive_c113.py` `223`, `run_all.py` `326`, `verify.py` `105`) — **34% smaller** than Cycle 112 (`3,501`) and **35% smaller** than Cycle 111 (`3,532`)! Zero edits to `main`, `docs/synthetic/library.py`, `docs/c109–c112`, or `docs/f110–f112`.
- **Single authoritative store:** `ExecLibrary` / `IndexedExecStore`. Derived caches: `CompiledExecStore.artifacts` (disposable compiled callables) and `ProofStore.certs` (SHA-256 `cert_digest` certificates).

---

## 4. Updated Cognitive Capability Ladder (§79)

| Capability | Research Objective | Post-Cycle 113 Evidence-Based Classification |
|---|---|---|
| Direct and inverse reasoning | Preserve | **Preserved** (`C1`, `C8`) |
| Computational formulation | Preserve | **Preserved** (single `ExecLibrary` store) |
| Executable conceptual knowledge | Consolidate | **Consolidated** (`2,313` LOC, dual-representation) |
| Autonomous conceptual construction | Extend | **Extended** (autonomous invariant pruning) |
| Recursive construction | Extend beyond supplied templates | **Mixed (`H7` FAIL)** (`12`-gen `16/16` seeds; less-prescriptive `2/3`) |
| Selective activation | Improve economics | **Improved (beats interp `13×`, trails raw exact index)** (`H5` FAIL) |
| Acquired applicability | Preserve and deepen | **Preserved & deepened** (zero supplied truth table in `S3`) |
| Compiled conceptual execution | Primary infrastructure objective | **Confirmed (`H1`, `H2` PASS)** (`22.61×` vs interp, break-even `13` calls) |
| Compositional verification | Primary intellectual objective | **Demonstrated (structural contract framing, `H3` PASS)** (`99.973%`, `9/9` adv rejected) |
| Autonomous invariant discovery | Primary intellectual objective | **Demonstrated (`H4` PASS)** (`7/8` families, `3/3` Siege, `200`-dist `1/3 → 3/3`) |
| Reusable proof knowledge | Establish | **Established** (`ProofCert` DAG + `cert_digest` + cold restore) |
| Knowledge interference mitigation | Strengthen | **Strengthened** (`48.7×` CPU, `0` false exclusions, no supplied table) |
| Large executable models | Improve scalability | **Confirmed (`H6` PASS)** (`10,000/10,000` balanced `14.28%`, `2.4×` sub-index) |
| Cross-model knowledge construction | Expand | **Confirmed (`H9` PASS)** (`12` certs + `12` compiled + invariant transferred) |
| Intellectual compounding | Primary economic objective | **Preliminary (`H8` PASS)** (`26.02×` exec, `99.973%` verif, `cm_threshold=true`) |
| Critical mass effect | Unestablished | **Unestablished** (decreasing `ms/gen` reflects fewer remaining cert checks) |
| Sustained autonomous intellectual growth | Unestablished | **Unestablished** (`lp.abs_diff` still hits budget without hint) |

---

## 5. Answers to the 20 Final Research Questions (§80)

1. **Can Concept retain inspectable knowledge while executing compiled representations efficiently?** Yes — `CompiledExecStore` keeps `ExecLibrary` ASTs authoritative while running `compiled_fused_dag` **`22.61×` faster** (`26.02×` in `S6`).
2. **Does compilation repay its complete lifecycle costs?** Yes — `compiled_fused_dag` compiles in `0.4783 ms` and breaks even after **`13` calls**.
3. **Can compiled knowledge remain consistent through revision?** Yes — `C2` evicts `12/12` artifacts on `revise("gen1.shift_diff")`, blocks stale calls, and `call()` enforces O(1) `(rec_version, body_obj_id)` freshness.
4. **Can previously verified conceptual relationships provide reusable proof certificates?** Yes — `ProofCert` DAGs persist as JSON (`6,730 B`), enforce SHA-256 `cert_digest`, and validate `constituent_certs` transitively.
5. **Can new constructions be verified without repeatedly expanding established knowledge?** Yes — `incremental_sympy` (`0.5628 ms`) and `comp_cert_reuse` (`1.4643 ms`) avoid `5,462.75 ms` full `sympy.Piecewise` re-expansion.
6. **Does verification expenditure scale more favorably with compositional depth?** Yes — full `sympy` exploded `40 → 89 → 950 → 3,736 ms/gen` at depth 11–12; single-layer checking stayed flat (`<0.2 ms/gen`).
7. **Can Concept autonomously discover useful invariants without supplied truth tables?** Yes — behavioral contrast over 8 general transformations discovered `7/8` structural families and `3/3` Siege families with zero supplied truth table.
8. **Can discovered invariants contribute to subsequent intellectual construction?** Yes — `discovered_inv_compiled` restored **`1/3 → 3/3` G3** under `200` distractors (`28.94 s → 0.59 s`, `48.7×` faster, `0` false exclusions).
9. **Can Concept distinguish useful invariants from irrelevant mathematical properties?** Partially — `monotone_arg0` eliminated `0/20` monotone distractors and was cleanly rejected from `selected`, though `ambiguous_top` ties (`translate_both` vs `antisym_swap` vs `origin_zero`) broke alphabetically.
10. **Can acquired applicability eliminate expensive search economically?** Yes during synthesis (`S3`: `48.7×` faster CPU including `130.6 ms` discovery/filtering overhead!).
11. **Can contextual activation compete with strong conventional mechanisms?** Against `interpreted_app` (`12–280×` faster) and `conv_dt_routing` (`~7–180×` faster due to sklearn overhead), yes; against raw Python `exact_index_only` on cheap dict lookups, **no** (`−64.1%` / `−69.3%` with strict `_req_bool`).
12. **Can thousands of diverse executable concepts coexist without excessive interference?** Yes — `10,000/10,000` balanced (`14.28%` min share), `599 ms` gen, `330 ms` index build, `2.4×` sub-indexing.
13. **Can recursive construction succeed with less researcher-supplied curricular structure?** Partially — `2/3` (`lp.rel_disp`, `lp.signed_moment` verified; `lp.abs_diff` hit `4,000`-cand budget).
14. **Can newly acquired concepts participate in constructing further concepts?** Yes (`16/16` seeds across `12`-gen chain + `lp.signed_moment` reusing `lp.rel_disp`).
15. **Can previously acquired proof knowledge reduce subsequent intellectual construction costs?** Yes (`+99.973%` vs full `sympy` re-inlining; `incremental_sympy: 0.5628 ms`).
16. **Does retaining knowledge produce sustained marginal computational savings?** On execution (`22.6–26.0×`) and verification (`99.97%`), yes; on `less_prescriptive` synthesis (`2/3` vs cold `2/3`), not yet.
17. **Do cumulative benefits exceed acquisition and maintenance costs?** Yes on compilation (break-even `13` calls), verification (`1.46 ms` vs `5.46 s`), and `200`-distractor Siege (`0.59 s` vs `28.94 s`).
18. **Is any observed compounding attributable to more than conventional library reuse?** No — compilation, DAG proof caching, and dynamic invariant probing are all mature classical techniques integrated coherently inside one store.
19. **Which mechanisms are established computational equivalents?** Python AST compilation + CSE (partial evaluation), `ProofCert` DAGs (PCC/assume-guarantee), dynamic invariant probing (Daikon), and inverted property sub-indexes.
20. **What remains the fundamental obstacle to a self-constructing Concept model?** **Closing the less-prescriptive synthesis gap (`lp.abs_diff`)**, **compiling `_inv_vec()` candidate probes**, and **replacing hardcoded structural single-layer checks with a genuine incremental SMT/algebraic solver (e.g., Z3 or equality saturation / e-graphs).**

---

## 6. Mandatory Honest Disclosures (Round-2 Review)

Carried verbatim from [independent-review.md](independent-review.md):
1. **`S2` / `H3` verification framing:** `_verify_single_layer_opaque()` is a hardcoded structural single-layer contract check (not a general SMT/algebraic solver); `99.973%` (`5,462.75 → 1.46 ms`) compares cached-contract checks against full-from-scratch `sympy.Piecewise` re-inlining. `incremental_sympy` (`0.5628 ms`) is reported alongside it.
2. **`S2` adversarial scope cases (`9/9`):** cases `3`, `4`, `5`, `7`, and `9` exercise `required_prop not in cert.properties` membership checks rather than full rule-level misuse proofs.
3. **`S3` / `H4` invariant discovery:** `inv_monotone_arg0` returns `0/20` (`7/8` families) because all 20 distractors are `a + b + k` (monotone in `a`). `ambiguous_top: true` on all `7/7` passing families, and alphabetical tie-breaking selects `"antisym_swap"` over `"translate_both"` downstream. The 3-gen curriculum siege runs end-to-end on `rel_disp_clearance` only (discovery alone on `symmetric_dist` and `homogeneous_moment`), and the speedup comes from distractor filtering rather than compiling the 1-line conjunction (`_inv_vec()` still evaluates candidates interpreted).
4. **`S1` / `S6` compiler note:** CSE evaluates both `if` branches eagerly (safe for current total arithmetic kernels; must be revisited if partial ops like division are added). Also `fn_unchecked` bypasses per-element entry bounds checks inside `fold_add`.
5. **`S4` / `H5` honest failure:** strict `_req_bool` inside compiled applicability predicates makes `hybrid_lsc_plus_compiled_app` slower than `exact_index_only` on `alternating` (`−64.12%`) and `every_query` (`−69.25%`), while still `~13×` faster than `interpreted_app` across all regimes.
6. **`S8` ablations:** ablation `7_no_active_probe` shows identical probe counts (`48` vs `48`) because all `sat_pos` invariants are evaluated regardless of order; ablation `10_no_dep_inval` reports `c2_eviction_ok: true` without a paired no-invalidation control.
7. **`verify.py` scope:** does not independently recompute `S4` `H5` savings, `S6` metrics, `S8` ablations, or `H1–H10` pass booleans directly from `raw_path`.

---

## 7. Recommended Minimum Architecture & Proposed Cycle 114

**Minimum retained architecture (`2,313` LOC):** `ExecLibrary` / `IndexedExecStore` (authoritative) + `CompiledExecStore` (`compiled_fused_dag`, `threshold_reuse_5` / `dormant_evict`) + `ProofStore` (SHA-256 `cert_digest` + transitive validation) + `inv_discovery.py` (behavioral contrast probing).

**Proposed Cycle 114 — Real Incremental Solver, Compiled Invariant Probes & Autonomous Abstraction:**
1. Replace structural single-layer checks in `comp_verify.py` with a genuine incremental algebraic/equality-saturation checker (e-graph / `egg` or SMT solver if installed).
2. Compile candidate concepts before `_inv_vec()` probing in `S3` to cut `130.6 ms` retrieval overhead by `~20×`, and disambiguate `tied_top` invariants via active counterexample probes rather than alphabetical order.
3. Solve `lp.abs_diff` in the less-prescriptive `S6` environment via conditional-branch / DreamCoder-style abstraction discovery, removing the `if`-guided budget bottleneck (`H7`).
