# Cycle 110 — Preregistered Experimental Protocol

**Campaign:** Synthetic Cognition — Autonomous Model Formulation & Adaptive Algorithmic Cognition
**Baseline:** `cycle109/factored-relational-cognition` (`80abe4a`)
**Seed lock protocol:** Separate pre-execution lock commit for audited code, then separate fresh SHA-256 seed draw (`quark-c110-confirmatory-v1:{i}`, `i=0..15` for heavy suites and `i=0..23` for core suites; pilot uses `range(6)` disjointly — never recycled!). Training set for empirical selectors (`conv_feature_selector`, `concept_conductivity`) uses strictly disjoint `quark-c110-train:{i}` seeds!

## 1. Hard Correctness Gates (`C1–C7`, ALL must pass)

| Gate | Requirement |
|---|---|
| `C1` | Zero invalid verified witnesses across all suites (independently replayed against raw physics/circuit/transition semantics). |
| `C2` | Zero unsafe lowering certifications across all negative-control transition systems (100% rejection). |
| `C3` | Zero unsupported impossibility claims across all decidable/oracle-verified instances. |
| `C4` | Zero invalid equivalence certifications across all unsound-generalization traps (`div_by_zero`, `noninvertible_sq`, `int_div_rounding`, `noncommuting`, `domain_violation`, `feas_vs_opt`). |
| `C5` | Exact agreement with independently verified settled optima on all small/exact instances and feasible-optimal agreement with independent HiGHS reference on larger linear instances. |
| `C6` | Zero conflation of `unknown_obs` with `decision_var` across all epistemic formulation instances. |
| `C7` | Legitimate alternative pathways (`routes`) preserved whenever optimal or required. |

## 2. Independent Research Hypotheses (`H1–H8`)

| ID | Hypothesis | Quantitative Acceptance Threshold (Locked Pre-Execution) |
|---|---|---|
| **H1** | Autonomous Formulation | `≥ 90%` verified semantically exact formulations on held-out primary formulation panel (incl. renamed symbols, distractors, unfamiliar counts, multi-law compositions), measured end-to-end vs human-formulated oracle model via the **same** backend! |
| **H2** | Autonomous Role Binding | `100%` exact classification across adversarial binding panel (renamed, reordered, unit mismatch, reversed edge direction, missing role, ambiguous duplicate, distractor properties), AND strictly beats a `name_matching` baseline on relabeled instances (`≥ +50 pp` gap). |
| **H3** | Verified Lowering & Hybrid | `100%` rejection of all unsafe sequential negative controls (`≥ 8` distinct interference mechanisms), `100%` certification of safe commuting additive controls, and exact hybrid split on `≥ 1` coupled factored+sequential transport/logistics world (`0` lost valid plans). |
| **H4** | Autonomous Equivalence Derivation | Derives & symbolically verifies `≥ 4` nontrivial algebraic equivalences (including `sum F*(x-p) == sum F*x - p*sum F`, linear regrouping, Ohm/power substitution `I*(I*R) == I^2*R`, cost factoring) strictly from elementary rewrite rules (zero pre-authored `moment_equiv_cert.v1`), rejects `100%` (`6/6`) invalid-generalization traps, and runtime-uses at least one derived cert downstream with exact solution parity. |
| **H5** | Algorithmic Cognition | Concept applicability selector achieves `≥ 95%` eligibility precision & `100%` soundness (`0` ineligible dispatches!) across all structural families in the 7-arm Tournament using only derived `structural_features` (no domain labels!). |
| **H6** | Procedure Composition & Adaptation | Executes verified multi-procedure pipelines (e.g., `symbolic_rewrite → factored_prop → decomp → {dp_chain | var_elim | highs_milp | deferred_mrv} → verify`) AND online switching (propagation-stall / lowering-rejection → fallback preserving partial results under **one shared budget** with switching charged) AND hybrid factored→sequential composition, matching exact optima with `0` budget violations. |
| **H7** | Cross-Model Portability & New Domain | Held-out **DC Electrical Circuits (`circuits`)** synthetic domain (Kirchhoff KCL/KVL + Ohm `V=I*R` + power budget + switch/unknown fault) formulated & solved with **zero edits** to core formulation/binding/lowering/selection engine (purely data in `domains_pack.json` + shared `laws_pack.json` & `algorithms_pack.json`), with verified deletion controls proving imported knowledge causally drives success. |
| **H8** | Adaptive Selection & Larger-Scale Economics | On the larger structural panel (`N ∈ {8, 12, 16, 24, 32}`, matched `decomp` vs `no_decomp` controls across `independent`, `chain`, `tree`, `ladder_tw2`, `sparse_cycle`, `dense_coupled`, `bilinear`), test whether: (a) adaptive `concept_conductivity` beats `fixed_best_general` with `≥ 20%` median CPU reduction and positive 95% bootstrap CI lower bound (honestly allowing FAIL!), AND (b) matched `decomp` beats `no_decomp` on separable `N ≥ 12` topologies with positive 95% CI lower bound! |

