# Foundations 97 — Intrinsic Selection and Constrained Cognitive Flow

- **Branch:** `foundations97/intrinsic-selection` (branched from `origin/astra/recurrent96` at `463c46f`; production `main` at `10ba197` **untouched**)
- **Deliverables:**
  - [c96_review.md](c96_review.md) — Independent audit of Cycle 96 (`463c46f`) + verification of C96's `autopsy.md` critique of Cycle 95 (`384b3fd`)
  - [literature.md](literature.md) — Primary-source review covering adaptive transport, ACO, Hebbian, TD/eligibility traces, UCT/MCTS, backprop, spreading activation, Hopfield, EBMs, factor graphs/BP, Markov/alias/Fenwick, particle filtering, AC-3, A*, MM bidirectional search, relational/logic programming, program synthesis, and quantum walks
  - [theory.md](theory.md) — Computational energy vs. 5 other quantities, relocation-of-bottleneck observation, adaptive conductivity limits, credit-assignment matrix, bidirectional noninvertible preimages & 5-state epistemic output, compound constraints, and open-ended limits
  - [experiments.py](experiments.py) / [results.json](results.json) / [verify.py](verify.py) — Post-review **illustrative exploratory** micro-benchmarks (`E1–E7`, `6.61 s`, **not** confirmatory evidence!)
  - [protocol_c97.md](protocol_c97.md) — Proposed preregistered Cycle 97 protocol (provisional, not yet locked)

---

## 1. Executive Synthesis

1. **Yes, computational activity can propagate intrinsically across directional executable relationships — but naive continuous conductivity/softmax/flow *relocates* the selection bottleneck and loses sharply to persistent binary negative exclusion (`γ = 0`) + derived postings + sparse winner dispatch.**
2. **Independent Cycle 96 audit ([c96_review.md](c96_review.md)) uncovered two critical corrections to the record:**
   - Cycle 96's `planner` had a stale-`skip` reference bug (`loop.py:142,160-161`) that accidentally exploited the `+1 mod 8` shift direction (`54.97 → 37.66` fixed on `change` vs `loop = 35.72`).
   - Cycle 96's `dense` failure (`0/3,072`) was a `cap = 10` + unexcluded-retry artifact (`planner` hits `84.00/96` at `cap = 64`; `loop` hits `90.62/96` at `cap = 134` sorted).
   - Cycle 96's `autopsy.md` critique of Cycle 95 Suite 3 (`found_u = ep["x"] & 1`) is **valid and accepted**.
3. **Every component of the user's intuition maps onto an established classical mechanism** — and the evidence supports adopting the **smallest classical combination**, NOT a bespoke Physarum/quantum-walk/energy engine.

---

## 2. Summary of Exploratory Micro-Benchmarks (`E1–E7`, Post-Review)

> All `E1–E7` results are **illustrative isolated micro-benchmarks** on small synthetic fixtures, post-remediation of an independent adversarial review. They guide [protocol_c97.md](protocol_c97.md) and are **not** confirmatory claims.

### `E1` — Dense Competition (`K=128`, low-init `w=0.01`, NO oracle shift reset!)

