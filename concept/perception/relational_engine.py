"""Operational heterogeneous typed relational engine & autonomous synthesizer (Cycle 17, Gates A/B/C).

Supports genuine non-Grid intermediate types:
  Grid -> Scene -> ObjectSet -> Object -> Position/Vector -> Scene -> Grid

Entities have independent local identities (`scene.obj_i`), so disconnected objects sharing
the exact same color are independently selectable, transformable, and movable without
affecting unrelated objects.

Explicitly distinguishes:
  - `InvalidOperation`: empty selection, missing ref, out-of-bounds placement, etc.
  - `AmbiguousSelection`: multiple objects tied for a uniqueness-requiring predicate.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from concept.perception.objects import Grid, SceneObject, extract_objects, infer_background_color
from concept.perception.spatial_ops import InvalidOperation, SearchBudget


@dataclass(frozen=True)
class AmbiguousSelection:
    """Explicit sentinel when a selector matches >1 tied objects."""
    selector: str
    count: int


@dataclass(frozen=True)
class Position:
    r: int
    c: int


@dataclass(frozen=True)
class Vector:
    dr: int
    dc: int


@dataclass(frozen=True)
class TypedScene:
    grid_h: int
    grid_w: int
    background: int
    objects: tuple[SceneObject, ...]


def grid_to_scene(g: Grid, background: int | None = None, scene_id: str = "s") -> TypedScene:
    bg = 0 if background is None else background
    objs = extract_objects(g, connectivity=4, multicolor=False, background=bg, scene_id=scene_id)
    return TypedScene(len(g), len(g[0]), bg, tuple(objs))


def select_object(
    objs: tuple[SceneObject, ...],
    predicate: str,
) -> SceneObject | InvalidOperation | AmbiguousSelection:
    """Typed selector: ObjectSet -> Object (explicit ambiguity on ties!)."""
    if not objs:
        return InvalidOperation(f"empty_object_set:{predicate}")
    if predicate == "largest":
        mx = max(o.area for o in objs)
        hits = [o for o in objs if o.area == mx]
        if len(hits) != 1:
            return AmbiguousSelection(predicate, len(hits))
        return hits[0]
    if predicate == "smallest":
        mn = min(o.area for o in objs)
        hits = [o for o in objs if o.area == mn]
        if len(hits) != 1:
            return AmbiguousSelection(predicate, len(hits))
        return hits[0]
    if predicate == "unique_color":
        cc = Counter(o.primary_color for o in objs)
        hits = [o for o in objs if cc[o.primary_color] == 1]
        if len(hits) != 1:
            return AmbiguousSelection(predicate, len(hits))
        return hits[0]
    if predicate == "leftmost":
        mn = min(o.bbox[1] for o in objs)
        hits = [o for o in objs if o.bbox[1] == mn]
        if len(hits) != 1:
            return AmbiguousSelection(predicate, len(hits))
        return hits[0]
    if predicate == "rightmost":
        mx = max(o.bbox[3] for o in objs)
        hits = [o for o in objs if o.bbox[3] == mx]
        if len(hits) != 1:
            return AmbiguousSelection(predicate, len(hits))
        return hits[0]
    return InvalidOperation(f"unknown_selector:{predicate}")


def get_position(obj: SceneObject) -> Position:
    return Position(obj.bbox[0], obj.bbox[1])


def local_transform_object(obj: SceneObject, op_name: str) -> SceneObject | InvalidOperation:
    """Transform an object strictly in its local bounding-box coordinates."""
    if op_name == "identity":
        return obj
    r0, c0, r1, c1 = obj.bbox
    oh, ow = obj.height, obj.width
    new_vals: list[tuple[int, int, int]] = []
    if op_name == "rot90":
        for r, c, v in obj.color_values:
            lr, lc = r - r0, c - c0
            nr, nc = lc, oh - 1 - lr
            new_vals.append((r0 + nr, c0 + nc, v))
    elif op_name == "flip_h":
        for r, c, v in obj.color_values:
            lr, lc = r - r0, c - c0
            new_vals.append((r0 + lr, c0 + (ow - 1 - lc), v))
    elif op_name == "flip_v":
        for r, c, v in obj.color_values:
            lr, lc = r - r0, c - c0
            new_vals.append((r0 + (oh - 1 - lr), c0 + lc, v))
    else:
        return InvalidOperation(f"unknown_local_op:{op_name}")

    new_vals.sort()
    nr0 = min(x[0] for x in new_vals)
    nr1 = max(x[0] for x in new_vals)
    nc0 = min(x[1] for x in new_vals)
    nc1 = max(x[1] for x in new_vals)
    nh, nw = nr1 - nr0 + 1, nc1 - nc0 + 1
    mask_l = [[0] * nw for _ in range(nh)]
    col_l = [[-1] * nw for _ in range(nh)]
    for cr, cc, cv in new_vals:
        mask_l[cr - nr0][cc - nc0] = 1
        col_l[cr - nr0][cc - nc0] = cv
    return SceneObject(
        local_id=obj.local_id,
        cells=frozenset((x[0], x[1]) for x in new_vals),
        color_values=tuple(new_vals),
        bbox=(nr0, nc0, nr1, nc1),
        primary_color=obj.primary_color,
        color_counts=dict(obj.color_counts),
        area=obj.area,
        height=nh,
        width=nw,
        centroid=(round(sum(x[0] for x in new_vals) / obj.area, 3), round(sum(x[1] for x in new_vals) / obj.area, 3)),
        normalized_mask=tuple(tuple(row) for row in mask_l),
        normalized_colors=tuple(tuple(row) for row in col_l),
        holes=obj.holes,
        sym_h=obj.sym_h,
        sym_v=obj.sym_v,
        is_rectangle=obj.is_rectangle,
        concept_uri=obj.concept_uri,
    )


def compute_relative_displacement(obj: SceneObject, ref: SceneObject, rel_op: str) -> Vector | InvalidOperation:
    """Compute typed displacement Vector(dr, dc) relating `obj` to `ref`."""
    if rel_op == "stay":
        return Vector(0, 0)
    ar0, ac0, ar1, ac1 = obj.bbox
    br0, bc0, br1, bc1 = ref.bbox
    if rel_op == "align_top":
        return Vector(br0 - ar0, 0)
    if rel_op == "align_left":
        return Vector(0, bc0 - ac0)
    if rel_op == "next_to_right":
        return Vector(br0 - ar0, (bc1 + 1) - ac0)
    if rel_op == "next_to_below":
        return Vector((br1 + 1) - ar0, bc0 - ac0)
    return InvalidOperation(f"unknown_rel_op:{rel_op}")


def translate_object(obj: SceneObject, vec: Vector, grid_h: int, grid_w: int) -> SceneObject | InvalidOperation:
    """Translate object by Vector; returns InvalidOperation if clipped out of canvas bounds."""
    if vec.dr == 0 and vec.dc == 0:
        return obj
    new_vals: list[tuple[int, int, int]] = []
    for r, c, v in obj.color_values:
        nr, nc = r + vec.dr, c + vec.dc
        if not (0 <= nr < grid_h and 0 <= nc < grid_w):
            return InvalidOperation("object_out_of_bounds")
        new_vals.append((nr, nc, v))
    new_vals.sort()
    r0, c0, r1, c1 = obj.bbox
    return SceneObject(
        local_id=obj.local_id,
        cells=frozenset((x[0], x[1]) for x in new_vals),
        color_values=tuple(new_vals),
        bbox=(r0 + vec.dr, c0 + vec.dc, r1 + vec.dr, c1 + vec.dc),
        primary_color=obj.primary_color,
        color_counts=dict(obj.color_counts),
        area=obj.area,
        height=obj.height,
        width=obj.width,
        centroid=(round(obj.centroid[0] + vec.dr, 3), round(obj.centroid[1] + vec.dc, 3)),
        normalized_mask=obj.normalized_mask,
        normalized_colors=obj.normalized_colors,
        holes=obj.holes,
        sym_h=obj.sym_h,
        sym_v=obj.sym_v,
        is_rectangle=obj.is_rectangle,
        concept_uri=obj.concept_uri,
    )


def replace_and_render(scene: TypedScene, target_id: str, new_obj: SceneObject) -> Grid | InvalidOperation:
    """Replace `target_id` with `new_obj`, preserving all unrelated objects. Checks canvas bounds."""
    out = [[scene.background] * scene.grid_w for _ in range(scene.grid_h)]
    # Draw untouched objects first
    for o in scene.objects:
        if o.local_id == target_id:
            continue
        for r, c, v in o.color_values:
            out[r][c] = v
    # Overlay transformed object (explicit bounds check)
    for r, c, v in new_obj.color_values:
        if not (0 <= r < scene.grid_h and 0 <= c < scene.grid_w):
            return InvalidOperation("render_out_of_bounds")
        out[r][c] = v
    return tuple(tuple(row) for row in out)


LOCAL_OPS: tuple[str, ...] = ("identity", "rot90", "flip_h", "flip_v")
REL_OPS: tuple[str, ...] = ("stay", "align_top", "align_left", "next_to_right", "next_to_below")
SELECTORS: tuple[str, ...] = ("largest", "smallest", "unique_color", "leftmost", "rightmost")


@dataclass(frozen=True)
class RelationalProgram:
    """Typed composable relational program over independent SceneObjects."""
    target_sel: str
    ref_sel: str
    local_op: str
    rel_op: str
    # Optional references to acquired capability tokens (for Gate C composition!)
    transform_token_id: str | None = None
    place_token_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_sel": self.target_sel,
            "ref_sel": self.ref_sel,
            "local_op": self.local_op,
            "rel_op": self.rel_op,
            "transform_token_id": self.transform_token_id,
            "place_token_id": self.place_token_id,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "RelationalProgram":
        return cls(
            target_sel=d["target_sel"],
            ref_sel=d["ref_sel"],
            local_op=d["local_op"],
            rel_op=d["rel_op"],
            transform_token_id=d.get("transform_token_id"),
            place_token_id=d.get("place_token_id"),
        )

    def pretty(self) -> str:
        t_part = f"CALL({self.transform_token_id})" if self.transform_token_id else f"LOCAL({self.target_sel}, {self.local_op})"
        p_part = f"CALL({self.place_token_id})" if self.place_token_id else f"REL({self.rel_op}, ref={self.ref_sel})"
        return f"REL_SEQ({t_part}, {p_part})"


def execute_relational_program(
    prog: RelationalProgram,
    g: Grid,
    rel_lib: "RelationalTokenLibrary | None" = None,
) -> Grid | InvalidOperation | AmbiguousSelection:
    """Execute typed pipeline: Grid -> Scene -> Select -> Transform -> RelMove -> Render."""
    scene = grid_to_scene(g)
    tgt = select_object(scene.objects, prog.target_sel)
    if isinstance(tgt, (InvalidOperation, AmbiguousSelection)):
        return tgt
    cur = local_transform_object(tgt, prog.local_op)
    if isinstance(cur, InvalidOperation):
        return cur
    if prog.rel_op != "stay":
        ref = select_object(scene.objects, prog.ref_sel)
        if isinstance(ref, (InvalidOperation, AmbiguousSelection)):
            return ref
        if ref.local_id == tgt.local_id:
            return InvalidOperation("self_reference_rel_op")
        vec = compute_relative_displacement(cur, ref, prog.rel_op)
        if isinstance(vec, InvalidOperation):
            return vec
        cur = translate_object(cur, vec, scene.grid_h, scene.grid_w)
        if isinstance(cur, InvalidOperation):
            return cur
    return replace_and_render(scene, tgt.local_id, cur)


@dataclass
class RelationalToken:
    """Persistent reusable relational capability (pure JSON, zero PyTorch)."""
    token_id: str
    family: str  # "transform" | "place" | "composite"
    target_sel: str
    ref_sel: str
    local_op: str
    rel_op: str
    dependencies: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "token_id": self.token_id,
            "family": self.family,
            "target_sel": self.target_sel,
            "ref_sel": self.ref_sel,
            "local_op": self.local_op,
            "rel_op": self.rel_op,
            "dependencies": list(self.dependencies),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "RelationalToken":
        return cls(
            token_id=d["token_id"],
            family=d["family"],
            target_sel=d["target_sel"],
            ref_sel=d["ref_sel"],
            local_op=d["local_op"],
            rel_op=d["rel_op"],
            dependencies=tuple(d.get("dependencies", ())),
        )


class RelationalTokenLibrary:
    """Pure-JSON persistent store for acquired relational capabilities."""

    def __init__(self) -> None:
        self.tokens: dict[str, RelationalToken] = {}

    def register(self, tok: RelationalToken) -> None:
        self.tokens[tok.token_id] = tok

    def save_json(self, path: str | Path) -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        txt = json.dumps({"schema_version": 1, "tokens": [t.to_dict() for t in self.tokens.values()]}, indent=2)
        p.write_text(txt, encoding="utf-8")
        return len(txt.encode("utf-8"))

    @classmethod
    def load_json(cls, path: str | Path) -> "RelationalTokenLibrary":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        lib = cls()
        for td in raw.get("tokens", ()):
            lib.register(RelationalToken.from_dict(td))
        return lib


def synthesize_relational(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    *,
    rel_lib: RelationalTokenLibrary | None = None,
    budget: SearchBudget | None = None,
) -> tuple[RelationalProgram | None, Grid | None, SearchBudget]:
    """Autonomous typed relational synthesis from demos alone (zero oracle!).

    If `rel_lib` contains independently acquired Family A (`transform`) and Family B (`place`)
    tokens, composes them FIRST before falling back to full primitive enumeration!
    """
    b = budget if budget is not None else SearchBudget(max_candidates=500)
    # 1. Try composing acquired relational tokens (Family A x Family B)
    if rel_lib is not None and rel_lib.tokens:
        b.retrievals += 1
        t_toks = [t for t in rel_lib.tokens.values() if t.family == "transform"]
        p_toks = [t for t in rel_lib.tokens.values() if t.family == "place"]
        # Direct single-family token reuse
        for t in t_toks:
            cand = RelationalProgram(t.target_sel, "largest", t.local_op, "stay", transform_token_id=t.token_id)
            if not b.charge_candidate():
                return None, None, b
            b.primitive_ops_executed += len(demos)
            if all(execute_relational_program(cand, i, rel_lib) == o for i, o in demos):
                pred = execute_relational_program(cand, test_in, rel_lib)
                return cand, (pred if isinstance(pred, tuple) else None), b
        for p in p_toks:
            cand = RelationalProgram(p.target_sel, p.ref_sel, "identity", p.rel_op, place_token_id=p.token_id)
            if not b.charge_candidate():
                return None, None, b
            b.primitive_ops_executed += len(demos)
            if all(execute_relational_program(cand, i, rel_lib) == o for i, o in demos):
                pred = execute_relational_program(cand, test_in, rel_lib)
                return cand, (pred if isinstance(pred, tuple) else None), b
        # Novel composition of independently acquired Family A + Family B!
        for t in t_toks:
            for p in p_toks:
                if t.target_sel != p.target_sel:
                    continue
                cand = RelationalProgram(
                    t.target_sel, p.ref_sel, t.local_op, p.rel_op,
                    transform_token_id=t.token_id, place_token_id=p.token_id,
                )
                if not b.charge_candidate():
                    return None, None, b
                b.primitive_ops_executed += len(demos)
                if all(execute_relational_program(cand, i, rel_lib) == o for i, o in demos):
                    pred = execute_relational_program(cand, test_in, rel_lib)
                    return cand, (pred if isinstance(pred, tuple) else None), b

    # 2. Full primitive relational enumeration (zero oracle!)
    for t_sel in SELECTORS:
        for l_op in LOCAL_OPS:
            # Stay first (1-step local transform)
            cand = RelationalProgram(t_sel, t_sel, l_op, "stay")
            if not b.charge_candidate():
                return None, None, b
            b.primitive_ops_executed += len(demos)
            if all(execute_relational_program(cand, i) == o for i, o in demos):
                pred = execute_relational_program(cand, test_in)
                return cand, (pred if isinstance(pred, tuple) else None), b
        for r_sel in SELECTORS:
            if r_sel == t_sel:
                continue
            for r_op in REL_OPS[1:]:
                for l_op in LOCAL_OPS:
                    cand = RelationalProgram(t_sel, r_sel, l_op, r_op)
                    if not b.charge_candidate():
                        return None, None, b
                    b.primitive_ops_executed += len(demos)
                    if all(execute_relational_program(cand, i) == o for i, o in demos):
                        pred = execute_relational_program(cand, test_in)
                        return cand, (pred if isinstance(pred, tuple) else None), b
    return None, None, b
