# DreamCoder & Stitch Research Acquisition & Comparison (Cycle 33)

## Primary References

1. **DreamCoder** — Ellis et al. (2020/2021), *DreamCoder: Bootstrapping Inductive Program Synthesis with Wake-Sleep Library Learning*, `https://arxiv.org/abs/2006.08381`, `https://github.com/ellisk42/ec` (MIT License).
2. **Stitch** — Bowers et al. (2023), *Top-Down Synthesis for Library Learning*, `https://arxiv.org/abs/2211.16605` (MIT License).

## Mechanism-by-Mechanism Acquisition Assessment

| Mechanism | Cognitive Problem | Principle | Concept Status | Practical Integration |
|---|---|---|---|---|
| **Best-first cost-guided enumeration** | Avoid exhausting budget on deep/expensive branches | Priority queue ordered by `(cost, depth)` / log-probability | **Cycle 33 (implemented)** in `unified_scheduler.py` | Bounded heap interleaving primitives, acquired `CALL`s, and derived inverses |
| **Compression-based library learning (MDL / Stitch)** | Prevent redundant abstractions from bloating search | Select abstractions maximizing `ΔDL = old_cost − (template + bindings)` | Existing in `recursive_library.py:factor()` & `canonical_dag.py` | Reuse existing hash-consed DAG + `prune_intern_pool()` |
| **Higher-order functional abstraction** | Learn reusable combinators (e.g., `twice(f, x)`) | Lambda / `INVOKE` over callable parameters | Existing `INVOKE` in `recursive_library.py` & `learn_composition()` | Future cycle: expand beyond unary callable ops once scheduler stabilizes |
| **Type-directed / constraint filtering** | Skip incompatible ops before execution | Prune ops violating type/arity/polarity/range constraints | **Cycle 33 (implemented)** (`constraint_guided` mode) | Zero-cost filter on observable demo bounds & exact arity/domain |
| **Neural recognition model (DreamCoder Sleep)** | Guide search probabilities from examples | Train small neural model predicting op probabilities | **Deferred** (Core stays frozen) | Optional future Core role once native scheduler ceiling is isolated |
| **E-graphs / equality saturation** | Preserve equivalent rewrites without premature pruning | Maintain equivalence classes (`egg`) | Partial: cost-diverse bank (`Term`) | Deferred; bounded structural diversity sufficient at current scale |

## Concept vs DreamCoder

| Dimension | Concept | DreamCoder |
|---|---|---|
| **Representation** | Content-addressed canonical DAG (schema v32, runtime hash-consed) | Typed λ-calculus ASTs |
| **Library learning** | Continuous online `factor()` + `FamilyIndex` + semantic roles | Batch sleep-phase compression over solved corpus |
| **Search scheduling** | Unified forward/backward agenda with derived `linear_form()` inverses | Top-down best-first enumeration over learned PCFG |
| **Neural dependency** | **Zero** (pure Python, Core optional) | Requires trained recognition neural net for hardest benchmarks |
| **Persistence & provenance** | Full lossless schema v32 (evidence, journal, exact `original`, events) | Lightweight program corpus |
| **Current advantage** | Inspectable, lossless provenance, zero-neural, exact rational backward inversion | Stronger demonstrated benchmark scale via learned PCFG + λ-calculus compression |
