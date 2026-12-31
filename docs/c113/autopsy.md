# Cycle 113 — Phase-1 Computational Performance Autopsy

Measured directly on baseline `cycle112/acquired-applicability` (`e273179`), untouched.

## 1. Execution Bottleneck (`ExecLibrary.call` vs Direct Python)
| Workload | Interpreted `ExecLibrary.call` | Direct Python Callable | Ratio |
|---|---:|---:|---:|
| `1,800` calls to `app.gen8_dispatch_ok` | `122.64 ms` | `0.15 ms` | **`815.4×`** |

Root causes in `docs/c111/exec_lib.py`:
1. Recursive Python closure `eval_expr` created on every call (including nested constituent `call()` invocations across all 8 generations).
2. Repeated `_check_input_val` bounds/type checks at every internal `call()` boundary even for already-verified intermediate results.
3. Repeated dictionary lookups for `KERNEL_BIN`/`KERNEL_UN`, `self.records[key]`, and `status in AUTH_STATUSES` on every node.
4. Repeated `list` allocations (`ops = [eval_expr(ch) for ch in children]`).

## 2. Verification Bottleneck (Cycle 112 `S8` Proof Workload)
| Generation | Proof Time (`ms`) | Notes |
|---|---:|---|
| `gen1.shift_diff` | `121.97` | Includes initial `sympy` warm-up + `sp.simplify` |
| `app.gen2_nonneg_shift` | `53.91` | Re-inlines `gen1` |
| `gen3.bounded_gap` | `45.41` | Re-inlines `gen1` + `gen2` |
| `gen4.within_tol` | `43.73` | Re-inlines `gen1..3` |
| `gen5.clamped_cost` | `46.12` | Re-inlines `gen1..4` |
| `gen6.budget_safe` | `42.08` | Re-inlines `gen1..5` |
| `gen7.dispatch_margin` | `84.61` | Re-expands full `Piecewise` tree (`2×` jump!) |
| `app.gen8_dispatch_ok` | `84.42` | Re-expands full `Piecewise` tree (`2×` jump!) |
| **Total** | **`522.25 ms`** | Monotonically rising per-gen cost with depth! |

## 3. Scaffolding & Scaling Bottlenecks Carried from Cycle 112
- `S5` `app.rel_coord_inv` used a supplied invariant truth table rather than autonomous transformation-based invariant discovery.
- `S4` `N=10,000` catalog had `min_family_share_pct = 1.33%` (`resource_budget: 133`, `math_affine: 5,195`).
- `S8` `H7` used a supplied 8-gen guarded-template grammar.
- `S3` / `S6` interpreted applicability checks ran `15.8×` slower than raw dict lookups and lost to `last_success_cache` on single-switch `abrupt_half`.
