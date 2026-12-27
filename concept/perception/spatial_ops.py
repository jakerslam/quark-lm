"""General-purpose spatial grid & object-centric operations + global search budget (Cycle 13, P0.4/P1).

Replaces silent shape-mismatch no-ops with explicit `InvalidOperation` results.
All operations are general-purpose geometric / relational transformations — zero ARC-specific hacks.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from typing import Callable

from concept.perception.objects import Grid, SceneObject, extract_objects


@dataclass(frozen=True)
class InvalidOperation:
    """Explicit failure sentinel when an operation cannot be applied cleanly."""
    reason: str


@dataclass
class SearchBudget:
    """Shared global budget across every stage of the cognitive solver pipeline."""
    max_candidates: int = 1000
    candidates_evaluated: int = 0
    primitive_ops_executed: int = 0
    object_extractions: int = 0
    relation_extractions: int = 0
    parameter_bindings: int = 0
    retrievals: int = 0
    abstraction_expansions: int = 0
    verifications: int = 0
    max_queue_size: int = 0

    def exhausted(self) -> bool:
        return self.candidates_evaluated >= self.max_candidates

    def charge_candidate(self, n: int = 1) -> bool:
        if self.candidates_evaluated + n > self.max_candidates:
            self.candidates_evaluated = self.max_candidates
            return False
        self.candidates_evaluated += n
        return True

    def to_dict(self) -> dict[str, int]:
        return {
            "max_candidates": self.max_candidates,
            "candidates_evaluated": self.candidates_evaluated,
            "primitive_ops_executed": self.primitive_ops_executed,
            "object_extractions": self.object_extractions,
            "relation_extractions": self.relation_extractions,
            "parameter_bindings": self.parameter_bindings,
            "retrievals": self.retrievals,
            "abstraction_expansions": self.abstraction_expansions,
            "verifications": self.verifications,
            "max_queue_size": self.max_queue_size,
        }


# --- General Grid / Canvas Operations (dimension-preserving & dimension-changing) ---

def rot90_rect(g: Grid) -> Grid:
    h, w = len(g), len(g[0])
    return tuple(tuple(g[h - 1 - r][c] for r in range(h)) for c in range(w))


def rot180(g: Grid) -> Grid:
    return tuple(tuple(reversed(row)) for row in reversed(g))


def rot270_rect(g: Grid) -> Grid:
    h, w = len(g), len(g[0])
    return tuple(tuple(g[r][w - 1 - c] for r in range(h)) for c in range(w))


def flip_h(g: Grid) -> Grid:
    return tuple(tuple(reversed(row)) for row in g)


def flip_v(g: Grid) -> Grid:
    return tuple(reversed(g))


def transpose(g: Grid) -> Grid:
    h, w = len(g), len(g[0])
    return tuple(tuple(g[r][c] for r in range(h)) for c in range(w))


def crop_nonzero(g: Grid, bg: int = 0) -> Grid | InvalidOperation:
    coords = [(r, c) for r, row in enumerate(g) for c, v in enumerate(row) if v != bg]
    if not coords:
        return InvalidOperation("empty_foreground")
    r0 = min(r for r, _ in coords)
    r1 = max(r for r, _ in coords)
    c0 = min(c for _, c in coords)
    c1 = max(c for _, c in coords)
    return tuple(tuple(g[r][c] for c in range(c0, c1 + 1)) for r in range(r0, r1 + 1))


def crop_object_bbox(g: Grid, obj: SceneObject) -> Grid:
    r0, c0, r1, c1 = obj.bbox
    return tuple(tuple(g[r][c] for c in range(c0, c1 + 1)) for r in range(r0, r1 + 1))


def tile_2x2(g: Grid) -> Grid:
    return tuple(row + row for row in g) + tuple(row + row for row in g)


def concat_h_flip(g: Grid) -> Grid:
    return tuple(row + tuple(reversed(row)) for row in g)


def concat_v_flip(g: Grid) -> Grid:
    return g + tuple(reversed(g))


def scale_2x(g: Grid) -> Grid:
    out: list[tuple[int, ...]] = []
    for row in g:
        doubled = tuple(v for v in row for _ in range(2))
        out.append(doubled)
        out.append(doubled)
    return tuple(out)


def scale_k(g: Grid, k: int) -> Grid | InvalidOperation:
    if k < 1 or k > 6:
        return InvalidOperation(f"invalid_scale_{k}")
    out: list[tuple[int, ...]] = []
    for row in g:
        scaled = tuple(v for v in row for _ in range(k))
        for _ in range(k):
            out.append(scaled)
    return tuple(out)


def pad_border(g: Grid, pad_color: int = 0, width: int = 1) -> Grid:
    w = len(g[0]) + 2 * width
    top = tuple(pad_color for _ in range(w))
    mid = tuple((pad_color,) * width + row + (pad_color,) * width for row in g)
    return (top,) * width + mid + (top,) * width


def color_swap(g: Grid, c1: int, c2: int) -> Grid:
    return tuple(tuple(c2 if v == c1 else (c1 if v == c2 else v) for v in row) for row in g)


def recolor_mask(g: Grid, src: int, dst: int) -> Grid:
    return tuple(tuple(dst if v == src else v for v in row) for row in g)


def fill_enclosed_holes(g: Grid, fill_color: int, bg: int = 0) -> Grid:
    """Fill interior background cells strictly enclosed by foreground with `fill_color`."""
    h, w = len(g), len(g[0])
    visited = [[False] * (w + 2) for _ in range(h + 2)]
    q: deque[tuple[int, int]] = deque([(0, 0)])
    visited[0][0] = True
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h + 2 and 0 <= nc < w + 2 and not visited[nr][nc]:
                inside = 1 <= nr <= h and 1 <= nc <= w
                if not inside or g[nr - 1][nc - 1] == bg:
                    visited[nr][nc] = True
                    q.append((nr, nc))
    out = [list(row) for row in g]
    for r in range(h):
        for c in range(w):
            if g[r][c] == bg and not visited[r + 1][c + 1]:
                out[r][c] = fill_color
    return tuple(tuple(row) for row in out)


def extract_largest_object(g: Grid, bg: int = 0, multicolor: bool = False) -> Grid | InvalidOperation:
    objs = extract_objects(g, connectivity=4, multicolor=multicolor, background=bg)
    if not objs:
        return InvalidOperation("no_objects")
    best = max(objs, key=lambda o: (o.area, -o.bbox[0], -o.bbox[1]))
    return crop_object_bbox(g, best)


def extract_smallest_object(g: Grid, bg: int = 0, multicolor: bool = False) -> Grid | InvalidOperation:
    objs = extract_objects(g, connectivity=4, multicolor=multicolor, background=bg)
    if not objs:
        return InvalidOperation("no_objects")
    best = min(objs, key=lambda o: (o.area, o.bbox[0], o.bbox[1]))
    return crop_object_bbox(g, best)


def extract_unique_color_object(g: Grid, bg: int = 0) -> Grid | InvalidOperation:
    objs = extract_objects(g, connectivity=4, multicolor=False, background=bg)
    if not objs:
        return InvalidOperation("no_objects")
    cc = Counter(o.primary_color for o in objs)
    uniq = [o for o in objs if cc[o.primary_color] == 1]
    if len(uniq) != 1:
        return InvalidOperation("ambiguous_unique_color")
    return crop_object_bbox(g, uniq[0])


def shift_grid(g: Grid, dr: int, dc: int, bg: int = 0) -> Grid:
    h, w = len(g), len(g[0])
    out = [[bg] * w for _ in range(h)]
    for r in range(h):
        for c in range(w):
            if g[r][c] != bg:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w:
                    out[nr][nc] = g[r][c]
    return tuple(tuple(row) for row in out)


def apply_object_masked(
    g: Grid,
    target_color: int,
    fn: Callable[[Grid], Grid],
) -> Grid | InvalidOperation:
    """Explicitly returns InvalidOperation if `fn` changes rectangular grid dimensions."""
    h, w = len(g), len(g[0])
    extracted = tuple(tuple(v if v == target_color else 0 for v in row) for row in g)
    transformed = fn(extracted)
    if isinstance(transformed, InvalidOperation):
        return transformed
    if not transformed or len(transformed) != h or len(transformed[0]) != w:
        return InvalidOperation("dimension_mismatch_in_masked_apply")
    out = []
    for r in range(h):
        row = []
        for c in range(w):
            if transformed[r][c] != 0:
                row.append(transformed[r][c])
            elif g[r][c] == target_color:
                row.append(0)
            else:
                row.append(g[r][c])
        out.append(tuple(row))
    return tuple(out)


def gravity_down(g: Grid, bg: int = 0) -> Grid:
    h, w = len(g), len(g[0])
    out = [[bg] * w for _ in range(h)]
    for c in range(w):
        vals = [g[r][c] for r in range(h) if g[r][c] != bg]
        for i, v in enumerate(reversed(vals)):
            out[h - 1 - i][c] = v
    return tuple(tuple(row) for row in out)


def most_frequent_nonzero_color(g: Grid, bg: int = 0) -> int | None:
    counts = Counter(v for row in g for v in row if v != bg)
    return counts.most_common(1)[0][0] if counts else None


def split_halves_overlay_or(g: Grid, sep_color: int, out_color: int) -> Grid | InvalidOperation:
    """General grid split along a uniform separator row/col and logical-AND overlay."""
    h, w = len(g), len(g[0])
    # Vertical separator column
    for c in range(1, w - 1):
        if all(g[r][c] == sep_color for r in range(h)):
            left_w = c
            right_w = w - c - 1
            if left_w == right_w:
                return tuple(
                    tuple(out_color if (g[r][j] != 0 and g[r][c + 1 + j] != 0) else 0 for j in range(left_w))
                    for r in range(h)
                )
    # Horizontal separator row
    for r in range(1, h - 1):
        if all(g[r][c] == sep_color for c in range(w)):
            top_h = r
            bot_h = h - r - 1
            if top_h == bot_h:
                return tuple(
                    tuple(out_color if (g[i][c] != 0 and g[r + 1 + i][c] != 0) else 0 for c in range(w))
                    for i in range(top_h)
                )
    return InvalidOperation("no_symmetric_separator")


# Core general-purpose spatial primitive registry
SPATIAL_PRIMITIVES: dict[str, Callable[[Grid], Grid | InvalidOperation]] = {
    "rot90": rot90_rect,
    "rot180": rot180,
    "rot270": rot270_rect,
    "flip_h": flip_h,
    "flip_v": flip_v,
    "transpose": transpose,
    "crop_nonzero": crop_nonzero,
    "tile_2x2": tile_2x2,
    "concat_h_flip": concat_h_flip,
    "concat_v_flip": concat_v_flip,
    "scale_2x": scale_2x,
    "shift_down_1": lambda g: shift_grid(g, 1, 0),
    "shift_up_1": lambda g: shift_grid(g, -1, 0),
    "shift_right_1": lambda g: shift_grid(g, 0, 1),
    "shift_left_1": lambda g: shift_grid(g, 0, -1),
    "gravity_down": gravity_down,
    "extract_largest": extract_largest_object,
    "extract_smallest": extract_smallest_object,
    "extract_unique_color": extract_unique_color_object,
}
