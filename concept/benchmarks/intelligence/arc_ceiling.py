"""Cycle 7 — Progressive Intelligence Difficulty Ceiling (Levels 1-6) on 4x4 colored grids.

Deliberately introduces object-specific (Level 4), conditional (Level 5), and depth-4
variable-length (Level 6) transformations to FIND where the current 8-op BFS solver fails
and diagnose the exact missing cognitive mechanism at each breaking point.
"""

from dataclasses import dataclass
import random

from concept.benchmarks.intelligence.arc_procedural import (
    PRIMITIVE_OPS,
    Grid,
    _compose,
    _random_grid,
    flip_h,
    rot90,
)


def _apply_only_color(g: Grid, target_color: int, fn) -> Grid:
    """Level 4 helper: transform ONLY cells of `target_color` while leaving all others fixed."""
    extracted = tuple(tuple(v if v == target_color else 0 for v in row) for row in g)
    transformed = fn(extracted)
    H, W = len(g), len(g[0])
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


def _cond_color_present(g: Grid, trigger_color: int, fn_true, fn_false) -> Grid:
    """Level 5 helper: apply `fn_true` iff `trigger_color` appears in grid, else `fn_false`."""
    present = any(trigger_color in row for row in g)
    return fn_true(g) if present else fn_false(g)


@dataclass(frozen=True)
class CeilingTask:
    task_id: str
    level: int
    level_name: str
    demos: tuple[tuple[Grid, Grid], ...]
    test_in: Grid
    test_out: Grid


def generate_ceiling_tasks(seed: int = 77) -> list[CeilingTask]:
    rng = random.Random(seed)
    tasks: list[CeilingTask] = []

    def _build(tid: str, level: int, lname: str, fn, cond_fn=None) -> CeilingTask:
        demos = []
        for di in range(4):
            gi = _random_grid(rng, 4, 4)
            if cond_fn is not None:
                # Guarantee both branches appear across demos
                gi = cond_fn(gi, di % 2 == 0)
            demos.append((gi, fn(gi)))
        ti = _random_grid(rng, 4, 4)
        return CeilingTask(tid, level, lname, tuple(demos), ti, fn(ti))

    # Level 1: Single op (4 tasks)
    for n in ("rot90", "flip_h", "shift_r", "swap_12"):
        tasks.append(_build(f"L1_{n}", 1, "single_op", PRIMITIVE_OPS[n]))

    # Level 2: 2-op compositions (4 tasks)
    for p in (("rot90", "flip_h"), ("flip_v", "swap_23"), ("gravity", "rot90"), ("shift_d", "swap_12")):
        tasks.append(_build(f"L2_{'_'.join(p)}", 2, "two_op", _compose(p, PRIMITIVE_OPS)))

    # Level 3: 3-op compositions (4 tasks)
    for p in (
        ("rot90", "flip_h", "swap_12"),
        ("gravity", "rot90", "swap_12"),
        ("flip_v", "shift_r", "swap_23"),
        ("shift_d", "swap_23", "rot90"),
    ):
        tasks.append(_build(f"L3_{'_'.join(p)}", 3, "three_op", _compose(p, PRIMITIVE_OPS)))

    # Level 4: Object-specific transformations (transform ONLY color k, leave others fixed!)
    for col, fn in ((1, rot90), (2, flip_h), (3, rot90), (1, flip_h)):
        tasks.append(_build(
            f"L4_only_c{col}_{fn.__name__}", 4, "object_specific",
            lambda g, c=col, f=fn: _apply_only_color(g, c, f),
        ))

    # Level 5: Conditional transformations (if trigger color present -> fn_a else fn_b)
    def _force_presence(g: Grid, want_present: bool, col: int = 3) -> Grid:
        if want_present:
            rows = [list(r) for r in g]
            rows[0][0] = col
            return tuple(tuple(r) for r in rows)
        return tuple(tuple(0 if v == col else v for v in r) for r in g)

    for col in (3, 2, 1, 3):
        tasks.append(_build(
            f"L5_cond_c{col}", 5, "conditional",
            lambda g, c=col: _cond_color_present(g, c, rot90, flip_h),
            cond_fn=lambda g, wp, c=col: _force_presence(g, wp, c),
        ))

    # Level 6: Depth-4 compositions (beyond depth=3 BFS budget cliff!)
    for p in (
        ("rot90", "shift_r", "swap_12", "gravity"),
        ("flip_v", "swap_23", "rot90", "shift_d"),
        ("gravity", "swap_12", "flip_h", "shift_r"),
        ("shift_d", "rot90", "swap_23", "flip_v"),
    ):
        tasks.append(_build(f"L6_{'_'.join(p)}", 6, "depth4_comp", _compose(p, PRIMITIVE_OPS)))

    return tasks
