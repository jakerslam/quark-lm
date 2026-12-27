"""Domain-general multi-entity collection & conditional operations (Cycle 18, Package B/D).

Provides reusable `filter_map(items, pred_fn, map_fn)` shared across:
  - Visual `SceneObject` collections (property-based conditional recolor & iteration)
  - Numeric `int` sequences (cross-domain structural transfer pilot!)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from concept.perception.objects import Grid, SceneObject, extract_objects
from concept.perception.spatial_ops import InvalidOperation, SearchBudget


# --- Universal domain-independent higher-order collection combinator ---

def filter_map_collection(
    items: list[Any],
    pred: Callable[[Any], bool],
    fn: Callable[[Any], Any],
) -> list[Any]:
    """Domain-independent higher-order operation: transform every item satisfying `pred`."""
    return [fn(x) if pred(x) else x for x in items]


# --- Visual Object Collection Predicates (general properties, NOT ARC-specific!) ---

OBJECT_PREDICATES: dict[str, Callable[[SceneObject], bool]] = {
    "area_eq_1": lambda o: o.area == 1,
    "area_ge_3": lambda o: o.area >= 3,
    "area_ge_4": lambda o: o.area >= 4,
    "is_rect": lambda o: o.is_rectangle and o.area >= 2,
    "has_hole": lambda o: o.holes > 0,
    "non_rect": lambda o: not o.is_rectangle,
}

# --- Numeric Collection Predicates (cross-domain transfer pilot!) ---

NUMERIC_PREDICATES: dict[str, Callable[[int], bool]] = {
    "gt_3": lambda x: x > 3,
    "ge_4": lambda x: x >= 4,
    "even": lambda x: x % 2 == 0,
    "eq_1": lambda x: x == 1,
}


def apply_conditional_recolor(
    g: Grid,
    pred_name: str,
    new_color: int,
    bg: int = 0,
) -> Grid | InvalidOperation:
    """Apply universal `filter_map_collection` to recolor ALL objects matching `pred_name`."""
    pred = OBJECT_PREDICATES.get(pred_name)
    if pred is None:
        return InvalidOperation(f"unknown_obj_pred:{pred_name}")
    objs = extract_objects(g, connectivity=4, multicolor=False, background=bg)
    out = [list(row) for row in g]
    def _recolor(obj: SceneObject) -> SceneObject:
        for r, c, _ in obj.color_values:
            out[r][c] = new_color
        return obj
    filter_map_collection(objs, pred, _recolor)
    return tuple(tuple(row) for row in out)


def synthesize_conditional_recolor(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    *,
    budget: SearchBudget | None = None,
) -> tuple[tuple[str, int] | None, Grid | None, SearchBudget]:
    """Autonomously discover `(pred_name, new_color)` for multi-object conditional recoloring."""
    b = budget if budget is not None else SearchBudget(max_candidates=200)
    # Candidate target colors strictly observed in demo outputs (zero oracle!)
    out_cols = sorted({v for _, o in demos for row in o for v in row if v != 0})
    for pred_name in OBJECT_PREDICATES:
        for nc in out_cols:
            if not b.charge_candidate():
                return None, None, b
            b.primitive_ops_executed += len(demos)
            if all(apply_conditional_recolor(i, pred_name, nc) == o for i, o in demos):
                pred = apply_conditional_recolor(test_in, pred_name, nc)
                return (pred_name, nc), (pred if isinstance(pred, tuple) else None), b
    return None, None, b


def apply_same_shape_as_ref_recolor(
    g: Grid,
    ref_color: int,
    new_color: int,
    bg: int = 0,
) -> Grid | InvalidOperation:
    """Relational iteration: recolor ALL objects sharing normalized shape with `ref_color` object."""
    from concept.perception.objects import same_shape
    objs = extract_objects(g, connectivity=4, multicolor=False, background=bg)
    refs = [o for o in objs if o.primary_color == ref_color]
    if len(refs) != 1:
        return InvalidOperation("ambiguous_or_missing_ref")
    ref = refs[0]
    out = [list(row) for row in g]
    def _recolor(obj: SceneObject) -> SceneObject:
        for r, c, _ in obj.color_values:
            out[r][c] = new_color
        return obj
    filter_map_collection(
        objs,
        lambda o: o.local_id != ref.local_id and same_shape(o, ref, ignore_translation=True, ignore_rotation=True, ignore_reflection=True, ignore_color=True),
        _recolor,
    )
    return tuple(tuple(row) for row in out)


def make_unified_rel_hooks() -> dict[str, Any]:
    """Hooks allowing `CognitiveTokenLibrary` + `execute_expr` to execute relational ops natively."""
    from concept.perception.relational_engine import (
        AmbiguousSelection,
        compute_relative_displacement,
        grid_to_scene,
        local_transform_object,
        replace_and_render,
        select_object,
        translate_object,
    )

    def _rel_local(g: Grid, sel_name: str, local_op: str) -> Any:
        scene = grid_to_scene(g)
        tgt = select_object(scene.objects, sel_name)
        if isinstance(tgt, (InvalidOperation, AmbiguousSelection)):
            return InvalidOperation(f"sel_fail:{tgt}")
        new_obj = local_transform_object(tgt, local_op)
        if isinstance(new_obj, InvalidOperation):
            return new_obj
        return replace_and_render(scene, tgt.local_id, new_obj)

    def _rel_place(g: Grid, tgt_sel: str, ref_sel: str, rel_op: str) -> Any:
        scene = grid_to_scene(g)
        tgt = select_object(scene.objects, tgt_sel)
        ref = select_object(scene.objects, ref_sel)
        if isinstance(tgt, (InvalidOperation, AmbiguousSelection)):
            return InvalidOperation(f"tgt_fail:{tgt}")
        if isinstance(ref, (InvalidOperation, AmbiguousSelection)):
            return InvalidOperation(f"ref_fail:{ref}")
        if tgt.local_id == ref.local_id:
            return InvalidOperation("self_ref")
        vec = compute_relative_displacement(tgt, ref, rel_op)
        if isinstance(vec, InvalidOperation):
            return vec
        moved = translate_object(tgt, vec, scene.grid_h, scene.grid_w)
        if isinstance(moved, InvalidOperation):
            return moved
        return replace_and_render(scene, tgt.local_id, moved)

    return {"rel_local": _rel_local, "rel_place": _rel_place}
