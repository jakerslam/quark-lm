# Concept AutoResearch Cycle 58 — Emergent Relational Intelligence & Fundamental Abstraction

Baseline: `dfc5a06` / `d0c0486` (Astra pre-58 investigation) · **Experimental only — zero production or Quark Core edits** (per Astra pre-58 directive).

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle58` · Raw data: [concept_autoresearch_cycle58.json](concept_autoresearch_cycle58.json).

## 1. Operational Definition & Four Encoding Hypotheses

**Definition:** *A relationship is a constraint or correspondence among distinguishable roles, operating under particular conditions and supported by deduplicated evidence.*

| Hypothesis | Verdict | Evidence |
|---|---|---|
| A — Explicit hardcoded primitives | **Keep minimal trusted set only** | Naming a relation (`CAUSES`, `CONTAINS`) grants no inference rule by itself |
| B — Typed addressable connections | **Retain (with D)** | `0.25 µs` role-directed lookup at `10,000` distractors |
| C — Emergent topology alone | **Insufficient** | Identical chain topology (`alpha` vs `beta`) cannot separate transitive from intransitive rules |
| **D — Acquired relational concepts (+ B)** | **Strongest supported** | `RelationPropertyRecord` acquires transitivity/symmetry/reflexivity from evidence, generalizes to unseen chains, and drops to `unknown` under ablation |

## 2. Experimental Results

### Experiment 1 — Identical Topology, Different Meaning (Decisive Pilot)

| Stage | Result |
|---|---|
| Stage 1 (no endpoint evidence — leakage check) | **`s1_abstains=True`** (`R(n1,n3) = unknown`, converse `= unknown`) |
| Stage 3 — `rel:alpha` unseen `R(x,z)` / converse | `true` (`learned_transitivity`) / `false` (`refuted_converse`) |
| Stage 3 — `rel:beta` unseen `R(x,z)` / converse | `false` (`refuted_transitivity`) / `false` (`refuted_converse`) |
| Stage 3 — `rel:gamma` (ambiguous twin) `R(x,z)` | **`unknown`** (`unverified_transitivity`) |
| Stage 4 — Selective ablation (remove `transitive`) | **`alpha R(x,z)` drops to `unknown`** |
| Stage 6 — 3-hop closure using acquired property | **`p0 → p3` derived (`True`)** |
| Duplicate-episode evidence check | **`dedup=True`** (`pos_trans` unchanged) |

### Experiment 2 — Cross-Domain Shared Invariant (No Name Supplied)

Unlabeled `(x, y)` pairs from Ohm's law (`12/R`), fraction value (`10/x`), travel time (`60/s`), plus negative controls linear (`2x`) and signed quadratic (`x²`):
- **Discovered cluster:** `['fraction_y_vs_x', 'ohms_law_I_vs_R', 'travel_t_vs_s']` — both negative controls cleanly excluded (**`True`**).
- **4th unseen domain transfer (Boyle's law `P*V = 24`):** predicted **`4`** at `V=6` (**`True`**).
- **Boundary check (`V = 0`):** cleanly rejected (`zero_safe=True`).

### Experiment 3 — Relationship-Conditioned Selection & Order-Independent Quantification

- Reversed insertion order invariance (`ANY`, `ALL`, `UNIQUE_ONE`): **`order_invar=True`**.
- `UNIQUE_ONE` fan-out > 1: returns **`ambiguous`** (`unique_ambig=True`), fixing the insertion-order `rel_via` defect.
- Keyed direction-preserving lookup at `10,000` distractors: `CONTAINS(?, sugar) = ['cake']`, `CONTAINS(sugar, ?) = ['sucrose']` in **`0.25 µs`**.

### Experiment 4 — Logical Integrity & Autonomous Causal Discrimination

- **Logical implication (`v → w → z`):** `v → z` = **`true`**, converse `z → v` = **`unknown`** (`logic_integrity_ok=True`; unlicensed converse is unwarranted, *not* assumed false!).
- **Autonomous causal synthesis** (World A `Y=X` vs World B `Y=U`, identical `(0,0,0), (1,1,1)` obs):
  - Consistent hypotheses enumerated from 2-var grammar: **`['Y=U', 'Y=X', 'Y=X_and_U', 'Y=X_or_U']`** (`underdet=True`).
  - Chosen intervention: **`(U=0, do X=1)`** (`int=[0, 1]`).
  - World A (`out=1`) vs World B (`out=0`) survivors are **disjoint** (`causal_disjoint=True`), while honestly preserving uneliminated rivals (`Y=X_or_U` / `Y=X_and_U`) until a 2nd probe!

### Experiment 5 — Domain-General Behavioral Diversity (96 Slots, Zero Boolean Hacks)

| Generator | Unique Behaviors / 96 Slots | Ratio |
|---|---:|---:|
| Raw generic BFS | `26 / 96` | 1.00× |
| **Domain-general behavioral-signature dedup** | **`96 / 96`** | **`3.69×`** |

## 3. Honest Limitations & Cycle 59 Recommendations

- **Not yet integrated into production:** `RelationPropertyRecord`, set-valued quantification adapter, and behavioral-signature deduplication remain experimental in `autoresearch_cycle58.py` pending review.
- **Pilot scale:** Experiment 1 used small clean chains and binary predicates; Experiment 4 used a 2-bit causal grammar. No noisy observations, large multi-seed world-pair CI intervals, or non-finite-domain proofs were attempted yet.
- **Cross-domain invariant scope:** `product_constant` detects exact `x*y = c` inverse proportionality; richer continuous/approximate invariants (power laws, conditional reversals, noisy data) remain open.
- **Cycle 59 recommendations (awaiting review):**
  1. Promote `RelationPropertyRecord` + order-independent quantification (`ANY/ALL/UNIQUE_ONE`) into `concept/ontology/` and `concept/world/knowledge_engine.py` behind clean opt-in APIs.
  2. Wire domain-general behavioral-signature deduplication into `interleaved_candidate_stream` and re-benchmark on the full **Cycle 57 Boolean 80/60 suite**!
  3. Expand identical-topology & causal-intervention pilots to **5 seeds × 20 noisy/ambiguous worlds** with multi-probe sequential disambiguation.
