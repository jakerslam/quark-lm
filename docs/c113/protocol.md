# Cycle 113 — Preregistered Experimental Protocol

**Campaign:** Compiled Cognition, Compositional Verification & Autonomous Invariant Discovery
**Baseline:** `cycle112/acquired-applicability` (`e273179`)
**Lock discipline:** Preregistration → modular harness + pilot (`range(6)`) + adversarial pre-lock review → audited lock commit → separate fresh untouched SHA-256 seed lock (`quark-c113-confirmatory-v1|{i}`, `i=0..15`, disjoint from pilot `range(6)` and train `quark-c113-train|{0..7}`) → unmodified confirmatory run → read-only `verify.py` → archive + SHA-256 hashes.

## 1. Hard Correctness Gates (`C1–C10`, ALL must pass)
| Gate | Requirement |
|---|---|
| `C1` | Exact compiled vs interpreted parity across all supported Cycle 111/112 ASTs & adversarial edge cases (strict `int`/`bool`, negative/zero, `if`, `fold_add`, scope errors). |
| `C2` | Zero stale compiled artifacts after constituent/equivalent/incompatible `revise()` or `delete()`. |
| `C3` | Zero invalid authoritative proof reuse (all 8 adversarial scope-violation cases rejected!). |
| `C4` | Zero invalid concept promotions (`scope_complete=True` required for authoritative constructed/app records). |
| `C5` | Zero unsafe invariant-based exclusions across all interference Siege families (`equiv.*` & valid foundations preserved!). |
| `C6` | Zero unsupported applicability certifications. |
| `C7` | Exact dependency invalidation across concepts, compiled artifacts, AND proof certificates. |
| `C8` | Exact downstream witness / oracle verification on all solved tasks. |
| `C9` | Preservation of unresolved / ambiguous possibilities (multiple consistent invariants preserved!). |
| `C10` | Exact proof certificate JSON persistence & cold-restore validation (rejecting tampered certificates!). |

## 2. Independent Research Hypotheses (`H1–H10`, honest FAILs allowed!)
| ID | Hypothesis | Quantitative Gate (Locked Pre-Execution) |
|---|---|---|
| **H1** | Compiled conceptual execution | `100%` of supported C111/C112 ASTs compile safely via whitelisted compiler with `100%` exact interpreted parity and `0` stale artifacts on revision. |
| **H2** | Execution economics | `≥10×` warm execution speedup over `ExecLibrary.call` interpreter on representative composite workload (`app.gen8_dispatch_ok`), AND reports exact ratio vs directly compiled Python ceiling + compile break-even `K*`! |
| **H3** | Compositional verification | Compositional `ProofCert` DAG reuse achieves **`≥30%` complete verification savings** (positive 95% bootstrap CI lower bound) vs full-from-scratch `sympy` verification on deeper 8/12-gen matched histories, with `0` invalid proof reuses (`C3`). |
| **H4** | Autonomous invariant discovery | Without supplied truth tables, discovers verified discriminating invariants across `≥3/3` independent construction families (and `≥6/8` general invariant families), **restoring `3/3` Gen-3 success under 200 distractors** with `0` false exclusions! |
| **H5** | Economical contextual activation | Compiled applicability + hybrid activation (`LSC + compiled app`) beats `interpreted_app` substantially AND achieves **`≥20%` full-lifecycle savings** vs exact scan on crowded/alternating/every-query workloads while letting LSC win `stable`/`abrupt_half` (economic gate $C_{\text{sel}} < C_{\text{avoid}}$ explicitly tested!). |
| **H6** | Executable catalog scalability | Balanced catalog of **`10,000/10,000` behaviorally distinct executable concepts** across 7 families with **`min_family_share_pct ≥ 10.0%`**, plus sub-linear within-scope property/range sub-indexing beating linear bucket scan! |
| **H7** | Recursive construction (less prescriptive) | Succeeds on C112's `3/5/8`-gen + **`12`-gen** histories AND on a **less-prescriptive** bottom-up construction environment (no supplied gen sequence, no mandatory intermediates, no fixed guard template!). |
| **H8** | Intellectual compounding | Evaluates **execution reuse**, **construction reuse**, **verification reuse**, and **full-history compounding** separately using fair matched comparisons (exec-only vs compiled Python; construction vs equal synth; verification vs full `sympy`; full-lifecycle), honestly allowing FAIL vs direct compiled Python ceiling! |
| **H9** | Cross-model knowledge transfer | Compiled concepts, discovered invariants, AND `ProofCert` DAG certificates export/import cleanly into an isolated fresh store and verify cross-domain (`nonneg`, `conservation`, `translation_inv`, `monotonic`, `separable`) with `0` engine edits. |
| **H10** | Architectural consolidation | Consolidates C111/C112/C113 inside **one** authoritative `ExecLibrary` store (derived compiled cache + derived proof certs, zero second authoritative engine!) and keeps minimal net LOC reported transparently. |

