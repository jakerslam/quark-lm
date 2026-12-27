"""Goal-directed cognitive synthesis with auto-derived operation effect signatures (Cycle 15, P1).

Derives effect signatures empirically from representative synthetic grids (no hardcoded cheat table!):
  - preserves_dims, swaps_hw, expands_h, expands_w, shrinks, preserves_colors
Then prioritizes primitives matching observable demonstration constraints, with automatic
fallback to the remaining primitives so completeness is never sacrificed!
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import random
from typing import Any

from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, SearchBudget
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.tokens.compositional_solver import SynthesisResult, synthesize_compositional


@dataclass(frozen=True)
class EffectSignature:
    op_name: str
    preserves_dims: bool
    swaps_hw: bool
    expands_h: bool
    expands_w: bool
    shrinks: bool
    preserves_color_multiset: bool


def _color_multiset(g: Grid) -> Counter:
    return Counter(v for row in g for v in row if v != 0)


def derive_effect_signatures(
    prim_names: tuple[str, ...],
    n_probes: int = 8,
    seed: int = 777,
) -> dict[str, EffectSignature]:
    """Automatically infer operation effect signatures by executing on probe grids."""
    rng = random.Random(seed)
    probes: list[Grid] = []
    for _ in range(n_probes):
        h = rng.randint(3, 5)
        w = h + rng.choice([0, 1])  # mix square & rectangular to detect hw swaps!
        g = [[0] * w for _ in range(h)]
        for col in rng.sample(range(1, 9), rng.randint(1, 2)):
            for _ in range(rng.randint(2, 4)):
                g[rng.randrange(h)][rng.randrange(w)] = col
        probes.append(tuple(tuple(r) for r in g))

    sigs: dict[str, EffectSignature] = {}
    for name in prim_names:
        fn = SPATIAL_PRIMITIVES[name]
        p_dims = s_hw = e_h = e_w = shr = p_col = 0
        valid = 0
        for g in probes:
            out = fn(g)
            if isinstance(out, InvalidOperation):
                continue
            valid += 1
            hi, wi = len(g), len(g[0])
            ho, wo = len(out), len(out[0])
            if hi == ho and wi == wo:
                p_dims += 1
            if hi == wo and wi == ho and hi != wi:
                s_hw += 1
            if ho > hi:
                e_h += 1
            if wo > wi:
                e_w += 1
            if ho < hi or wo < wi:
                shr += 1
            if _color_multiset(g) == _color_multiset(out):
                p_col += 1
        d = max(valid, 1)
        sigs[name] = EffectSignature(
            op_name=name,
            preserves_dims=(p_dims == valid and valid > 0),
            swaps_hw=(s_hw > 0),
            expands_h=(e_h / d >= 0.8),
            expands_w=(e_w / d >= 0.8),
            shrinks=(shr > 0),
            preserves_color_multiset=(p_col / d >= 0.8),
        )
    return sigs


def extract_demo_constraints(demos: list[tuple[Grid, Grid]]) -> dict[str, bool]:
    """Observable demonstration constraints (never reads test outputs)."""
    return {
        "same_dims": all(len(i) == len(o) and len(i[0]) == len(o[0]) for i, o in demos),
        "swaps_hw": all(len(i) == len(o[0]) and len(i[0]) == len(o) and len(i) != len(i[0]) for i, o in demos),
        "expands_h": all(len(o) > len(i) for i, o in demos),
        "expands_w": all(len(o[0]) > len(i[0]) for i, o in demos),
        "shrinks": all(len(o) < len(i) or len(o[0]) < len(i[0]) for i, o in demos),
        "same_colors": all(_color_multiset(i) == _color_multiset(o) for i, o in demos),
    }


def order_ops_goal_directed(
    demos: list[tuple[Grid, Grid]],
    prim_names: tuple[str, ...],
    sigs: dict[str, EffectSignature],
) -> tuple[tuple[str, ...], int]:
    """Score & rank operations by compatibility with demo constraints (returns ordered ops, n_primary)."""
    c = extract_demo_constraints(demos)
    scored: list[tuple[int, int, str]] = []
    primary_count = 0
    for idx, name in enumerate(prim_names):
        s = sigs[name]
        score = 0
        if c["expands_h"] and s.expands_h:
            score += 4
        if c["expands_w"] and s.expands_w:
            score += 4
        if c["expands_h"] != s.expands_h and (c["expands_h"] or s.expands_h):
            score -= 2
        if c["expands_w"] != s.expands_w and (c["expands_w"] or s.expands_w):
            score -= 2
        if c["swaps_hw"] and s.swaps_hw:
            score += 4
        if c["shrinks"] and s.shrinks:
            score += 3
        if c["same_dims"] and s.preserves_dims:
            score += 2
        if c["same_colors"] and s.preserves_color_multiset:
            score += 1
        if score > 0:
            primary_count += 1
        scored.append((-score, idx, name))
    scored.sort()
    return tuple(n for _, _, n in scored), primary_count


def solve_goal_directed(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    sigs: dict[str, EffectSignature],
    *,
    token_lib: CognitiveTokenLibrary | None = None,
    prim_names: tuple[str, ...] = (
        "rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose",
        "crop_nonzero", "tile_2x2", "concat_h_flip", "concat_v_flip",
        "shift_down_1", "shift_up_1", "shift_right_1", "shift_left_1",
        "gravity_down", "extract_largest", "extract_smallest", "extract_unique_color",
    ),
    max_depth: int = 2,
    budget: SearchBudget | None = None,
    include_masked: bool = True,
) -> tuple[SynthesisResult, bool]:
    """Goal-directed search: orders ops by effect signature, retains full fallback completeness.

    Returns (SynthesisResult, used_fallback).
    """
    ordered, n_primary = order_ops_goal_directed(demos, prim_names, sigs)
    b = budget if budget is not None else SearchBudget(max_candidates=1000)
    res = synthesize_compositional(
        demos,
        test_in,
        token_lib=token_lib,
        prim_names=ordered,
        include_masked=include_masked,
        max_depth=max_depth,
        budget=b,
    )
    used_fallback = (res.program is None) or (res.budget.candidates_evaluated > max(n_primary, 1))
    return res, used_fallback
