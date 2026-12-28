# Quark Concept — AutoResearch Cycle 47 Report & Astra Handoff Dossier
**Persistent Constraint Propagation and Higher-Order Causal Advantage**

- **Baseline commit:** `090d56d` (Cycle 46)
- **Research reference:** `c9be9f6` (Astra's pre-Cycle 44 Siege)
- **Scope:** Pure Python, zero Rust, zero PyTorch, zero `Quark Core` changes.
- **Updated / new modules:**
  - [req_solver.py](../concept/tokens/req_solver.py) — persistent branch-local candidate domains (`cur_domains` copied per branch and restored on backtrack, intersected against index postings), separated `_exhausted_prop()` / `_exhausted_anchor()` checks, and `NONZERO` preservation through `MUL` and `DIV`.
  - [autoresearch_cycle47.py](../concept/benchmarks/autoresearch_cycle47.py) — decisive matched-entry-point coupled higher-order causal tournament + `NONZERO` / boundary checks.
- **JSON artifacts:**
  - [concept_cycle47_coupled_ho_causal.json](concept_cycle47_coupled_ho_causal.json)
  - [concept_cycle47_nonzero_boundary.json](concept_cycle47_nonzero_boundary.json)
  - [concept_autoresearch_cycle47.json](concept_autoresearch_cycle47.json)

---

## 1. Decisive Coupled Higher-Order Causal Tournament (Matched Ordinary Entry Points!)

Over 5 non-commuting unary capabilities (`a1 = 2x+3`, `a2 = 3x+1`, `a3 = 2x−5`, `sq = x^2`, `rat_20 = 1/(x+20)`), comparing the **exact same `UnifiedScheduler` entry point**, library, property index, and resource budget (`400` evals / `100,000` ops):

### Structure 1: Reciprocal Nested Composition — `F(G(x)) + G(F(x))`

| Arm | Verified | Evals | Charged Ops | CALLs | `H` Used | `H` Executed | Time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_scheduler_without_H` | **False** | 400 | 30,557 | 955 | False | False | 42.79 |
| **`B_scheduler_with_H`** | **True** | **49** (`−87.8%`) | **3,600** (`−88.2%`) | **100** (`−89.5%`) | **True** | **True** | **6.35** (**6.7×**) |
| `C_direct_ho_diagnostic` | True | 1 | 35 | 25 | True | True | 0.44 |

### Structure 2: Repeated Outer Callable — `F(G(x)) − F(x)`

| Arm | Verified | Evals | Charged Ops | CALLs | `H` Used | `H` Executed | Time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A_scheduler_without_H` | True | 62 | 4,369 | 100 | False | False | 6.77 |
| **`B_scheduler_with_H`** | **True** | **49** (`−21.0%`) | **3,593** (`−17.8%`) | **95** | **True** | **True** | **5.57** (**1.22×**) |
| `C_direct_ho_diagnostic` | True | 1 | 28 | 20 | True | True | 0.44 |

**Interpretation (honestly scoped):** This is the **first matched-entry-point causal higher-order win** in the project's history — on both accuracy (`False → True` on `F(G(x))+G(F(x))`), charged ops (`−88.2%` / `−17.8%`), CALL events (`−89.5%` / `−5.0%`), and wall-clock time (`6.7×` / `1.22×`).

*Important scope note:* This Stage A diagnostic used **supplied** higher-order templates (`tok:ho:recip`, `tok:ho:rep_outer`) to isolate the causal reasoning advantage of coupled constraints. On simple additive `F(x)+G(x)` (preserved in `c9be9f6`), first-order reasoning still matches HO.

---

## 2. `NONZERO` Propagation & Anchor Boundary Checks

All **`5/5`** checks passed:
- `mul_preserves_nonzero = True`, `mul_zero_nonzero_contradiction = True`
- `div_preserves_nonzero = True`, `div_zero_nonzero_contradiction = True`
- `first_anchor_resolves = True`

---

## 3. Concise Astra Siege Handoff Dossier

### Cycles 44–47 Progression
- **Cycle 44 (`201b5ce`):** Unified recursive requirement propagation (`2F−3G` + 5 held-out arbitrary shapes at `1` eval each, zero pattern handlers).
- **Cycle 45 (`86eb025`):** Contextual behavior-vector propagation (non-polynomial rational `2/(x+10)−3/(x+20)`, nested `F(G(x))`, `UNCONSTRAINED`, strict bounds, 38-case Boolean audit).
- **Cycle 46 (`090d56d`):** Consolidated `PolyBackend` + `VectorBackend` into single `_run_unified_core`, seamless `poly → vector` transition on mixed evidence, `NONZERO`, live `dup_arg_pruned=1`.
- **Cycle 47 (this commit):** Persistent branch-local domain refinement, `NONZERO` preservation through `MUL`/`DIV`, and **first matched-entry-point causal higher-order win** on coupled structures (`F(G(x))+G(F(x))` and `F(G(x))−F(x)`).

### Reproduce
```sh
python3 -m concept.benchmarks.autoresearch_cycle47
python3 -m unittest discover -s concept/tests
python3 -m unittest discover -s tests
```

### Open Questions for Next Astra Siege / Cycle 48
1. **Autonomous discovery of coupled structures:** Can `discover_recursive_abstractions()` discover `F(G(x))+G(F(x))` and `F(G(x))−F(x)` from *autonomously acquired* supporting compositions (Stage C, no supplied templates)?
2. **Compiled constraints vs explicit HO execution:** Given the `6.7×` win on `F(G(x))+G(F(x))`, does compiling the learned constraint skeleton directly into first-order `CALL`s beat executing the `INVOKE` wrapper at runtime?
3. **Scaling coupled HO binding:** As non-commuting library size grows beyond 5–25 callables, how should `VectorBackend` avoid scanning all eligible anchors when no polynomial descriptor applies?
4. **Abstraction utility policy:** When should an automatically discovered abstraction be retained vs archived so simple additive tasks don't pay unnecessary HO retrieval overhead?
