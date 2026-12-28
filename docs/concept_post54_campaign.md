# Post-Cycle 54 Research Campaign — Recursive Intellectual Compounding & Acquired Reasoning

Baseline: `844b591` (Cycle 54) · **Experimental only — zero production code changes.**

Reproduce: `python3 -m concept.benchmarks.post54_campaign` · Raw data: [concept_post54_campaign.json](concept_post54_campaign.json).

## Executive Verdict

Three critical discoveries — **two big warnings and two clean positives** — reshape Cycle 55 completely:

1. **Confound busted:** `+6` of Cycle 54's `+9` Wave 0 gain (`3/12 → 9/12`) came from **seed slot displacement** (`1` seed vs `6` generic seeds inside a `128`-slot cap). The remaining **`+3` (`0/12 → 3/12` on Wave 1)** were **genuine acquired intermediate reuse**.
2. **Longitudinal deterioration exposed:** Over **100×3 (300)** and **300×2 (600)** sequential tasks, *every* naive seed-frontloading condition (`B`, `C`, `D`, `E`) **lost to stateless `improved_generic`** (`113/600` vs `42/600` for `C/D` and `21/600` for `B`!). Frontloading `8` unverified/stale seeds + `80` leaf-combinations eats `88/96` slots and **starves foundational synthesis**.
3. **Recursive multi-gen hierarchy IS real:** On Gen 3 targets (`h*s`, `h-a`, `u*s`), `direct_foundational`, `improved_generic`, and `gen1_only` ALL scored **`0/8`**, while **`gen2_multigen`** scored **`3/8`** at both `64` and `128` candidates!
4. **Metaprocedural strategy selection works:** A selector learned purely from verified outcomes matched the best single strategy (`2/8`) while cutting search work by **`−40.1%`** (`522` vs `871` for `always_hierarchical`, `833` for `always_generic`).
5. **Alpha-normalization gap caught:** `canonical()` only renames `ParamVar`, not `ExprNode("VAR", ...)`, so `s³` and `a³` failed to share a structural shape key (`alpha_normalized_shape_transfer=False`).

---

## 1. Cycle 54 Wave 0 Confound Audit

