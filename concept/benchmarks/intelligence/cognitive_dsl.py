"""Typed general-purpose cognitive primitives & leak-free synthesis solver (Cycle 8, Phase 2).

Adds three minimal general-purpose cognitive combinators (NO puzzle-specific answers!):
  1. SELECT + APPLY : `apply_masked(g, color, op)`     — transform only cells matching `color`
  2. IF             : `if_color_present(g, c, op_t, op_f)` — branch on predicate `c in g`
  3. REPEAT         : `repeat_op(g, op, n)`             — bounded iterative application

Also provides honest primitive-operation instrumentation (`op_counter`) counting every
atomic grid operation executed during candidate evaluation and macro expansion.
"""

from collections import deque
from dataclasses import dataclass
from typing import Callable

from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS, Grid


@dataclass
class OpCounter:
    programs_evaluated: int = 0
    primitive_ops_executed: int = 0


def apply_masked(g: Grid, target_color: int, fn: Callable[[Grid], Grid], counter: OpCounter | None = None) -> Grid:
    """APPLY(fn, SELECT(g, color == target_color)) — preserves unselected cells and background."""
    extracted = tuple(tuple(v if v == target_color else 0 for v in row) for row in g)
    transformed = fn(extracted)
    if counter is not None:
        counter.primitive_ops_executed += 1
    H, W = len(g), len(g[0])
    if not transformed or len(transformed) != H or len(transformed[0]) != W:
        return g
    out = []
    for r in range(H):
        row = []
        for c in range(W):
            if transformed[r][c] != 0:
                row.append(transformed[r][c])
            elif g[r][c] == target_color:
                row.append(0)
            else:
                row.append(g[r][c])
        out.append(tuple(row))
    return tuple(out)


def if_color_present(
    g: Grid,
    trigger_color: int,
    fn_true: Callable[[Grid], Grid],
    fn_false: Callable[[Grid], Grid],
    counter: OpCounter | None = None,
) -> Grid:
    """IF(color_present(g, trigger_color), fn_true, fn_false)."""
    present = any(trigger_color in row for row in g)
    if counter is not None:
        counter.primitive_ops_executed += 1
    return fn_true(g) if present else fn_false(g)


def repeat_op(g: Grid, fn: Callable[[Grid], Grid], count: int, counter: OpCounter | None = None) -> Grid:
    cur = g
    for _ in range(count):
        cur = fn(cur)
        if counter is not None:
            counter.primitive_ops_executed += 1
    return cur


@dataclass(frozen=True)
class ProgramNode:
    """Structured AST node tracking expanded primitive depth (NOT opaque closure)."""
    name: str
    sub_ops: tuple[str, ...]  # flattened primitive sequence for honest op counting

    def execute(self, g: Grid, lib: dict[str, Callable[[Grid], Grid]], counter: OpCounter) -> Grid:
        cur = g
        for s in self.sub_ops:
            cur = lib[s](cur)
            counter.primitive_ops_executed += 1
        return cur


def solve_bfs_instrumented(
    demos: tuple[tuple[Grid, Grid], ...],
    test_in: Grid,
    library: dict[str, tuple[Callable[[Grid], Grid], int]],  # name -> (fn, expanded_prim_cost)
    max_depth: int = 3,
    max_evals: int = 700,
) -> tuple[Grid | None, tuple[str, ...] | None, OpCounter]:
    """Leak-free BFS synthesis: NEVER reads `test_out`, counts exact primitive ops executed."""
    counter = OpCounter()
    names = list(library.keys())
    queue: deque[tuple[str, ...]] = deque((n,) for n in names)

    def _run_seq(g: Grid, seq: tuple[str, ...]) -> Grid:
        cur = g
        for n in seq:
            fn, cost = library[n]
            cur = fn(cur)
            counter.primitive_ops_executed += cost
        return cur

    while queue:
        prog = queue.popleft()
        counter.programs_evaluated += 1
        if counter.programs_evaluated > max_evals:
            return None, None, counter
        matched = True
        for inp, out in demos:
            if _run_seq(inp, prog) != out:
                matched = False
                break
        if matched:
            return _run_seq(test_in, prog), prog, counter
        if len(prog) < max_depth:
            for n in names:
                queue.append((*prog, n))
    return None, None, counter


def solve_cognitive_staged(
    demos: tuple[tuple[Grid, Grid], ...],
    test_in: Grid,
    base_lib: dict[str, tuple[Callable[[Grid], Grid], int]],
    colors: tuple[int, ...] = (1, 2, 3),
    max_depth: int = 3,
    max_evals: int = 700,
) -> tuple[Grid | None, str | None, OpCounter]:
    """General-purpose staged cognitive solver:
      Stage 1: Direct/macro BFS composition (covers L1-L3 & L6 via macro reuse!)
      Stage 2: Scoped object/color masking `APPLY(op, SELECT(color))` (covers L4!)
      Stage 3: Conditional branching `IF(color_present, op_t, op_f)` (covers L5!)
    Zero access to `test_out` at every stage.
    """
    pred, prog, c1 = solve_bfs_instrumented(demos, test_in, base_lib, max_depth=max_depth, max_evals=max_evals)
    if pred is not None:
        return pred, f"seq({','.join(prog or ())})", c1

    total = OpCounter(c1.programs_evaluated, c1.primitive_ops_executed)
    # Stage 2: SELECT + APPLY (scoped color mask over general spatial ops)
    scoped_ops = ("rot90", "flip_h", "flip_v", "shift_r", "shift_d")
    for col in colors:
        for op_name in scoped_ops:
            fn = PRIMITIVE_OPS[op_name]
            total.programs_evaluated += 1
            if all(apply_masked(inp, col, fn, total) == out for inp, out in demos):
                return apply_masked(test_in, col, fn, total), f"APPLY({op_name}, SELECT(color=={col}))", total

    # Stage 3: IF(color_present, op_t, op_f) — splits demos by predicate automatically!
    branch_ops = ("rot90", "flip_h", "flip_v", "shift_r", "shift_d", "swap_12", "swap_23", "gravity")
    for col in colors:
        pos_demos = [(i, o) for i, o in demos if any(col in r for r in i)]
        neg_demos = [(i, o) for i, o in demos if not any(col in r for r in i)]
        if not pos_demos or not neg_demos:
            continue
        op_t_found = None
        for op_name in branch_ops:
            fn = PRIMITIVE_OPS[op_name]
            total.programs_evaluated += 1
            total.primitive_ops_executed += len(pos_demos)
            if all(fn(i) == o for i, o in pos_demos):
                op_t_found = op_name
                break
        if op_t_found is None:
            continue
        op_f_found = None
        for op_name in branch_ops:
            fn = PRIMITIVE_OPS[op_name]
            total.programs_evaluated += 1
            total.primitive_ops_executed += len(neg_demos)
            if all(fn(i) == o for i, o in neg_demos):
                op_f_found = op_name
                break
        if op_f_found is not None:
            res = if_color_present(test_in, col, PRIMITIVE_OPS[op_t_found], PRIMITIVE_OPS[op_f_found], total)
            return res, f"IF(present({col}), {op_t_found}, {op_f_found})", total

    return None, None, total
