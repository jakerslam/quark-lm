"""Progressive intellectual distillation: structural extraction, transactional rewriting & counterfactual utility.

Pure Python, zero Rust, zero PyTorch.
Cycle 50 principles:
  - Never hardcode specific primitives (squaring, doubling, etc.).
  - Every canonical restructuring is transactional & verified against original source evidence
    (rolls back atomically if ANY validation row fails).
  - Semantic identities, original expressions, provenance, and evidence are ALWAYS preserved.
  - Counterfactual utility distinguishes frequency from actual reasoning savings.
"""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from time import perf_counter
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.recursive_library import ast_node_count, digest, scope_math


def _node_key(node: Any) -> Any:
    if isinstance(node, E):
        return ("E", node.op, tuple(_node_key(a) for a in node.args))
    if isinstance(node, P):
        return ("P", node.name, node.param_type)
    if isinstance(node, Fraction):
        return ("F", node.numerator, node.denominator)
    return ("L", type(node).__name__, node)


def _iter_proper_subtrees(node: Any, *, is_root: bool = True):
    if not isinstance(node, E):
        return
    if not is_root:
        yield node
    for arg in node.args:
        yield from _iter_proper_subtrees(arg, is_root=False)


def _replace_subtree(node: Any, target_key: Any, replacement: Any) -> tuple[Any, int]:
    if _node_key(node) == target_key:
        return replacement, 1
    if isinstance(node, E):
        changed = 0
        new_args = []
        for arg in node.args:
            na, c = _replace_subtree(arg, target_key, replacement)
            new_args.append(na)
            changed += c
        if changed:
            return E(node.op, tuple(new_args)), changed
    return node, 0


def extract_shared_subtrees(
    graph: Any,
    *,
    min_support: int = 2,
    min_nodes: int = 3,
    max_candidates: int = 8,
) -> list[dict[str, Any]]:
    """Mine recurring proper unary subtrees across DISTINCT verified `graph.sources`.

    General & domain-agnostic (works on polynomials, rationals, nested calls, etc.).
    """
    buckets: dict[Any, dict[str, Any]] = {}
    seen_sources_by_key: dict[Any, set[str]] = defaultdict(set)
    seen_prog_keys: set[Any] = set()

    for sid in sorted(graph.sources):
        src = graph.sources[sid]
        if src.domain != "number" or not isinstance(src.body, E):
            continue
        # Deduplicate identical source programs so aliases never inflate support
        pkey = _node_key(src.body)
        if pkey in seen_prog_keys:
            continue
        seen_prog_keys.add(pkey)
        for sub in _iter_proper_subtrees(src.body):
            if sub.op in ("VAR", "CONST") or ast_node_count(sub) < min_nodes:
                continue
            vtypes = list(sub.variables_typed())
            # Extract clean single-variable reusable unary primitives
            if len(vtypes) != 1 or vtypes[0][1] != "number":
                continue
            sk = _node_key(sub)
            if sid in seen_sources_by_key[sk]:
                continue
            seen_sources_by_key[sk].add(sid)
            entry = buckets.setdefault(sk, {
                "expr": sub,
                "var_name": vtypes[0][0],
                "nodes": ast_node_count(sub),
                "support_sources": [],
                "key": sk,
            })
            entry["support_sources"].append(sid)

    ranked = [
        e for e in buckets.values()
        if len(e["support_sources"]) >= min_support
    ]
    # Rank by total estimated structural node savings: (support - 1) * (nodes - 2)
    ranked.sort(
        key=lambda e: (-(len(e["support_sources"]) - 1) * max(1, e["nodes"] - 2), -e["nodes"], e["expr"].pretty())
    )
    out = []
    for e in ranked[:max_candidates]:
        out.append({
            "expr": e["expr"],
            "pretty": e["expr"].pretty(),
            "var_name": e["var_name"],
            "nodes": e["nodes"],
            "support_count": len(e["support_sources"]),
            "support_sources": list(e["support_sources"]),
            "est_nodes_saved": (len(e["support_sources"]) - 1) * max(1, e["nodes"] - 2),
        })
    return out


