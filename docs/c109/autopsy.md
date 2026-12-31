# Cycle 109 — Phase-1 Autopsy: Grounding Bottlenecks & Reusable Foundations

Audited prior repository artifacts on `origin/astra/cycle108` (`a5d6714`): `docs/c103/`, `docs/f105/`, `docs/f106/`, `docs/f107/`, `docs/c107/`, `docs/c108/`, and `docs/f108/`.

## 1. Exact Origin of Cycle 108's Grounding Expenditure

In `docs/c108/run.py`, the `"regression"` arm (`docs/c108/regression.py`) executes:
```python
p = replace(p, actions=tuple(binder.materialize()))
```
- `Binder.materialize()` (`docs/c107/engine.py`) eagerly enumerates `itertools.product(*(self.domains[i] for i in r.reads))` for the `pass` rule before `Investigation` starts.
- On `split` (4 components × 2–3 positions + 2 pivots × 3 positions = `3 × 2 × 3 × 2 × 3 × 3 = 324` full states), backward regression actually cut agenda expansions **10×** (`33.19` vs `334.75`) and snapshots **6×** (`4.6 KB` vs `28.7 KB`), yet complete CPU rose from `17.85 ms` (`dynamic`) to **`29.56 ms`** (`regression`) solely because upfront grounding of feasible `pass` bindings dominated total runtime.
- Meanwhile `docs/c108/constraint.py` solved `split` in **`0.04 ms`** by looping over each assembly separately (`Σ F_i x_i = p Σ F_i`) — exploiting structural independence that the generic planner never derived.

## 2. C103 Reconnection: Compressing Enumerations vs. Avoiding Enumeration

- `docs/c103/engine.py` (`Masks`) compressed candidate families into `n^d`-bit syntax-indexed masks, achieving `99.42%` pruning by observation 2 and cutting child derivation transitions `82.50%` (`1,425` vs `8,995`).
- However, because every bit corresponded to a distinct syntax word, snapshot size grew **`O(D² · Σ n^k)`**: `16 KB` (`d=3`) → `124.8 MB` (`d=7`, `265.5 MB` peak Python allocation) vs `10.53 ms` / `2.36 MB` for a pooled half-map join.
- **Cycle 109 design lesson:** Do **not** index possible worlds by syntax word bits. Represent the *relation* itself (`Σ F_i (x_i - p) = 0`, `|x_i| < c`, `t_A + t_B <= L`) with variable domains and dependency edges — space proportional to variables + constraints (`O(|V| + |C|)`), NOT `∏ |D_i|`! (And explicitly test where dense coupling forces branching/search back toward exponential cost.)

## 3. F106 / C107 / C108 Reusable Assets (Preserved Untouched)

- `docs/synthetic/library.py`: Finite scoped portable `Library` (`arg`, `literal`, `if`, `kernel ∈ {add, sub, mul, le, eq}`, `call`, checked finite `evidence`, acyclic dependency manifests).
- `docs/f105/planner.py`: Pinned `Search`, `Action`, `Problem` (shared forward agenda, unchanged!).
- `docs/f106/activation.py`: Unweighted backward closure prefilter + on-demand `Moves` binding + scalar `(op, args)` memoization (`demand` cut sparse warm runtime `321.26 → 4.45 ms`).
- `docs/f107/mechanics.json` + `docs/c107/dynamic.json` + `docs/c108/mechanics.json`: Scoped laws (`mechanics.moment`, `mechanics.equilibrium`, `mechanics.traction`, `mechanics.balance_at`, `mechanics.signed_moment`).
- `docs/c107/engine.py`: `Rule`, `Binder`, `Dynamic` (dependency-checked finite rules, projection & posting-join caches).
- `docs/c108/regression.py`: Exact unit-cost ground conjunction regression (`Investigation`). Note C108 independent review caught the contradictory-goal bug (`((0,0),(0,1))`), the over-conservative unknown-force abstention when `x == p` (zero moment arm!), and the `1a669c7` commit-hook seed-lock collision.

## 4. Specific Gaps Cycle 109 & Foundations 109 Target

1. **Factored preimages** (domains, bounds, symbolic equalities/inequalities, AND/OR alternatives) instead of enumerated `Action("pass", ...)` tuples.
2. **Deferred binding** with honest accounting of both avoided and remaining search.
3. **Dependency-derived structural decomposition** (connected components + shared-variable coupling + shared-resource/deadline summaries), including coupled cases where naive per-assembly solving is *invalid*.
4. **Zero-arm & completion-set epistemic reasoning** (`F*(x-p)=0` at `x=p` holds for all finite `F`, distinguishing robust vs conditional vs contingent vs impossible).
5. **Multi-directional unified relational mechanism** (Foundations 109: one evolving compositional map + one resumable thread flowing forward and backward through shared variables).
6. **Portable factored requirement & decomposition artifacts** transferring across non-mechanics domains without modifying the cognitive engine.
