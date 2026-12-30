# Cycle 98 — Preregistered Experimental Protocol
## Topology-First Compositional Relevance

- **Status:** PREREGISTERED (locked prior to harness build and confirmatory seed draw)
- **Branch:** `cycle98/topology-first-relevance` (branched from `origin/astra/topology97` at `b7362c1`)
- **Production baseline (untouched):** `main` at `10ba197`
- **Predecessors:** Cycle 94 (`e7559a5`), Foundations 95 (`5ea7491`), Cycle 95 (`384b3fd`), Cycle 96 (`463c46f`), Foundations 97 (`ae0a929`), Foundations 97B (`72d22af`), Cycle 97 (`b7362c1`)

---

## 1. Central Hypothesis & Separation Rule

> **H0 (null):** Acquired topology provides no discovery improvement beyond degree-matched random edges once candidate execution costs are equalized; any apparent savings come from faster rejection of unsuccessful candidates or from conventional n-gram/library indexing.
>
> **H1 (experimental):** Organizing executable concepts through Level 0 topology (shared primitives, shared subexpressions, inherited compositional connectivity, verified experience) reduces **candidates proposed before the first verified unfamiliar solution** — independently of execution speed — and supports 3-generation causally dependent acquisition (`A → B → C`) without introducing unnecessary specialized machinery.

**Mandatory separation rule (Section 6):**
- **Primary selection metric:** `proposals_to_first_verified` (`1.0` equalized unit per candidate tested, zero discount for compiled execution of rejected candidates!).
- **Execution metrics (reported separately):** primitive vector steps, compiled cache hits, rejected saved steps, CPU ms breakdown (build, maintenance, traversal, verification, serialization), persistent bytes, peak `tracemalloc` bytes.
- Every competitor receives identical primitives, terminal verifier (`0..15` behavior check, zero intermediate reward), rotating persistent negative exclusion, whole-program caching, and budgets.

---

## 2. Development vs. Confirmatory Split

- **Development seeds:** `DEV_SEEDS = [2001, 2002, 2003, 2004]`
- **Confirmatory seeds:** `32` independent seeds derived via `sha256(f"quark-c98-confirmatory-v1:{i}")[:8] mod (2^31 - 1)` for `i in 0..31`, saved to `docs/c98/seeds.json` **only after** independent pre-execution review returns `APPROVE_FOR_LOCK`.
- **Execution hygiene:** `3` rotated-order repetitions per `(seed, arm)` for timed suites, aggregated by seed median before `5,000`-draw paired bootstrap (`bootstrap_seed = 98005`). Failed locked runs preserved untouched; diagnostics kept strictly separate.

---

## 3. Seven Preregistered Experimental Suites

### Suite 1 — Topology-Only Tournament (`Level 0`, Milestone A)
- Fixed catalog of `M = 512` distinct depth-4 programs over 8 total 4-bit primitives; fixed executor, learning rule, and BFS/neighbor-then-rotating-fallback policy. **Change ONLY `adj`.**
- All non-empty topologies matched to the **same mean degree `d = 8`** (exact edge count `E` verified by `verify.py`). `degree_matched_random` uses Maslov–Sneppen degree-preserving edge rewiring of `shared_subexpr`.
- Arms: `no_topology`, `random_edges`, `degree_matched_random`, `shared_primitive`, `shared_subexpr`, `verified_experience`, `functional_equiv`, `hierarchical_comp`.
- Evaluates `64` sequential unfamiliar sibling queries per seed (sharing `2–3` ops / subexpr motif with prior anchor) AND `32` misleading-similarity queries.

### Suite 2 — Compositional Relevance, Inherited Connectivity & Applicability (`Levels 0 vs 2 vs 3`, Milestones B & D)
- Phase 1 acquires composite `C_1` (length-3 motif). Phase 2 tests unfamiliar targets containing `C_1` (plus misleading single-primitive decoys) under **equalized candidate cost (`1.0` per proposal)**.
- Arms: `no_inherited_links`, `inherited_topology_L0`, `comp_derived_applicability_L2`, `explicit_applicability_L3`, `conv_ngram_posting` (conventional inverted subexpr index, equal privileges!).

### Suite 3 — 3-Generation Causal Cumulative Acquisition (`A → B → C`, Milestone F)
- Genuine program synthesis over the 8 total 4-bit primitives (`0..15` terminal verification, **ZERO** hardcoded parity/mask/answer keys!).
- **Gen 1 (`A`):** length-2 composition `(p_a, p_b)` discovered from raw search (`8^2 = 64`).
- **Gen 2 (`B`):** length-4 composition containing `A` (`(p_c, *A, p_d)` — raw depth-4 = `4,096`).
- **Gen 3 (`C`):** length-6 composition containing `B` (`(p_e, *B, p_f)` — raw depth-6 = `262,144`, intractable under cap `600` without promotion!).
- **Equalized proposal cap:** `600` candidates per generation (`1.0` unit/proposal).
- All 9 arms (mandatory Section 21 ablations):
  `full_acquired_topology`, `drop_composite_A`, `drop_composite_B`, `drop_edges_keep_exec`, `drop_exec_keep_topology`, `drop_strength_keep_conn`, `degree_matched_random_repl`, `raw_obs_only`, `conventional_lib_grammar`.

### Suite 4 — Dense Unfamiliar Competition, Intrinsic Goal Direction & Conductivity (Milestone C)
- `K ∈ {64, 256, 1024}` distinct plausible unfamiliar alternatives, including misleading high-strength decoys, indirect 2-hop targets, and shifting objectives.
- Every arm gets persistent scoped negative exclusion (C97 lesson!).
- Arms: `forward_only_excl`, `backward_only_excl`, `bidir_topo_intersection`, `sparse_local_pref_excl`, `boltzmann_exp_R_T`, `conv_ngram_index_excl`.

