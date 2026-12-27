"""Selective Cognitive Activation & leak-free ARC task interface (Cycle 16, P0/B).

Fixes Cycle 15's two core issues:
  1. Unindexed library growth caused negative transfer (`acc@b25: 1.000 -> 0.722`) by
     unconditionally prepending all acquired tokens before foundational primitives.
  2. External ARC evaluator checked hidden test answers before invoking fallbacks.

Provides:
  - `CapabilityDescriptor`: compact descriptor empirically derived from probe grids.
  - `SelectiveCognitiveIndex`: filters/ranks acquired tokens strictly by observable
    demo constraints (`same_dims`, `expands_h`, `expands_w`, `shrinks`, `swaps_hw`,
    `same_colors`) and interleaves them with primitives so irrelevant growth cannot
    starve foundational search.
  - `solve_arc_task_leak_free()`: takes ONLY `(demos, test_inputs, ...)` — never sees
    hidden test outputs, commits ONE program for all test inputs!
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import random
from typing import Any

from concept.perception.objects import Grid
from concept.perception.spatial_ops import (
    InvalidOperation,
    SPATIAL_PRIMITIVES,
    SearchBudget,
    color_swap,
    fill_enclosed_holes,
    split_halves_overlay_or,
)
from concept.tokens.anti_unify import ExprNode, expanded_prim_cost
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import SynthesisResult, eval_expr_strict, synthesize_compositional
from concept.tokens.goal_directed_solver import (
    EffectSignature,
    extract_demo_constraints,
    order_ops_goal_directed,
)


@dataclass(frozen=True)
class CapabilityDescriptor:
    """Compact descriptor for descriptor-level retrieval without full recursive expansion."""
    token_id: str
    preserves_dims: bool
    swaps_hw: bool
    expands_h: bool
    expands_w: bool
    shrinks: bool
    preserves_color_multiset: bool
    is_color_masked: bool
    param_types: tuple[str, ...]
    expanded_cost: int
    dependency_depth: int


def _col_ms(g: Grid) -> Counter:
    return Counter(v for row in g for v in row if v != 0)


def derive_token_descriptor(
    tok: CognitiveToken,
    lib: CognitiveTokenLibrary,
    n_probes: int = 6,
    seed: int = 42,
) -> CapabilityDescriptor:
    """Empirically estimate a token's effect descriptor on probe grids (clearly labeled estimate)."""
    rng = random.Random(seed)
    vtypes = tuple(vt for _, vt in tok.template.variables_typed())
    p_dims = s_hw = e_h = e_w = shr = p_col = 0
    valid = 0
    is_masked = tok.template.op == "APPLY" or (
        tok.template.op == "SEQ"
        and any(isinstance(a, ExprNode) and a.op in ("APPLY", "CALL") for a in tok.template.args)
    )

    for _ in range(n_probes):
        h = rng.randint(4, 5)
        w = h + rng.choice([0, 1])
        g = [[0] * w for _ in range(h)]
        c_test = rng.randint(1, 5)
        for r, c in ((0, 0), (1, 0), (2, 0), (2, 1)):
            if r < h and c < w:
                g[r][c] = c_test
        grid: Grid = tuple(tuple(row) for row in g)
        if len(tok.param_names) == 0:
            call_expr = ExprNode("CALL", (tok.immutable_id,))
        elif len(tok.param_names) == 1 and vtypes and vtypes[0] == "color":
            call_expr = ExprNode("CALL", (tok.immutable_id, c_test))
        elif len(tok.param_names) == 1 and vtypes and vtypes[0] == "op":
            call_expr = ExprNode("CALL", (tok.immutable_id, "rot90"))
        else:
            continue
        try:
            out = eval_expr_strict(call_expr, grid, lib)
        except Exception:
            continue
        if isinstance(out, InvalidOperation):
            continue
        valid += 1
        hi, wi = len(grid), len(grid[0])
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
        if _col_ms(grid) == _col_ms(out):
            p_col += 1

    d = max(valid, 1)
    return CapabilityDescriptor(
        token_id=tok.immutable_id,
        preserves_dims=(p_dims == valid and valid > 0),
        swaps_hw=(s_hw > 0),
        expands_h=(e_h / d >= 0.8),
        expands_w=(e_w / d >= 0.8),
        shrinks=(shr > 0),
        preserves_color_multiset=(p_col / d >= 0.8),
        is_color_masked=is_masked,
        param_types=vtypes,
        expanded_cost=expanded_prim_cost(tok.template, lib),
        dependency_depth=lib.dependency_depth(tok.immutable_id),
    )


