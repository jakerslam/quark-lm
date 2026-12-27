# Quark Concept — AutoResearch Cycle 18 Report: Unified Compositional Intelligence & Generalization

**Baseline:** `c108463` (Cycle 17)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)

## Summary of Executed Results

| Gate / Experiment | Metric | Result |
|---|---|---:|
| **Gate A — Unified Executable `CALL`** | Single `CognitiveTokenLibrary`, live trace | **`[('CALL','tok:higher_AB'), ('CALL','tok:obj_xform'), ('REL_LOCAL',...), ('CALL','tok:obj_place'), ('REL_PLACE',...)]`** |
| Cross-process JSON restore + missing-dep test | Fresh subprocess, zero PyTorch | **`ok=True`, `missing_dep_raises=True`, `torch=False`** |
| **Gate B — Multi-Entity & Conditional** ([multi_entity.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/perception/multi_entity.py)) | Fam1 (`area_ge_3 -> 8`) / Fam2 (same-shape copies) | **`unseen=True (12 c)` / `6` cells recolored (`both_matched=True`)** |
| **Gate C — Cumulative Curve (`0/10/30` eps × 3 seeds)** | Tokens · `rel@b25` (cands) · `global@b25` | **`0.0`→`1.000 (19.0c)` · `2.3`→`0.000 (25.0c)` · `8.3`→`1.000 (4.3c)` (`global=0.800`)** |
| **Gate D — Cross-Domain Transfer Pilot** | Shared `filter_map_collection` (numeric + visual) | **`numeric_ok=True` / `visual_ok=True`** |
| External ARC Dev 50 (leak-free) | Baseline vs `+multi_entity` | **`7/50` vs `7/50` (`new=[]`)** |

## Key Scientific Findings

### 1. Unified Executable `CALL` Is Now Genuinely Live
Relational and grid capabilities now live in **one `CognitiveTokenLibrary`** and execute through **one `execute_expr()` interpreter**. Deleting `tok:obj_xform` causes `tok:higher_AB` to raise `KeyError` immediately — proving `CALL` is a live executable dependency, not copied metadata.

### 2. Fixing First-Pair Clustering Unlocked Real Multi-Seed Accumulation (`0 → 2.3 → 8.3` Tokens!)
`promote_fortified()` previously compared only `(uniq[0], uniq[1])` inside each AST skeleton cluster, stalling at **`0.0` tokens** whenever the first two discovered programs had different ops. Scanning representative pairs inside each cluster produced our **first genuine 3-seed cumulative curve**:
- **`ep=0`:** `0.0` tokens, `rel@b25 = 1.000` (`19.0` candidates)
- **`ep=10`:** `2.3` tokens — transient negative transfer (`rel@b25 = 0.000`) from early broad `op`-templates competing ahead of `rot90`
- **`ep=30`:** **`8.3` generalized abstractions** — `rel@b25` rebounds to **`1.000` in `4.3` candidates (`4.4×` faster than `ep=0`!)** while `global@b25` dips to `0.800` (exposing the need for tighter contextual gating once a library reaches ~10 tokens).

### 3. Honest External ARC Status
ARC Dev 50 held at **`7/50`** (`new=[]`, `0` regressions) under the strict leak-free protocol.