### Suite 5 — Dense Meaningful Scaling, Proliferation & Retirement (Milestone H)
- `N ∈ {100, 1_000, 10_000, 100_000}` concepts crossed with meaningful dense degree `d ∈ {4, 16, 64}` (at `N=100,000`, `d ∈ {4, 16}` measured explicitly and `d=64` checked/extrapolated transparently!) + streaming edge turnover & obsolescence.
- Arms: `uncapped_topology`, `capped_lru_retire` (bounded degree `d_max`, rare-capability pinning, contradiction pruning), `conv_inverted_ngram`.

### Suite 6 — Eight Negative Controls
1. `NC1_random_topology` — random graph matches `no_topology` (no spurious lift).
2. `NC2_misleading_similarity` — decoys share 3/3 primitives with anchor, target shares 0 (fallback still solves!).
3. `NC3_irrelevant_acquired` — irrelevant acquired composites do not inflate proposals beyond tolerance or break accuracy.
4. `NC4_unlearnable_random_target` — target behavior absent from catalog → `unresolved`, `0` false claims.
5. `NC5_unobservable_distinction` — contradictory identical visible inputs → `abstained`, `0` false claims.
6. `NC6_unrepresentable_solution` — target outside primitive basis → `unresolved`, `0` false claims.
7. `NC7_struct_ident_func_diff` — noncommutative swap `(a, b)` vs `(b, a)` behaves differently (syntax match never claims equivalence!).
8. `NC8_no_topo_advantage` — uniform i.i.d. target independent of prior anchor → topology lift `≈ 0%`.

### Suite 7 — Complete Lifecycle Economics & Obsolescence Horizon (Milestone G)
- Primary realized utility formula (zero double-counting):
  $$U(K) = C_{\text{without } K} - C_{\text{with } K} - C_{\text{acquisition}} - C_{\text{maintenance}}$$
- Pricing reported in **both** (a) primary `process_cpu_ms + 0.01 * proposals_to_first_verified` (reflecting equalized proposal cost plus real lifecycle CPU: build + traversal + maintenance + verification + credit + retirement + serialization) AND (b) pure `process_cpu_ms` separately!
- Two horizons: `persistent_related_64` (64 related tasks) and `obsolete_shift_12` (motif turns obsolete at task 12 — tests negative utility before break-even!).

---

## 4. Preregistered Acceptance Milestones (A–H, Evaluated Independently)

| Milestone | Quantitative Pass Criterion |
|---|---|
| **A — Topological relevance** | In Suite 1, best Level-0 meaningful topology (`shared_subexpr`, `hierarchical_comp`, or `shared_primitive`) reduces median `proposals_to_first_verified` by **`≥ 25%`** vs. `degree_matched_random` (paired 95% CI lo > 0) under identical executor, edge count, and degree sequence. |
| **B — Compositional acquisition benefit** | In Suite 2, `inherited_topology_L0` reduces equalized `proposals_to_first_verified` by **`≥ 25%`** vs. `no_inherited_links` (95% CI lo > 0), persisting when execution costs are strictly `1.0` per candidate. |
| **C — Intrinsic selection** | In Suite 4 at `K=1,024`, `bidir_topo_intersection` or `forward_only_excl` achieves **`≥ 95%`** verified coverage with **`≥ 40%`** fewer proposals than `conv`? No — vs. unindexed rotating fallback / global rescoring (`boltzmann_exp_R_T`), inspecting `< 20%` of the `K=1,024` bucket per warm/guided hit. |
| **D — Architectural efficiency** | Either Level 0 (`inherited_topology_L0`) achieves within **`5%`** of Level 3 (`explicit_applicability_L3`) on equalized proposals (meaning Level 3 is **unnecessary!**), OR Level 3 beats Level 0 by **`≥ 15%`** on **both** proposals and total priced lifecycle cost (justifying its extra machinery). Reported separately as `L0_sufficient` vs `L3_justified`! |
| **E — Autonomous structural discovery** | In Suite 3, Gen 1 (`A`) is discovered from raw primitives (`100%` of seeds) with zero supplied target location and `0` invalid claims, and Suite 6 `NC4/NC5/NC6` return `0` false claims. |
| **F — Cumulative intellectual acquisition** | In Suite 3, all 3 generations (`A, B, C`) solve `≥ 90%` of seeds under equalized cap `600`, `drop_composite_A` degrades Gen 2 (`B`) proposals by **`≥ 25%`** (95% CI lo > 0), `drop_composite_B` degrades Gen 3 (`C`) proposals by **`≥ 25%`** (95% CI lo > 0), AND `drop_edges_keep_exec` degrades proposals by **`≥ 15%`** vs `full_acquired_topology` (separating topology from executable consolidation!). |
| **G — Independent economic advantage** | In Suite 7 (`persistent_related_64`), at non-inferior verified coverage (lower 95% CI ≥ 0 pp), best topology arm achieves **`≥ 20%`** lower cumulative priced cost (95% CI lo > 0) than the strongest equally privileged conventional baseline (`conv_ngram_index_excl` / `conv_lib_grammar`). **Reject distinctiveness if conventional matches or beats it!** |
| **H — Scalable maintenance** | In Suite 5 (`N = 100 → 100,000` at dense `d=16`), `capped_lru_retire` keeps median active degree `≤ d_max`, warm local traversal CPU growth **`< 10×`**, and lower persistent memory than `uncapped_topology` while preserving rare verified capabilities (`100%` recall on pinned rare test). |
