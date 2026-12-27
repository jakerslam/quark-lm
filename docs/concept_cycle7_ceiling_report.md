# Quark Concept — Cycle 7 Report: The Intelligence Ceiling Campaign

**Baseline:** `0990e43` (Cycle 6)
**Reproduction command:** `python3 -m concept.benchmarks.autoresearch_cycle7`
**Executed Artifacts (all measured, zero fabricated numbers):**
- `docs/concept_intelligence_ceiling.json` (Track 1 — Levels 1–6 ceiling)
- `docs/concept_cumulative_120.json` (Track 2 — 120-problem dynamic library learning)
- `docs/concept_neural_grid_golf.json` (Track 3 — fair neural Grid Golf)
- `docs/concept_semantic_codec.json` (Track 4 — bidirectional Semantic Codec v0)
- `docs/concept_autoresearch_cycle7.json`

---

## Track 1 — Progressive Difficulty Ceiling (8-op BFS, `depth ≤ 3`, `evals ≤ 700`)

| Level | Challenge | Exact Grid Solve | Mean Evals | Status | Failure Autopsy |
|---|---|---:|---:|---|---|
| **L1** | Single op | **1.000** | `3.2` | PASS | — |
| **L2** | Two-op composition | **1.000** | `38.0` | PASS | — |
| **L3** | Three-op composition | **1.000** | `275.2` | PASS | — |
| **L4** | Object-specific (`rot90` only color `k`) | **`0.000`** | `584.0` | **CEILING HIT** | Missing **object-scoped masking operator** (`apply(op, where=mask)`) |
| **L5** | Conditional (`if color present → A else B`) | **`0.000`** | `584.0` | **CEILING HIT** | Missing **branching operator** (`if(pred, op_a, op_b)`) |
| **L6** | Depth-4 composition | **`0.000`** | `584.0` | **CEILING HIT** | Exceeds flat `depth=3` BFS budget (solvable via **macro reuse**) |

---

## Track 2 — 120-Problem Cumulative Intelligence (Dynamic Library Learning)

Same solver starts with the 8 primitives (**zero preloaded macros**), dynamically caches discovered `2op` macros as it solves problems, and is compared against an identical stateless fresh solver:

| Problem Bucket | Fresh Mean Evals | Cumulative Mean Evals | Speedup |
|---|---:|---:|---:|
| `1–20` | `63.0` | `58.4` | `1.08×` |
| `21–40` | `125.1` | `122.8` | `1.02×` |
| `41–60` | `157.2` | `116.7` | `1.35×` |
| `61–80` | `115.5` | `30.6` | **`3.77×`** |
| `81–100` | `126.3` | `59.7` | `2.12×` |
| **`101–120`** | `171.3` | **`27.9`** | **`6.13×`** |
| **Overall (120)** | `126.4` | **`69.4`** | **`1.82×`** (`+34` macros learned) |

**Result:** Clear, measured cumulative learning curve — solving earlier problems makes problems `101–120` **`6.13×` cheaper** to solve!

---

## Track 3 — Fair Neural Intelligence Golf (`4×4` grids, 200 train / 100 unseen test)

| Task | Model | Params | Exact Full-Grid Acc | Cell Acc |
|---|---|---:|---:|---:|
| `rot90` | **`quark_symbolic_0param`** | **`0`** | **`1.000`** | **`1.000`** |
| `rot90` | `mlp_~1k` | `1,354` | `0.000` | `0.597` |
| `rot90` | `mlp_~10k` | `9,868` | `0.930` | `0.995` |
| `rot90` | `mlp_~100k` | `99,136` | `0.990` | `0.999` |
| `gravity` | **`quark_symbolic_0param`** | **`0`** | **`1.000`** | **`1.000`** |
| `gravity` | `mlp_~1k` | `1,354` | `0.000` | `0.712` |
| `gravity` | `mlp_~10k` | `9,868` | **`0.090`** | `0.838` |
| `gravity` | `mlp_~100k` | `99,136` | **`0.100`** | `0.856` |

**Result:** On non-local conditional transformation **`gravity`**, even a **99,136-parameter MLP** trained on 200 examples solves only **10%** of unseen `4×4` grids exactly (`0.100`), whereas Quark solves **100% (`1.000`)** with **`0` neural parameters**.

---

## Track 4 — Quark Semantic Codec v0 (`concept/codec/semantic_codec.py`, Zero LLM)

- Rule round-trip (`English → PersistentRule → English → PersistentRule`): **`1.000`**
- Relation parsing (`"BoxA contains BoxB."`): **`True`**
- Epistemic rendering (`TRUE` / `UNKNOWN` / `DISPUTED`): **`True`**
  - `"Yes, F is true (3 step(s))."`
  - `"Unknown: insufficient evidence to determine F."`
  - `"Disputed: F is both derived and explicitly negated."`

---

## Next Priorities (Cycle 8)
1. **Break L4 & L5** with the *minimal* general additions identified by Track 1's autopsy: `apply_masked(color, op)` and `if_branch(pred, op_a, op_b)`.
2. **Break L6 (depth 4)** using Track 2's cumulative macro library (zero extra BFS depth!).
3. Run bounded evaluation on real public **ARC-AGI-1** development tasks using the expanded operator library.