## 3. Experimental Suites (`S1–S8`)
- **S1 — Compiler Tournament & Lifecycle Economics (`H1`, `H2`, `C1`, `C2`):** 5 execution engines (`interpreted`, `cached_ast`, `linear_vm`, `compiled_py_ast`, `compiled_fused_dag`) + direct Python ceiling on `app.gen8_dispatch_ok`, C111 laws (`mech_equilibrium`, `spatial_clearance`, `ohm_law`, `kcl_balance`, `additive_budget`), edge/error cases, revision/invalidation/recompilation, AND 4 demand-driven policies (`eager`, `lazy_first_use`, `threshold_reuse_5`, `dormant_evict`).
- **S2 — Compositional Verification Tournament & Scope-Safety (`H3`, `C3`, `C7`, `C10`):** 6-arm tournament (`full_from_scratch`, `result_memo`, `cached_sympy_norm`, `incremental_sympy`, `proof_dag`, `comp_cert_reuse`) across 8-gen & **12-gen** histories, JSON persistence/cold-restore + tampered-cert rejection, AND **9 adversarial scope-safety cases** (changed constituent, narrowed domain, div-by-zero, noncommuting swap, invalid unit, wrong var substitution, stronger conclusion, broken assumption, feas-not-opt).
- **S3 — Autonomous Invariant Discovery & Multi-Family Interference Siege (`H4`, `C5`, `C6`, `C9`):** General 8-transformation vocabulary (`translate_both`, `swap_args`, `scale_both`, `negate_args`, `shift_arg0`, `origin_zero`, `monotone_arg0`, `zero_annihilate`) tested across **8 structural invariant families** with **no supplied truth table**, active discriminating probing vs random probing, ambiguity preservation, AND repeating the **interference Siege (`0/50/200` distractors)** across **3 independent families** (`rel_disp_clearance`, `symmetric_dist`, `homogeneous_moment`) comparing `no_filter`, `supplied_inv`, `discovered_inv_interp`, `discovered_inv_compiled`!
- **S4 — Compiled Contextual & Hybrid Activation + 7-Regime Drift (`H5`, `C5`, `C6`):** Compares `exact_index_only`, `last_success_cache`, `interpreted_app`, `compiled_app`, `hybrid_lsc_plus_compiled_app`, `conv_dt_routing` across `128` crowded concepts, all `7` drift regimes (`stable`, `slow_every_32`, `periodic_16`, `abrupt_half`, `alternating`, `every_query`, `unseen_combo`), plus economic gate $C_{\text{selection}} < C_{\text{avoided}}$!
- **S5 — Balanced `10,000`-Concept Catalog & Sub-Indexing + Compilation Policy (`H6`):** Balanced 7-family `10,000/10,000` unique executable ASTs (`min_family_share_pct ≥ 10%`), property/range sub-indexing vs linear bucket scan, and `eager` vs `lazy` vs `threshold` vs `dormant_evict` compilation policies!
- **S6 — Recursive Construction (`3/5/8/12`-gen), Less-Prescriptive Environment & Fair Compounding (`H7`, `H8`, `C4`, `C8`):** Full 4-way decomposition (execution reuse, construction reuse, verification reuse, full-history compounding) + less-prescriptive objective-driven bottom-up synthesis + Critical Mass sweep!
- **S7 — Cross-Model Transfer of Concepts, Invariants & `ProofCert`s (`H9`, `C8`, `C10`):** Isolated export/import + cross-domain proof property transfer (`nonneg`, `conservation`, `translation_inv`, `monotonic`, `separable`) + constructed-vs-supplied parity!
- **S8 — Foundations 113 & 10 Real Causal Ablations (`H10`):** Direct vs dual-representation consolidation check + 10 independent executed ablations (`no_compile`, `no_lazy`, `no_compiled_app`, `no_fused_dag`, `no_comp_certs`, `no_auto_inv`, `no_active_probe`, `no_hybrid_act`, `no_sub_index`, `no_dep_inval`).