class SelectiveCognitiveIndex:
    """Compact contextual activation index for acquired CognitiveTokens."""

    def __init__(self, lib: CognitiveTokenLibrary) -> None:
        self.lib = lib
        self.descriptors: dict[str, CapabilityDescriptor] = {}
        self.rebuild()

    def rebuild(self) -> None:
        self.descriptors = {
            tid: derive_token_descriptor(tok, self.lib)
            for tid, tok in self.lib.tokens.items()
        }

    def score_for_demos(self, demos: list[tuple[Grid, Grid]], tid: str) -> float:
        d = self.descriptors.get(tid)
        if d is None:
            return -10.0
        c = extract_demo_constraints(demos)
        # Hard compatibility checks (prevent irrelevant dim-mismatch tokens from firing!)
        if c["same_dims"] and not d.preserves_dims:
            return -10.0
        if (c["expands_h"] or c["expands_w"]) and d.preserves_dims:
            return -10.0
        if c["shrinks"] and not d.shrinks:
            return -10.0

        # Check observable per-color transformation divergence:
        # color-masked tokens are relevant when EITHER only a subset of colors changed OR
        # different colors underwent different normalized shape changes (e.g. one rotated
        # while another merely translated).
        if d.is_color_masked and c["same_dims"]:
            changed_colors: set[int] = set()
            unchanged_colors: set[int] = set()
            shape_changed_colors: set[int] = set()
            for inp, out in demos:
                in_pts: dict[int, list[tuple[int, int]]] = {}
                out_pts: dict[int, list[tuple[int, int]]] = {}
                for r in range(len(inp)):
                    for col in range(len(inp[0])):
                        vi, vo = inp[r][col], out[r][col]
                        if vi != 0:
                            in_pts.setdefault(vi, []).append((r, col))
                        if vo != 0:
                            out_pts.setdefault(vo, []).append((r, col))
                        if vi != vo:
                            if vi != 0:
                                changed_colors.add(vi)
                            if vo != 0:
                                changed_colors.add(vo)
                        elif vi != 0:
                            unchanged_colors.add(vi)
                for cv, pts in in_pts.items():
                    opts = out_pts.get(cv, [])
                    if not opts:
                        continue  # clipped off edge — not evidence against masked transform
                    if len(opts) != len(pts):
                        shape_changed_colors.add(cv)
                        continue
                    mr0, mc0 = min(r for r, _ in pts), min(k for _, k in pts)
                    or0, oc0 = min(r for r, _ in opts), min(k for _, k in opts)
                    s_in = sorted((r - mr0, k - mc0) for r, k in pts)
                    s_out = sorted((r - or0, k - oc0) for r, k in opts)
                    if s_in != s_out:
                        shape_changed_colors.add(cv)
            only_subset_changed = bool(changed_colors) and bool(unchanged_colors - changed_colors)
            per_color_diverged = bool(shape_changed_colors) and bool((changed_colors | unchanged_colors) - shape_changed_colors)
            if not (only_subset_changed or per_color_diverged):
                return -2.0

        score = 0.0
        if c["same_dims"] and d.preserves_dims:
            score += 2.0
        if c["same_colors"] and d.preserves_color_multiset:
            score += 1.5
        if c["swaps_hw"] and d.swaps_hw:
            score += 3.0
        if c["expands_h"] and d.expands_h:
            score += 3.0
        if c["expands_w"] and d.expands_w:
            score += 3.0
        if c["shrinks"] and d.shrinks:
            score += 3.0
        # Slight preference for deeper / reused abstractions once compatible
        score += 0.3 * d.dependency_depth
        if "op" in d.param_types:
            score -= 1.0  # concrete color-masked tokens rank ahead of broader op-templates
        return score

    def retrieve_relevant(
        self,
        demos: list[tuple[Grid, Grid]],
        *,
        min_score: float = 0.0,
        max_tokens: int = 8,
    ) -> tuple[CognitiveTokenLibrary, int, int]:
        """Return a filtered sub-library of ONLY relevant tokens.

        Returns (filtered_lib, examined_count, retrieved_count).
        """
        examined = len(self.descriptors)
        scored: list[tuple[float, str]] = []
        for tid in self.descriptors:
            sc = self.score_for_demos(demos, tid)
            if sc >= min_score:
                scored.append((sc, tid))
        scored.sort(key=lambda x: (-x[0], x[1]))
        sub = CognitiveTokenLibrary()
        for _, tid in scored[:max_tokens]:
            sub.register(self.lib.tokens[tid])
        return sub, examined, len(sub.tokens)


