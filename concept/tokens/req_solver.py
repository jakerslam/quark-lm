"""Generalized recursive requirement propagation over typed expression trees.

Pure Python, zero Rust, zero PyTorch.
Replaces pattern-specific binding handlers (e.g. F+G, F+2G, 2F-3G) with ONE general
recursive propagator operating over ordinary primitive inverse semantics:
  - ADD(L, R) = T  -> R = T - L  (or L = T - R)
  - SUB(L, R) = T  -> R = L - T  (or L = T + R)
  - MUL(L, R) = T  -> R = T / L  (if L != 0; 0*R=0 unconstrained; 0*R!=0 contradiction)
  - DIV(L, R) = T  -> R = L / T  (if T != 0; zero denominator rejected)
  - INVOKE(F, arg) -> lookup exact requirement in PropertyIndex (descriptor mode)
                      or check exact equality with existing binding for repeated F!

Every complete candidate is independently verified via `eval_math_expr` with full
`Work.operation` charging and transitive exclusion enforcement.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import Work
from concept.tokens.property_index import _poly_add, _poly_mul, _poly_sub, fit_poly_hypothesis


def _poly_is_zero(p: tuple[Fraction, ...]) -> bool:
    return all(c == 0 for c in p)


def _poly_is_const(p: tuple[Fraction, ...]) -> Fraction | None:
    if len(p) == 1:
        return p[0]
    if all(c == 0 for c in p[1:]):
        return p[0]
    return None


def _poly_scale(p: tuple[Fraction, ...], s: Fraction) -> tuple[Fraction, ...]:
    out = [c * s for c in p]
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def _poly_div_const(num: tuple[Fraction, ...], den: tuple[Fraction, ...]) -> tuple[Fraction, ...] | None:
    dc = _poly_is_const(den)
    if dc is None or dc == 0:
        return None
    return _poly_scale(num, Fraction(1) / dc)


def _collect_callable_counts(node: Any) -> Counter[str]:
    counts: Counter[str] = Counter()
    def _walk(n: Any) -> None:
        if isinstance(n, E):
            if n.op in ("CALL", "INVOKE") and n.args and isinstance(n.args[0], P) and n.args[0].param_type == "callable":
                counts[n.args[0].name] += 1
                for a in n.args[1:]:
                    _walk(a)
                return
            for a in n.args:
                _walk(a)
    _walk(node)
    return counts


def _eval_poly_if_known(
    node: Any,
    bindings: dict[str, str],
    arg_map: dict[str, str],
    poly_by_tid: dict[str, tuple[Fraction, ...]],
    max_deg: int = 2,
) -> tuple[Fraction, ...] | None:
    """Forward-evaluate exact polynomial descriptor of `node` if ALL callables in `node` are bound."""
    if isinstance(node, bool):
        return None
    if isinstance(node, (int, Fraction)):
        return (Fraction(node),)
    if isinstance(node, P):
        if node.param_type == "number" and node.name in arg_map:
            return (Fraction(0), Fraction(1))
        return None
    if not isinstance(node, E):
        return None
    if node.op == "VAR" and len(node.args) == 1:
        return (Fraction(0), Fraction(1))
    if node.op == "CONST" and len(node.args) == 1 and not isinstance(node.args[0], bool):
        return (Fraction(node.args[0]),)
    if node.op == "DIV" and len(node.args) == 2:
        l = _eval_poly_if_known(node.args[0], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        r = _eval_poly_if_known(node.args[1], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        if l is None or r is None:
            return None
        return _poly_div_const(l, r)
    if node.op in ("ADD", "SUB", "MUL") and len(node.args) == 2:
        l = _eval_poly_if_known(node.args[0], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        r = _eval_poly_if_known(node.args[1], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        if l is None or r is None:
            return None
        if node.op == "ADD":
            return _poly_add(l, r)
        if node.op == "SUB":
            return _poly_sub(l, r)
        return _poly_mul(l, r, max_deg=max_deg)
    if node.op in ("CALL", "INVOKE") and len(node.args) == 2 and isinstance(node.args[0], P) and node.args[0].param_type == "callable":
        tid = bindings.get(node.args[0].name)
        if tid is None or tid not in poly_by_tid:
            return None
        arg_p = _eval_poly_if_known(node.args[1], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        if arg_p is None:
            return None
        # Only direct identity argument x -> tok_p directly; otherwise compose
        if arg_p == (Fraction(0), Fraction(1)):
            return poly_by_tid[tid]
        tok_p = poly_by_tid[tid]
        acc: tuple[Fraction, ...] = (Fraction(0),)
        power: tuple[Fraction, ...] = (Fraction(1),)
        for idx, coeff in enumerate(tok_p):
            if coeff != 0:
                term = _poly_mul((coeff,), power, max_deg=max_deg)
                if term is None:
                    return None
                acc = _poly_add(acc, term)
            if idx < len(tok_p) - 1:
                nxt = _poly_mul(power, arg_p, max_deg=max_deg)
                if nxt is None:
                    if any(c != 0 for c in tok_p[idx + 1:]):
                        return None
                    break
                power = nxt
        return acc
    return None


def _propagate_poly(
    node: Any,
    req: tuple[Fraction, ...],
    bindings: dict[str, str],
    arg_map: dict[str, str],
    poly_by_tid: dict[str, tuple[Fraction, ...]],
    by_poly: dict[tuple[Fraction, ...], list[str]],
    allowed_ids: list[str],
    allowed_set: set[str],
    trace: list[dict[str, Any]],
    max_deg: int = 2,
    stats: dict[str, int] | None = None,
    max_propagations: int = 2000,
    max_anchor_trials: int = 500,
) -> dict[str, str] | None:
    """Recursively propagate exact polynomial requirement `req` down ANY supported tree."""
    if stats is not None:
        if stats["propagations"] >= max_propagations or stats["anchor_trials"] >= max_anchor_trials:
            stats["budget_exhausted"] = 1
            return None
        stats["propagations"] += 1

    # Base case 1: node is already completely known -> check exact agreement!
    known = _eval_poly_if_known(node, bindings, arg_map, poly_by_tid, max_deg=max_deg)
    if known is not None:
        return dict(bindings) if known == req else None

    if not isinstance(node, E):
        return None

    # Base case 2: unresolved callable invocation INVOKE(P(f, 'callable'), arg)
    if node.op in ("CALL", "INVOKE") and len(node.args) == 2 and isinstance(node.args[0], P) and node.args[0].param_type == "callable":
        pname = node.args[0].name
        arg_p = _eval_poly_if_known(node.args[1], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        if arg_p == (Fraction(0), Fraction(1)):
            if pname in bindings:
                cur_tid = bindings[pname]
                return dict(bindings) if poly_by_tid.get(cur_tid) == req else None
            # Direct O(1) descriptor lookup!
            cands = [t for t in by_poly.get(req, ()) if t in allowed_set]
            if stats is not None:
                stats["index_lookups"] += 1
            for tid in cands:
                nxt = dict(bindings)
                nxt[pname] = tid
                trace.append({"step": "bind_from_req", "param": pname, "token": tid, "req": [str(c) for c in req]})
                return nxt
            return None
        return None

    # Recursive case: binary primitive operator with one known child & one unknown child!
    if node.op in ("ADD", "SUB", "MUL", "DIV") and len(node.args) == 2:
        l_node, r_node = node.args
        l_val = _eval_poly_if_known(l_node, bindings, arg_map, poly_by_tid, max_deg=max_deg)
        r_val = _eval_poly_if_known(r_node, bindings, arg_map, poly_by_tid, max_deg=max_deg)

        if l_val is not None and r_val is None:
            if node.op == "ADD":
                sub_req = _poly_sub(req, l_val)
            elif node.op == "SUB":
                sub_req = _poly_sub(l_val, req)
            elif node.op == "MUL":
                if _poly_is_zero(l_val):
                    # 0 * R = 0 is unconstrained; 0 * R != 0 is contradiction!
                    return None if not _poly_is_zero(req) else dict(bindings)
                sub_req = _poly_div_const(req, l_val)
                if sub_req is None:
                    return None
            else:  # DIV: L / R = req -> R = L / req (if req != 0)
                if _poly_is_zero(req):
                    return None
                sub_req = _poly_div_const(l_val, req)
                if sub_req is None:
                    return None
            trace.append({"step": "propagate", "op": node.op, "side": "right", "sub_req": [str(c) for c in sub_req]})
            return _propagate_poly(r_node, sub_req, bindings, arg_map, poly_by_tid, by_poly, allowed_ids, allowed_set, trace, max_deg=max_deg, stats=stats, max_propagations=max_propagations, max_anchor_trials=max_anchor_trials)

        if r_val is not None and l_val is None:
            if node.op == "ADD":
                sub_req = _poly_sub(req, r_val)
            elif node.op == "SUB":
                sub_req = _poly_add(req, r_val)
            elif node.op == "MUL":
                if _poly_is_zero(r_val):
                    return None if not _poly_is_zero(req) else dict(bindings)
                sub_req = _poly_div_const(req, r_val)
                if sub_req is None:
                    return None
            else:  # DIV: L / R = req -> L = req * R
                if _poly_is_zero(r_val):
                    return None
                sub_req = _poly_mul(req, r_val, max_deg=max_deg)
                if sub_req is None:
                    return None
            trace.append({"step": "propagate", "op": node.op, "side": "left", "sub_req": [str(c) for c in sub_req]})
            return _propagate_poly(l_node, sub_req, bindings, arg_map, poly_by_tid, by_poly, allowed_ids, allowed_set, trace, max_deg=max_deg, stats=stats, max_propagations=max_propagations, max_anchor_trials=max_anchor_trials)

        # Both children still contain unknowns -> choose most-constrained unresolved callable, bind, recurse!
        unbound = [p for p in _collect_callable_counts(node) if p not in bindings]
        if not unbound:
            return None
        # Prefer callable appearing most frequently (maximizes constraint propagation!)
        counts = _collect_callable_counts(node)
        pick = sorted(unbound, key=lambda p: (-counts[p], p))[0]
        for tid in allowed_ids:
            if tid not in poly_by_tid:
                continue
            if stats is not None and stats["anchor_trials"] >= max_anchor_trials:
                stats["budget_exhausted"] = 1
                return None
            nxt_b = dict(bindings)
            nxt_b[pick] = tid
            if stats is not None:
                stats["anchor_trials"] += 1
            sub_trace: list[dict[str, Any]] = []
            res = _propagate_poly(node, req, nxt_b, arg_map, poly_by_tid, by_poly, allowed_ids, allowed_set, sub_trace, max_deg=max_deg, stats=stats, max_propagations=max_propagations, max_anchor_trials=max_anchor_trials)
            if res is not None:
                trace.append({"step": "anchor", "param": pick, "token": tid})
                trace.extend(sub_trace)
                return res
    return None


def solve_template_requirements(
    template_tid: str,
    tok: Any,
    lib: Any,
    domains: dict[str, str],
    demos: list[tuple[dict[str, Any], Any]],
    names: tuple[str, ...],
    work: Work,
    *,
    property_index: Any = None,
    allowed_ids: list[str] | None = None,
    memo: dict[Any, Any] | None = None,
    eval_max_depth: int = 64,
    max_deg: int = 2,
    max_propagations: int = 2000,
    max_anchor_trials: int = 500,
) -> tuple[E | None, dict[str, Any] | None]:
    """Resolve ANY supported higher-order template via generalized recursive requirement propagation.

    Zero pattern-specific handlers! Handles 2F(x)-3G(x), aF(x)+bG(x)+d, (F(x)-G(x))/c,
    F(x)+G(x)*H(x), F(x)-(G(x)+H(x)), repeated callables, etc.
    Always independently verifies the returned candidate via `eval_math_expr(..., _on_op=work.operation)`.
    """
    if property_index is None or not demos or not names:
        return None, None
    vname = names[0]
    t_poly = fit_poly_hypothesis(demos, vname, max_deg=max_deg)
    if t_poly is None:
        return None, None

    vtypes = dict(tok.template.variables_typed())
    call_ps = [p for p in tok.param_names if vtypes.get(p) == "callable"]
    val_ps = [p for p in tok.param_names if vtypes.get(p) != "callable"]
    if not call_ps or len(val_ps) != 1:
        return None, None

    if allowed_ids is None:
        allowed_ids = [t for t in sorted(property_index.poly_by_tid) if domains.get(t) == "number"]
    allowed_set = set(allowed_ids)
    # Degree-matched candidates first for speed, then remaining
    t_deg = len(t_poly) - 1
    ordered_ids = sorted(
        (t for t in allowed_ids if t in property_index.poly_by_tid),
        key=lambda t: (len(property_index.poly_by_tid[t]) - 1 != t_deg, t),
    )

    arg_map = {val_ps[0]: vname}
    trace: list[dict[str, Any]] = []
    stats = {"propagations": 0, "index_lookups": 0, "anchor_trials": 0, "budget_exhausted": 0}
    bindings = _propagate_poly(
        tok.template, t_poly, {}, arg_map,
        property_index.poly_by_tid, property_index.by_poly,
        ordered_ids, allowed_set, trace, max_deg=max_deg, stats=stats,
        max_propagations=max_propagations, max_anchor_trials=max_anchor_trials,
    )
    work.retrieved += stats["anchor_trials"] + stats["index_lookups"]
    if bindings is None or any(p not in bindings for p in call_ps):
        return None, None

    bmap: dict[str, Any] = {**bindings, val_ps[0]: E("VAR", (vname,))}
    expr = E("CALL", (template_tid, *(bmap[p] for p in tok.param_names)))
    # Independent verification with full Work.operation charging!
    if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
        return None, None
    work.constructed += 1
    work.evaluated += 1
    envs = [e for e, _ in demos]
    target = tuple(Fraction(y) for _, y in demos)
    if memo is None:
        memo = {}
    for e, expected in zip(envs, target):
        if work.spent() >= work.primitive_limit:
            return None, None
        r = eval_math_expr(expr, e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
        if isinstance(r, MathError) or r != expected:
            return None, None

    return expr, {
        "token": template_tid,
        "pattern": "general_recursive_requirement",
        "bindings": dict(bindings),
        "method": "recursive_req_propagation",
        "stats": stats,
        "propagation_trace": trace,
    }


def propagate_bool_req(op: str, target: bool, known_left: bool | None = None, known_right: bool | None = None) -> dict[str, Any]:
    """Boolean partial requirement propagation preserving relational ambiguity & contradictions.

    Returns dict with status in {"exact", "ambiguous", "contradiction", "unconstrained"}
    and any derived required value for the unresolved operand.
    """
    if op == "NOT":
        return {"status": "exact", "required": not target}
    if op == "AND":
        if target is True:
            if known_left is False or known_right is False:
                return {"status": "contradiction"}
            return {"status": "exact", "required_left": True, "required_right": True}
        # target is False
        if known_left is True:
            return {"status": "exact", "required_right": False} if known_right is not True else {"status": "contradiction"}
        if known_right is True:
            return {"status": "exact", "required_left": False}
        if known_left is False or known_right is False:
            return {"status": "unconstrained"}
        return {"status": "ambiguous", "constraint": "not_both_true"}
    if op == "OR":
        if target is False:
            if known_left is True or known_right is True:
                return {"status": "contradiction"}
            return {"status": "exact", "required_left": False, "required_right": False}
        # target is True
        if known_left is False:
            return {"status": "exact", "required_right": True} if known_right is not False else {"status": "contradiction"}
        if known_right is False:
            return {"status": "exact", "required_left": True}
        if known_left is True or known_right is True:
            return {"status": "unconstrained"}
        return {"status": "ambiguous", "constraint": "at_least_one_true"}
    return {"status": "unsupported"}


# ---------------------------------------------------------------------------
# Cycle 45: Generalized Contextual Behavior-Vector Requirement Propagation
# ---------------------------------------------------------------------------

class _Unconstrained:
    """Sentinel marking an observation row where any finite value satisfies the relation (e.g., 0 * b = 0)."""
    def __repr__(self) -> str:
        return "UNCONSTRAINED"


UNCONSTRAINED = _Unconstrained()


def _vec_eval_if_known(
    node: Any,
    bindings: dict[str, str],
    arg_map: dict[str, str],
    envs: list[dict[str, Any]],
    lib: Any,
    work: Work,
    memo: dict[Any, Any],
    eval_max_depth: int,
) -> tuple[Fraction, ...] | None:
    """Evaluate `node` across `envs` if ALL callables in `node` are already bound."""
    if isinstance(node, bool):
        return None
    if isinstance(node, (int, Fraction)):
        v = Fraction(node)
        return (v,) * len(envs)
    if isinstance(node, P):
        if node.param_type == "number" and node.name in arg_map:
            vn = arg_map[node.name]
            return tuple(Fraction(e[vn]) for e in envs)
        return None
    if not isinstance(node, E):
        return None
    if node.op == "VAR" and len(node.args) == 1:
        vn = str(node.args[0])
        return tuple(Fraction(e[vn]) for e in envs)
    if node.op == "CONST" and len(node.args) == 1 and not isinstance(node.args[0], bool):
        v = Fraction(node.args[0])
        return (v,) * len(envs)
    if node.op in ("ADD", "SUB", "MUL", "DIV") and len(node.args) == 2:
        l = _vec_eval_if_known(node.args[0], bindings, arg_map, envs, lib, work, memo, eval_max_depth)
        r = _vec_eval_if_known(node.args[1], bindings, arg_map, envs, lib, work, memo, eval_max_depth)
        if l is None or r is None:
            return None
        out: list[Fraction] = []
        for a, b in zip(l, r):
            if node.op == "ADD":
                out.append(a + b)
            elif node.op == "SUB":
                out.append(a - b)
            elif node.op == "MUL":
                out.append(a * b)
            else:
                if b == 0:
                    return None
                out.append(a / b)
        return tuple(out)
    if node.op in ("CALL", "INVOKE") and len(node.args) == 2 and isinstance(node.args[0], P) and node.args[0].param_type == "callable":
        tid = bindings.get(node.args[0].name)
        if tid is None:
            return None
        arg_v = _vec_eval_if_known(node.args[1], bindings, arg_map, envs, lib, work, memo, eval_max_depth)
        if arg_v is None:
            return None
        vals: list[Fraction] = []
        for e, av in zip(envs, arg_v):
            if work.spent() >= work.primitive_limit:
                return None
            res = eval_math_expr(E("CALL", (tid, av)), e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
            if isinstance(res, MathError) or not isinstance(res, Fraction):
                return None
            vals.append(res)
        return tuple(vals)
    return None


def _inv_vec(op: str, req_vec: tuple[Any, ...], known_vec: tuple[Fraction, ...], side: str) -> tuple[Any, ...] | None:
    """Elementwise inverse preserving UNCONSTRAINED rows & rejecting contradictions / div-by-zero."""
    out: list[Any] = []
    for t, k in zip(req_vec, known_vec):
        if t is UNCONSTRAINED:
            out.append(UNCONSTRAINED)
            continue
        if op == "ADD":
            out.append(t - k)
        elif op == "SUB":
            out.append((k - t) if side == "right" else (t + k))
        elif op == "MUL":
            if k == 0:
                if t != 0:
                    return None  # contradiction: 0 * ? != 0
                out.append(UNCONSTRAINED)
            else:
                out.append(t / k)
        elif op == "DIV":
            if side == "right":  # k / ? = t
                if t == 0:
                    if k != 0:
                        return None
                    out.append(UNCONSTRAINED)
                else:
                    out.append(k / t)
            else:  # ? / k = t
                if k == 0:
                    return None
                out.append(t * k)
        else:
            return None
    return tuple(out)


def _arg_output_consistent(arg_vec: tuple[Fraction, ...], req_vec: tuple[Any, ...]) -> bool:
    """Duplicate-argument consistency: if arg[i] == arg[j], required outputs must agree!"""
    seen: dict[Fraction, Fraction] = {}
    for a, r in zip(arg_vec, req_vec):
        if r is UNCONSTRAINED:
            continue
        if a in seen and seen[a] != r:
            return False
        seen[a] = r
    return True


def _vec_matches(actual: tuple[Fraction, ...], req: tuple[Any, ...]) -> bool:
    return all(r is UNCONSTRAINED or a == r for a, r in zip(actual, req))


def solve_contextual_requirements(
    template_tid: str,
    tok: Any,
    lib: Any,
    domains: dict[str, str],
    demos: list[tuple[dict[str, Any], Any]],
    names: tuple[str, ...],
    work: Work,
    *,
    allowed_ids: list[str] | None = None,
    memo: dict[Any, Any] | None = None,
    eval_max_depth: int = 64,
    max_propagations: int = 1000,
    max_anchor_trials: int = 200,
) -> tuple[E | None, dict[str, Any] | None]:
    """Contextual behavior-vector recursive requirement solver (works on NON-polynomial capabilities!).

    Handles:
      - Rational functions like 1/(x+c), (x+a)/(x+b)
      - Weighted combinations of non-polynomial functions (e.g. 2*F(x) - 3*G(x))
      - Nested callable composition F(G(x)) with derived argument vectors & duplicate-arg consistency
      - Partial UNCONSTRAINED positions (e.g. 0 * ? = 0) & contradictions
    Strictly bounded by `work.limit`, `work.primitive_limit`, `max_propagations`, `max_anchor_trials`.
    """
    if not demos or not names:
        return None, None
    vtypes = dict(tok.template.variables_typed())
    call_ps = [p for p in tok.param_names if vtypes.get(p) == "callable"]
    val_ps = [p for p in tok.param_names if vtypes.get(p) != "callable"]
    if not call_ps or len(val_ps) != 1:
        return None, None
    if allowed_ids is None:
        allowed_ids = [t for t in sorted(lib.tokens) if domains.get(t) == "number"]
    if memo is None:
        memo = {}

    envs = [e for e, _ in demos]
    target: tuple[Any, ...] = tuple(Fraction(y) for _, y in demos)
    arg_map = {val_ps[0]: names[0]}
    stats = {"propagations": 0, "anchor_trials": 0, "dup_arg_pruned": 0, "budget_exhausted": 0}
    trace: list[dict[str, Any]] = []
    # Contextual cache keyed by (tid, arg_vec) so repeated calls on SAME derived args reuse!
    ctx_cache: dict[tuple[str, tuple[Fraction, ...]], tuple[Fraction, ...] | None] = {}

    def _eval_tok_on_vec(tid: str, arg_vec: tuple[Fraction, ...]) -> tuple[Fraction, ...] | None:
        ckey = (tid, arg_vec)
        if ckey in ctx_cache:
            return ctx_cache[ckey]
        vals: list[Fraction] = []
        for e, av in zip(envs, arg_vec):
            if work.spent() >= work.primitive_limit:
                return None
            r = eval_math_expr(E("CALL", (tid, av)), e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
            if isinstance(r, MathError) or not isinstance(r, Fraction):
                ctx_cache[ckey] = None
                return None
            vals.append(r)
        vt = tuple(vals)
        ctx_cache[ckey] = vt
        return vt

    def _prop(node: Any, req: tuple[Any, ...], bindings: dict[str, str], depth: int = 0) -> dict[str, str] | None:
        if stats["propagations"] >= max_propagations or stats["anchor_trials"] >= max_anchor_trials or work.spent() >= work.primitive_limit:
            stats["budget_exhausted"] = 1
            return None
        stats["propagations"] += 1

        # Forward check when subtree is fully bound
        known = _vec_eval_if_known(node, bindings, arg_map, envs, lib, work, memo, eval_max_depth)
        if known is not None:
            return dict(bindings) if _vec_matches(known, req) else None

        if not isinstance(node, E):
            return None

        # INVOKE(F, arg)
        if node.op in ("CALL", "INVOKE") and len(node.args) == 2 and isinstance(node.args[0], P) and node.args[0].param_type == "callable":
            pname = node.args[0].name
            arg_v = _vec_eval_if_known(node.args[1], bindings, arg_map, envs, lib, work, memo, eval_max_depth)
            if arg_v is not None:
                if not _arg_output_consistent(arg_v, req):
                    stats["dup_arg_pruned"] += 1
                    return None
                if pname in bindings:
                    actual = _eval_tok_on_vec(bindings[pname], arg_v)
                    return dict(bindings) if (actual is not None and _vec_matches(actual, req)) else None
                for tid in allowed_ids:
                    if stats["anchor_trials"] >= max_anchor_trials or work.spent() >= work.primitive_limit:
                        stats["budget_exhausted"] = 1
                        return None
                    stats["anchor_trials"] += 1
                    actual = _eval_tok_on_vec(tid, arg_v)
                    if actual is not None and _vec_matches(actual, req):
                        nxt = dict(bindings)
                        nxt[pname] = tid
                        trace.append({"step": "ctx_bind", "param": pname, "token": tid})
                        return nxt
                return None
            # Derived argument itself contains an unresolved callable (e.g. F(G(x))) -> anchor inner callable!
            inner_unbound = [p for p in _collect_callable_counts(node.args[1]) if p not in bindings]
            if not inner_unbound:
                return None
            pick = sorted(inner_unbound)[0]
            for tid in allowed_ids:
                if stats["anchor_trials"] >= max_anchor_trials or work.spent() >= work.primitive_limit:
                    stats["budget_exhausted"] = 1
                    return None
                stats["anchor_trials"] += 1
                nxt_b = dict(bindings)
                nxt_b[pick] = tid
                res = _prop(node, req, nxt_b, depth + 1)
                if res is not None:
                    trace.append({"step": "ctx_anchor_inner", "param": pick, "token": tid})
                    return res
            return None

        # Binary arithmetic with one known child & one unknown child
        if node.op in ("ADD", "SUB", "MUL", "DIV") and len(node.args) == 2:
            l_node, r_node = node.args
            l_val = _vec_eval_if_known(l_node, bindings, arg_map, envs, lib, work, memo, eval_max_depth)
            r_val = _vec_eval_if_known(r_node, bindings, arg_map, envs, lib, work, memo, eval_max_depth)
            if l_val is not None and r_val is None:
                sub_req = _inv_vec(node.op, req, l_val, "right")
                if sub_req is None:
                    return None
                trace.append({"step": "ctx_propagate", "op": node.op, "side": "right"})
                return _prop(r_node, sub_req, bindings, depth + 1)
            if r_val is not None and l_val is None:
                sub_req = _inv_vec(node.op, req, r_val, "left")
                if sub_req is None:
                    return None
                trace.append({"step": "ctx_propagate", "op": node.op, "side": "left"})
                return _prop(l_node, sub_req, bindings, depth + 1)

            unbound = [p for p in _collect_callable_counts(node) if p not in bindings]
            if not unbound:
                return None
            counts = _collect_callable_counts(node)
            pick = sorted(unbound, key=lambda p: (-counts[p], p))[0]
            for tid in allowed_ids:
                if stats["anchor_trials"] >= max_anchor_trials or work.spent() >= work.primitive_limit:
                    stats["budget_exhausted"] = 1
                    return None
                stats["anchor_trials"] += 1
                nxt_b = dict(bindings)
                nxt_b[pick] = tid
                res = _prop(node, req, nxt_b, depth + 1)
                if res is not None:
                    trace.append({"step": "ctx_anchor", "param": pick, "token": tid})
                    return res
        return None

    bindings = _prop(tok.template, target, {})
    work.retrieved += stats["anchor_trials"]
    if bindings is None or any(p not in bindings for p in call_ps):
        return None, None

    bmap: dict[str, Any] = {**bindings, val_ps[0]: E("VAR", (names[0],))}
    expr = E("CALL", (template_tid, *(bmap[p] for p in tok.param_names)))
    if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
        return None, None
    work.constructed += 1
    work.evaluated += 1
    for e, expected in zip(envs, target):
        if work.spent() >= work.primitive_limit:
            return None, None
        r = eval_math_expr(expr, e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
        if isinstance(r, MathError) or r != expected:
            return None, None

    return expr, {
        "token": template_tid,
        "pattern": "contextual_behavior_vector",
        "bindings": dict(bindings),
        "method": "contextual_req_propagation",
        "stats": stats,
        "propagation_trace": trace,
    }
