"""Multi-resolution object-centric representation & spatial relations (Cycle 13, P1).

Supports:
  - Resolution A: Raw grid (H, W, cell values)
  - Resolution B: Connected-component objects (4- or 8-connected, same-color or multicolor,
                  configurable background color — never assumed strictly 0)
  - Resolution C: Typed spatial/property relationships with canonical conceptual IDs
  - Resolution D: Higher-order scene summary (repeated shapes, alignment, color histogram)

Local scene identities (e.g. `scene_0.obj_2`) are kept strictly distinct from persistent
abstract concept URIs (e.g. `geometry.rectangle`, `geometry.shape`).
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Any

Grid = tuple[tuple[int, ...], ...]

# Canonical conceptual identifiers shared across perception, tokens, inference & codecs
CONCEPT_URIS = {
    "shape": "geometry.shape",
    "position": "spatial.position",
    "area": "quantity.area",
    "color": "visual.color",
    "left_of": "relation.left_of",
    "right_of": "relation.right_of",
    "above": "relation.above",
    "below": "relation.below",
    "adjacent_to": "relation.adjacent_to",
    "touches": "relation.touches",
    "contains_bbox": "relation.contains_bbox",
    "encloses": "relation.encloses",
    "inside": "relation.inside",
    "aligned_with": "relation.aligned_with",
    "same_color": "relation.same_color",
    "same_shape": "relation.same_shape",
    "same_size": "relation.same_size",
    "larger_than": "relation.larger_than",
    "smaller_than": "relation.smaller_than",
    "distance": "relation.distance",
    "relative_offset": "relation.relative_offset",
}


def infer_background_color(grid: Grid) -> int:
    """Most-frequent color heuristic for configurable background detection."""
    if not grid or not grid[0]:
        return 0
    counts = Counter(v for row in grid for v in row)
    return counts.most_common(1)[0][0]


@dataclass(frozen=True)
class SceneObject:
    """Transient local object instance (NOT a persistent cognitive token)."""
    local_id: str
    cells: frozenset[tuple[int, int]]
    color_values: tuple[tuple[int, int, int], ...]  # (r, c, color) sorted
    bbox: tuple[int, int, int, int]  # (r_min, c_min, r_max, c_max) inclusive
    primary_color: int
    color_counts: dict[int, int]
    area: int
    height: int
    width: int
    centroid: tuple[float, float]
    normalized_mask: tuple[tuple[int, ...], ...]  # relative to bbox, 1=occupied, 0=empty
    normalized_colors: tuple[tuple[int, ...], ...]  # relative to bbox, color or -1=empty
    holes: int
    sym_h: bool
    sym_v: bool
    is_rectangle: bool
    concept_uri: str = "geometry.shape"


@dataclass(frozen=True)
class SceneRelation:
    subject: str
    predicate: str  # canonical URI, e.g. relation.left_of
    obj: str
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class SceneRepresentation:
    scene_id: str
    grid: Grid
    height: int
    width: int
    background: int
    connectivity: int
    multicolor: bool
    objects: list[SceneObject]
    relations: list[SceneRelation]
    # Resolution D — higher-order structure summary
    color_histogram: dict[int, int]
    repeated_shape_groups: list[list[str]]
    aligned_rows: list[list[str]]
    aligned_cols: list[list[str]]


def _count_enclosed_holes(mask: tuple[tuple[int, ...], ...]) -> int:
    """Count background regions strictly enclosed inside the object's bounding-box mask."""
    h, w = len(mask), len(mask[0])
    # Pad mask with 1-cell border of 0s and flood-fill exterior 0s
    visited = [[False] * (w + 2) for _ in range(h + 2)]
    q: deque[tuple[int, int]] = deque([(0, 0)])
    visited[0][0] = True
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h + 2 and 0 <= nc < w + 2 and not visited[nr][nc]:
                inside = 1 <= nr <= h and 1 <= nc <= w
                if not inside or mask[nr - 1][nc - 1] == 0:
                    visited[nr][nc] = True
                    q.append((nr, nc))
    holes = 0
    for r in range(h):
        for c in range(w):
            if mask[r][c] == 0 and not visited[r + 1][c + 1]:
                holes += 1
                hq: deque[tuple[int, int]] = deque([(r, c)])
                visited[r + 1][c + 1] = True
                while hq:
                    cr, cc = hq.popleft()
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < h and 0 <= nc < w and mask[nr][nc] == 0 and not visited[nr + 1][nc + 1]:
                            visited[nr + 1][nc + 1] = True
                            hq.append((nr, nc))
    return holes