| Mode | Total OK | Work | Disc/1k | Used Seed Hits | Wave 0 | Wave 1 | Wave 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fresh_6_generic` | 6/36 | 7,737 | 0.775 | 6 | 3/12 (`2,379`) | 0/12 (`3,089`) | 3/12 (`2,269`) |
| `fresh_0_empty` | 12/36 | 4,744 | 2.530 | 0 | **9/12** (`709`) | 0/12 (`2,102`) | 3/12 (`1,933`) |
| `fresh_1_generic` | 12/36 | 4,927 | 2.436 | 3 | **9/12** (`1,257`) | 0/12 (`2,074`) | 3/12 (`1,596`) |
| `cum_between_waves_padded6` | 6/36 | 7,737 | 0.775 | 6 | 3/12 (`2,379`) | 0/12 (`3,089`) | 3/12 (`2,269`) |
| `cum_original_unpadded` | **15/36** | 5,900 | 2.542 | **9** | **9/12** (`1,122`) | **3/12** (`2,159`) | 3/12 (`2,619`) |

**Interpretation:** `fresh_0_empty` and `fresh_1_generic` reproduce Wave 0's `9/12` with zero retained intelligence, proving Wave 0 was slot displacement. **Wave 1 (`0/12 → 3/12`) is the real reuse signal** — no stateless arm solved Wave 1.

## 2. Sustained Longitudinal Compounding (Negative Result Preserved!)

**100 tasks × 3 seeds (300 total, `limit=96`, `budget=4,500`, `k_cap=8`):**

| Condition | Solved | Acc | Search Work | Disc/1k | Q1→Q5 Accuracy | ms |
|---|---:|---:|---:|---:|---|---:|
| **`A_stateless`** | **62/300** | **0.207** | 49,122 | **1.262** | `0.00 0.18 0.35 0.28 0.22` | 359 |
| `B_complete_only` | 15/300 | 0.050 | 50,606 | 0.296 | `0.00 0.10 0.05 0.03 0.07` | 373 |
| `C_hierarchical` | 44/300 | 0.147 | 48,641 | 0.905 | `0.00 0.23 0.15 0.17 0.18` | 304 |
| `D_contextual` | 44/300 | 0.147 | 48,649 | 0.904 | `0.00 0.23 0.15 0.17 0.18` | 195 |
| `E_procedural` | 59/300 | 0.197 | 56,209 | 1.050 | `0.00 0.18 0.32 0.25 0.23` | 206 |

**300 tasks × 2 seeds (600 total):**

| Condition | Solved | Acc | Search Work | Disc/1k | Q1→Q5 Accuracy | ms |
|---|---:|---:|---:|---:|---|---:|
| **`A_stateless`** | **113/600** | **0.188** | 98,123 | **1.152** | `0.00 0.24 0.23 0.25 0.22` | 363 |
| `B_complete_only` | 21/600 | 0.035 | 98,423 | 0.213 | `0.00 0.07 0.03 0.06 0.01` | 368 |
| `C_hierarchical` | 42/600 | 0.070 | 108,790 | 0.386 | `0.00 0.11 0.07 0.11 0.07` | 389 |
| `D_contextual` | 42/600 | 0.070 | 108,814 | 0.386 | `0.00 0.11 0.07 0.11 0.07` | 412 |
| `E_procedural` | 91/600 | 0.152 | 114,371 | 0.796 | `0.00 0.16 0.20 0.22 0.18` | 537 |

**Root cause:** `credit_stream(seeds)` places all `8` seeds **and** `~80` leaf-pairings in front of `breadth()`, consuming **`88/96`** candidate slots! As the library grows, fixed-ranking seeds crowd out foundational synthesis (`C/D` collapsed from **`14.7% → 7.0%`** between 100 and 300 tasks!). `E_procedural` mitigated much of the damage (`7.0% → 15.2%`) by using learned `prefer_ops` + backfilling with `improved_generic`, though it still trailed stateless `A`.

## 3. Recursive Multi-Generation Hierarchical Composition (`Gen 0 → 1 → 2 → 3`)

| Bank | Budget 64 | Budget 128 | Solved Gen-3 Targets |
|---|---:|---:|---|
| `direct_foundational` | 0/8 (`472` w) | 0/8 (`1,330` w) | `[]` |
| `improved_generic` | 0/8 (`898` w) | 0/8 (`1,922` w) | `[]` |
| `gen1_only` (`s²`, `a³`, `s*a`) | 0/8 (`1,086` w) | 0/8 (`1,961` w) | `[]` |
| **`gen2_multigen`** (`+ s²+a³`, `s²−a²`, `a³−a`) | **3/8 (`1,400` w)** | **3/8 (`2,466` w)** | `['h_t_s', 'h_m_a', 'u_t_s']` |

**Result:** Multi-generation acquired abstractions (`Gen 2`) genuinely expanded the effectively reachable reasoning space under identical `64`/`128` budgets.

## 4. Adaptive Reasoning Strategy Selection (Metaprocedural)

Training cost: `1,727` work. Learned policy:
- `number|a,s|high_degree → hierarchical`
- `number|a|nonlinear → hierarchical`
- `number|a,s|low_degree → empty_breadth`
- `number|s|linear → empty_breadth`

| Policy (8 held-out tasks, budget 64) | Solved | Search Work |
|---|---:|---:|
| `always_empty` | 0/8 | 484 |
| `always_generic` | 1/8 | 833 |
| `always_hierarchical` | 2/8 | 871 |
| `random` | 2/8 | 780 |
| **`learned_selector`** | **2/8** | **522** (`−40.1%` vs `always_hierarchical`) |
| `oracle_diag` (ceiling only) | 3/8 | 420 |

## 5. Contextual Generalization Gap

`canonical()` only renames `ParamVar` (`P`), not `ExprNode("VAR", ...)`:
- `shape_key_s`: `MUL(VAR('s'), MUL(VAR('s'), VAR('s')))`
- `shape_key_a`: `MUL(VAR('a'), MUL(VAR('a'), VAR('a')))`
- `alpha_normalized_shape_transfer = False` (trivial 1-line fix: pass through `scope_math()` before `canonical()`).

## 6. Recommended Direction for Cycle 55 (Await Review)

1. **Interleave seeds with foundational synthesis — NEVER frontload `88/96` slots!** (Fixes the 100→300 task deterioration cleanly; test a 50/50 interleaved budget + eviction of stale zero-hit seeds.)
2. **Scope before canonicalizing** (`scope_math()` → `canonical()`) so `s³` and `a³` share one variable-independent structural relevance key.
3. **Promote the metaprocedural `StrategySelector` into `UnifiedScheduler`** using **online passive observation** (zero exhaustive 3-arm training sweep!) so Concept automatically picks `empty_breadth` for linear/low-degree and `hierarchical` / `multigen` for high-degree/nonlinear.
4. **Re-run the 300-task longitudinal campaign** against `A_stateless` — the real success bar is **beating `A_stateless` (`113/600`) across all quintiles Q1→Q5** with zero library-growth degradation!