def distill_rewrite_sources(
    graph: Any,
    subtree_expr: E,
    var_name: str,
    *,
    provenance: str = "distilled_shared_primitive",
) -> dict[str, Any]:
    """Transactionally extract `subtree_expr` into a canonical token & rewrite matching sources.

    Preserves `source.original`, semantic IDs, validation records, and rolls back atomically
    if ANY rewritten source fails independent verification against its validation rows.
    """
    t0 = perf_counter()
    scoped = scope_math(subtree_expr)
    tid = "tok:distill:" + digest(("distill", var_name, scoped))
    target_key = _node_key(subtree_expr)
    replacement = E("CALL", (tid, P(var_name, "number")))

    # Snapshot affected sources before mutating so rollback is 100% atomic!
    existed = tid in graph.lib.tokens
    old_domain = graph.domains.get(tid)
    old_bodies: dict[str, Any] = {}
    rewritten_sids: list[str] = []
    replacements = 0

    if not existed:
        tok = CognitiveToken(
            immutable_id=tid,
            template=graph.intern(scoped),
            param_names=(var_name,),
            provenance=provenance,
            dependencies=(),
            epistemic_status="validated",
            validation_count=0,
        )
        graph.lib.tokens[tid] = tok
        graph.domains[tid] = "number"

    try:
        for sid in sorted(graph.sources):
            src = graph.sources[sid]
            if src.domain != "number" or not isinstance(src.body, E):
                continue
            new_body, cnt = _replace_subtree(src.body, target_key, replacement)
            if cnt == 0:
                continue
            # Independently verify rewritten source against ALL its validation rows!
            for env, expected in src.validation:
                r = eval_math_expr(new_body, env, graph.lib, _max_depth=64)
                if isinstance(r, MathError) or r != expected:
                    raise ValueError(f"distill_verification_failed:{sid}")
            old_bodies[sid] = src.body
            src.body = graph.intern(new_body)
            rewritten_sids.append(sid)
            replacements += cnt

        if not rewritten_sids:
            raise ValueError("no_sources_rewritten")

        if not existed:
            graph.lib.tokens[tid].validation_count = len(rewritten_sids)
            graph.record_acquisition(tid)
        graph.events.append({
            "kind": "distilled",
            "token": tid,
            "expression": subtree_expr.pretty(),
            "rewritten_sources": rewritten_sids,
            "replacements": replacements,
        })
    except ValueError as exc:
        # Atomic rollback!
        for sid, ob in old_bodies.items():
            graph.sources[sid].body = ob
        if not existed:
            graph.lib.tokens.pop(tid, None)
            if old_domain is None:
                graph.domains.pop(tid, None)
            else:
                graph.domains[tid] = old_domain
        return {
            "ok": False,
            "status": str(exc),
            "token": tid,
            "rewritten_sources": [],
            "replacements": 0,
            "ms": round((perf_counter() - t0) * 1000.0, 2),
        }

    return {
        "ok": True,
        "status": "committed",
        "token": tid,
        "expression": subtree_expr.pretty(),
        "rewritten_sources": rewritten_sids,
        "replacements": replacements,
        "ms": round((perf_counter() - t0) * 1000.0, 2),
    }


def evaluate_counterfactual_utility(
    learner: Any,
    calibration_tasks: list[tuple[str, Any]],
    candidate_tid: str,
    *,
    budget: int = 400,
    op_cap: int = 100000,
) -> dict[str, Any]:
    """Measure marginal counterfactual utility of `candidate_tid` (with vs without) on calibration tasks."""
    from concept.tokens.constructive_reasoner import Exhausted, Work
    from concept.tokens.property_index import HierarchicalPropertyIndex
    from concept.tokens.unified_scheduler import UnifiedScheduler

    t0 = perf_counter()
    results = {}
    for arm, excl in (("with", frozenset()), ("without", frozenset({candidate_tid}))):
        solved = 0
        evals = 0
        ops = 0
        pi = HierarchicalPropertyIndex(learner.graph.lib, learner.graph.domains)
        for _name, rows in calibration_tasks:
            w = Work(budget, op_cap)
            sc = UnifiedScheduler(
                learner.graph.lib, learner.graph.domains, index=learner.index,
                recent_reserve=0, diversity_activation=True, residual_join=True,
                memoize_calls=True, goal_directed_complement=True,
                retrieval_rounds=2, property_index=pi,
            )
            try:
                expr, _ = sc.solve(rows[:5], ("x",), work=w, excluded=excl)
            except Exhausted:
                expr = None
            ok = expr is not None and all(
                eval_math_expr(expr, e, learner.graph.lib, _max_depth=64) == y
                for e, y in rows[5:]
            )
            solved += int(ok)
            evals += w.evaluated
            ops += w.spent()
        results[arm] = {"solved": solved, "evals": evals, "ops": ops}

    delta_solved = results["with"]["solved"] - results["without"]["solved"]
    delta_ops = results["without"]["ops"] - results["with"]["ops"]  # positive => candidate SAVED ops!
    delta_evals = results["without"]["evals"] - results["with"]["evals"]
    return {
        "token": candidate_tid,
        "with": results["with"],
        "without": results["without"],
        "delta_solved": delta_solved,
        "delta_evals_saved": delta_evals,
        "delta_ops_saved": delta_ops,
        "keep_active": (delta_solved > 0) or (delta_solved == 0 and delta_ops > 0),
        "calibration_ms": round((perf_counter() - t0) * 1000.0, 2),
    }
