# Proposed Preregistered Cycle 97 Protocol
## Following Foundations 97 Exploratory Evidence (Provisional — Not Yet Locked!)

> **Design rule:** Foundations 97 micro-benchmarks are **illustrative exploratory results**, not confirmatory proofs. They suggest that continuous scalar conductivity/decay/ACO/softmax struggles under low-initial-priority dense competition unless paired with persistent negative exclusion, that dynamic dataflow tracing removes unreferenced dead-code credit without extra oracle calls (while still tying uniform reinforcement on misleading shortcuts), that analytic bidirectional preimages cut expansions on constrained/invertible subgraphs (AC-3 and autonomous feature invention were **not** exercised yet in F97), and that dynamic Fenwick sampling scales $\Theta(\log K)$ vs. $\Theta(K)$ linear scan/alias rebuild.
>
> Therefore, Cycle 97 should **NOT** preregister a grand Physarum/quantum-walk/energy engine. It should test the **smallest surviving combination** against strong individual AND **combined** conventional baselines, with leave-one-out ablations.

---

## 1. Central Falsifiable Question for Cycle 97

> **Can a minimal substrate combining (a) persistent scoped negative exclusion, (b) derived type/guard postings + bidirectional preimage narrowing, (c) dataflow-attributed terminal credit, (d) contradiction-triggered CEGAR state splitting, and (e) goal→structural→random exploration outperform equally privileged conventional CEGAR, adaptive-exclusion planner, and bidirectional MM search — on *terminal-only* verification with *unrevealed* state features and *dense (`K=128`)* plausible competition?**

---

## 2. Locked Confirmatory Design

- **Seeds:** `32` fresh SHA-256 seeds derived *after* independent code review (`quark-c97-confirmatory-v1:{i}`).
- **Environment (closes BOTH Cycle 96 privileges!):**
  1. **No supplied sufficient key:** raw opaque observable vector mixed with distractors (requires feature selection / explicit DSL synthesis of composite features like `parity`, `XOR`, `diff` — specify exact primitive grammar & budget before lock!).
  2. **Terminal-only verification:** **no** intermediate step-level correctness oracle; only terminal verified pass/fail `R ∈ {0, 1}` (optional paid intermediate probes priced at `1.0 ms` each; **internal primitive attempts explicitly charged at `0.1 ms` per unit** OR reported as a separate primary sensitivity table so Python µs-noise does not hide attempt differences!).
  3. **Dense competition (specified `C` and `n_eps`!):** `K ∈ {8, 32, 128}`, `C = 4` cues, `n_eps = 192` (sufficient for `13 · C = 52` discovery episodes even under `cap=10`/ep!) on **single-step** or **narrowed multi-step** pipelines (do *not* demand $128^4$ unguided discovery at `cap=10`!).
  4. **Nonstationarity:** rare substitutions/withdrawals (with surviving alternative justification) and cost reversal; learner must detect exhaustion/contradiction and reset scoped exclusions **with zero oracle shift notification**.
  5. **Epistemic traps (explicit finite domain bounds!):** ambiguous (multi-solution), unsatisfiable, cyclic, and budget-exhausted instances using a single unified 5-state taxonomy (`verified`, `possible` = locally consistent before verification, `insufficient_information` = multiple solutions survive without distinguishing evidence, `inconsistent_constraints` = proven empty over finite domain, `budget_exhausted` = cap hit).
- **Competitor Arms (strictly equal privileges, primitives, memory cap `8 MiB`, attempt/probe caps):**
  1. `ctx_winner_fallback` (C96 null)
  2. `persistent_excl_planner` (C96 best adaptive planner — **with the `loop.py:161` stale-`skip` bug fixed!**)
  3. `cegar_state_refinement` (C95 strongest conventional learner)
  4. `bidir_mm_ac3` (Holte 2016 MM + Mackworth 1977 AC-3)
  5. `combined_conventional` (`persistent_excl` + `cegar` + `bidir_mm_ac3` — **mandatory strong combined comparator!**)
  6. `mcts_uct` (full tree-based UCT, not 1-step bandit)
  7. `fenwick_pers_excl` (dynamic $O(\log K)$ weighted sampling **paired** with persistent exclusion — clean test of continuous weights!)
  8. `program_synth_cegis` (direct conjunctive/DSL synthesis baseline)
  9. `minimal_hybrid_c97` + **leave-one-out ablations** (removing each individual component one at a time!).
- **Primary Price:** `process_cpu_ms + 1.0 * external_probes` (with secondary sensitivity reporting `process_cpu_ms + 0.1 * primitive_attempts + 1.0 * external_probes`), including setup, indexing, normalization, tracing, credit assignment, verification, revision, and serialization. Report wall time, peak `tracemalloc`, serialized bytes, attempts, and break-even episode separately.
- **Repetitions & Statistics:** Rotated execution order, `3` reps per `(seed, arm)`, aggregate per seed, `5,000`-draw paired bootstrap CIs.
- **Pre-Execution Audit:** Independent reviewer must return `APPROVE_FOR_LOCK` before seed draw. Preserve failed locked runs untouched.

---

## 3. Explicit Acceptance Gates (Independent Pass/Fail)

- **Gate A (Dense recovery without intermediate oracle):** At `K=128, C=4, n_eps=192, cap=10`, `minimal_hybrid_c97` achieves `≥ 70%` solved rate with `0` invalid claims and zero oracle shift resets.
- **Gate B (Terminal credit precision & misleading-shortcut test):** Under `T ≥ 6` step pipelines containing both **unreferenced dead code** AND **syntactically referenced dead code (`x*0`)** AND a **misleading shortcut**, `dataflow_dependency` matches `counterfactual_loo` on unreferenced drift (`< 0.02`) at `≤ 0.25×` verify calls, while explicitly measuring whether `counterfactual_loo` beats it on syntactic-dead-code & misleading shortcuts.
- **Gate C (5-state epistemic soundness on finite bounded domains):** `100%` exact classification across invertible, lossy/ambiguous, unsatisfiable, cyclic, and budget-exhausted controls under the unified 5-state taxonomy.
- **Gate D (Causal autonomous composite feature invention):** Within a frozen, pre-registered minimal DSL (no researcher-hardcoded `parity`/`mask` routes!), at least 2 autonomously synthesized composite intermediate features each yield `≥ 15%` paired savings (95% CI > 0) under causal removal while unrelated deletion stays `< 5%`.
- **Gate E (Economic advantage vs. strongest conventional AND combined baseline):** `minimal_hybrid_c97` achieves non-inferior coverage (lower 95% CI on coverage delta `≥ 0 pp`) AND `≥ 20%` median paired cumulative priced savings (95% CI lo > 0) against the strongest equally privileged baseline **including `combined_conventional`**. **If `combined_conventional` or any single conventional component matches or beats `minimal_hybrid_c97`, adopt the simpler conventional component directly and reject the distinctive claim.**
