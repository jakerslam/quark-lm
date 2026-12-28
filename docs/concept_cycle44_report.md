# Quark Concept — AutoResearch Cycle 44 Report
**Generalized Recursive Requirement Resolution**

- **Engine baseline:** `a197454` (Cycle 43)
- **Research baseline:** `c9be9f6` (Astra's pre-Cycle 44 Siege artifacts, preserved untouched: [concept_pre44_astra_siege.md](concept_pre44_astra_siege.md), [pre44_routes.py](../concept/benchmarks/pre44_routes.py), [concept_pre44_routes.json](concept_pre44_routes.json))
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **New / updated modules:**
  - [req_solver.py](../concept/tokens/req_solver.py) — unified recursive requirement propagator (`solve_template_requirements`, `_propagate_poly`, `propagate_bool_req`) replacing all pattern-specific binding handlers.
  - [higher_order.py](../concept/tokens/higher_order.py) — delegates descriptor-space HO binding directly to `solve_template_requirements()` (removed `_extract_weighted_call()`).
  - [autoresearch_cycle44.py](../concept/benchmarks/autoresearch_cycle44.py) — Cycle 44 benchmark suite.
- **JSON artifacts:**
  - [concept_cycle44_astra_2f_minus_3g.json](concept_cycle44_astra_2f_minus_3g.json)
  - [concept_cycle44_held_out_structures.json](concept_cycle44_held_out_structures.json)
  - [concept_cycle44_req_semantics.json](concept_cycle44_req_semantics.json)
  - [concept_cycle44_matched_routes.json](concept_cycle44_matched_routes.json)
  - [concept_autoresearch_cycle44.json](concept_autoresearch_cycle44.json)

---

## 1. Astra's Unresolved Failure: `2F(x) − 3G(x)`

Resolved autonomously via `recursive_req_propagation` with **zero dedicated pattern handler** (the propagator derives `3G = 2F − T` and then `G = (2F − T) / 3` using ordinary `SUB` and `MUL` inverse semantics):

- **Solved:** `True` (`ok = True` on held-out inputs)
- **Evaluations:** **`1`** (vs failed after 4 evals in Cycle 43)
- **Charged ops:** **`54`**
- **Symbolic stats:** `propagations = 40`, `index_lookups = 13`, `anchor_trials = 13`

---

## 2. Held-Out Arbitrary Expression-Structure Generalization

None of these structures has a dedicated handler:

| Structure | Discovered | Solved | Evals | Charged Ops | Propagations | Anchor Trials | Method |
|---|---:|---:|---:|---:|---:|---:|---|
| `5F + 7G − 2` | True | **True** | **1** | 60 | 41 | 13 | `recursive_req_propagation` |
| `3 * (F + G)` | True | **True** | **1** | 48 | 8 | 3 | `recursive_req_propagation` |
| `(F − G) / 2` | True | **True** | **1** | 48 | 28 | 13 | `recursive_req_propagation` |
| `F + G + H` (3 callables) | True | **True** | **1** | 66 | 102 | 52 | `recursive_req_propagation` |
| `F − (G + H)` (3 callables nested) | True | **True** | **1** | 66 | 489 | 244 | `recursive_req_propagation` |

---

## 3. Boolean Partial / Ambiguous / Contradictory Requirement Semantics

All **`7/7`** semantic checks passed:
- `AND = True` → exact `(True, True)`; `AND = False` → `ambiguous`; `AND = True, L = False` → `contradiction`.
- `OR = False` → exact `(False, False)`; `OR = True` → `ambiguous`; `OR = False, R = True` → `contradiction`.
- `NOT = True` → exact `False`.

---

## 4. Matched Entry-Point Attribution Correction (Reproducing `pre44_routes.py`)

| Route | Verified | Evaluations | `Work.spent()` | CALL Events | `H` Executed |
|---|---:|---:|---:|---:|---|
| `scheduler_off` | True | 8 | 210 | 42 | No |
| `scheduler_on` | True | 8 | 210 | 42 | No |
| `direct_pair` | True | 1 | 60 | 18 | No |
| `direct_binder` | True | 1 | 60 | 24 | Yes |

As Astra documented, Cycle 43's previously reported `8 → 1` candidate reduction disappears under matched entry points. Cycle 44 explicitly records this correction: the unified recursive propagator **dramatically expands structural coverage** (`6/6` arbitrary shapes including `2F−3G` and 3-callable trees), while establishing a causal runtime/search win for explicit higher-order execution over an equivalent first-order scheduler remains open.

---

## 5. Honest Caveats

1. **Sequential composition (`F(G(x))`) & non-polynomial trees:** `_propagate_poly` currently propagates exact polynomial descriptors (degree ≤ 2). General example-vector recursive propagation for `F(G(x))` and rational/division-by-variable trees remains open for Cycle 45.
2. **Symbolic work vs `Work.spent()`:** Propagation steps, index lookups, and anchor trials are reported explicitly in `stats` alongside `Work.spent()`; unifying them into one weighted cost model remains open.
3. **3-callable anchor search:** `F − (G + H)` solved in `1` eval / `66` ops but needed `244` anchor trials (`489` propagations); heuristic ordering over anchor degrees can reduce this further.
