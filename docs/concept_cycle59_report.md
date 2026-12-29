# Concept AutoResearch Cycle 59 — Recursive Relational Acquisition & Emergent Abstraction

Baseline: `db807bf` (Cycle 58) · **Experimental only — zero production or Quark Core edits** (Cycle 58's logical integrity fix was applied directly to `concept/benchmarks/autoresearch_cycle58.py`).

*Artifact availability note:* Astra's separate-workspace `post58_*` files listed in §4 (`docs/post58_findings.md`, `post58_relations.py`, `post58_invariants.py`, `post58_boolean.py`, JSONs, `test_post58.py`) were not present in this working tree. Cycle 59 independently implements and reproduces the core relational algebra, invariant synthesis, Boolean diversity/wider-search comparison, and epistemic integrity checks from scratch.

Reproduce: `python3 -m concept.benchmarks.autoresearch_cycle59` · Raw data: [concept_autoresearch_cycle59.json](concept_autoresearch_cycle59.json).

## 1. Logical Integrity Defect Fixed (`autoresearch_cycle58.py`)

In Cycle 58, `RelationPropertyRecord.query_pair()` returned `"false"` for unrelated pairs when universal transitivity or symmetry was refuted. **Fixed:**
- Refuting universal transitivity (`R(a,b), R(b,c), ¬R(a,c)`) now yields **`"unknown"`** (`universal_transitivity_refuted`) on unrelated pairs — never implicit `false`.
- Refuting universal symmetry now yields **`"unknown"`** (`universal_symmetry_refuted`) on unrelated reverses.
- Conflicting direct evidence (`(x,y)` in both positive and explicit negative sets) now returns **`"contradictory"`**.
- Finite samples remain **`epistemic_status="hypothesis"`**.
- Audit result: **`all_passed=True`**.

## 2. Recursive Relational Acquisition (5 Seeds, 3 Gens — Pure `ExprNode`, Zero Detectors!)

Using only `REL`, `ID`, `CONV`, `COMP`, `INTER`, `SUBSET` over `ExprNode`:
- **Gen 1 autonomously synthesized:** **`SUBSET(COMP(REL('R'), REL('R')), REL('R'))`** ($R \circ R \subseteq R$)
- **Held-out validation:** **`200/200` positive graphs passed, `200/200` negative controls rejected**.

**Gen 2 (`C = COMP(B, CONV(B))`, 5 seeds, full exam accounting):**

| Arm | Seeds | Target Exams | Source Exams | Total Exams |
|---|---:|---:|---:|---:|
| `A_no_prop_ablation` | 0/5 | 10 | 0 | 10 |
| `B_wrong_sym_prop` | 0/5 | 10 | 0 | 10 |
| `C_reuse_acquired_trans` | **5/5** | **5** | 10 | **15** |
| `D_all_short_props` | 5/5 | 20 | 10 | 30 |
| **`E_autonomous_req_select`** | **5/5** | **5** | 10 | **15** |
| `F_wider_primitive_B` | 5/5 | 225 | 0 | 225 |

- **`E_autonomous_req_select`** (ranks candidates by observed 2-hop composition witness without any target ID) matches Oracle `C_reuse_acquired_trans` (**`5/5`, `15` total exams incl. source cost** vs **`225` primitive search = `−93.3%`**).
- **Gen 3 (`D = COMP(C, C)`, honest partial result):** **`2/5`** seeds passed the strict `g2_neg` counterexample filter (because `COMP(C, C)` on 3 random non-transitive negative graphs happened not to expose a violation; the benchmark was not tweaked!).

## 3. Autonomous Arithmetic Invariant Synthesis (No Templates Supplied)

Depth-2 `ExprNode` grammar over `(x, y, ADD, SUB, MUL)`:

| Hidden Law | Synthesized Invariant | Constant | Evals | Unseen Point OK |
|---|---|---:|---:|---|
| `y = 12/x` | `MUL(VAR('x'), VAR('y'))` | `12` | 7 | **True** |
| `y = 12/x - x` | `MUL(VAR('x'), ADD(VAR('x'), VAR('y')))` | `12` | 42 | **True** |
| `y = 2x + 1` | `ADD(VAR('x'), SUB(VAR('x'), VAR('y')))` | `-1` | 12 | **True** |

## 4. Boolean Utilization Autopsy (3-Var, 30 Targets)

| Method | Unique Funcs | Direct Hit /30 | 1-Join Reachable /30 |
|---|---:|---:|---:|
| `raw_96` | 26 | 24/30 | 30/30 |
| `behavior_dedup_96` | **96** | **30/30** | 30/30 |
| `wider_raw_200` | 44 | **30/30** | 30/30 |

Consistent with Astra's post-58 finding: **wider raw search (`200` slots) matches `behavior_dedup_96`'s `30/30` direct hit**, though `behavior_dedup_96` delivers `2.18×` more unique behaviors inside `96` slots. Behavioral dedup should remain optional until it beats wider ordinary search on total wall-clock cost on harder targets.

## 5. Honest Limitations & Cycle 60 Recommendations

- **Not yet integrated into production:** the `ExprNode` relational algebra evaluator and autonomous `SUBSET` synthesizer remain experimental pending review.
- **Gen 3 filter sensitivity:** `2/5` seeds passed because the random `g2_neg` graphs didn't consistently violate `D ∘ D ⊆ D`. Future runs should generate explicit targeted counterexample graphs for derived compositions.
- **Next steps for Cycle 60 (awaiting review):**
  1. Promote the tiny `ExprNode` relational algebra (`REL/ID/CONV/COMP/SUBSET`) + Cycle 59 `unknown`/`contradictory` semantics into a single shared module used by `concept/ontology/` and `concept/world/knowledge_engine.py`.
  2. Test **multi-generation autonomous selection** across genuinely different relation families (orders, equivalences, partial maps, non-transitive graphs) with distractor pools of 20+ acquired properties.
  3. Wire the Cycle 59 invariant synthesizer into `concept/tokens/requirements.py` as an alternative non-polynomial descriptor provider.
