# Cycle 109 · Factored Computational Reasoning

- **Branch:** `cycle109/factored-relational-cognition` (from `origin/astra/cycle108` `a5d6714`)
- **Production baseline (untouched):** `main` at `10ba197`
- **Strict 3-commit lock chain:** `99d186a` (preregistration) → `ac17264` (two-round audited harness, `git diff --cached --check` clean) → `b8f79a9` (separate fresh untouched `quark-c109-confirmatory-v2` 24-seed lock)
- **Confirmatory archive:** `docs/c109/confirmatory_results.json` (`58.93s`), `docs/c109/confirmatory_raw.jsonl.gz` (`20 KB`, SHA-256 `2b4655278f1a6b4e612144ee7f087bb07765b382fcd585fa0bac83f626d7d6a0`)
- **Companion report:** [Foundations 109 · Unified Relational Cognition](../f109/README.md) · [Protocol](protocol.md) · [Spec](spec.md) · [Autopsy](autopsy.md) · [Independent review](independent-review.md)
- **Portable artifacts:** [mechanics_pack.json](mechanics_pack.json) (`6` scoped laws) · [requirements_pack.json](requirements_pack.json) (`5` versioned factored requirement/decomposition/equivalence artifacts)
- **Independent verification:** `verify.py` passed `1,768` raw rows (`S1:936, S2:720, S3:9, S4:1, S5:5, S6:96, S7:1`), replayed **`560/560`** solved Suite 1 witnesses against raw physics (`oracle.py`), verified **`120/120`** `dep_derived` partitions independently, validated both portable JSON packs in isolation, and recomputed `best_general_baseline`, bootstrap CIs, `C1–C7`, and `H1–H6` with zero imports from `run_all.py`.

---

## Executive Summary

**All 7 hard correctness gates passed (`C1–C7`). Four of six hypotheses passed (`H1, H4, H5, H6`); two failed cleanly (`H2, H3`).**

1. **Factored preimages eliminate C108's grounding bottleneck.** Across the 5 common mechanics strata (`A_independent_2`, `B_shared_component`, `B_shared_resource`, `C_fully_coupled`, `D_alternatives`), `factored_deferred` ran in **`1.293 ms`** — **`92×` faster than `demand_forward` (`118.44 ms`), `206×` faster than `grounded_regression` (`266.02 ms`), and `224×` faster than `indexed_forward` (`289.70 ms`)** — closing the gap to the specialized algebraic comparator `conv_csp_ac3` (`0.902 ms`) from C108's `446–739×` down to **`1.433×`**.
2. **H1 passed dramatically.** Full serialized `Preimage` size fell **`89.918% [88.971, 90.934]`** (`760 B` vs `7,538 B`), and evaluated `pass` candidates fell **`99.588% [99.486, 99.588]`** (`4.0` vs `972.0`). On `8` parts (`531,441` Cartesian states, C103 syntax-mask formula est. `~613.6 MB`), factored preimages stayed at **`1.18–1.39 KB`**.
3. **H2 failed against `lifted_regression` (`−4.263% [−6.802, +0.082]`).** Once Round-2 pre-execution review caught and removed a GC/allocator cyclic-shift artifact (which had fabricated a phantom `+23.59%` pilot pass!), `dep_derived` (`1.293 ms`) slightly trailed `lifted_regression` (`no_decomposition`, `1.193 ms`) on 4–5 part worlds due to component-loop overhead. Both use the exact same factored propagator.
4. **H3 failed the `≥ 20%` speedup gate at `N=6`, while proving `100%` structural correctness.** `dep_derived` matched the oracle partition on **`120/120`** instances (`0` invalid), whereas `false_independent` produced **`25` invalid witnesses** (`13` on `B_shared_component`, `2` on `B_shared_resource`, **`10/24` on `C_fully_coupled`**). At `N=6` (`A_independent_3_holdout`), `dep_derived` saved `+9.049% [−16.866, +34.458]` (CI spans 0); clear separation emerges by `N=8` in Suite 3 (`0.304 ms` independent vs `1.823 ms` chain vs `6.861 ms` dense).
5. **H4, H5, and H6 passed.** `unified_relational` achieved `100%` exact parity at `1.181×` of `lifted_regression` (`1.091×` of `factored_deferred`); portable JSON templates transferred via generic `instantiate_template` to `scheduling`, `spatial_packing`, and `resource_allocation` with verified optimality and `1/1/1` deletion parity; and runtime-validated `moment_equiv_cert.v1` switched cleanly to the distinct expanded `eq_sum_weighted` propagator (`24/24` parity, `0` engine edits).

