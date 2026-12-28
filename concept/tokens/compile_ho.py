"""Minimal verified compilation (specialization) of bound higher-order calls.

Pure Python, zero Rust, zero PyTorch.
Lowers a fully bound `CALL(ho_tid, ...)` into an equivalent first-order `CALL` expression
WITHOUT expanding underlying `CALL` definitions into primitives. Preserves generalized
abstraction identity, bindings, and provenance as derived metadata.
"""

from __future__ import annotations

from time import perf_counter
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P


def compile_bound_ho(
    expr: E,
    lib: Any,
    *,
    excluded: frozenset[str] = frozenset(),
) -> tuple[E | None, dict[str, Any]]:
    """Specialize a closed, validated bound higher-order `CALL(ho_tid, ...)` to first-order `CALL`s.

    Returns (compiled_expr | None, metadata). Refuses specialization safely on missing,
    unvalidated, excluded, or unsupported tokens so callers can fall back to INVOKE execution.
    """
    t0 = perf_counter()
    if not isinstance(expr, E) or expr.op != "CALL" or not expr.args or lib is None:
        return None, {"status": "not_ho_call"}
    ho_tid = str(expr.args[0])
    if ho_tid in excluded or ho_tid not in lib.tokens:
        return None, {"status": "missing_or_excluded", "ho_token": ho_tid}
    tok = lib.tokens[ho_tid]
    vals = expr.args[1:]
    if len(vals) != len(tok.param_names):
        return None, {"status": "arity_mismatch", "ho_token": ho_tid}

    vtypes = dict(tok.template.variables_typed())
    bindings: dict[str, Any] = {}
    callable_bindings: dict[str, str] = {}
    for pname, raw_v in zip(tok.param_names, vals):
        if vtypes.get(pname) == "callable":
            if (
                not isinstance(raw_v, str)
                or raw_v in excluded
                or raw_v not in lib.tokens
                or lib.tokens[raw_v].epistemic_status != "validated"
            ):
                return None, {"status": "invalid_callable_binding", "param": pname, "value": raw_v}
            bindings[pname] = raw_v
            callable_bindings[pname] = raw_v
        else:
            bindings[pname] = raw_v

    def _lower(node: Any) -> Any:
        if isinstance(node, P):
            if node.name in bindings:
                return bindings[node.name]
            return node
        if isinstance(node, E):
            if node.op == "INVOKE" and node.args:
                target = node.args[0]
                if isinstance(target, P) and target.name in callable_bindings:
                    bound_tid = callable_bindings[target.name]
                    return E("CALL", (bound_tid, *(_lower(a) for a in node.args[1:])))
                if isinstance(target, str) and target in lib.tokens:
                    return E("CALL", (target, *(_lower(a) for a in node.args[1:])))
                raise ValueError(f"unresolved_invoke_target:{target!r}")
            return E(node.op, tuple(_lower(a) for a in node.args))
        return node

    try:
        lowered = _lower(tok.template)
    except ValueError as exc:
        return None, {"status": "lowering_failed", "reason": str(exc)}

    compile_us = (perf_counter() - t0) * 1_000_000.0
    return lowered, {
        "status": "compiled",
        "ho_token": ho_tid,
        "callable_bindings": callable_bindings,
        "compile_us": round(compile_us, 2),
        "derived_from": ho_tid,
    }


def verify_compiled_parity(
    ho_expr: E,
    compiled_expr: E,
    envs: list[dict[str, Any]],
    lib: Any,
    *,
    max_depth: int = 64,
) -> dict[str, Any]:
    """Differentially verify generalized HO execution vs compiled first-order execution.

    Cycle 48.1 Fortify: compares exact `MathError.reason` categories, not merely whether
    both executions failed.
    """
    mismatches = 0
    errors = 0
    for env in envs:
        r_ho = eval_math_expr(ho_expr, env, lib, _max_depth=max_depth)
        r_co = eval_math_expr(compiled_expr, env, lib, _max_depth=max_depth)
        if isinstance(r_ho, MathError) or isinstance(r_co, MathError):
            errors += 1
            if not (isinstance(r_ho, MathError) and isinstance(r_co, MathError) and r_ho.reason == r_co.reason):
                mismatches += 1
        elif r_ho != r_co:
            mismatches += 1
    return {
        "checks": len(envs),
        "error_cases": errors,
        "mismatches": mismatches,
        "ok": mismatches == 0,
    }
