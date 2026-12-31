# Cycle 109 — Preregistered Experimental Protocol
## Factored Computational Reasoning

- **Status:** PREREGISTERED (locked prior to confirmatory seed draw; source lock and seed lock committed separately!)
- **Branch:** `cycle109/factored-relational-cognition` (from `origin/astra/cycle108` at `a5d6714`)
- **Production baseline (untouched):** `main` at `10ba197`

## 1. Hypotheses (H1–H6, Evaluated Independently)

| ID | Hypothesis | Quantitative Confirmatory Criterion (`n=24` seeds/stratum, 5,000-draw paired bootstrap, seed `109005`) |
|---|---|---|
| **H1** | Representational compression | On multi-assembly `split` (`4` parts) and `scaling` (`≥ 6` parts), `factored_deferred` reduces **both** materialized `pass` bindings **and** serialized preimage state bytes by **`≥ 50%`** (95% CI lo > 0) vs `grounded_regression` (and we measure memory growth vs C103's `n^d` syntax masks!). |
| **H2** | Cognitive efficiency | Against the strongest equally equipped **general-purpose planner** (`indexed_forward`, `demand_forward`, `grounded_regression`, `lifted_regression` — excluding specialized `conv_csp_ac3`, reported separately!), `factored_deferred` achieves **`≥ 20%` lower complete CPU expenditure** (95% CI lo > 0) at matched correctness across Strata A–D (`split`, `coupled`, `fully_coupled`, `alternate`). |
| **H3** | Structural decomposition | `dep_derived` achieves `100%` exact agreement with independent oracle across Strata A–C (`0` invalid witnesses, unlike `false_independent`!), matches `oracle_supplied` component partition accuracy (`100%`), and reduces complete CPU **`≥ 20%`** (CI lo > 0) vs `no_decomposition` on separable Strata A (and deadline-summarized split!). |
| **H4** | Architectural unification | Foundations 109 `unified_relational` (one evolving compositional map + single resumable directional thread) matches `100%` exact optima across all tournament strata AND achieves complete CPU **`≤ 1.25×`** of the best separate general-purpose baseline (else cleanly fails unification economics!). |
| **H5** | Portable intellectual knowledge | Exported mechanics requirement & decomposition templates import into an isolated clean loader and participate in verified reasoning across **`≥ 3` non-mechanics models** (`scheduling`, `spatial_packing`, `resource_allocation`) with zero engine edits and `0` mismatches (deletion restores ordinary derivation identically). |
| **H6** | Learning compatibility | Supplying a new verified relation/equivalence (`Σ F_i x_i = p Σ F_i`, new collection op, or new constraint world) passes finite evidence checks and executes inside the unchanged engine (`0` engine code edits). |

## 2. Hard Correctness Gates (`C1–C7`, Zero Tolerance)

- `C1`: `0` invalid verified solutions (replayed against independent raw `oracle.py`).
- `C2`: `0` unsafe exclusions / `0` unsupported impossibility claims (budget exhaustion reported strictly as `"budget"`).
- `C3`: `100%` exact optimum agreement across all verifiable strata (`A–F`, noninvertible, cross-domain).
- `C4`: Alternative pathways preserved (`alternate` / Stratum D finds optimal bypass when cheaper than mechanical).
- `C5`: Exact epistemic classification of unknown inputs (`robust_valid`, `zero_arm_irrelevant`, `conditional_only`, `impossible_all_completions`, `unresolvable_no_common_plan`).
- `C6`: Exact interference detection (individually possible / jointly impossible) and revision safety (`0` stale witnesses reused).
- `C7`: Valid dependency decomposition (`dep_derived` agrees with true constraint graph; `false_independent` empirically produces invalid witnesses on coupled Stratum C!).

## 3. Experimental Suites & Structural Holdouts

1. **Suite 1 — Tournament & Strata A–D (Core Mechanics, `n=24` fresh seeds/stratum, `reps=3` rotated):**
   - `A_independent_2`: 2 independent assemblies (4 parts, asymmetric tracks, deadline-coupled).
   - `A_independent_3_holdout`: **3** independent assemblies (6 parts — **structural holdout**, never tuned on pilot!).
   - `B_shared_component`: 2 assemblies sharing a movable component (`shared_x`) contributing to both equilibrium equations.
   - `B_shared_resource`: 2 assemblies competing for a shared pivot/clearance budget (`p_A != p_B` or resource slot).
   - `C_fully_coupled`: 2 assemblies with shared payload + joint balance + clearance coupling where greedy independent solving yields invalid combined plans!
   - `D_alternatives`: Coupled/split assemblies with mechanical clearance+balance route `∨` prepared bypass route `∨` alternate shift route.
   - Arms (all given identical facts, laws, deadlines, verification):
     `indexed_forward`, `demand_forward`, `grounded_regression`, `lifted_regression`, `factored_deferred`, `unified_relational`, plus domain-specialized comparator **`conv_csp_ac3`** (reported separately!).
2. **Suite 2 — Structural Decomposition Controls (Strata A, A3, B, C):**
   - `no_decomposition`, `oracle_supplied`, `dep_derived`, `random_group`, `false_independent`, `conv_csp_graph`.
3. **Suite 3 — Deferred Binding & C103 Scaling Boundary (Stratum G):**
   - Vary `N_components ∈ {2, 4, 6, 8, 12}` (independent vs chain-coupled vs dense-coupled) and `domain_size ∈ {3, 5, 7}` + compare symbolic node count / serialized bytes vs Cartesian product `∏ |D_i|` AND vs C103's `n^d` mask formula! Explicitly locate where dense coupling causes factored propagation to fall back to search.
4. **Suite 4 — Noninvertible & Multi-Directional Relationships:**
   - `sq(x) = y`, `abs(x - c) <= r`, `sum(a_i * x_i) = b`, `and(p, q)`, box intersection, lossy state reset, plus `c = a + b` solved in all 4 information directions (`{a,b}→c`, `{a,c}→b`, `{b,c}→a`, `{c}→relation(a,b)`).
5. **Suite 5 — Unknown Information, Zero-Arm Annihilation, Interference & Robustness (Stratum E):**
   - Unknown force with `x == p` (exact `{0}` contribution for all `F ∈ {1..4}` — robust plan exists!).
   - Unknown force with `x != p` where all completions solve individually with different optima and **no common plan** (`unresolvable_no_common_plan`).
   - Contingent observation-dependent solution, conditional-only solution, and all-completions-impossible proof.
   - Joint-interference fixtures (individually satisfiable, jointly impossible, plus direct contradiction).
6. **Suite 6 — Revision, Invalidation & Symbolic Equivalence Choice (Stratum F):**
   - Force edit, dimension/position edit, track removal, clearance change, assembly membership change, and law change comparing `full_rebuild`, `local_invalidation`, `dep_invalidation`, `selective_revalidation`.
   - Supplied equivalence selection: `Σ F_i x_i = p Σ F_i` vs `Σ F_i (x_i - p) = 0` (runtime import without engine edits = H6!).
7. **Suite 7 — Portable Cross-Domain Transfer & Knowledge Reuse (H5, H6):**
   - Export mechanics requirement/decomposition templates (`docs/c109/requirements_pack.json`, `docs/c109/mechanics_pack.json`) → verify round-trip → apply untouched to **scheduling**, **spatial_packing**, **resource_allocation**, and **arithmetic** models (deletion control confirms exact fallback!).
   - Separately count: exact result cache, identical constraint reuse, parameterized template reuse, structural decomposition reuse, cross-domain transfer, and equivalence reuse!

## 4. Lifecycle Accounting & Confirmatory Discipline

- Measure in separate non-overlapping buckets (CPU ns + deterministic op counts + `tracemalloc` peak bytes): `load/validate`, `construct/represent`, `dep_analyze/decompose`, `propagate/ground`, `bind/search`, `verify/replay`, `persist/restore`, `revision/invalidate`.
- **Pilot seeds:** `PILOT_SEEDS = list(range(8))` (used strictly for dev & independent review).
- **Confirmatory seeds:** `24` fresh seeds derived via `sha256(f"quark-c109-confirmatory-v1:{i}")[:8] mod (2^31 - 1)` for `i in 0..23`, written to `docs/c109/seeds.json` in a **separate lock commit** AFTER pre-execution review approves the committed code (`git diff --check` verified beforehand!).
- Refusal guard: runner refuses to overwrite locked confirmatory logs. Every failed run preserved.