---

## 1. Correctness Gates (`C1–C7`) & Hypotheses (`H1–H6`)

| Gate / Hypothesis | Verdict | Confirmatory Result (`n=24`, `reps=3`, 5,000-draw paired bootstrap) |
|---|---|---|
| `C1` Zero invalid solutions | **PASS** | `0` invalid (`560/560` S1 witnesses replayed against raw physics) |
| `C2` Zero unsupported impossibility / budget | **PASS** | `0` mismatches, `0` budget exhaustions across S1 & S3 |
| `C3` Exact optima | **PASS** | `100%` parity across S1, S2 (`dep_derived`), S6 revisions (`96/96`), S6 `H6` (`24/24`) |
| `C4` Alternative pathways preserved | **PASS** | Optimal bypass/detour chosen whenever cheaper (`D_alternatives`: `24/24`) |
| `C5` Unknown / epistemic exactness | **PASS** | Engine `classify_epistemic_engine` matched oracle `5/5` classes (incl. `zero_arm_annihilations=1`) |
| `C6` Interference & revision safety | **PASS** | Joint contradiction detected; `stale_reused_total = 0` across `96` revisions |
| `C7` Dependency decomposition validity | **PASS** | `120/120` exact oracle partitions, `0` invalid; `false_independent` `10/24` invalid on Stratum C |
| **H1** Representational compression | **PASS** | Bytes: **`89.918% [88.971, 90.934]`**; eval candidates: **`99.588% [99.486, 99.588]`** |
| **H2** Efficiency vs best general planner | **FAIL** | vs `lifted_regression` (`no_decomposition`): **`−4.263% [−6.802, +0.082]`**; vs `conv_csp_ac3`: `1.433×` |
| **H3** Structural decomposition | **FAIL** | `120/120` partitions, `25` `false_ind` invalid, `A3` speedup **`+9.049% [−16.866, +34.458]`** |
| **H4** Architectural unification | **PASS** | `100%` parity; **`1.181×`** vs `lifted_regression`, **`1.091×`** vs `factored_deferred` |
| **H5** Portable intellectual knowledge | **PASS** | `3/3` non-mechanics models via `instantiate_template` + `1/1/1` deletion parity |
| **H6** Learning compatibility | **PASS** | `24/24` `signed_moment` ↔ `expanded_torque` parity (`0` engine edits) |

---

## 2. Suite-by-Suite Confirmatory Results

### Suite 1 — Six-Strata Tournament (GC-Isolated, Zero Pickle Inside Timers)