| Arm | `K=8, cap=10` (solved / ms) | `K=128, cap=10, low_init` (solved / att / ms / B) | `K=128, cap=160` (solved / ms) | `K=128, cap=10, shift48` (solved / ms) |
|---|---:|---:|---:|---:|
| `indexed_ctx_winner` | `96.00` / `0.025` | `7.50` / `960` / `0.291` / `36` | `96.00` / `0.164` | `7.50` / `0.264` |
| `naive_softmax_no_excl` | `94.62` / `0.124` | `1.12` / `956` / `7.283` / `4,648` | `66.75` / `42.555` | `11.81` / `6.713` |
| `adaptive_cond_soft_decay` | `95.31` / `0.085` | `0.06` / `960` / `2.127` / `4,648` | `80.38` / `6.584` | `5.88` / `2.079` |
| `fenwick_no_pers_excl` | `96.00` / `0.287` | `0.25` / `960` / `1.533` / `9,344` | `96.00` / `5.131` | `5.38` / `1.473` |
| **`fenwick_with_pers_excl`** | `96.00` / `0.115` | **`48.06`** / `556` / `0.698` / `10,390` | `96.00` / `0.751` | `11.69` / `1.310` |
| **`persistent_excl_planner`** | `96.00` / `0.030` | **`74.44`** / **`299.5`** / **`0.285`** / **`510`** | `96.00` / `0.174` | **`52.75`** / **`0.617`** |
| `ucb1_bandit` | `96.00` / `0.140` | `16.00` / `854` / `6.390` / `5,686` | `96.00` / `8.556` | `7.94` / `7.128` |
| `aco_1step_bandit` | `96.00` / `0.154` | `0.00` / `960` / `6.430` / `4,640` | `96.00` / `8.052` | `7.69` / `6.197` |

**Deconfounded insight:** Adding persistent exclusion to continuous Fenwick weights jumped `0.25 → 48.06/96`, proving **cross-episode negative exclusion** (not sampling style) drives recovery — yet deterministic `persistent_excl_planner` still outperformed `fenwick_with_pers_excl` on solved count (`74.44 vs 48.06`, `52.75 vs 11.69` post-shift), CPU (`2.4×`), and memory (`20×` smaller: `510 vs 10,390 B`).

### `E2` — Terminal-Only Credit Assignment (Real Provenance Trace, Single-Sided Updates)

| Method | Enabler (slot 0) | Irrel Drift (slots 1–2) | Shortcut Avoid (slot 3) | Verify Calls | CPU (ms) |
|---|---:|---:|---:|---:|---:|
| `uniform_path` | `0.990` | `0.208` | `0.678` | `80` | `0.106` |
| `positional_decay` | `0.895` | `0.225` | `0.859` | `80` | `0.122` |
| **`dataflow_dependency`** | **`0.990`** | **`0.000`** | `0.678` *(ties uniform!)* | **`80`** | **`0.101`** |
| **`counterfactual_loo`** | **`0.990`** | **`0.000`** | **`0.957`** | `480` (`6×`) | `0.323` |

### `E3` — Bidirectional Preimages & 5-State Epistemic Output
- `3x+5=20`: `2` vs `1,024` expansions (`pre_verify="possible" → "verified"`, `[5]`).
- `x & 3 == 1` (`0..15`, analytic inverse): `5` vs `16`, **`insufficient_information`**, `[1, 5, 9, 13]`.
- `2x+1=20`: `1` vs `1,024`, **`inconsistent_constraints`**, `[]`.
- `if x&1: 2x+1 else x+3 == 19`: `3` vs `32`, **`insufficient_information`**, `[9, 16]`.
- Cap `5`: **`budget_exhausted`** (never claims unsat).
- Depth-4, `b=8` injective meet-in-the-middle (`goal=55`): **`77` vs `102`** deque+closed-set BFS nodes (`1.32×`, `0.010 vs 0.054 ms`); `unique_solution_claimed=False`.

### `E4` — Simultaneous Constraints & Distributed DAG Memo
- `XOR` pairwise additive: **`0.50`** vs conjunctive in-sample table **`1.00`**.
- `4^8 = 65,536` paths (`33` reachable states): tree cap `5,013` **missed opt**; `dag_memo` **`33` exp (`0.029 ms`, opt=`10`)**; sequential `Dijkstra` **`29` exp (`0.032 ms`, opt=`10`)**.
- Executed unsafe value-only merge: **`0.50`** vs complete-key `(val, need_parity)` merge **`1.00`**.

### `E5` — Exploration (`N=200`, Real Fallback in Hybrid)
- Structurally similar: `random=100.5`, `structural=26.0`, `goal_directed=2.5`, **`hybrid=1.0`** (`16/16`).
- Syntactically distant adversarial: `random=94.0`, **`structural=120.0`** (worse than random), **`goal_directed=2.5`**, `hybrid=3.0` (`16/16`, fallback intact).

