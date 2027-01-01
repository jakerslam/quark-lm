# Foundations 119 · Exact events and safe elimination

[Cycle 119 results](../c119/README.md) · [Interval code](../c119/intervals.py) · [Conventional integer control](../c119/controls.py)

For integer wait length k, an idle trajectory is x(k) = x(0) + k d in each slot. Its validity through k follows from an initially valid state, a valid endpoint, and coordinatewise monotonicity. Ordinary actions do not apply idle effects during execution.

## Interval construction

Intersect a closed integer domain with the following constraints.

1. Wait duration is nonnegative and remains within the global horizon. Every idle slot must remain inside its box.
2. An action start or finish satisfies its inclusive timing bounds. The duration is fixed and its finish must also meet the horizon.
3. Each guard restricts the affine expression of its slot. For nonzero slope compute the exact rational crossing. An inequality uses the appropriate floor or ceiling according to slope sign. Equality accepts an integral crossing only. Zero slope is a constant test.
4. Each action effect must produce a legal state: an increment shifts the intercept and a constant assignment sets the slope to zero. Untouched slots retain their legal pre-action bound.
5. Goal conjunctions restrict the same idle trajectory independently of actions.

Take the smallest left endpoint among nonempty action and goal intervals. Unknown optional actions are separated using the known and all-enabled graphs. There is no rounding approximation. The optimized integer control rewrites each inequality as d k ≤ c and uses integer division directly.

## Why a positive jump is sound

At a fixed state and time, the idle trajectory is deterministic. Before the first feasible action or goal, every reachable continuation is another valid idle tick. A jump replaces this forced prefix, with exactly the same endpoint and elapsed time. If no event exists there can be no useful continuation along that idle ray. At a decision point the candidate expands legal actions and the next idle tick. Exact time/state duplicate handling remains in force. The compression does not rely on a larger charge dominating smaller charge, or any clock-based equivalence between different pairs.

The proof applies separately within each availability graph. It preserves feasibility, optimum and replayable timing. Search-cap outcomes may differ because a macro consumes one expansion. Any capped result still has to distinguish exhausted from infeasible. The two extreme availability graphs retain their monotonic inclusion, including for zero-duration actions. Unknown initial values remain unresolved.

## Interior counterexample

A reset is legal throughout the tested interval. It takes one time unit and resets a rising resource to zero. An exit at absolute time 5 requires resource value two. Only starting the reset at time 2 works. A planner that jumps between eligibility changes of the reset can miss the only valid plan. The safe planner retains each potential departure once any action is legal. The reviewer constructed 24 further strictly interior examples. [Executable negative controls](../c119/adversarial.py) · [Reviewer checks](../c119/independent-review.md)

## Witness validity

A compressed idle event gives integral start and end timestamps and a positive length. There are no gaps between events. A constant signed idle update has bounds-valid intermediate ticks if its endpoints are valid. Ordinary action replay still checks its full guard, effects, duration and deadline. The independent review found that a preliminary verifier accepted fractional timestamps through arithmetic equality. The corrected verifier enforces exact integer times and rejects that witness. Model outputs were never fractional. Unit replay and reconstruction are exercised separately.

There is no proof here for nonlinear idle effects, automatic events, concurrency, time-varying availability observations or a policy over uncertain readings. The operational runtime continues enumerating when idle changes state. The experimental proof is a reusable guard-admissibility calculation, with conventional execution parity and a recorded dense-workload loss.