| Stratum (24 seeds each) | `indexed_forward` | `demand_forward` | `grounded_regression` | `lifted_regression` | `factored_deferred` | `unified_relational` | `conv_csp_ac3` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_independent_2` (4 parts, ms) | 36.78 | 19.99 | 30.95 | **0.195** | 0.202 | 0.251 | 0.059 |
| `A_independent_3_holdout` (6 parts, ms) | *(skipped >3k)* | *(skipped >3k)* | *(skipped >3k)* | **0.168** | 0.244 | 0.309 | 0.063 |
| `B_shared_component` (ms) | 92.78 | 21.49 | 86.93 | 0.352 | **0.339** | 0.412 | 0.386 |
| `B_shared_resource` (ms) | 39.83 | 21.21 | 34.39 | **0.212** | 0.229 | 0.257 | 0.220 |
| `C_fully_coupled` (ms) | 101.75 | 39.53 | 93.47 | **0.187** | 0.205 | 0.244 | 0.194 |
| `D_alternatives` (ms) | 21.53 | 14.09 | 19.19 | **0.193** | 0.196 | 0.246 | 0.160 |
| **5-Strata Median Sum (ms)** | **289.70** | **118.44** | **266.02** | **1.193** | **1.293** | **1.410** | **0.902** |

- **Deferred-binding accounting (`A_independent_2`):** `grounded_regression` evaluated `972` `pass` candidates (`1` surviving action, `7,538 B` state); `demand_forward` evaluated `342` (`33,609 B`); `factored_deferred` evaluated `4` (`2` leaves, **`760 B`** full `Preimage`); `unified_relational` took `6` thread steps (`8` eval, `2` leaves, `760 B`).
- **On `B_shared_component`**, `factored_deferred` (`0.339 ms`) even edged out specialized `conv_csp_ac3` (`0.386 ms`)!

### Suite 2 — Structural Decomposition Controls (`120` Instances, `5` Strata × `24` Seeds)

| Mode | `A_indep_2` (match / inv / ms) | `A_indep_3` (match / inv / ms) | `B_shared_comp` (match / inv / ms) | `B_shared_res` (match / inv / ms) | `C_fully_coupled` (match / inv / ms) |
|---|---|---|---|---|---|
| `no_decomposition` | 24/24 / 0 / 0.147 | 24/24 / 0 / **0.098** | 24/24 / 0 / 0.274 | 24/24 / 0 / 0.124 | 24/24 / 0 / 0.132 |
| `oracle_supplied` | 24/24 / 0 / 0.132 | 24/24 / 0 / 0.149 | 24/24 / 0 / 0.279 | 24/24 / 0 / 0.124 | 24/24 / 0 / 0.156 |
| **`dep_derived`** | 24/24 / 0 / 0.135 | 24/24 / 0 / 0.150 | 24/24 / 0 / 0.288 | 24/24 / 0 / 0.131 | 24/24 / 0 / 0.144 |
| `conv_csp_graph` | 24/24 / 0 / 0.133 | 24/24 / 0 / 0.163 | 24/24 / 0 / 0.284 | 24/24 / 0 / 0.137 | 24/24 / 0 / 0.147 |
| `false_independent` | 24/24 / 0 / 0.128 | 24/24 / 0 / 0.151 | 8/24 / **13** / 0.236 | 22/24 / **2** / 0.132 | 14/24 / **10** / 0.253 |
| `random_group` | 1/24 / **23** / 0.099 | 4/24 / **20** / 0.143 | 0/24 / **24** / 0.107 | 2/24 / **22** / 0.103 | 4/24 / **20** / 0.117 |

*(Notice `dep_derived` matched `oracle_supplied` and `conv_csp_graph` on **`120/120`** partitions with `0` invalid witnesses; `false_independent` broke **`25`** coupled cases and `random_group` broke **`109/120`**!)*

### Suite 3 — Scaling Boundary & Reconnect with Cycle 103 (`seeds[:6]`, `0` budget exhaustions)

| `N` parts / `M` asems / `|D|` | Coupling | Cartesian space | C103 mask ref (B)* | Factored `Preimage` (B) | Peak alloc (B) | Comps | Leaf bindings | CPU (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 / 1 / 3 | independent | 27 | 2,304 | 488 | 8,098 | 1 | 1 | 0.106 |
| 4 / 2 / 3 | independent | 729 | 149,760 | 720 | 12,051 | 2 | 2 | 0.162 |
| 6 / 3 / 3 | independent | 19,683 | 9,586,944 | 951 | 15,472 | 3 | 3 | 0.231 |
| 8 / 4 / 3 | independent | 531,441 | 613,566,720 | **1,182** | 19,933 | **4** | 4 | **0.304** |
| 6 / 3 / 5 | independent | 421,875 | 9,586,944 | 993 | 19,548 | 3 | 3 | 0.331 |
| 6 / 3 / 3 | chain | 19,683 | 9,586,944 | 977 | 18,664 | 1 | 1 | 0.950 |
| 6 / 3 / 3 | dense | 19,683 | 9,586,944 | 1,110 | 22,436 | 1 | 1 | 0.643 |
| 8 / 4 / 3 | chain | 531,441 | 613,566,720 | 1,221 | 26,044 | 1 | 1 | **1.823** |
| 8 / 4 / 3 | dense | 531,441 | 613,566,720 | 1,394 | 34,399 | 1 | 1 | **6.861** |

*(\*Theoretical C103 syntax-mask formula `D² · Σ_{k=1..N} 8^k / 8` bytes for comparison — not executed C103 `Masks`.)* **Clear boundary:** representation stays linear (`O(|V| + |C|)`, `~0.5–1.4 KB`), while dense coupling drives search CPU **`22.6×`** higher (`6.861 ms` vs `0.304 ms` at `N=8`).

### Suite 4 — Multi-Directional `a + b = c` & Noninvertible Relations

- Same `eq_add` instance resolved `{2, 3} → c=[5]`, `{a, 3, c=5} → a=[2]`, `{2, b, c=5} → b=[3]`, and `{c=4} → a,b=[0..4]` with `residual_active=1`.
- Noninvertible checks passed: `x²=4 → [-2, 2]`, `|x−1|≤2 → [-1..3]`, `2x+3y=12 → x=[0..6], y=[0..4]` (retained), `p∧q=0 →` preserves multi-value (and `p=1, r=0 → q=[0]`), `p∧q=1 → [1],[1]`, `box_intersect → [1,2,3]`, `lossy_reset → x=[0..4], y=[0]`, signed `−2x ≤ −6 → [3,4,5]`.

### Suite 5 — Unknown Information, Zero-Arm Annihilation & Interference (`C5, C6`)

- All 5 completion-set fixtures matched engine vs independent oracle: `zero_arm_robust` (`zero_arm_irrelevant`, `zero_arm_annihilations=1`), `nonzero_arm_no_common_plan` (`conditional_only`), `impossible_all_completions` (`impossible_all_completions`), `contingent_mixed` (`contingent_mixed`), `robust_via_bypass` (`robust_valid`, *via non-mechanical bypass route*).
- Joint interference (`x−y=1` and `x−y=−1` over `{0,1}`): each satisfiable individually, jointly `None` (contradiction).

### Suite 6 — Revisions, Invalidation, Equivalence (`H6`) & Suspend/Resume

- Across `96` edits on `A_independent_2` (`16` each: `force` 4 changed, `position` 6, `track_drop` 4, `clearance` 3, `membership` 11, `law` 0): `stale_reused_total = 0`, `96/96` matched exact oracle. `dep_invalidation` reused `45` unchanged component solutions (`128` rebuilt). Median CPU: `full_rebuild = 0.143 ms`, `local_invalidation = 0.132 ms`, `dep_invalidation = 0.132 ms`, `selective_revalidation = 0.134 ms` *(zero oracle peek)*.
- `H6` (`moment_equiv_cert.v1` runtime-validated): **`24/24`** exact parity — centered `signed_moment` (`0.139 ms`) slightly beat expanded `eq_sum_weighted` (`0.150 ms`).
- `RelationalThread` suspend/resume (`advance(2)` + `pickle`): **`24/24`** parity (`21/24` genuinely suspended mid-search).

### Suite 7 — Portable Cross-Domain Transfer (`H5`)

Isolated `requirements_pack.json` validation + data-driven `instantiate_template` verified **3 non-mechanics models** with brute-force optimal parity and `1/1/1` deletion parity (`scheduling` via `additive_budget.v1`, `spatial_packing` via `symmetric_bound.v1`, `resource_allocation` via `linear_balance.v1` with `origin=2`). Library load cost: **`7.73 ms`** (shared once across queries).

---

## 3. Complexity & Marginal Intellectual Development Ledgers

| Layer | Cycle 109 Addition | Reused Untouched |
|---|---|---|
| Portable scalar laws | `6` records (`mechanics_pack.json`, checked via `Library`) | `docs/synthetic/library.py`, `f107/mechanics.json`, `c107/dynamic.json`, `c108/mechanics.json` |
| Portable requirement artifacts | `5` versioned JSON templates (`requirements_pack.json`) | `c108/requirement.json` preserved |
| Host engine code | `factored.py` (bounds/AC-3-style propagator + `instantiate_template` + `classify_epistemic_engine`), `decompose.py` (bipartite CC / Union-Find), `unified.py` (Foundations 109 `RelationalMap`/`RelationalThread`) | `f105/planner.py` (`Search`), `c107/engine.py` (`Binder`/`Dynamic`), `c108/regression.py` (`Investigation`), `c108/model.py` |
| New relation / constraint types | `1` core `Constraint` AST (`12` generic ops, zero mechanics-specific host ops) | Standard integer arithmetic |
| Marginal new-domain cost (`H5`) | Data-only role binding dicts (`0` engine edits for scheduling, spatial packing, resource allocation, or `expanded_torque`!) | Same `propagate` / `solve_component_deferred` |
| Dedicated solver credit | **Explicit:** `factored.py` implements established CSP bounds propagation + MRV branch-and-bound + connected-component decomposition (NOT claimed as a novel algorithm). | — |

---

## 4. Updated Cognitive Capability Ladder

| Capability | Post-Cycle 109 Status |
|---|---|
| Direct deduction / Constructive / Cross-domain / Dynamic relational | **Demonstrated** (preserved; `560/560` witnesses replayed) |
| Inverse reasoning | **Upgraded:** multi-value noninvertible & factored preimages without full enumeration |
| Intermediate objective formation & resolution | **Upgraded:** unresolved sub-clauses inside factored `Preimage` / `RelationalMap` (`H1` pass) |
| Intermediate objective reuse | **Upgraded:** `3` non-mechanics JSON template transfers (`H5` pass) + per-component invalidation reuse (`45` hits) |
| Symbolic constraint reasoning | **Demonstrated (finite integer fragment):** `92–224×` faster than grounded planners, `1.43×` of specialized CSP |
| Structural decomposition | **Correctness demonstrated (`120/120` exact)**; CPU advantage at `N ≥ 8` (`H3` failed at `N=6`) |
| Unified relational cognition | **Preliminary pass (`H4`):** single map + resumable thread within `1.181×` of best general baseline (`1.091×` of factored) |
| Cognitive abstraction | **Preliminary:** centered vs expanded equivalence certified (`H6` pass) |
| Autonomous acquisition / Recursive compounding | **Deferred / Unproven** |

---

## 5. Answers to the 17 Final Research Questions

1. **Can Concept represent computational possibilities without enumerating them?** Yes (`O(|V| + |C|)`, `760 B` vs `7,538 B` on `A_independent_2`, `1.18–1.39 KB` vs `531,441` states at `N=8`).
2. **Can it derive useful factored preimages from existing knowledge?** Yes (`world_to_preimage` + `instantiate_template` cut evaluated candidates `99.588%`).
3. **Can it combine requirements originating from different domains?** Yes (mechanics balance + spatial clearance + shared resource + deadline + scheduling/packing templates share one `Constraint` AST).
4. **Can it defer concrete binding without merely postponing exhaustive search?** Yes on sparse/independent worlds (`4` leaf bindings out of `531,441` at `N=8`, `0.304 ms`); **no** universal escape on dense coupled worlds (`6.861 ms`, `22.6×` slower at `N=8`).
5. **Can dependency relationships reveal independent subproblems?** Yes (`120/120` exact oracle partitions, `0` invalid).
6. **Can it correctly reason about coupled components?** Yes (`24/24` on `B_shared_component`, `B_shared_resource`, and `C_fully_coupled`, where `false_independent` failed `25` times).
7. **Can it preserve alternative reasoning pathways compactly?** Yes (`D_alternatives` `24/24` exact optima via `alts` route list without Cartesian expansion).
8. **Can it recognize when unknown information is irrelevant?** Yes (`zero_arm_robust` triggered `zero_arm_annihilations=1` and classified `zero_arm_irrelevant` without oracle access).
9. **Can it construct robust solutions under bounded uncertainty?** Yes within finite completion sets (`5/5` classes matched oracle; `robust_via_bypass` succeeded via non-mechanical bypass route).
10. **Can forward and backward computation share one relational mechanism?** Yes (`RelationalThread` + `eq_add` / `propagate`, `H4` `1.181×` of best general baseline, `100%` parity — see [Foundations 109](../f109/README.md)).
11. **Can maps be represented as evolving compositions of ordinary conceptual knowledge?** Yes (`RelationalMap` holds domains, constraints, alternatives, provenance, and unresolved sub-clauses without a separate domain controller).
12. **Can reusable constraint structures transfer across synthetic models?** Yes (`3/3` non-mechanics models via JSON templates + deletion parity `1/1/1`).
13. **Does the resulting architecture reduce complete computational expenditure?** **`92–224×` vs grounded C105/C107/C108 planners**, **`−4.263%` vs `lifted_regression`** (`H2` fail), and **`1.433×` slower than specialized `conv_csp_ac3`**.
14. **Which capabilities are explained by established constraint-solving techniques?** **Nearly all** of the core computational gains: integer interval/bounds propagation, MRV branch-and-bound, connected-component decomposition (`Union-Find`), and exact zero-arm algebra are classical CSP techniques!
15. **How much additional cognitive machinery was required?** One `Constraint` AST + bounds propagator (`factored.py`), bipartite CC (`decompose.py`), and optional LIFO `RelationalThread` (`unified.py`), reusing C105/C107/C108 untouched.
16. **How much portable knowledge was preserved?** `6` scoped executable laws (`mechanics_pack.json`) + `5` versioned factored requirement/decomposition/equivalence templates (`requirements_pack.json`), all prior packs untouched.
17. **What remains the fundamental obstacle to scalable cognition?** Dense coupled constraint search (still exponential worst case), hand-authored role mappings / template libraries (autonomous discovery deferred), and narrowing the `1.43×` gap against domain-specialized solvers while testing non-unit temporal/continuous/partially observable physics.

---

## 6. Disclosures, Negative Findings & Next Protocol

- **Negative results:** `H2` failed (`−4.263%` vs `lifted_regression` after removing Round-2's GC-order artifact); `H3` failed the `≥ 20%` speedup bar at `N=6`; `conv_csp_ac3` still beats `factored_deferred` (`0.902` vs `1.293 ms`); dense coupling degrades runtime `22.6×` at `N=8`; `eq_sum_weighted` is slightly slower than centered `signed_moment`.
- **Disclosures:** See [independent-review.md](independent-review.md) §3 (`classify_epistemic_engine` tie ordering, `dep_invalidation` omitting `limit`, binary `bool_and`, theoretical C103 formula, `A_independent_2` revision scope, `A_independent_3_holdout` heavy-arm skip, `lifted_regression` sharing `no_decomposition`).
- **Minimum recommended architecture:** `Library` + `Constraint`/`Preimage` + `propagate` + `bipartite_components` + `solve_component_deferred` (retaining `f105/planner.py` only for general non-factored transition planning).
- **Next protocol (Cycle 110):** Scale Suite 3 to `N ∈ {10, 12, 16}` with genuine variable elimination / treewidth-aware decomposition, add autonomous role/equivalence candidate discovery against a strong CSP/SMT baseline (`z3`/OR-tools if permitted, otherwise textbook DPLL/CDCL + tree decomposition), and test continuous/multi-step temporal interference where actions cannot be reduced to edit-cost placement.