### `E6` — Open-Ended EIG (No Verifier Claim)
- Computes real $\text{IG}(p_0)=1.0$ bit (`8 → 4` surviving hypotheses, entropy `3.0 → 2.0` bits) and **stops with `insufficient_information`** (`claimed_verified_without_verifier=False`).

### `E7` — Sampling & Update Overhead (`n_steps=2,000`, incl. `naive_linear` & real dict)

| `K` | `naive_linear` (µs) | `naive_softmax` (µs) | `vose_alias_rebuild` (µs) | `fenwick_dynamic` (µs) | `sparse_winner_dict` (µs) |
|---:|---:|---:|---:|---:|---:|
| `8` | `0.279` | `0.561` | `1.677` | `0.713` | **`0.044`** |
| `32` | `0.566` | `1.504` | `6.156` | `0.867` | **`0.049`** |
| `128` | `1.845` | `7.231` | `22.835` | `1.052` | **`0.045`** |
| `1,024` | `13.725` | `51.660` | `185.039` | `1.503` | **`0.045`** |
| `8,192` | `109.632` | `397.481` | `1,466.803` | **`2.161`** (`50.7×` vs linear!) | **`0.044`** (`2,492×` vs linear!) |

---

## 3. Architectural Subtraction Recommendations

**Remove / Do NOT build:**
- Global Physarum / Laplacian solves as general cognitive inference.
- Unindexed softmax / Vose-rebuild / ACO / dense weight vectors (`0.06–1.81/96` without `pers_bad`, `48–1,467 µs` at `K=8,192`).
- Scalar Hebbian frequency reinforcement or collapsing truth/confidence/cost/utility into one `w_ij`.
- Unchecked energy minimization or cyclic loopy BP as truth engines.
- Classical complex-amplitude "path integral" simulation (no BQP-vs-BPP speedup!).

**Retain (smallest defensible foundation):**
1. Immutable typed executable concepts with **derived I/O/guard postings**.
2. Mutable complete-key state + **cycle guard** + exact verification.
3. **Disposable sparse contextual winner hint** (`O(1)` hit/update).
4. **Scoped persistent negative exclusion (`γ = 0`)** with contradiction/exhaustion self-reset (no oracle reset!).
5. **Contradiction-triggered CEGAR state splitting** (depth ≤ 2+ conjunctive guards; no pairwise flattening).
6. **Dataflow provenance** for cheap dead-code rejection (plus bounded counterfactual LOO when shortcuts are suspected).
7. **Analytic backward preimage / constraint sets** where inverses exist (never fabricating unique predecessors on lossy ops), emitting unified **5-state epistemic outputs**.
8. **Goal → structural → bounded random** exploration fallback.

---

## 4. Disclosed Caveats (Post-Review)

- `E1–E7` are tiny synthetic **illustrative** micro-benchmarks (not confirmatory). `AC-3` and autonomous composite-feature DSL synthesis were **not** executed here and remain open for Cycle 97.
- In `E1`, `ucb1_bandit` and `aco_1step_bandit` are 1-step bandits (not tree MCTS or heuristic multi-step ACO); hyperparameters differ modestly across weight rules; shifted winners in `shift48` inherit prior ~`1.0` weight rather than `0.01`.
- In `E2`, `dataflow_dependency` tracks clean register provenance (cannot catch syntactic-but-dead expressions like `x * 0`) and ties `uniform_path` (`0.678`) on misleading shortcuts; `ep % 4 != 0` is deterministic.
- In `E3`, `meet_in_middle` uses injective ops only and fixed `2+2` depth split; its solution `[4, 3, 3, 0]` is verified for `goal=55` without claiming uniqueness.
- In `E4`, XOR is an in-sample expressiveness check (not held-out generalization), and pure Dijkstra (`29` exp) beat DAG memo (`33` exp).
- In `E5`, the exact I/O type filter (`200 → 4`) is uncharged, and `hybrid` (`3.0`) trailed `goal_directed` (`2.5`) on the syntactically distant target.
- `verify.py` validates summary invariants in `results.json` rather than re-executing `experiments.py` independently.

