"""End-to-end autonomous cognitive acquisition loop & parameter binder (Cycle 13, P1/P2).

Closes Cycle 12's gap:
  Demonstrations -> Synthesize concrete programs (NO oracle!) -> Structural skeleton clustering
  -> Typed anti-unification -> MDL/utility promotion -> Pure-JSON CognitiveTokenLibrary
  -> Contextual retrieval -> Autonomous parameter binding (exhaustive vs property-diff)
  -> Execute & verify on held-out examples!
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from concept.perception.objects import Grid
from concept.perception.spatial_ops import (
    InvalidOperation,
    SPATIAL_PRIMITIVES,
    SearchBudget,
    apply_object_masked,
)
from concept.tokens.anti_unify import ExprNode, anti_unify, execute_expr
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


def _safe_apply_masked(g: Grid, color: int, fn: Any) -> Grid:
    res = apply_object_masked(g, color, fn)
    if isinstance(res, InvalidOperation):
        return g
    return res


def synthesize_concrete_program(
    demos: list[tuple[Grid, Grid]],
    *,
    prim_names: tuple[str, ...] = ("rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose"),
    budget: SearchBudget | None = None,
) -> ExprNode | None:
    """Discover a concrete APPLY(PRIM(op), SELECT_COLOR(c)) or PRIM(op) program from demos alone."""
    # Candidate colors present in demos (observable, never oracle)
    colors = sorted({v for inp, _ in demos for row in inp for v in row if v != 0})
    # 1. Try single global primitive first
    for op in prim_names:
        if budget and not budget.charge_candidate():
            return None
        fn = SPATIAL_PRIMITIVES[op]
        if budget:
            budget.primitive_ops_executed += len(demos)
        if all(fn(inp) == out for inp, out in demos):
            return ExprNode("PRIM", (op,))

    # 2. Try masked color-selected single primitive
    for op in prim_names:
        fn = SPATIAL_PRIMITIVES[op]
        for c in colors:
            if budget and not budget.charge_candidate():
                return None
            if budget:
                budget.primitive_ops_executed += len(demos)
            if all(apply_object_masked(inp, c, fn) == out for inp, out in demos):
                return ExprNode("APPLY", (ExprNode("PRIM", (op,)), ExprNode("SELECT_COLOR", (c,))))
    return None


@dataclass
class PromotionReport:
    promoted: list[str] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)
    pairs_considered: int = 0
    clusters_formed: int = 0


def discover_and_promote_abstractions(
    programs: list[ExprNode],
    library: CognitiveTokenLibrary,
    *,
    min_support: int = 2,
    max_vars: int = 1,
) -> PromotionReport:
    """Cluster discovered programs by AST skeleton, anti-unify pairs, promote via utility/MDL."""
    report = PromotionReport()
    clusters: dict[str, list[ExprNode]] = defaultdict(list)
    for p in programs:
        clusters[p.skeleton()].append(p)
    report.clusters_formed = len(clusters)

    seen_templates: set[str] = {t.template.pretty() for t in library.tokens.values()}
    for skel, group in sorted(clusters.items()):
        if len(group) < min_support:
            report.rejected.append((skel, "insufficient_support"))
            continue
        # Compare representative pairs within the cluster (no blind cross-cluster O(N^2))
        unique_group = list(dict.fromkeys(group))
        if len(unique_group) < min_support:
            report.rejected.append((skel, "identical_programs_no_generalization"))
            continue
        p0, p1 = unique_group[0], unique_group[1]
        report.pairs_considered += 1
        lgg = anti_unify(p0, p1)
        vars_info = lgg.variables_typed()
        pretty = lgg.pretty()

        if len(vars_info) == 0:
            report.rejected.append((pretty, "no_parameters_discovered"))
            continue
        if len(vars_info) > max_vars:
            report.rejected.append((pretty, f"too_many_free_vars_{len(vars_info)}"))
            continue
        if pretty in seen_templates:
            report.rejected.append((pretty, "duplicate_template"))
            continue

        # Count how many discovered programs match this template via simple substitution
        tid = f"tok:auto_{lgg.op.lower()}_{len(library.tokens)}"
        deps: list[str] = []
        if lgg.op == "APPLY" and isinstance(lgg.args[0], ExprNode) and lgg.args[0].op == "PRIM":
            deps.append(f"prim:{lgg.args[0].args[0]}")
        tok = CognitiveToken(
            immutable_id=tid,
            template=lgg,
            param_names=tuple(v for v, _ in vars_info),
            provenance="autonomous_anti_unification",
            dependencies=tuple(deps),
        )
        library.register(tok)
        seen_templates.add(pretty)
        report.promoted.append(tid)
    return report


def infer_changed_colors(demos: list[tuple[Grid, Grid]]) -> list[int]:
    """Observable property-difference analyzer: returns colors whose cell positions changed."""
    changed: set[int] = set()
    for inp, out in demos:
        if len(inp) != len(out) or len(inp[0]) != len(out[0]):
            return sorted({v for row in inp for v in row if v != 0})
        for r in range(len(inp)):
            for c in range(len(inp[0])):
                if inp[r][c] != out[r][c]:
                    if inp[r][c] != 0:
                        changed.add(inp[r][c])
                    if out[r][c] != 0:
                        changed.add(out[r][c])
    return sorted(changed)


def solve_with_cognitive_tokens(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    library: CognitiveTokenLibrary,
    *,
    binding_strategy: str = "property_diff",  # "exhaustive" | "property_diff"
    budget: SearchBudget | None = None,
) -> tuple[Grid | None, ExprNode | None, int]:
    """Retrieve acquired CognitiveTokens contextually and bind unseen args with ZERO oracle.

    Returns (predicted_grid, bound_expr, binding_attempts).
    """
    candidates = library.retrieve_by_op(op_name="APPLY", param_type="color")
    if budget:
        budget.retrievals += 1
    binding_attempts = 0

    if binding_strategy == "property_diff":
        colors = infer_changed_colors(demos)
    else:
        colors = sorted({v for inp, _ in demos for row in inp for v in row if v != 0})

    for tok in candidates:
        param_name = tok.param_names[0]
        for c in colors:
            binding_attempts += 1
            if budget:
                budget.parameter_bindings += 1
                if not budget.charge_candidate():
                    return None, None, binding_attempts
            inst = tok.template.substitute({param_name: c}, check_types=True)
            if budget:
                budget.primitive_ops_executed += len(demos)
                budget.verifications += 1
            ok = all(
                execute_expr(inst, inp, SPATIAL_PRIMITIVES, _safe_apply_masked, library) == out
                for inp, out in demos
            )
            if ok:
                tok.uses += 1
                pred = execute_expr(inst, test_in, SPATIAL_PRIMITIVES, _safe_apply_masked, library)
                return pred, inst, binding_attempts
    return None, None, binding_attempts