def _rot90_mat(mat: tuple[tuple[int, ...], ...]) -> tuple[tuple[int, ...], ...]:
    h, w = len(mat), len(mat[0])
    return tuple(tuple(mat[h - 1 - r][c] for r in range(h)) for c in range(w))


def _flip_h_mat(mat: tuple[tuple[int, ...], ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(tuple(reversed(row)) for row in mat)


def same_shape(
    a: SceneObject,
    b: SceneObject,
    *,
    ignore_translation: bool = True,
    ignore_rotation: bool = False,
    ignore_reflection: bool = False,
    ignore_color: bool = True,
) -> bool:
    """Exact shape equivalence under configurable geometric/color transformations."""
    if not ignore_translation and a.bbox != b.bbox:
        return False
    ma = a.normalized_mask if ignore_color else a.normalized_colors
    mb = b.normalized_mask if ignore_color else b.normalized_colors
    if ma == mb:
        return True
    if not ignore_rotation and not ignore_reflection:
        return False

    candidates = [mb]
    if ignore_rotation:
        cur = mb
        for _ in range(3):
            cur = _rot90_mat(cur)
            candidates.append(cur)
    if ignore_reflection:
        base = list(candidates)
        for m in base:
            candidates.append(_flip_h_mat(m))
    return any(ma == c for c in candidates)


def extract_objects(
    grid: Grid,
    *,
    connectivity: int = 4,
    multicolor: bool = False,
    background: int | None = 0,
    scene_id: str = "s0",
) -> list[SceneObject]:
    """Extract connected components from a grid as SceneObjects."""
    if not grid or not grid[0]:
        return []
    h, w = len(grid), len(grid[0])
    bg = infer_background_color(grid) if background is None else background
    deltas = (
        ((-1, 0), (1, 0), (0, -1), (0, 1))
        if connectivity == 4
        else ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
    )
    visited = [[False] * w for _ in range(h)]
    objects: list[SceneObject] = []

    for r in range(h):
        for c in range(w):
            val = grid[r][c]
            if visited[r][c] or val == bg:
                continue
            q: deque[tuple[int, int]] = deque([(r, c)])
            visited[r][c] = True
            comp: list[tuple[int, int, int]] = []
            while q:
                cr, cc = q.popleft()
                cv = grid[cr][cc]
                comp.append((cr, cc, cv))
                for dr, dc in deltas:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < h and 0 <= nc < w and not visited[nr][nc]:
                        nv = grid[nr][nc]
                        if nv == bg:
                            continue
                        if multicolor or nv == val:
                            visited[nr][nc] = True
                            q.append((nr, nc))

            comp.sort()
            r_min = min(x[0] for x in comp)
            r_max = max(x[0] for x in comp)
            c_min = min(x[1] for x in comp)
            c_max = max(x[1] for x in comp)
            oh = r_max - r_min + 1
            ow = c_max - c_min + 1
            area = len(comp)
            counts = Counter(x[2] for x in comp)
            primary_color = counts.most_common(1)[0][0]
            mask_l = [[0] * ow for _ in range(oh)]
            col_l = [[-1] * ow for _ in range(oh)]
            for cr, cc, cv in comp:
                mask_l[cr - r_min][cc - c_min] = 1
                col_l[cr - r_min][cc - c_min] = cv
            mask = tuple(tuple(row) for row in mask_l)
            ncols = tuple(tuple(row) for row in col_l)
            sym_h = mask == _flip_h_mat(mask)
            sym_v = mask == tuple(reversed(mask))
            is_rect = area == oh * ow
            holes = _count_enclosed_holes(mask)
            cy = sum(x[0] for x in comp) / area
            cx = sum(x[1] for x in comp) / area
            concept_uri = "geometry.rectangle" if is_rect and len(counts) == 1 else "geometry.shape"
            objects.append(SceneObject(
                local_id=f"{scene_id}.obj_{len(objects)}",
                cells=frozenset((x[0], x[1]) for x in comp),
                color_values=tuple(comp),
                bbox=(r_min, c_min, r_max, c_max),
                primary_color=primary_color,
                color_counts=dict(counts),
                area=area,
                height=oh,
                width=ow,
                centroid=(round(cy, 3), round(cx, 3)),
                normalized_mask=mask,
                normalized_colors=ncols,
                holes=holes,
                sym_h=sym_h,
                sym_v=sym_v,
                is_rectangle=is_rect,
                concept_uri=concept_uri,
            ))
    return objects


def _bbox_contains(outer: tuple[int, int, int, int], inner: tuple[int, int, int, int]) -> bool:
    return (
        outer[0] <= inner[0]
        and outer[1] <= inner[1]
        and outer[2] >= inner[2]
        and outer[3] >= inner[3]
        and outer != inner
    )


def _strictly_enclosed(outer: SceneObject, inner: SceneObject) -> bool:
    """True if every cell of inner lies strictly inside outer's bbox and outer has an enclosing hole."""
    if outer.holes == 0 or not _bbox_contains(outer.bbox, inner.bbox):
        return False
    r0, c0, r1, c1 = outer.bbox
    ir0, ic0, ir1, ic1 = inner.bbox
    return r0 < ir0 and c0 < ic0 and r1 > ir1 and c1 > ic1


def extract_relations(objects: list[SceneObject], max_objects: int = 40) -> list[SceneRelation]:
    """Compute pairwise spatial & property relationships (bounded for hub safety)."""
    rels: list[SceneRelation] = []
    subset = objects[:max_objects]
    n = len(subset)
    for i in range(n):
        a = subset[i]
        for j in range(i + 1, n):
            b = subset[j]
            ar0, ac0, ar1, ac1 = a.bbox
            br0, bc0, br1, bc1 = b.bbox

            if ac1 < bc0:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["left_of"], b.local_id))
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["right_of"], a.local_id))
            elif bc1 < ac0:
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["left_of"], a.local_id))
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["right_of"], b.local_id))

            if ar1 < br0:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["above"], b.local_id))
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["below"], a.local_id))
            elif br1 < ar0:
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["above"], a.local_id))
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["below"], b.local_id))

            # 4-connected touching check
            touches = any(
                (r + dr, c + dc) in b.cells
                for r, c in a.cells
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
            )
            if touches:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["touches"], b.local_id))
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["touches"], a.local_id))

            # BBox adjacency (1-cell gap or touching without overlap)
            if _bbox_contains(a.bbox, b.bbox):
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["contains_bbox"], b.local_id))
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["inside"], a.local_id))
                if _strictly_enclosed(a, b):
                    rels.append(SceneRelation(a.local_id, CONCEPT_URIS["encloses"], b.local_id))
            elif _bbox_contains(b.bbox, a.bbox):
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["contains_bbox"], a.local_id))
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["inside"], b.local_id))
                if _strictly_enclosed(b, a):
                    rels.append(SceneRelation(b.local_id, CONCEPT_URIS["encloses"], a.local_id))

            if abs(a.centroid[0] - b.centroid[0]) < 0.5 or abs(a.centroid[1] - b.centroid[1]) < 0.5:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["aligned_with"], b.local_id))

            if a.primary_color == b.primary_color:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["same_color"], b.local_id))
            if a.area == b.area:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["same_size"], b.local_id))
            elif a.area > b.area:
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["larger_than"], b.local_id))
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["smaller_than"], a.local_id))
            else:
                rels.append(SceneRelation(b.local_id, CONCEPT_URIS["larger_than"], a.local_id))
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["smaller_than"], b.local_id))
            if same_shape(a, b, ignore_translation=True, ignore_color=True):
                rels.append(SceneRelation(a.local_id, CONCEPT_URIS["same_shape"], b.local_id))
    return rels