---

## 5. Answers to the Twelve Fundamental Questions

1. **Can selection become an intrinsic property of a computational conceptual network?** Partially: local posting dispatch + sparse winners + scoped exclusions can drive execution without a separate global scorer — **provided** applicability is factored into derived indexes and a minimal generic runtime executes the clock, cycle guard, and verifier.
2. **What mathematical quantity should represent computational activation or flow?** Keep **6 quantities separate**: execution budget (consumed), probability mass (normalized only for exploration/inference), activation salience (optional queue priority), information (bits/EIG), mathematical energy (soft ranking only), and binary epistemic validity. Do not conflate them into one conserved "energy".
3. **Can local relationship strengths economically determine computational direction?** Only when backed by $O(1)$ sparse hints or $O(\log K)$ Fenwick trees; naive $\Theta(K)$ normalization/softmax loses sharply (`E7`: `109.6–397.5 µs` vs `0.044 µs` sparse / `2.161 µs` Fenwick at `K=8,192`).
4. **Can terminal evidence reliably reinforce the relationships responsible for correct reasoning?** Partially: uniform path & positional decay drift on dead code (`0.21–0.23`); dynamic dataflow drops unreferenced dead code cleanly (`0.000` drift, `80` verifies) while tying uniform on shortcuts (`0.678`); counterfactual LOO rejects shortcuts (`0.957`) at `6×` verify cost (`480`).
5. **Can negative evidence prevent repeated unproductive thought?** **Yes — it is the single strongest lever found** (`E1`: persistent exclusion lifted Fenwick `0.25 → 48.06/96` and deterministic planner `7.50 → 74.44/96`, and cleared C96's `dense` failure at `cap=64` once unconfounded).
6. **Can desired outcomes constrain computational activity before solutions are known?** Yes — backward I/O types (`E5`: `200 → 4`) and analytic preimages (`E3`: `1,024 → 1–2`) prune the space before executing candidates.
7. **Can forward and backward propagation jointly discover unknown computational pathways?** Yes on invertible/typed subgraphs (`E3`), while lossy/noninvertible/conditional ops must propagate candidate constraint sets and emit `insufficient_information` / `inconsistent_constraints` / `budget_exhausted` instead of fabricating predecessors.
8. **Can multiple provisional pathways cooperate or compete without combinatorial explosion?** Yes classically via **DAG state memoization / DP** (`E4`: `65,536` paths → `33` states) — **only** when merge keys include full remaining obligations (`unsafe_merge=0.50` vs `safe=1.00`). No quantum interference speedup exists classically.
9. **Can shared primitives and structural similarities facilitate new relationship discovery?** Yes as a secondary ranker (`E5`: `hybrid=1.0` vs `goal=2.5` on similar targets) — **never** as a hard filter, because distant targets penalize structural priors (`120.0` vs `94.0` random).
10. **Can the system discover relevant distinctions without researcher-supplied contextual representations?** Partially for conjunctive combinations of *observable* attributes (C95 CEGAR: `1.000` causal-key acc); **open** for inventing genuinely new executable composite features under expensive terminal-only verification (Cycle 97 Gate D target!).
11. **Which mechanisms offer measurable value beyond established conventional alternatives?** None of the continuous-flow/energy/BP/ACO mechanisms beat plain **sparse winner + persistent negative exclusion + CEGAR + Dijkstra/DP + analytic preimages**.
12. **What is the smallest defensible architecture supporting these behaviors?** The 8-item minimal substrate in §3 (no Wilson weights, no softmax, no Physarum/energy engine, no loopy BP, no separate meta-controller).

---

## 6. Reproduction

```bash
python3 docs/f97/experiments.py
python3 docs/f97/verify.py
```
