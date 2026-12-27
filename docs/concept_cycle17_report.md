# Quark Concept — AutoResearch Cycle 17 Report: Relational Intelligence & Cognitive Generalization

**Baseline:** `22a9018` (Cycle 16)  
**Architecture Principles:** [concept_core_architecture_principles.md](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/concept_core_architecture_principles.md)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)

## Summary of Executed Results

| Gate / Experiment | Metric | Result |
|---|---|---:|
| **Gate A — Operational Relational Synthesis** ([relational_engine.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/perception/relational_engine.py)) | Same-color disconnected objects, unseen config | **`REL_SEQ(LOCAL(largest, rot90), REL(next_to_right, ref=smallest))`** (`unseen=True`, `14` cands) |
| Explicit ambiguity & bounds checks | Tied objects / out-of-bounds placement | **`AmbiguousSelection=True` / `InvalidOperation=True`** |
| **Gate B — Independent Acquisition** | Family A (`transform`) / Family B (`place`) | **`FamA (2 cands)` / `FamB (13 cands)`** |
| Pure-JSON cross-process restore (`482 B`) | Fresh subprocess, zero PyTorch | **`ok=True`, `cands=3`, `torch=False`** |
| **Gate C — Novel Composition (`FamA + FamB`)** | Experienced vs Fresh relational search | **`3 cands` vs `14 cands` (`4.67×` speedup!)** |
| Consolidated composite capability | `rel:comp_AB` dependencies | **`['rel:famA_transform', 'rel:famB_place']`** |
| External ARC Dev 50 (strictly leak-free) | Baseline vs `+relational` | **`7/50` vs `7/50` (`new=[]`)** |

## Key Scientific Findings

### 1. Concept Now Reasons Over Independent Entities (Not Just Colors)
In Gate A, every scene contained **two disconnected objects sharing the exact same color** (a large L-shape and a smaller distractor), plus a separate reference dot — varying colors, L-orientation, positions, and canvas sizes (`8×9`, `9×10`, `10×11`). Color-based masking cannot isolate the target object; Concept's typed pipeline (`Grid → TypedScene → ObjectSet → Object → Position/Vector → TypedScene → Grid`) autonomously discovered the correct relational program in `14` candidates and solved the unseen configuration with zero oracle.

### 2. Two Independently Acquired Capability Families Compose Into a Novel Program
Unlike earlier linear chains (`G1 → G2 → G3`), Cycle 17 acquired two distinct capability families independently:
- **Family A (`rel:famA_transform`):** local rotation of the selected largest entity.
- **Family B (`rel:famB_place`):** relative placement (`next_to_right`) against the smallest reference entity.

On a novel combination never present in either acquisition family, Concept autonomously composed **`REL_SEQ(CALL(rel:famA_transform), CALL(rel:famB_place))`** in **`3` candidates vs `14` fresh (`4.67×` speedup)** and consolidated it into `rel:comp_AB`.

### 3. Honest External ARC Check (`7/50 → 7/50`, `new=[]`)
No historical ARC Dev 50 task regressed and none newly matched the current 1-target relational vocabulary (`local_op + rel_op`). Real ARC object tasks commonly require **multi-object iteration (`FOR_EACH`), ray/line drawing, conditional recoloring by property, or pattern repetition** — the clear next expressive step for Cycle 18.
