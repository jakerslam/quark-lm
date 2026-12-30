# Cycle 95 — Autopsy, Initial Inventory & Researcher-Supplied Bias Audit

## 1. Historical Autopsy: Where Concept Failed to Select Efficiently

Synthesized directly from repository records (`docs/square/`, `docs/competition92/`, `docs/c93/`, `docs/c94/`, `docs/f95/`, and Cycles 78–87 on `main` at `10ba197`):

| System / Cycle | Verified Achievement | Exact Bottleneck / Failure Mode |
|---|---|---|
| **Genesis** (`acd98ad5`) | 54 descriptor records, single-pass signed property clauses, set ops, BFS reachability | No feedback path: derived consequences did not feed subsequent rules (16-edge chain stopped at depth `1`). No general variable joins. |
| **Square One** (`9af979e`) | Feedback recovered 100 missed multi-step proofs; static necessary-input grouping cut 100k-record query from `544 ms → 0.251 ms` | Repeated consideration of inactive rules dominated cost; conventional derived index nearly matched ontology. |
| **Competition92** (`ed29936`) | Forward/reverse postings gave `9 µs` at 10 branches up to 100k rules | Symmetric wide fan-out collapsed selection: `10,000` alternatives cost `6,727 µs` (`3,274` examinations for a 4-edge proof). |
| **Plasticity93** (`94dc96e`) | Contextual routing achieved `1.0` eval on transfer/reversal/insertion | Ranking inspected all `128` weights per request; dense EMA (`12.064 ms`) lost to sparse `last_winner` (`4.782 ms`, `2.5×` cheaper). |
| **Cycles 78–87** (`main` `10ba197`) | O(1) cert indexes, incremental org (`175.2×` local vs rebuild), verified 4-gen proof composition (`4/4` vs direct `2/4` at `max_steps=160`) | Conventional postings scaled `3.71×` vs production `21.7×` over `100×` diverse growth (C86); lookup classifier tied reflection identically (`astra/reflect`); deterministic macro beat Concept `46–69×` on 4-gen frontier and `3.99×` on `K=128` lifecycle CPU (C87). |
| **Expressiveness94** (`e7559a5`) | Functionally complete Boolean basis + synchronous feedback (bounded) + tape construction (conditional universality) | Expressiveness alone does not tell the system *which* observation to seek, *which* rule is missing, or *when* a conclusion is justified. |
| **Foundations95** (`5ea7491`) | Intermediate output redirected stage lookups (`3` attempts vs `186.56` scan at `N=10k, K=128`) | Cue schema was researcher-supplied; `last` (`0.795 ms`) beat `prob` (`4.596 ms`) and `joint` (`0.878 ms`); autonomous discovery of a *missing* relational schema remained completely open. |

**Core recurring failure pattern:**
1. **Missing feedback / missing schema:** when local observable state aliases distinct required actions, updating weights or recalling a single cue winner oscillates forever.
2. **Whole-population scanning:** scoring/copying every candidate in a wide bucket (`K=128`, `10,000`) swamps savings from fewer executions.
3. **Unfavorable economics vs. simple null baselines:** adding elaborate weights/reflection/proof-splicing overhead routinely loses to sparse contextual memory or deterministic indexing/macros unless the extra mechanism solves a problem those null baselines *structurally cannot solve*.

---

## 2. Initial Learner Knowledge Inventory (Cycle 95)

Every learner starts with **strictly identical** initial knowledge:

- **Primitive Boolean & finite-algebra operations (fixed across all tasks, no task-specific primitives):**
  - `PRIM_ID`, `PRIM_NOT`, `PRIM_AND`, `PRIM_OR`, `PRIM_XOR`, `PRIM_EQ`, `PRIM_NAND`
  - `PRIM_ROT_L`, `PRIM_SWAP`, `PRIM_MASK`, `PRIM_PARITY`, `PRIM_MOD4_STEP`
  - (In Suite 5 scaling, `N` executable compositions/variants built from the same finite operator family with distinct parameters/ports and public type tags.)
- **Initial relational graph:**
  - Empty learned edge set (`learned_edges = {}`).
  - Only **static public type postings** (`type_in → list[concept_id]`) and **static callable precondition guards** derived directly from each concept's signature (available equally to every arm).
- **Initial history/feature access:**
  - Publicly observable current state dictionary `s` (opaque attribute names like `a0, a1, ...` — **NO** semantic names like `causal_flag` or `answer_cue`!).
  - Public episode trace list `h` containing previously executed concepts' public type tags, port indices, and computed output values (plus any paid probe responses).
  - Distractor attributes and irrelevant historical records are mixed identically alongside causal attributes.

---

## 3. Researcher-Supplied Representational Biases (Explicit Audit)

In the spirit of radical honesty, here is **every** piece of structure supplied by the harness (none of it conceals task answers, and ALL of it is shared identically by every competitor):

1. **Finite typed attribute-value interface:** States are flat dicts of finite-valued public attributes (`a0..am`), and traces are finite lists of `(stage, op_type, out_val)` records. The learner does *not* invent the concept of "variable" or "history list" from raw pixels/bytes.
2. **Candidate predicate language:** All inductive learners (`decision_tree`, `rule_induction`, `state_refinement`, `active_automata`, `cegis_memo`, `factor_bp`, `concept_ard`) share the **exact same** atomic predicate generator: equality tests on public state attributes, public history fields (`prev_op_type`, `prev_out_parity`, `prev_out_mod4`), and public intermediate outputs, plus conjunctions (`AND`) up to bounded depth `3` (for conjunctive learners). No learner receives the true causal feature subset!
3. **Exact verification oracle & feedback:** Each executed attempt returns exact `(ok, actual_output, mismatch)` against the hidden ground-truth transition law. In the real world, verification is often noisy or expensive; here we charge CPU + `1.0 ms` per paid external probe and keep verification calls counted separately.
4. **Probe menu:** The environment exposes a generic menu of finite diagnostic probes (e.g., testing candidate predicate bit/mode queries) with opaque IDs `p0..pr`, costing `1.0 ms` each. No probe label reveals which attribute matters.
5. **Structural role normalization on transfer:** When moving from acquisition to disjoint-ID transfer, learners receive the public `op_type` (e.g., `T0..T7`) and port index (`port_0..port_m`) of each concept, **not** a mapping between old IDs and new IDs. All learners that abstract over public types get identical access to those tags.
6. **Single-environment Python harness:** Timing uses CPython `time.process_time()`. Constants (e.g., dict hashing vs. list scans) reflect CPython overhead rather than hardware-optimal code.

**What is NOT supplied to any learner:**
- Which attribute(s) or history entry differentiates paired aliased states.
- Whether history is relevant or pure noise.
- Whether the task requires a single condition, a conjunction, an equivalence, or is unlearnable/ambiguous.
- Which composed procedure cancels/inverts another.
- When an environmental substitution, withdrawal, or cost reversal occurs.
- Which of the two admissible routes remains valid after withdrawal.
- Any task-specific operator, macro, or target concept ID.
