"""Exact rational quantitative execution, discovery, multi-param abstraction & validation (Cycle 21).

Reuses Concept's unified `ExprNode`, `anti_unify`, and `CognitiveTokenLibrary` —
ZERO disconnected math token store, ZERO Core, ZERO PyTorch!
Uses `fractions.Fraction` for exact arithmetic with explicit `MathError` sentinels.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
from typing import Any

from concept.tokens.anti_unify import ExprNode, ParamVar, anti_unify, ast_node_count
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


@dataclass(frozen=True)
class MathError:
    reason: str


NumVal = Fraction | int


def _to_frac(v: Any) -> Fraction | MathError:
    if isinstance(v, Fraction):
        return v
    if isinstance(v, int) and not isinstance(v, bool):
        return Fraction(v)
    if isinstance(v, MathError):
        return v
    return MathError(f"invalid_number:{v!r}")


def eval_math_expr(
    expr: Any,
    env: dict[str, NumVal],
    token_lib: CognitiveTokenLibrary | None = None,
    *,
    _depth: int = 0,
    _max_depth: int = 10,
    _trace: list[tuple[str, str]] | None = None,
    _on_op=None,
    _on_call=None,
    _on_event=None,
    _call_depth: int = 0,
    _memo=None,
    _observe=None,
    _trusted: bool = True,
) -> Fraction | bool | MathError:
    """Evaluate a quantitative `ExprNode` with exact Fraction arithmetic and live CALL tracing."""
    if _depth > _max_depth:
        return MathError("recursion_depth_exceeded")
    if isinstance(expr, Fraction):
        return expr
    if isinstance(expr, ParamVar):
        return _to_frac(env[expr.name]) if expr.name in env else MathError(f"missing_var:{expr.name}")
    if isinstance(expr, int) and not isinstance(expr, bool):
        return Fraction(expr)
    if not isinstance(expr, ExprNode):
        return MathError(f"unsupported_node:{expr!r}")

    op = expr.op
    def evaluate(node, scope=env, call_depth=_call_depth):
        return eval_math_expr(node, scope, token_lib, _depth=_depth + 1, _max_depth=_max_depth,
                              _trace=_trace, _on_op=_on_op, _on_call=_on_call, _on_event=_on_event,
                              _call_depth=call_depth, _memo=_memo, _observe=_observe, _trusted=_trusted)

    arities = {"VAR": 1, "CONST": 1, "ADD": 2, "SUB": 2, "MUL": 2, "DIV": 2, "IF_GT": 4}
    if op in arities and len(expr.args) != arities[op] or op in ("CALL", "INVOKE") and not expr.args:
        return MathError(f"invalid_arity:{op}")
    if _on_op is not None and op in ("ADD", "SUB", "MUL", "DIV", "IF_GT", "CALL"):
        _on_op(op, _call_depth)
        if _observe is not None and op != "CALL":
            _observe(op, expr, env, _depth)
    if op == "VAR":
        name = str(expr.args[0])
        if name not in env:
            return MathError(f"missing_var:{name}")
        val = _to_frac(env[name])
        if _trace is not None:
            _trace.append(("VAR", f"{name}={val}"))
        return val
    if op == "CONST":
        return _to_frac(expr.args[0])
    if op in ("ADD", "SUB", "MUL", "DIV"):
        a = evaluate(expr.args[0])
        if isinstance(a, MathError):
            return a
        b = evaluate(expr.args[1])
        if isinstance(b, MathError):
            return b
        af, bf = _to_frac(a), _to_frac(b)
        if isinstance(af, MathError):
            return af
        if isinstance(bf, MathError):
            return bf
        if op == "ADD":
            return af + bf
        if op == "SUB":
            return af - bf
        if op == "MUL":
            return af * bf
        if bf == 0:
            return MathError("division_by_zero")
        return af / bf
    if op == "IF_GT":
        # IF_GT(lhs, rhs, then_expr, else_expr)
        lhs = evaluate(expr.args[0])
        rhs = evaluate(expr.args[1])
        if isinstance(lhs, MathError):
            return lhs
        if isinstance(rhs, MathError):
            return rhs
        branch = expr.args[2] if lhs > rhs else expr.args[3]
        return evaluate(branch)
    if op == "INVOKE":
        target = expr.args[0]
        tid = env.get(target.name) if isinstance(target, ParamVar) else target
        if (not isinstance(tid, str) or token_lib is None or tid not in token_lib.tokens
                or token_lib.tokens[tid].epistemic_status != "validated"):
            return MathError("invalid_callable")
        return evaluate(ExprNode("CALL", (tid, *expr.args[1:])))
    if op == "CALL":
        if token_lib is None:
            return MathError("missing_token_lib")
        tid = str(expr.args[0])
        if tid not in token_lib.tokens:
            return MathError(f"missing_dep:{tid}")
        tok = token_lib.tokens[tid]
        if _trusted and not token_lib.authorized(tid):
            return MathError(f"untrusted_token:{tid}:{tok.epistemic_status}")
        vals = expr.args[1:]
        if len(vals) != len(tok.param_names):
            return MathError(f"arity_mismatch:{tid}:{len(vals)}!={len(tok.param_names)}")
        if _trace is not None:
            _trace.append(("CALL", f"{tid}({','.join(str(v) for v in vals)})"))
        if _on_call is not None:
            _on_call(tid)
        sub_env = {}
        types = dict(tok.template.variables_typed())
        for pname, raw_v in zip(tok.param_names, vals):
            if types.get(pname) == "callable":
                value = env.get(raw_v.name) if isinstance(raw_v, ParamVar) else raw_v
                if (not isinstance(value, str) or value not in token_lib.tokens
                        or token_lib.tokens[value].epistemic_status != "validated"):
                    return MathError("invalid_callable")
                sub_env[pname] = value
                continue
            ev = evaluate(raw_v)
            if isinstance(ev, MathError):
                return ev
            sub_env[pname] = ev
        scope = {**env, **sub_env}
        if _observe is not None:
            _observe("CALL", tid, scope, _depth)
        # Private to one search over a frozen library. Preserve full execution
        # for provenance hooks, including nested calls. Never cache errors.
        key = None
        if _memo is not None and _trace is None and _on_event is None and _on_call is None:
            # Snapshot the actual reachable authorization context, including nested calls.
            from concept.tokens.recursive_library import references
            pending, seen = [tid], {}
            while pending:
                dep = pending.pop()
                if dep in seen:
                    continue
                item = token_lib.tokens.get(dep)
                if item is None:
                    seen[dep] = None
                    continue
                seen[dep] = (item.template, item.param_names, token_lib.authorized(dep))
                pending.extend(references(item.template))
            key = (_trusted, tuple(seen.items()), tid, _max_depth - _depth,
                   tuple(sorted((k, type(v), v) for k, v in scope.items())))
            if key in _memo:
                return _memo[key]
        inst = tok.template.substitute(sub_env)
        # Legacy tokens can refer to variables in the caller. New family
        # registration checks that all variables are explicitly bound.
        if _on_event is not None:
            _on_event("enter", tid, sub_env)
        result = evaluate(inst, scope, _call_depth + 1)
        if key is not None and isinstance(result, Fraction):
            _memo[key] = result
        if _on_event is not None:
            _on_event("exit", tid, result)
        return result
    return MathError(f"unknown_math_op:{op}")


def _fits_demos(expr: ExprNode, demos: list[tuple[dict[str, NumVal], NumVal]], token_lib: CognitiveTokenLibrary | None = None) -> bool:
    for env, expected in demos:
        res = eval_math_expr(expr, env, token_lib)
        if isinstance(res, MathError) or res != _to_frac(expected):
            return False
    return True


def discover_math_expr(
    demos: list[tuple[dict[str, NumVal], NumVal]],
    *,
    var_names: tuple[str, ...] = ("x",),
    const_pool: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 10),
    token_lib: CognitiveTokenLibrary | None = None,
    max_candidates: int = 1200,
) -> tuple[ExprNode | None, int]:
    """Autonomously discover exact quantitative expressions from worked examples alone (zero oracle!).

    Searches:
      1. Depth-1 proportional/offset forms: MUL(var, k), ADD(var, b), SUB(var, b)
      2. Depth-2 affine forms: ADD(MUL(var, k), b), SUB(MUL(var, k), b), ADD(MUL(v1, k), v2)
      3. Conditional forms: IF_GT(var, thr, ADD(var, bonus), var) / SUB
      4. Acquired token composition (when `token_lib` has quantitative tokens!)
    Returns (discovered_expr, candidates_evaluated).
    """
    cands = 0

    def _check(e: ExprNode) -> bool:
        nonlocal cands
        if cands >= max_candidates:
            return False
        cands += 1
        return _fits_demos(e, demos, token_lib)

    # 1. Single-step proportional & additive forms
    for vn in var_names:
        v = ExprNode("VAR", (vn,))
        for k in const_pool:
            for op in ("MUL", "ADD", "SUB"):
                e = ExprNode(op, (v, k))
                if _check(e):
                    return e, cands

    # 2. Two-variable sum: ADD(v1, v2)
    if len(var_names) >= 2:
        for i in range(len(var_names)):
            for j in range(i + 1, len(var_names)):
                e = ExprNode("ADD", (ExprNode("VAR", (var_names[i],)), ExprNode("VAR", (var_names[j],))))
                if _check(e):
                    return e, cands

    # 3. Depth-2 affine: ADD/SUB(MUL(v, k), b)
    for vn in var_names:
        v = ExprNode("VAR", (vn,))
        for k in const_pool:
            if k == 1:
                continue
            mk = ExprNode("MUL", (v, k))
            for b in const_pool:
                for op in ("ADD", "SUB"):
                    e = ExprNode(op, (mk, b))
                    if _check(e):
                        return e, cands

    # 4. Conditional adjustment: IF_GT(v, thr, SUB/ADD(v, adj), v)
    for vn in var_names:
        v = ExprNode("VAR", (vn,))
        for thr in const_pool:
            for adj in const_pool:
                for op in ("SUB", "ADD"):
                    e = ExprNode("IF_GT", (v, thr, ExprNode(op, (v, adj)), v))
                    if _check(e):
                        return e, cands

    # 5. Branching composition of acquired tokens (when token_lib is populated!)
    if token_lib is not None:
        q_toks = [t for t in token_lib.tokens.values() if t.template.op in ("MUL", "ADD", "SUB", "IF_GT")]
        for t in q_toks:
            for vn in var_names:
                v = ExprNode("VAR", (vn,))
                if len(t.param_names) == 1:
                    for k in const_pool:
                        e = ExprNode("CALL", (t.immutable_id, k))
                        if _check(e):
                            return e, cands
    return None, cands


def generalize_math_programs(
    programs: list[ExprNode],
    lib: CognitiveTokenLibrary,
    token_id: str,
    *,
    val_demos: list[tuple[dict[str, NumVal], NumVal]] | None = None,
    val_param_env: dict[str, Any] | None = None,
    max_vars: int = 3,
    provenance: str = "quantitative_anti_unification",
) -> tuple[CognitiveToken | None, str]:
    """Multi-parameter anti-unification + REAL independent semantic validation before promotion!"""
    if len(programs) < 2:
        return None, "insufficient_support"
    lgg = programs[0]
    for p in programs[1:]:
        lgg = anti_unify(lgg, p)
    params = lgg.variables()
    if len(params) == 0:
        return None, "no_parameters"
    if len(params) > max_vars:
        return None, f"too_many_params_{len(params)}"

    # Extract dependencies from primitives & nested CALLs
    deps: list[str] = []
    def _walk(n: Any) -> None:
        if isinstance(n, ExprNode):
            if n.op == "CALL" and n.args:
                deps.append(str(n.args[0]))
            elif n.op in ("ADD", "SUB", "MUL", "DIV", "IF_GT"):
                deps.append(f"prim:math.{n.op.lower()}")
            for a in n.args:
                _walk(a)
    _walk(lgg)

    tok = CognitiveToken(
        immutable_id=token_id,
        template=lgg,
        param_names=params,
        provenance=provenance,
        dependencies=tuple(dict.fromkeys(deps)),
    )

    # Real independent semantic validation (NEVER silently skip!)
    if val_demos is not None:
        if not val_demos:
            return None, "validation_missing"
        if val_param_env is None:
            return None, "validation_binding_missing"
        # Validate by actually executing through a temporary library
        tmp = CognitiveTokenLibrary()
        for k, v in lib.tokens.items():
            tmp.register(v)
        tmp.register(tok)
        call_args = tuple(val_param_env[p] for p in params)
        call_expr = ExprNode("CALL", (token_id,) + call_args)
        if not _fits_demos(call_expr, val_demos, tmp):
            return None, "semantic_validation_failed"

    if val_demos is None:
        return tok, "discovered_unvalidated"
    tok.epistemic_status = "validated"
    tok.validation_count = len(val_demos)
    lib.register(tok)
    return tok, "promoted_validated"
