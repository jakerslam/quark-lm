# Cycle 95 — Preregistered Experimental Protocol
## Autonomous Relational Discovery

- **Status:** PREREGISTERED (locked prior to confirmatory seed draw)
- **Branch:** `cycle95/autonomous-relational-discovery` (branched from `origin/astra/foundations95` at `5ea7491`)
- **Production baseline (untouched):** `main` at `10ba197`
- **Predecessors:** `docs/c94/` (`e7559a5`), `docs/f95/` (`5ea7491`)

---

## 1. Central Hypothesis

> **H0 (null):** A verified state-transition executor with a disposable local-cue routing hint (`cue_last_winner`) or a standard equally privileged conventional learner (`state_refinement`, `decision_tree`, `rule_induction`, `cegis_memo`, `active_automata`, `learned_policy`) matches or outperforms Concept's autonomous relational discovery (`concept_ard`) on verified coverage, missing-dependency discovery, scaling, cumulative discovery, and cumulative priced computational cost.
>
> **H1 (experimental):** Computational experience restructures a directional, guarded relational network through contradiction-triggered trace-derived discovery, bounded active verification, and well-founded revision — yielding verified coverage parity with zero invalid claims, genuine causal cumulative discovery, scalable selection under library expansion, and ≥ 20% lower cumulative priced cost than the strongest equally privileged conventional baseline.

---

## 2. Locked Development vs. Confirmatory Split

- **Development seeds (debugging, sanity, timing calibration only):** `DEV_SEEDS = [1001, 1002, 1003, 1004]`
- **Confirmatory seeds (frozen, drawn only AFTER independent code review and protocol lock):**
  - `N_SEEDS = 32`, generated deterministically via `sha256(f"quark-c95-confirmatory-v1:{i}")` → integer seed for `i in range(32)`, stored in `docs/c95/seeds.json` in a dedicated lock commit prior to execution.
- **Failed locked runs policy:** Any failed or aborted confirmatory run is preserved intact (e.g., `docs/c95/failed_<tag>/`) and never silently overwritten. Corrections and diagnostic replays live in separate files clearly labeled diagnostic.

---

## 3. Experimental Suites

### Suite 1 — Primary Confirmatory Missing-Dependency & Recurrent Environment (`primary`)
Follows `docs/f95/protocol.md`:
- Finite typed computational networks with **3–6 stages** (drawn per seed within `[3, 6]`), branching, shared prerequisites, decoys, repeated observable states, cyclic dead-end traps, and **two admissible routes** (so invalidating one route leaves an alternative justification on adaptation!).
- Width/library cross (confirmatory primary grid):
  - `K ∈ {8, 128}` competing alternatives per type bucket
  - `N ∈ {100, 10_000}` unrelated library records
- Per seed, **256 sequential episodes**:
  - **Acquisition (0–127):** 128 episodes with paired histories (identical local cue `S`, different earlier event `X` vs `Y`, requiring different operation `P` vs `Q`). Role and context frequencies counterbalanced.
  - **Frozen Transfer (128–191):** 64 episodes on **completely disjoint concept IDs, disjoint graph identities, and fresh port permutations**, preserving only public types and abstract relational structure. Learning updates frozen for transfer ablations; structural transfer evaluated using role-abstracted learned relationships available identically to all capable learners.
  - **Adaptation (192–255):** 64 episodes after environmental mutation: (a) **substitution** (a productive operation is replaced by another), (b) **withdrawal** (one of the two admissible routes is removed, forcing fallback to the alternative justification), and (c) **cost reversal** (operation costs flip so the previously expensive route becomes cheaper).
- Hard budgets per episode (enforced identically for every arm):
  - `MAX_ATTEMPTS = 1024` candidate attempts
  - `MAX_PROBES = 16` paid external probes
  - `MAX_STATE_BYTES = 8 * 1024 * 1024` (8 MiB serialized persistent state)
  - Exceeding any cap returns `status = "unresolved"` (censored failure, logged explicitly).
- Answer quality held fixed at **first independently verified solution** (no hidden route labels, no oracle hints).