*(Formulation hypotheses H1–H7 remain scientifically meaningful even if H8's economic superiority gate fails or ties conventional feature selection / HiGHS.)*

## 3. Experimental Suites

- **Suite 1 — Formulation & Variable-ID Panel (`H1`, `C6`):** Raw `FactWorld`s across mechanics (independent, shared component, shared resource, coupled, alternatives, unknown force), scheduling, spatial packing, resource allocation, and **opaque-renamed + distractor-injected** variants (`0`, `10`, `30` distractor properties/entities!). Arms: `A` human oracle model, `B` conventional domain compiler, `C` conventional general relational formulation (unindexed scan baseline), `D` Concept autonomous formulation (indexed), `E` Concept w/o variable-ID ablation, `F` Concept w/ supplied role mappings, `G` Concept w/ supplied lowering. **Same-backend isolation:** run formulated models through the exact same `shared_csp` AND (when linear) `highs_milp`!
- **Suite 2 — Adversarial Role Binding (`H2`):** 10 challenge classes × `n=16` seeds: standard, renamed symbols (seeded bijection), reordered records, unfamiliar count (`N=2..12`), distractor properties, wrong unit, reversed edge direction, missing required role, ambiguous dual candidate, wrong variable kind (`unknown_obs` posed as `decision_var`). Compare Concept relational binder vs `name_matching` baseline vs `unit_blind` ablation.
- **Suite 3 — Verified Lowering, Interference & Hybrid (`H3`, `C2`, `C7`):** Safe commuting additive controls (exhaustive check small + symbolic sufficient-condition check large `N=16, 32`) vs **9 distinct unsafe negative controls**:
  1. Noncommuting writes (order-dependent position/state overwrite)
  2. Destructive interference (action A invalidates B's precondition)
  3. Resource consumption + replenishment
  4. Temporary intermediate configuration required
  5. Irreversible action (one-way lock)
  6. Intermediate safety invariant hazard
  7. Time-expiring action availability
  8. State-dependent transition cost
  9. Route preparation affecting another route
  Plus **1 insufficient-evidence** opaque-effect transition (must return `insufficient_evidence`, NOT `verified_factored`!), plus **1 hybrid world** (factored mechanical config determines route eligibility for sequential transport/prep/replenish solved by pinned `f105/planner.py`!).
- **Suite 4 — Autonomous Equivalence Derivation (`H4`, `C4`):** Derive & verify 5 nontrivial equivalences from elementary rewrite rules (`rewrite_pack.json`) — NO `moment_equiv_cert.v1` supplied:
  1. `sum F*(x - p) == sum F*x - p*sum F` (centered moment ↔ expanded torque)
  2. `a*(b + c) + a*d == a*(b + c + d)` (cost factoring)
  3. `V == I*R` & `P == I*V` → `P == I^2*R` (Ohm/power substitution)
  4. `sum(I_in) - sum(I_out) == 0` ↔ `sum(I_in) == sum(I_out)` (conservation rearrangement)
  5. `(x + y) - y == x` (additive cancellation)
  Plus **6 invalid-generalization traps** (must ALL reject!): `zero_factor_cancel`, `noninvertible_sq_root`, `int_floor_div_roundtrip`, `noncommuting_swap`, `domain_sign_flip`, `feas_not_opt_cost_drop`. Compare against `sympy.simplify`/`expand` and test runtime cert reuse on `n=16` mechanics instances.
- **Suite 5 — Larger-Scale Structural Topology & Matched Decomposition (`H8`):** `N ∈ {8, 12, 16, 24, 32}` across `independent`, `chain`, `tree`, `bounded_tw_ladder`, `sparse_cycle`, `dense_coupled`, `shared_resource`, `bilinear_nonlin`. Run **matched** `decomp` vs `no_decomp` controls on identical worlds, plus `highs_milp` (linear), `dp_chain` (chains), `var_elim` (bounded treewidth), `deferred_mrv`, and `indexed_binding`. Record peak memory in a separate `tracemalloc` pass (zero timing contamination!).
- **Suite 6 — 7-Arm Adaptive Selection Tournament (`H5`, `H8`):** Mixed structural panel (held-out from disjoint `quark-c110-train:*` training seeds!) across 7 arms: `fixed_best_general`, `researcher_domain_dispatch`, `conv_feature_selector` (trained decision tree/ridge-like feature rule on training split), `conv_portfolio` (time-sliced eligible portfolio), `concept_applicability`, `concept_conductivity` (sparse empirical relational preference weights on training split — strictly filtered by verified eligibility!), `offline_oracle` (ceiling only). Also test **online adaptation** (propagation stall / lowering rejection → fallback sharing partial domains, single budget, switching cost billed!) and **multi-procedure composition** (`H6`)!
- **Suite 7 — New Synthetic Domain: DC Electrical Circuits (`H7`):** Held-out domain loaded purely from `domains_pack.json` + shared `laws_pack.json` + `algorithms_pack.json` (zero engine edits!). Covers linear KCL/KVL + fixed-R Ohm (MILP/DP eligible!), bilinear variable-R Ohm (`V = I*R` — MUST reject MILP and route to propagation+MRV / var-elim!), unknown fault current (`unknown_obs` epistemic check!), plus **deletion controls** stripping KCL/Ohm/rewrite rules. Also tests cross-model transfer ledger across math, spatial, mechanics, temporal, resource allocation, and circuits.
- **Suite 8 — Causal Ablations (11 independent removals) & Complete Lifecycle Accounting:** Remove one at a time: (1) variable ID, (2) role binding, (3) indexed relevance retrieval, (4) lowering verification, (5) equivalence derivation, (6) applicability rules, (7) adaptive selection, (8) procedure composition, (9) partial-result reuse, (10) dependency decomposition, (11) portable knowledge pack. Also measure full lifecycle breakdown (load, retrieve, var-ID, bind, formulate, lower, equiv, select, execute, reconstruct, verify, persistence/cold-restore via `pickle` outside hot timers).

## 4. Methodological Safeguards (Preserved from C109 Review)

1. **GC & allocator isolation:** Separate heavy/C++ arms (`highs_milp`, `sympy`, `f105_search`, `indexed_unfiltered`) from sub-millisecond Python arms into separate timing blocks; randomize arm order independently per seed and per rep; run `gc.collect()` outside timed spans (`gc.disable()` only during tight sub-ms single-call spans? Even better: `gc.collect()` before each arm call + randomized permutation + report median of `reps=3` per seed and 10,000-resample bootstrap 95% CI across seeds!).
2. **Zero `pickle` / `tracemalloc` inside timed regions.**
3. **Complete lifecycle timing reported alongside solver-only timing** (never claiming solver-only as total cognitive cost!).
4. **No budget-exhaustion silent downgrades:** timeouts/budget hits reported explicitly as `"budget"` and counted against correctness/completeness.
5. **Independent `verify.py`:** parses `confirmatory_raw.jsonl.gz` from scratch, re-executes witness checks against raw world specs (zero trust in engine summary flags!), recomputes all `C1–C7` and `H1–H8` verdicts and bootstrap CIs.
