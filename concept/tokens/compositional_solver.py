"""Unified typed compositional solver & recursive acquisition engine (Cycle 14, P0/P1).

Key upgrades over Cycle 13:
  1. Strict `InvalidOperation` propagation — invalid ops NEVER become identity grids!
  2. Exact short-circuit execution accounting — charges ONLY executed demos.
  3. Multi-step `SEQ` synthesis over BOTH foundational primitives AND acquired `CognitiveToken`s
     via `CALL(token_id, args...)` (enabling genuine Gen 1 -> Gen 2 -> Gen 3 recursive acquisition!).
  4. Type-directed composition + optional behavioral equivalence pruning.
  5. Fortified promotion: verifies generalized template against EVERY supporting program and
     records actual AST description-length savings (`nodes_before - nodes_after`).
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
from concept.tokens.acquisition_loop import infer_changed_colors
from concept.tokens.anti_unify import ExprNode, anti_unify, ast_node_count, execute_expr, expanded_prim_cost
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


def eval_expr_strict(
    expr: ExprNode,
    grid: Grid,
    token_lib: CognitiveTokenLibrary | None = None,
) -> Grid | InvalidOperation:
    """Single unified execution path — propagates InvalidOperation strictly."""
    return execute_expr(
        expr,
        grid,
        SPATIAL_PRIMITIVES,
        apply_object_masked,
        token_lib=token_lib,
        _invalid_cls=InvalidOperation,
    )


def _check_demos_strict(
    expr: ExprNode,
    demos: list[tuple[Grid, Grid]],
    token_lib: CognitiveTokenLibrary | None,
    budget: SearchBudget,
) -> bool:
    """Short-circuit demo verification charging ONLY actually executed demos."""
    for inp, out in demos:
        budget.primitive_ops_executed += expanded_prim_cost(expr, token_lib)
        res = eval_expr_strict(expr, inp, token_lib)
        if isinstance(res, InvalidOperation) or res != out:
            return False
    return True


def _run_step_outputs(
    expr: ExprNode,
    inputs: tuple[Grid, ...],
    token_lib: CognitiveTokenLibrary | None,
    budget: SearchBudget,
) -> tuple[Grid, ...] | InvalidOperation:
    outs: list[Grid] = []
    for inp in inputs:
        budget.primitive_ops_executed += expanded_prim_cost(expr, token_lib)
        res = eval_expr_strict(expr, inp, token_lib)
        if isinstance(res, InvalidOperation):
            return res
        outs.append(res)
    return tuple(outs)


@dataclass
class SynthesisResult:
    program: ExprNode | None
    predicted: Grid | None
    used_tokens: list[str]
    expanded_depth: int
    pruned_duplicates: int
    budget: SearchBudget


def _extract_called_tokens(expr: ExprNode) -> list[str]:
    found: list[str] = []
    def _walk(node: Any) -> None:
        if isinstance(node, ExprNode):
            if node.op == "CALL" and node.args:
                found.append(str(node.args[0]))
            for a in node.args:
                _walk(a)
    _walk(expr)
    return list(dict.fromkeys(found))


def synthesize_compositional(
    demos: list[tuple[Grid, Grid]],
    test_in: Grid,
    *,
    token_lib: CognitiveTokenLibrary | None = None,
    exec_lib: CognitiveTokenLibrary | None = None,
    interleave_tokens: bool = False,
    prim_names: tuple[str, ...] = (
        "rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose",
        "crop_nonzero", "tile_2x2", "concat_h_flip", "concat_v_flip",
        "shift_down_1", "shift_up_1", "shift_right_1", "shift_left_1",
        "gravity_down", "extract_largest", "extract_smallest", "extract_unique_color",
    ),
    include_masked: bool = True,
    max_depth: int = 2,
    use_behavioral_pruning: bool = True,
    budget: SearchBudget | None = None,
) -> SynthesisResult:
    """Unified BFS compositional solver over primitives AND acquired CognitiveTokens.

    - `token_lib`: root capabilities allowed into the ACTIVE search frontier.
    - `exec_lib`: full dependency-closure library used when EXECUTING `CALL` references
      (defaults to `token_lib`). Keeps dependencies executable without bloating search!
    - `interleave_tokens`: when True, competitively interleaves token calls and raw
      primitives so acquired tokens never starve foundational operations.
    """
    b = budget if budget is not None else SearchBudget(max_candidates=1000)
    resolve_lib = exec_lib if exec_lib is not None else token_lib
    demo_inputs = tuple(i for i, _ in demos)
    demo_outputs = tuple(o for _, o in demos)

    tok_atoms: list[ExprNode] = []
    prim_atoms: list[ExprNode] = []
    changed_cols = infer_changed_colors(demos)
    all_cols = sorted({v for inp, _ in demos for row in inp for v in row if v != 0})
    bind_cols = changed_cols if changed_cols else all_cols

    if token_lib is not None:
        def _tok_priority(t: CognitiveToken) -> tuple:
            vtypes = tuple(vt for _, vt in t.template.variables_typed())
            is_op_param = int("op" in vtypes)
            return (is_op_param, -resolve_lib.dependency_depth(t.immutable_id) if resolve_lib else 0, -t.uses, t.immutable_id)
        toks = sorted(token_lib.tokens.values(), key=_tok_priority)
        b.retrievals += 1
        for tok in toks:
            if len(tok.param_names) == 0:
                tok_atoms.append(ExprNode("CALL", (tok.immutable_id,)))
            elif len(tok.param_names) == 1:
                vtypes = dict(tok.template.variables_typed())
                ptype = vtypes.get(tok.param_names[0], "any")
                if ptype == "color":
                    for c in bind_cols:
                        b.parameter_bindings += 1
                        tok_atoms.append(ExprNode("CALL", (tok.immutable_id, c)))
                elif ptype == "op":
                    op_pool = ("rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose") if tok.template.op == "APPLY" else prim_names
                    for op_n in op_pool:
                        b.parameter_bindings += 1
                        tok_atoms.append(ExprNode("CALL", (tok.immutable_id, op_n)))

    # Global primitive ops
    for op in prim_names:
        prim_atoms.append(ExprNode("PRIM", (op,)))

    # Masked color-selected ops (only when same dims across demos)
    same_dims = all(len(i) == len(o) and len(i[0]) == len(o[0]) for i, o in demos)
    if include_masked and same_dims:
        for op in ("rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose"):
            for c in bind_cols:
                prim_atoms.append(ExprNode("APPLY", (ExprNode("PRIM", (op,)), ExprNode("SELECT_COLOR", (c,)))))

    if interleave_tokens and tok_atoms:
        atoms: list[ExprNode] = []
        ti_idx = pi_idx = 0
        while ti_idx < len(tok_atoms) or pi_idx < len(prim_atoms):
            if pi_idx < len(prim_atoms):
                atoms.append(prim_atoms[pi_idx])
                pi_idx += 1
            if ti_idx < len(tok_atoms):
                atoms.append(tok_atoms[ti_idx])
                ti_idx += 1
    else:
        atoms = tok_atoms + prim_atoms

    pruned_dups = 0
    seen_states: set[tuple[Grid, ...]] = {demo_inputs}
    frontier: list[tuple[ExprNode, tuple[Grid, ...]]] = []

    # Depth 1
    for expr in atoms:
        if not b.charge_candidate():
            return SynthesisResult(None, None, [], 0, pruned_dups, b)
        outs = _run_step_outputs(expr, demo_inputs, resolve_lib, b)
        if isinstance(outs, InvalidOperation):
            continue
        if outs == demo_outputs:
            pred = eval_expr_strict(expr, test_in, resolve_lib)
            if not isinstance(pred, InvalidOperation):
                return SynthesisResult(
                    expr, pred, _extract_called_tokens(expr),
                    expanded_prim_cost(expr, resolve_lib), pruned_dups, b,
                )
            continue
        if use_behavioral_pruning:
            if outs in seen_states:
                pruned_dups += 1
                continue
            seen_states.add(outs)
        frontier.append((expr, outs))
        if len(frontier) > b.max_queue_size:
            b.max_queue_size = len(frontier)

    # Depth 2..max_depth (compose frontier with atoms -> SEQ)
    for _depth in range(2, max_depth + 1):
        next_frontier: list[tuple[ExprNode, tuple[Grid, ...]]] = []
        for prefix_expr, prefix_outs in frontier:
            prefix_steps = prefix_expr.args if prefix_expr.op == "SEQ" else (prefix_expr,)
            for step in atoms:
                if not b.charge_candidate():
                    return SynthesisResult(None, None, [], 0, pruned_dups, b)
                outs = _run_step_outputs(step, prefix_outs, resolve_lib, b)
                if isinstance(outs, InvalidOperation):
                    continue
                comp = ExprNode("SEQ", prefix_steps + (step,))
                if outs == demo_outputs:
                    pred = eval_expr_strict(comp, test_in, resolve_lib)
                    if not isinstance(pred, InvalidOperation):
                        return SynthesisResult(
                            comp, pred, _extract_called_tokens(comp),
                            expanded_prim_cost(comp, resolve_lib), pruned_dups, b,
                        )
                    continue
                if use_behavioral_pruning:
                    if outs in seen_states:
                        pruned_dups += 1
                        continue
                    seen_states.add(outs)
                next_frontier.append((comp, outs))
                if len(next_frontier) > b.max_queue_size:
                    b.max_queue_size = len(next_frontier)
        frontier = next_frontier

    return SynthesisResult(None, None, [], 0, pruned_dups, b)


@dataclass
class FortifiedPromotionReport:
    promoted: list[str] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)
    dl_savings_nodes: dict[str, int] = field(default_factory=dict)
    supporting_counts: dict[str, int] = field(default_factory=dict)
    pairs_considered: int = 0


def _matches_template(concrete: ExprNode, template: ExprNode) -> dict[str, Any] | None:
    """Verify whether `concrete` is an exact substitution instance of `template`."""
    env: dict[str, Any] = {}
    def _match(c: Any, t: Any) -> bool:
        from concept.tokens.anti_unify import ParamVar
        if isinstance(t, ParamVar):
            if t.name in env:
                return env[t.name] == c
            env[t.name] = c
            return True
        if isinstance(c, ExprNode) and isinstance(t, ExprNode):
            if c.op != t.op or len(c.args) != len(t.args):
                return False
            return all(_match(ca, ta) for ca, ta in zip(c.args, t.args))
        return c == t
    return env if _match(concrete, template) else None


def promote_fortified(
    programs: list[ExprNode],
    library: CognitiveTokenLibrary,
    *,
    min_support: int = 2,
    max_vars: int = 1,
    prefix: str = "tok:auto",
) -> FortifiedPromotionReport:
    """Fortified abstraction promotion with full-group verification & real AST MDL savings."""
    report = FortifiedPromotionReport()
    clusters: dict[str, list[ExprNode]] = defaultdict(list)
    for p in programs:
        clusters[p.skeleton()].append(p)

    seen_templates: set[str] = {t.template.pretty() for t in library.tokens.values()}
    for skel, group in sorted(clusters.items()):
        uniq = list(dict.fromkeys(group))
        if len(uniq) < min_support:
            report.rejected.append((skel, "insufficient_unique_support"))
            continue
        # Group by best matching pair within the cluster (never stall on first mismatched pair!)
        candidate_lggs: list[tuple[ExprNode, list[tuple[str, str]], str]] = []
        seen_lgg_strs: set[str] = set()
        for i_p in range(min(len(uniq), 12)):
            for j_p in range(i_p + 1, min(len(uniq), 12)):
                report.pairs_considered += 1
                lgg_cand = anti_unify(uniq[i_p], uniq[j_p])
                vi = lgg_cand.variables_typed()
                pr = lgg_cand.pretty()
                if 1 <= len(vi) <= max_vars and pr not in seen_templates and pr not in seen_lgg_strs:
                    seen_lgg_strs.add(pr)
                    candidate_lggs.append((lgg_cand, vi, pr))
        if not candidate_lggs:
            report.rejected.append((skel, "no_valid_generalization_pair"))
            continue

        for lgg, vinfo, pretty in candidate_lggs:
            # Verify against ALL programs in the cluster (not just the first pair!)
            supported = [p for p in uniq if _matches_template(p, lgg) is not None]
            if len(supported) < min_support:
                report.rejected.append((pretty, "failed_cluster_support_verification"))
                continue

            # Real description-length delta (AST nodes before vs template + compact call sites)
            nodes_before = sum(ast_node_count(p) for p in supported)
            nodes_after = ast_node_count(lgg) + sum(1 + len(vinfo) for _ in supported)
            dl_savings = nodes_before - nodes_after
            if dl_savings <= 0:
                report.rejected.append((pretty, f"no_mdl_savings_{dl_savings}"))
                continue

            # Extract dependencies (both prim:* and recursive tok:*!)
            deps: list[str] = []
            def _collect_deps(n: Any) -> None:
                if isinstance(n, ExprNode):
                    if n.op == "PRIM" and n.args:
                        deps.append(f"prim:{n.args[0]}")
                    elif n.op == "CALL" and n.args:
                        deps.append(str(n.args[0]))
                    for a in n.args:
                        _collect_deps(a)
            _collect_deps(lgg)

            tid = f"{prefix}_{len(library.tokens)}"
            tok = CognitiveToken(
                immutable_id=tid,
                template=lgg,
                param_names=tuple(v for v, _ in vinfo),
                provenance="recursive_anti_unification" if any(d.startswith("tok:") for d in deps) else "anti_unification",
                dependencies=tuple(dict.fromkeys(deps)),
            )
            library.register(tok)
            seen_templates.add(pretty)
            report.promoted.append(tid)
            report.dl_savings_nodes[tid] = dl_savings
            report.supporting_counts[tid] = len(supported)
    return report
