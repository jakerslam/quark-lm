# Cycle 98 — Initial Architectural Inventory & Researcher-Supplied Knowledge Audit

## 1. Initial Substrate Inventory

- **Fundamental computational primitives (`8`):** `rotl1`, `swap2`, `xor5`, `xorA`, `add3`, `add7`, `inv_bits`, `sq_mix` on `0..15` (`{0..15} -> {0..15}`).
- **Fundamental relational primitives (`1`):** `link(u, v)` (optional direction & scalar weight in Level 1 only).
- **Initial acquired composites:** `∅` (empty).
- **Initial learned topology:** `∅` (empty; fixed topologies compared strictly in Suite 1, acquired online in Suites 2–7).
- **Execution loop (`4` rules):** `expand` (propose next unexcluded neighbor / rotating fallback), `verify` (terminal 16-input behavior check, zero intermediate oracle), `exclude` (scoped persistent negative exclusion), `commit` (cache verified program + optional composite promotion / edge wiring).
- **Specialized controllers / task-specific mechanisms:** `0`.

## 2. Researcher-Supplied Knowledge Audit

What IS supplied equally to every competitor:
1. The fixed 8-primitive basis over finite domain `0..15`.
2. Terminal-only full-domain behavior verification (`all(prog(x) == target(x) for x in range(16))`), which is very informative compared to partial noisy observations.
3. The candidate program catalog in Suites 1, 2, 4, 5, and 6 (and compositional depth grammar in Suite 3).
4. Persistent rotating negative exclusion (validated by Cycle 97's diagnostic — given to **every** baseline equally, never withheld!).
5. Whole-program execution caching (given equally!).
6. Pre-registered edge budget `E` / mean degree `d` in Suite 1 (matching controls fairly).

What is **NOT** supplied to any learner:
1. Which target program solves the query (zero ID hints, zero target locations).
2. Which intermediate composite (`A` or `B`) should be promoted in Suite 3 (`A` and `B` must be discovered from raw terminal search).
3. Which primitives or subexpressions will matter on future unfamiliar sibling tasks vs. misleading similarities.
4. When a motif becomes obsolete in Suite 7.
5. Any task-specific macro, heuristic distance, or feature partition naming the causal coordinates.

## 3. Known Historical Lesson Carried Forward (from C95–C97)

- **C95 (`384b3fd`):** Autonomous conjunctive guard discovery works, yet `concept_ard` lost `-10.26%` to CEGAR (`state_refinement`) and Suite 3 hardcoded `found_u = ep["x"] & 1` (not true synthesis).
- **C96 (`463c46f`):** Contextual cache tied `refine` (`-0.014%`); `planner` had a `+1 mod 8` stale-`skip` bug (`54.97 → 37.66` fixed); `dense` `0/3,072` was a `cap=10` artifact.
- **F97 (`ae0a929`):** Persistent binary negative exclusion (`γ=0`) beats continuous conductivity/decay/softmax/ACO; dynamic Fenwick sampling scales $\Theta(\log K)$ vs $\Theta(K)$ linear/alias rebuild.
- **C97 (`b7362c1`):** Pressure compilation cut execution steps `27.84%` on sibling transfer, **yet `13,543.25 / 13,889.38 = 97.51%` of saved steps occurred on rejected candidates** (0% reduction in `proposals_to_first_verified`!), and whole-program compilation beat pressure by `10.56%`. Cycle 98 attacks **proposal selection** directly.