def solve_selective(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    index: SelectiveCognitiveIndex | None,
    *,
    prim_names: tuple[str, ...] = (
        "rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose",
        "crop_nonzero", "tile_2x2", "concat_h_flip", "concat_v_flip",
        "shift_down_1", "shift_up_1", "shift_right_1", "shift_left_1",
        "gravity_down", "extract_largest", "extract_smallest", "extract_unique_color",
    ),
    sigs: dict[str, EffectSignature] | None = None,
    max_depth: int = 2,
    include_masked: bool = True,
    budget: SearchBudget | None = None,
    max_retrieved: int = 6,
    interleave_tokens: bool = False,
) -> tuple[SynthesisResult, int, int]:
    """Competitive search using ONLY contextually relevant acquired tokens.

    Passes `exec_lib=index.lib` so retrieved higher-order tokens retain access to their
    full dependency closure WITHOUT forcing those dependencies into the search frontier!
    """
    b = budget if budget is not None else SearchBudget(max_candidates=1000)
    examined = retrieved = 0
    sub_lib: CognitiveTokenLibrary | None = None
    exec_lib: CognitiveTokenLibrary | None = None
    if index is not None and index.lib.tokens:
        sub_lib, examined, retrieved = index.retrieve_relevant(demos, min_score=1.0, max_tokens=max_retrieved)
        if sub_lib.tokens:
            exec_lib = index.lib
        else:
            sub_lib = None

    ordered = prim_names
    if sigs is not None:
        ordered, _ = order_ops_goal_directed(demos, prim_names, sigs)

    res = synthesize_compositional(
        demos,
        test_in,
        token_lib=sub_lib,
        exec_lib=exec_lib,
        interleave_tokens=interleave_tokens,
        prim_names=ordered,
        include_masked=include_masked,
        max_depth=max_depth,
        budget=b,
    )
    return res, examined, retrieved


@dataclass
class TaskPrediction:
    program_str: str | None
    predictions: list[Grid | None]
    used_tokens: list[str]
    budget: SearchBudget
    status: str  # "solved_demo_consistent" | "budget_exhausted" | "no_program_found"


def solve_arc_task_leak_free(
    demos: list[tuple[Grid, Grid]],
    test_inputs: list[Grid],
    *,
    index: SelectiveCognitiveIndex | None = None,
    sigs: dict[str, EffectSignature] | None = None,
    max_candidates: int = 1000,
    max_depth: int = 2,
) -> TaskPrediction:
    """STRICTLY leak-free ARC task solver: NEVER accepts hidden test outputs!

    Synthesizes ONE program from demonstrations and applies it consistently across ALL test inputs.
    """
    b = SearchBudget(max_candidates=max_candidates)
    if not test_inputs:
        return TaskPrediction(None, [], [], b, "no_program_found")

    # Stage 1: Selective compositional synthesis on demo pairs (applied to first test input)
    res, _, _ = solve_selective(demos, test_inputs[0], index, sigs=sigs, max_depth=max_depth, budget=b)
    if res.program is not None and res.predicted is not None:
        # Apply the SAME committed program to every test input
        preds: list[Grid | None] = [res.predicted]
        lib_ref = index.lib if index is not None else None
        for ti in test_inputs[1:]:
            p = eval_expr_strict(res.program, ti, lib_ref)
            preds.append(None if isinstance(p, InvalidOperation) else p)
        return TaskPrediction(res.program.pretty(), preds, res.used_tokens, b, "solved_demo_consistent")

    # Stage 2: General color-swap / hole-fill / separator-overlay fallback (NO test-output access!)
    same_dims = all(len(i) == len(o) and len(i[0]) == len(o[0]) for i, o in demos)
    if same_dims:
        cols = sorted({v for i, o in demos for g in (i, o) for row in g for v in row})
        for i_c in range(len(cols)):
            for j_c in range(i_c + 1, len(cols)):
                if not b.charge_candidate():
                    return TaskPrediction(None, [None] * len(test_inputs), [], b, "budget_exhausted")
                c1, c2 = cols[i_c], cols[j_c]
                if all(color_swap(inp, c1, c2) == out for inp, out in demos):
                    return TaskPrediction(
                        f"color_swap:{c1}<->{c2}",
                        [color_swap(ti, c1, c2) for ti in test_inputs],
                        [],
                        b,
                        "solved_demo_consistent",
                    )
        for fc in [c for c in cols if c != 0]:
            if not b.charge_candidate():
                return TaskPrediction(None, [None] * len(test_inputs), [], b, "budget_exhausted")
            if all(fill_enclosed_holes(inp, fc) == out for inp, out in demos):
                return TaskPrediction(
                    f"fill_holes:{fc}",
                    [fill_enclosed_holes(ti, fc) for ti in test_inputs],
                    [],
                    b,
                    "solved_demo_consistent",
                )
    else:
        in_c = sorted({v for i, _ in demos for row in i for v in row if v != 0})
        out_c = sorted({v for _, o in demos for row in o for v in row if v != 0})
        if len(out_c) == 1:
            for sc in in_c:
                if not b.charge_candidate():
                    return TaskPrediction(None, [None] * len(test_inputs), [], b, "budget_exhausted")
                if all(split_halves_overlay_or(inp, sc, out_c[0]) == out for inp, out in demos):
                    preds = []
                    for ti in test_inputs:
                        p = split_halves_overlay_or(ti, sc, out_c[0])
                        preds.append(None if isinstance(p, InvalidOperation) else p)
                    return TaskPrediction(
                        f"split_and_overlay:sep={sc},out={out_c[0]}",
                        preds,
                        [],
                        b,
                        "solved_demo_consistent",
                    )

    status = "budget_exhausted" if b.exhausted() else "no_program_found"
    return TaskPrediction(None, [None] * len(test_inputs), [], b, status)
