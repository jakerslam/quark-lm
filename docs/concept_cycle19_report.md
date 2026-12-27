# Quark Concept — AutoResearch Cycle 19 Report: Experience-Driven Intelligence & Recursive Learning

**Baseline:** `3172770` (Cycle 18)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)

## Summary of Executed Results

### Gate A — Experience-Assisted Acquisition (`0 / 10 / 30` eps × 3 seeds, fixed `b=250`)
Marginal acquisition challenge on **unfamiliar 2-step & 3-step compositions (`color=7`, `color=8`)** never seen in acquisition:

| Episodes | Mean Tokens | Fresh (`b=250`) | Acquisition-Isolated (`b=250`) | **Experience-Assisted (`b=250`)** | Live `CALL` Solves |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.0 | `0.00` (`250.0c`) | `0.00` (`250.0c`) | **`0.00`** (`250.0c`) | 0 |
| 10 | 4.0 | `0.00` (`250.0c`) | `0.00` (`250.0c`) | **`0.17`** (`223.5c`) | **1** |
| 30 | 8.7 | `0.00` (`250.0c`) | `0.00` (`250.0c`) | **`0.33`** (`245.0c`) | **2** |

> **Decisive finding:** Under the exact same `250`-candidate budget, both the **Fresh** and **Acquisition-Isolated** learners stayed at **`0.00`** at every checkpoint. Only the **Experience-Assisted** learner climbed monotonically (**`0.00 → 0.17 → 0.33`**) by retrieving and executing its own previously acquired abstractions via live `CALL` expressions!

### Gate B — Dependency-Selective Execution & Competitive Interleaving
- Active frontier contained **only** `['tok:root_AB']` (dependencies `tok:xform`, `tok:place` excluded from search).
- Execution with `exec_lib=full_lib` succeeded (`ok=True`).
- Execution without closure (`token_lib=frontier_only`) explicitly raised `KeyError` (`missing_raises=True`).
- Competitive interleaving (`interleave_tokens=True` in [compositional_solver.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/concept/tokens/compositional_solver.py#L100-L179)) prevents acquired tokens from starving foundational primitives.

### Gate C — Genuine Learned Cross-Domain Abstraction Transfer
- Source domain (**numeric sequences**): anti-unified `FILTER_MAP('gt_3', 'mul_10')` and `FILTER_MAP('even', 'add_5')` into **`FILTER_MAP(?v0, ?v1)`**.
- Target domain (**visual `SceneObject`s**): bound `('area_ge_4', 'recolor_9')` directly to the learned template without rewriting it (`num_ok=True`, `vis_ok=True`).

## Honest Limitations & Next Bottleneck
- `assisted` hit `0.33` at `ep=30` — the 3-step challenge still requires deeper recursive chaining during the diverse curriculum itself (plus **autonomous relational acquisition** directly on the diverse stream so external ARC object tasks can benefit).
- External ARC remains unchanged from Cycle 18 (`7/50` Dev, `1/50` V1, `3/50` V2, `6/50` V3).