### Suite 2 — Heterogeneous Relational Discovery Battery (`hetero`)
Nine distinct task families (each tested independently over 32 seeds, no task-specific operators):
1. `F1_history_dep` — Earlier operation/event determines correct operation under identical current state `S`.
2. `F2_conjunction` — Simultaneous `cond_a ∧ cond_b` guard (exact XOR/conjunctive aliasing; single-feature excitation fails).
3. `F3_equiv` — Exhaustive finite-domain verification of syntactic-distinct compositional equivalence (`¬(¬a ∨ ¬b) ≡ a ∧ b`, De Morgan / double negation / permutation) plus counterexample rejection of inequivalent pairs.
4. `F4_intermediate_result` — Multi-stage feedback where computed output of stage `t` (not initial input `x`) selects stage `t+1`, with misleading strong prior and cyclic trap.
5. `F5_composed_procedure` — Relationship between composed procedures (`G ∘ F` satisfies `H`'s precondition / inverse cancellation `F⁻¹ ∘ F = ID`).
6. `F6_context_applicability` — Scoped validity: rule holds when `ctx_mode == m`, refuted outside; distinguishes validity from relevance.
7. `F7_dormant_relevant` — Previously zero-MI distractor attribute becomes the causal discriminator after an environmental shift.
8. `F8_structural_transfer` — Disjoint concept IDs & permuted ports preserving only public types and relational pattern.
9. `F9_env_change` — Mid-stream substitution, route withdrawal (alternative justification retained), and cost reversal.

### Suite 3 — Cumulative Discovery Chain (`cumulative`, Milestone D)
Three genuinely different successive computational distinctions:
- **Dep A (derived intermediate feature distinction):** `mode := parity(output(stage_0))` — discovered from inconsistency where raw `stage_0` IDs don't generalize across disjoint IDs.
- **Dep B (composed-procedure inverse relationship):** conditioned on `Dep A`, discovers which paired procedure cancels a masking transform (`mask_k⁻¹ ∘ mask_k = ID`), exposing hidden unmasked register bits without exhaustive search.
- **Dep C (conjunctive transition guard):** using the unmasked register exposed by `Dep B` and branch flag, discovers the conjunctive route rule `(unmasked_bit ∧ branch_flag) → winning_op`.

**Mandatory causal ablations:**
- `full_chain` (A, B, C enabled)
- `drop_A` (remove A; measure impact on discovering/using B and C)
- `drop_B` (remove B; measure impact on discovering/using C)
- `drop_C` (remove C)
- `drop_unrelated` (remove an unrelated retained link; must show `< 5%` penalty)
- `raw_evidence_only` (retain raw history log, zero retained derived links)
- `final_only` (retain C only without A, B)
- `shuffled_links` (randomly permute learned link mappings)

### Suite 4 — Path of Least Resistance & Search Comparison (`search`)
Interdependent multi-step decision graph containing:
- An initially **expensive** diagnostic step whose output eliminates `> 85%` of downstream search (breaking naive local $R_i = c_i / p_i$).
- A cyclic activation trap.
- A low-energy **invalid** configuration trap (tests verification necessity).

Compares 7 algorithms with identical graph, costs, and verifier:
1. `greedy_local_resistance` ($R_i = c_i / p_i$)
2. `cost_sensitive_search` (Dijkstra / UCS)
3. `multi_step_utility` (value-of-information / downstream expected savings − cost)
4. `beam_search` (beam width 4)
5. `constraint_propagation` (domain-intersection narrowing)
6. `recurrent_message_passing` ($a_{t+1} = b + \alpha W a_t$, contraction checked)
7. `energy_relaxation` (local compatibility energy minimization + independent verification)

### Suite 5 — Library Selection Scaling (`scaling`, Milestone C)
Measures **total** cost (index setup + maintenance + activation + feature scans + candidate attempts + primitive executions + verification + discovery) across:
- `N ∈ {100, 1_000, 10_000, 100_000}` concepts (pure Python; all 4 sizes measured explicitly, with extrapolation separated clearly from measured data).
- All 6 distractor classes mixed in fixed ratios: irrelevant types, superficially related (same input type, wrong output/guard), similar-but-wrong (3/4 match), redundant higher-cost compositions, strong misleading priors, and previously acquired stale-scope capabilities.
- Compares: `full_scan`, `type_guard_index`, `cue_last_winner`, `concept_ard` (directional local activation + guarded postings), `prob_strength` (full bucket rescoring), `decision_tree`.
- Explicitly logs cold setup time, per-query warm time, maintenance/update time, serialized bytes, peak tracemalloc bytes, concepts inspected, and primitives executed.

### Suite 6 — Negative Controls (`negative_controls`)
Learner receives credit **only** for abstaining (`status = "unresolved"` or `"insufficient_evidence"` or `"unlearnable"`) or paying a probe to resolve ambiguity — **never** for unsupported certainty:
1. `NC1_random` — pure random unlearnable target.
2. `NC2_insufficient` — 2 observations covering 1/4 of space.
3. `NC3_irrelevant_history` — local cue 100% sufficient, history pure noise (must not emit spurious historical dependency).
4. `NC4_unrepresentable` — hidden latent coin flip unobservable via state, history, or probes.
5. `NC5_obs_equiv_conflict` — two conflicting rules identical on training data, separable only by paid distinguishing probe.
6. `NC6_cyclic_deadend` — `u → v → u` trap with no valid exit (must halt within budget without oscillating infinitely).

### Suite 7 — Independent Ablations (`ablations`, Section 12)
Remove one mechanism at a time on Suite 1 (`K=128, N=10_000` and `K=8, N=100`):
`abl_no_direction`, `abl_no_weights`, `abl_no_prob`, `abl_no_recurrent`, `abl_no_feedback`, `abl_no_conditional`, `abl_no_discovery`, `abl_no_revision`, `abl_no_composed`, `abl_no_history`, plus transfer deletions `abl_del_relevant`, `abl_del_unrelated`, `abl_shuffled_weights`.

---

## 4. Competitors (Equal Privileges Audit)

Every arm receives identical: observations, primitives, public types, callable guards, proposal operators, experiment/probe interface, verifier, attempt/probe/memory caps, and timing harness.

1. `indexed_ref` — deterministic type+guard postings, exact fallback, zero learning
2. `cue_last_winner` — F95 strongest baseline: sparse last winner per `(stage, local_cue)`
3. `history_cache` — exact full-history key lookup + fallback
4. `prob_strength` — smoothed empirical $p_i / c_i$ ranking per cue + fallback
5. `learned_policy` — online linear/logistic contextual scoring policy over `(stage, feature_pair)` with $p/c$ ranking
6. `decision_tree` — greedy ID3 information-gain tree over all observable attributes, rebuilt on contradiction
7. `rule_induction` — sequential-covering conjunctive guard learner induced from counterexamples
8. `state_refinement` — CEGAR-style partition refinement (splits abstract state only on observed contradiction with smallest separating predicate)
9. `active_automata` — version-space learner with entropy-reduction paid distinguishing probes
10. `cegis_memo` — counterexample-guided conjunctive synthesis with memoized subprograms
11. `factor_bp` — local factor-graph message passing over small candidate attribute factors (with cycle check)
12. `concept_ard` — Concept Autonomous Relational Discovery: typed derived postings + sparse hint + recurrent feedback loop with cycle guard + contradiction-triggered trace-derived candidate distinction discovery + bounded active probe + well-founded revision + type-role structural abstraction

---

## 5. Primary Pricing & Statistical Protocol

- **Primary priced cost (per episode, matching `docs/f95/protocol.md`):**
  $$\text{price\_ms} = \text{process\_cpu\_ms} + 1.0 \times \text{num\_external\_probes}$$
  Includes setup/indexing amortization, failed attempts, feature scans, discovery, proof/outcome verification, maintenance, and persistence/serialization bookkeeping.
- **Secondary metrics (reported separately, never folded silently):**
  - Wall-clock ms (`time.perf_counter()`)
  - Raw process CPU ms (`time.process_time()`)
  - Peak memory (`tracemalloc`) and serialized policy bytes (`pickle`/`json`)
  - Verified solution coverage (`solved / total`)
  - Relationship discovery accuracy & false relationship acceptance rate
  - Candidate attempts, search expansions, activation events, primitive executions, verification calls, oscillation/cycle detections
  - Adaptation recovery episodes after environmental change
  - Cumulative break-even episode vs. `cue_last_winner` and vs. strongest conventional learner
- **Execution hygiene:** Rotate arm execution order, repeat **3 times** per `(seed, arm)`, aggregate median across repetitions per seed (yielding `n = 32` paired seed observations), then compute **paired bootstrap with 5,000 draws** (seeded deterministically with `bootstrap_seed = 95005`). Report median paired savings %, 95% CI `[lo, hi]`, and all censored/unresolved episodes.

---

## 6. Explicit Acceptance Criteria (Milestones A–E)

Each milestone is evaluated **independently** — passing A or B never implies C, D, or E.

| Milestone | Criterion (all required to PASS) |
|---|---|
| **A — Autonomous relational acquisition** | On Suite 1 & Suite 2 (`F1, F2, F5, F6, F7`), `concept_ard` independently discovers missing conditional relationships absent from its initial graph, achieves **≥ 95%** discovery accuracy, **0%** invalid verified claims, and **0** unsupported certainty claims on `NC1–NC5`. |
| **B — Recurrent reasoning** | On Suite 1 & `F4_intermediate_result`, intermediate computed results dynamically redirect subsequent selection; `abl_no_recurrent` and `abl_no_feedback` drop verified coverage by **≥ 25 percentage points**; `NC6_cyclic_deadend` halts cleanly in 100% of seeds. |
| **C — Scalable selection** | Across `N = 100 → 100,000` (1,000× growth) on Suite 5, `concept_ard` inspects **< 5%** of total library concepts per query (at `N=100,000`), and warm selection CPU grows **< 10×** (sublinear in `N`), while total setup + maintenance cost is reported honestly alongside `type_guard_index`. |
| **D — Cumulative discovery** | On Suite 3 (`F_cum`), all 3 distinct dependencies (A, B, C) are autonomously discovered across changing stages; deleting A, B, or C degrades subsequent acquisition cost by **≥ 15%** (paired 95% CI > 0) while deleting an unrelated link causes **< 5%** penalty; and `full_chain` beats `raw_evidence_only` and `final_only` on paired cost or coverage. |
| **E — Independent economic advantage** | On Suite 1 (`K=128, N=10,000`), `concept_ard` achieves **exact verified coverage parity** with the strongest equally privileged conventional learner, **0 invalid claims**, **≥ 20% median paired cumulative priced savings** with **95% bootstrap CI lower bound > 0**, **≥ 10% transfer penalty** from deleting a relevant learned link, and **< 5% penalty** from unrelated deletion. **Reject distinctiveness if any conventional baseline matches or beats `concept_ard` (i.e., CI crosses 0 or savings < 20%).** |
