# Cycle 112 / Foundations 112 — Phase-1 Activation Autopsy

Audited baselines:
- Production/prior branch: `cycle111/executable-knowledge-construction` (`a41f4fb`, verified `7/7` C, `7/8` H, `H5` honest fail under 10 same-unit distractors).
- Exploratory study: `astra/activation109` (`3f667ed`, `docs/a109/{README.md,summary.txt,drift.txt}`).
- Preserved assets (untouched): `main`, `docs/synthetic/library.py`, `docs/c109/`, `docs/c110/`, `docs/c111/`, `docs/f110/`, `docs/f111/`.

## 1. What `astra/activation109` Established vs Left Open

| Finding from `a109` | Implication for Cycle 112 |
|---|---|
| Exact-scope dictionary kept warm global probes flat (`640` at length 16) from `100` to `100,000` records, while startup index build still scaled (`~115 ms` at `100K`). | Do **not** benchmark naive full-library scan as the main comparator. Adopt exact-scope indexing as the baseline and measure **index build + maintenance + restoration** explicitly. |
| Last-success pointer (`conductivity`) cut crowded-bucket probes (`17,074 → 1,051` at `1,024` decoys) only when applicability repeated (`287,890 → 28,357` stationary; `→ 57,401` every-64 drift; **`0` hits** every-query drift). | Unconditional conductivity / last-success caching cannot handle changing context. Move to **context-conditioned executable applicability predicates** (`A → B valid when C ∧ D, economical when E`) separating semantic validity, objective relevance, and computational utility. |
| All `100,000` catalog records were inactive metadata decoys, not loaded executable ASTs. | Replace metadata decoys with **genuinely diverse, behaviorally distinct executable concepts** competing in the **same scope** (`100`, `1,000`, `10,000`, plus `100,000` feasibility probe). |
| No persistence, peak memory, or selective dependency invalidation measured. | Measure `pickle`/JSON persistence, `tracemalloc` peak memory (outside CPU spans), and transitive selective invalidation + reverification. |

## 2. What Cycle 111 (`a41f4fb`) Established vs Left Open

| Finding from C111 | Implication for Cycle 112 |
|---|---|
| `ExecLibrary` (`docs/c111/exec_lib.py`) cleanly executes portable JSON ASTs with strict `int`/`bool` typing and `C6` transitive invalidation. | Reuse `ExecLibrary` verbatim as the single authoritative representation — represent applicability predicates **as ordinary executable records** (no second authoritative store!). |
| `H5` honestly failed (`3/3 → 2/3`) under `+10` unrelated same-unit `(m,m) → m` distractors (`g2_clr` and `g3_safe_pair` exhausted `4,000` cands). | Directly revisit intelligence noise across `0`, `10`, `50`, `200` distractors (unrelated, superficially similar, competing valid alternatives, stale-relevant, and **with acquired applicability**). |
| `H6` compounding was tiny (`+0.842%` warm vs cold at `K=16`) because `g1_abs` was `150` cands vs `g2_clr` `4,000` cands. | Test **multi-generation (`3, 5, 8` gen)** curricula where **acquired applicability itself participates in constructing later concepts** and charge full history (`cold`, `warm`, `persisted`) including acquisition, verification, and index maintenance. |
| `H8` tied `conv_lightweight_selector` identically (`18.0363 ms`, `160/160` picks). | Keep brutal honesty: compare against `sklearn.tree.DecisionTreeClassifier`, sequential-covering rule induction, version-space learning, CEGIS, exact indexing, last-success caching, and indexed rule engines using identical inputs and budgets. |

## 3. Smallest Meaningful Acquired-Applicability Experiment

Each executable concept `c` in `ExecLibrary` can be paired with ordinary executable predicate records `app.*` whose AST evaluates over structured observable context descriptors `(input_types, units, domain_card, is_linear, is_nonneg, is_symmetric, is_separable, has_zero, has_unknown, obj_kind, n_vars, n_cons, max_deg, cost_budget)`. No target concept IDs, hidden structural labels, or future outcomes enter online acquisition.