def analyze_scene(
    grid: Grid,
    *,
    scene_id: str = "s0",
    connectivity: int = 4,
    multicolor: bool = False,
    background: int | None = 0,
) -> SceneRepresentation:
    """Build full multi-resolution SceneRepresentation (A: raw, B: objects, C: relations, D: summary)."""
    h = len(grid)
    w = len(grid[0]) if h else 0
    bg = infer_background_color(grid) if background is None else background
    objs = extract_objects(grid, connectivity=connectivity, multicolor=multicolor, background=bg, scene_id=scene_id)
    rels = extract_relations(objs)
    hist = dict(Counter(v for row in grid for v in row))

    # Resolution D: repeated shapes, row/col alignments
    by_shape: dict[tuple[tuple[int, ...], ...], list[str]] = {}
    by_row: dict[int, list[str]] = {}
    by_col: dict[int, list[str]] = {}
    for o in objs:
        by_shape.setdefault(o.normalized_mask, []).append(o.local_id)
        by_row.setdefault(round(o.centroid[0]), []).append(o.local_id)
        by_col.setdefault(round(o.centroid[1]), []).append(o.local_id)

    return SceneRepresentation(
        scene_id=scene_id,
        grid=grid,
        height=h,
        width=w,
        background=bg,
        connectivity=connectivity,
        multicolor=multicolor,
        objects=objs,
        relations=rels,
        color_histogram=hist,
        repeated_shape_groups=[g for g in by_shape.values() if len(g) > 1],
        aligned_rows=[g for g in by_row.values() if len(g) > 1],
        aligned_cols=[g for g in by_col.values() if len(g) > 1],
    )
