"""ARC-inspired procedural nonlinguistic grid reasoning environment & program-synthesis solver (Cycle 6, Phase 3).

Generates input/output colored grid demonstrations (no transformation IDs exposed!)
across single operators, 2-op compositions, and held-out 3-op compositions.
Evaluates **exact full-grid match**, cell-level accuracy, candidate programs evaluated,
and **library-learning reuse** (adding discovered 2-op fragments to a persistent library).
"""

from collections import deque
from dataclasses import dataclass
import random
from typing import Callable


Grid = tuple[tuple[int, ...], ...]
GridOp = Callable[[Grid], Grid]


def rot90(g: Grid) -> Grid:
    H, W = len(g), len(g[0])
    return tuple(tuple(g[H - 1 - r][c] for r in range(H)) for c in range(W))


def flip_h(g: Grid) -> Grid:
    return tuple(tuple(reversed(row)) for row in g)


def flip_v(g: Grid) -> Grid:
    return tuple(reversed(g))


def translate_r(g: Grid) -> Grid:
    return tuple(row[-1:] + row[:-1] for row in g)


def translate_d(g: Grid) -> Grid:
    return g[-1:] + g[:-1]


def recolor_1_2(g: Grid) -> Grid:
    swap = {1: 2, 2: 1}
    return tuple(tuple(swap.get(v, v) for v in row) for row in g)


def recolor_2_3(g: Grid) -> Grid:
    swap = {2: 3, 3: 2}
    return tuple(tuple(swap.get(v, v) for v in row) for row in g)


def gravity_down(g: Grid) -> Grid:
    H, W = len(g), len(g[0])
    cols = []
    for c in range(W):
        nz = [g[r][c] for r in range(H) if g[r][c] != 0]
        cols.append([0] * (H - len(nz)) + nz)
    return tuple(tuple(cols[c][r] for c in range(W)) for r in range(H))


PRIMITIVE_OPS: dict[str, GridOp] = {
    "rot90": rot90,
    "flip_h": flip_h,
    "flip_v": flip_v,
    "shift_r": translate_r,
    "shift_d": translate_d,
    "swap_12": recolor_1_2,
    "swap_23": recolor_2_3,
    "gravity": gravity_down,
}


@dataclass(frozen=True)
class GridTask:
    task_id: str
    split: str                                     # "1op", "2op", "3op_ood"
    demos: tuple[tuple[Grid, Grid], ...]           # input -> output pairs
    test_in: Grid
    test_out: Grid
    true_program: tuple[str, ...]                  # hidden from solver!


def _random_grid(rng: random.Random, H: int = 4, W: int = 4) -> Grid:
    return tuple(tuple(rng.choice([0, 0, 1, 2, 3]) for _ in range(W)) for _ in range(H))


def _compose(op_names: tuple[str, ...], lib: dict[str, GridOp]) -> GridOp:
    def _fn(g: Grid) -> Grid:
        cur = g
        for n in op_names:
            cur = lib[n](cur)
        return cur
    return _fn


def generate_arc_procedural_tasks(seed: int = 42) -> list[GridTask]:
    rng = random.Random(seed)
    names = list(PRIMITIVE_OPS.keys())
    tasks: list[GridTask] = []

    def _make_task(tid: str, split: str, prog: tuple[str, ...]) -> GridTask:
        fn = _compose(prog, PRIMITIVE_OPS)
        demos = []
        for _ in range(3):
            gi = _random_grid(rng, 4, 4)
            demos.append((gi, fn(gi)))
        ti = _random_grid(rng, 4, 4)
        return GridTask(tid, split, tuple(demos), ti, fn(ti), prog)

    # 1-op tasks (all 8 primitives)
    for n in names:
        tasks.append(_make_task(f"1op_{n}", "1op", (n,)))

    # 2-op tasks (16 distinct non-trivial pairs)
    pairs = [
        ("rot90", "flip_h"), ("rot90", "swap_12"), ("flip_v", "shift_r"),
        ("shift_d", "swap_23"), ("gravity", "rot90"), ("swap_12", "swap_23"),
        ("flip_h", "shift_d"), ("rot90", "gravity"), ("shift_r", "swap_12"),
        ("flip_v", "swap_23"), ("gravity", "swap_12"), ("rot90", "shift_r"),
        ("flip_h", "swap_23"), ("shift_d", "gravity"), ("swap_12", "rot90"),
        ("flip_v", "gravity"),
    ]
    for i, p in enumerate(pairs):
        tasks.append(_make_task(f"2op_{i}", "2op", p))

    # 3-op UNFAMILIAR composition tasks (12 held-out triples built from the 8 primitives!)
    triples = [
        ("rot90", "flip_h", "swap_12"),
        ("flip_v", "shift_r", "swap_23"),
        ("gravity", "rot90", "swap_12"),
        ("shift_d", "swap_23", "rot90"),
        ("swap_12", "swap_23", "flip_h"),
        ("flip_h", "shift_d", "gravity"),
        ("rot90", "shift_r", "swap_23"),
        ("flip_v", "swap_23", "shift_d"),
        ("gravity", "swap_12", "flip_h"),
        ("rot90", "gravity", "shift_r"),
        ("shift_r", "swap_12", "rot90"),
        ("flip_v", "gravity", "swap_12"),
    ]
    for i, t in enumerate(triples):
        tasks.append(_make_task(f"3op_{i}", "3op_ood", t))
    return tasks


def solve_program_bfs(
    task: GridTask,
    library: dict[str, GridOp],
    max_depth: int = 3,
    max_evals: int = 600,
) -> tuple[Grid | None, tuple[str, ...] | None, int]:
    """Breadth-first enumerative program synthesis over `library` using ONLY demos."""
    evals = 0
    names = list(library.keys())
    queue: deque[tuple[str, ...]] = deque((n,) for n in names)

    while queue:
        prog = queue.popleft()
        evals += 1
        if evals > max_evals:
            return None, None, evals
        fn = _compose(prog, library)
        if all(fn(inp) == out for inp, out in task.demos):
            return fn(task.test_in), prog, evals
        if len(prog) < max_depth:
            for n in names:
                queue.append((*prog, n))
    return None, None, evals
