"""Unified recursive requirement-resolution engine with pluggable semantic backends.

Pure Python, zero Rust, zero PyTorch.
Cycle 46 consolidation:
  - Separates SHARED cognitive control (`_UnifiedCore`: traversal, partial bindings,
    progressive candidate-domain narrowing, MRV/occurrence variable selection, resource
    enforcement, failure telemetry, and independent verification) from representation-specific
    semantics (`PolyBackend` for exact polynomial descriptors, `VectorBackend` for contextual
    behavior vectors including non-polynomial rationals & nested F(G(x))).
  - Preserves exact partial-requirement semantics: `UNCONSTRAINED` (0 * b = 0) vs
    `NONZERO` (0 / b = 0, denominator must be != 0!), explicit vector-length validation,
    and duplicate-argument consistency pruning.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Callable

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import Work
from concept.tokens.property_index import _poly_add, _poly_mul, _poly_sub, fit_poly_hypothesis


# ---------------------------------------------------------------------------
# Partial-requirement sentinels
# ---------------------------------------------------------------------------

class _Unconstrained:
    """Any finite value satisfies this observation row (e.g., 0 * b = 0)."""
    def __repr__(self) -> str:
        return "UNCONSTRAINED"


class _NonZero:
    """Any NONZERO finite value satisfies this observation row (e.g., 0 / b = 0)."""
    def __repr__(self) -> str:
        return "NONZERO"


UNCONSTRAINED = _Unconstrained()
NONZERO = _NonZero()


# ---------------------------------------------------------------------------
# Shared polynomial helpers
# ---------------------------------------------------------------------------

def _poly_is_zero(p: tuple[Fraction, ...]) -> bool:
    return all(c == 0 for c in p)


def _poly_is_const(p: tuple[Fraction, ...]) -> Fraction | None:
    if len(p) == 1 or all(c == 0 for c in p[1:]):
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
            for a in n.args:
                _walk(a)
    _walk(node)
    return counts


# ---------------------------------------------------------------------------
# Shared semantic backend interface & unified recursive core
# ---------------------------------------------------------------------------

@dataclass
class SemanticBackend:
    """Representation-specific operations plugged into the shared recursive solver."""
    name: str
    eval_known: Callable[[Any, dict[str, str]], Any]
    derive_child_req: Callable[[str, Any, Any, str], Any]
    matches: Callable[[Any, Any], bool]
    eval_arg: Callable[[Any, dict[str, str]], Any]
    is_identity_arg: Callable[[Any], bool]
    eval_tok_on_arg: Callable[[str, Any], Any]
    lookup_for_req: Callable[[Any, Any, list[str], set[str]], list[str] | None]
    check_arg_consistency: Callable[[Any, Any], bool]
    format_req: Callable[[Any], Any]


def _run_unified_core(
    node: Any,
    root_req: Any,
    backend: SemanticBackend,
    call_ps: list[str],
    allowed_ids: list[str],
    work: Work,
    *,
    max_propagations: int = 2000,
    max_anchor_trials: int = 500,
) -> tuple[dict[str, str] | None, dict[str, Any], list[dict[str, Any]]]:
    """Single shared recursive requirement-propagation & candidate-domain-narrowing core."""
    allowed_set = set(allowed_ids)
    # Candidate domain D(P) for each unresolved callable parameter
    domains: dict[str, list[str]] = {p: list(allowed_ids) for p in call_ps}
    stats: dict[str, Any] = {
        "backend": backend.name,
        "propagations": 0,
        "index_lookups": 0,
        "anchor_trials": 0,
        "dup_arg_pruned": 0,
        "budget_exhausted": 0,
        "domain_snapshots": [{"stage": "initial_eligible", "size": len(allowed_ids)}],
    }
    trace: list[dict[str, Any]] = []

    def _exhausted_anchor() -> bool:
        if (
            stats["propagations"] >= max_propagations
            or stats["anchor_trials"] >= max_anchor_trials
            or work.spent() >= work.primitive_limit
        ):
            stats["budget_exhausted"] = 1
            return True
        return False

    def _exhausted_prop() -> bool:
        if stats["propagations"] >= max_propagations or work.spent() >= work.primitive_limit:
            stats["budget_exhausted"] = 1
            return True
        return False

    def _select_var(unbound: list[str], counts: Counter[str], cur_domains: dict[str, list[str]]) -> str:
        # Most-constrained (smallest domain D(P)), then highest occurrence count (MRV + degree!)
        return sorted(unbound, key=lambda p: (len(cur_domains.get(p, allowed_ids)), -counts[p], p))[0]

    def _prop(cur: Any, req: Any, bindings: dict[str, str], cur_domains: dict[str, list[str]]) -> dict[str, str] | None:
        if _exhausted_prop():
            return None
        stats["propagations"] += 1

        known = backend.eval_known(cur, bindings)
        if known is not None:
            return dict(bindings) if backend.matches(known, req) else None

        if not isinstance(cur, E):
            return None

        # Base / nested invocation: INVOKE(P(f, 'callable'), arg)
        if cur.op in ("CALL", "INVOKE") and len(cur.args) == 2 and isinstance(cur.args[0], P) and cur.args[0].param_type == "callable":
            pname = cur.args[0].name
            arg_val = backend.eval_arg(cur.args[1], bindings)
            if arg_val is not None:
                if not backend.check_arg_consistency(arg_val, req):
                    stats["dup_arg_pruned"] += 1
                    trace.append({"step": "dup_arg_pruned", "param": pname})
                    return None
                if pname in bindings:
                    actual = backend.eval_tok_on_arg(bindings[pname], arg_val)
                    return dict(bindings) if (actual is not None and backend.matches(actual, req)) else None
                # Narrow candidate domain D(pname) persistently inside this branch!
                branch_dom = cur_domains[pname]
                branch_set = set(branch_dom)
                narrowed = backend.lookup_for_req(req, arg_val, branch_dom, branch_set)
                if narrowed is not None:
                    narrowed = [t for t in narrowed if t in branch_set]
                    stats["index_lookups"] += 1
                    cur_domains[pname] = narrowed
                    stats["domain_snapshots"].append({
                        "stage": f"refine:{pname}", "size": len(narrowed),
                    })
                    for tid in narrowed:
                        nxt = dict(bindings)
                        nxt[pname] = tid
                        trace.append({"step": "bind_from_req", "param": pname, "token": tid, "req": backend.format_req(req)})
                        return nxt
                    return None
                # Contextual scan over branch-local D(pname)
                compatible: list[str] = []
                for tid in branch_dom:
                    if _exhausted_anchor():
                        return None
                    stats["anchor_trials"] += 1
                    actual = backend.eval_tok_on_arg(tid, arg_val)
                    if actual is not None and backend.matches(actual, req):
                        compatible.append(tid)
                        nxt = dict(bindings)
                        nxt[pname] = tid
                        cur_domains[pname] = compatible
                        trace.append({"step": "ctx_bind", "param": pname, "token": tid})
                        return nxt
                cur_domains[pname] = []
                return None

            # Argument expression itself contains an unresolved callable (e.g., F(G(x)))
            inner_counts = _collect_callable_counts(cur.args[1])
            inner_unbound = [p for p in inner_counts if p not in bindings]
            if not inner_unbound:
                return None
            pick = _select_var(inner_unbound, inner_counts, cur_domains)
            for tid in list(cur_domains[pick]):
                if _exhausted_anchor():
                    return None
                stats["anchor_trials"] += 1
                nxt_b = dict(bindings)
                nxt_b[pick] = tid
                nxt_d = {k: list(v) for k, v in cur_domains.items()}
                nxt_d[pick] = [tid]
                res = _prop(cur, req, nxt_b, nxt_d)
                if res is not None:
                    trace.append({"step": "anchor_inner", "param": pick, "token": tid})
                    return res
            return None

        # Binary arithmetic propagation: ADD / SUB / MUL / DIV
        if cur.op in ("ADD", "SUB", "MUL", "DIV") and len(cur.args) == 2:
            l_node, r_node = cur.args
            l_val = backend.eval_known(l_node, bindings)
            r_val = backend.eval_known(r_node, bindings)
            if l_val is not None and r_val is None:
                sub_req = backend.derive_child_req(cur.op, req, l_val, "right")
                if sub_req is None:
                    return None
                trace.append({"step": "propagate", "op": cur.op, "side": "right"})
                return _prop(r_node, sub_req, bindings, cur_domains)
            if r_val is not None and l_val is None:
                sub_req = backend.derive_child_req(cur.op, req, r_val, "left")
                if sub_req is None:
                    return None
                trace.append({"step": "propagate", "op": cur.op, "side": "left"})
                return _prop(l_node, sub_req, bindings, cur_domains)

            counts = _collect_callable_counts(cur)
            unbound = [p for p in counts if p not in bindings]
            if not unbound:
                return None
            pick = _select_var(unbound, counts, cur_domains)
            for tid in list(cur_domains[pick]):
                if _exhausted_anchor():
                    return None
                stats["anchor_trials"] += 1
                nxt_b = dict(bindings)
                nxt_b[pick] = tid
                nxt_d = {k: list(v) for k, v in cur_domains.items()}
                nxt_d[pick] = [tid]
                res = _prop(cur, req, nxt_b, nxt_d)
                if res is not None:
                    trace.append({"step": "anchor", "param": pick, "token": tid})
                    return res
        return None

    result = _prop(node, root_req, {}, {p: list(v) for p, v in domains.items()})
    work.retrieved += stats["anchor_trials"] + stats["index_lookups"]
    return result, stats, trace


# ---------------------------------------------------------------------------
# Backend 1: Exact Polynomial Descriptor Semantics
# ---------------------------------------------------------------------------

def _eval_poly_if_known(
    node: Any,
    bindings: dict[str, str],
    arg_map: dict[str, str],
    poly_by_tid: dict[str, tuple[Fraction, ...]],
    max_deg: int = 2,
) -> tuple[Fraction, ...] | None:
    if isinstance(node, bool):
        return None
    if isinstance(node, (int, Fraction)):
        return (Fraction(node),)
    if isinstance(node, P):
        return (Fraction(0), Fraction(1)) if (node.param_type == "number" and node.name in arg_map) else None
    if not isinstance(node, E):
        return None
    if node.op == "VAR" and len(node.args) == 1:
        return (Fraction(0), Fraction(1))
    if node.op == "CONST" and len(node.args) == 1 and not isinstance(node.args[0], bool):
        return (Fraction(node.args[0]),)
    if node.op == "DIV" and len(node.args) == 2:
        l = _eval_poly_if_known(node.args[0], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        r = _eval_poly_if_known(node.args[1], bindings, arg_map, poly_by_tid, max_deg=max_deg)
        return _poly_div_const(l, r) if (l is not None and r is not None) else None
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


def _make_poly_backend(arg_map: dict[str, str], property_index: Any, max_deg: int = 2) -> SemanticBackend:
    p_by_tid = property_index.poly_by_tid
    by_poly = property_index.by_poly
    id_poly = (Fraction(0), Fraction(1))

    def _derive(op: str, req: tuple[Fraction, ...], known: tuple[Fraction, ...], side: str) -> tuple[Fraction, ...] | None:
        if op == "ADD":
            return _poly_sub(req, known)
        if op == "SUB":
            return _poly_sub(known, req) if side == "right" else _poly_add(req, known)
        if op == "MUL":
            if _poly_is_zero(known):
                return None if not _poly_is_zero(req) else (Fraction(0),)
            return _poly_div_const(req, known)
        if op == "DIV":
            if side == "right":
                return None if _poly_is_zero(req) else _poly_div_const(known, req)
            return None if _poly_is_zero(known) else _poly_mul(req, known, max_deg=max_deg)
        return None

    return SemanticBackend(
        name="poly",
        eval_known=lambda node, b: _eval_poly_if_known(node, b, arg_map, p_by_tid, max_deg=max_deg),
        derive_child_req=_derive,
        matches=lambda actual, req: actual == req,
        eval_arg=lambda node, b: _eval_poly_if_known(node, b, arg_map, p_by_tid, max_deg=max_deg),
        is_identity_arg=lambda a: a == id_poly,
        eval_tok_on_arg=lambda tid, a: p_by_tid.get(tid) if a == id_poly else None,
        lookup_for_req=lambda req, a, dom, aset: [t for t in by_poly.get(req, ()) if t in aset] if a == id_poly else None,
        check_arg_consistency=lambda a, req: True,
        format_req=lambda req: [str(c) for c in req],
    )


# ---------------------------------------------------------------------------
# Backend 2: Contextual Behavior-Vector Semantics
# ---------------------------------------------------------------------------

def _inv_vec(op: str, req_vec: tuple[Any, ...], known_vec: tuple[Fraction, ...], side: str) -> tuple[Any, ...] | None:
    """Elementwise inverse validating lengths, preserving UNCONSTRAINED & NONZERO rows."""
    if len(req_vec) != len(known_vec):
        raise ValueError(f"vector_length_mismatch:{len(req_vec)}!={len(known_vec)}")
    out: list[Any] = []
    for t, k in zip(req_vec, known_vec):
        if t is UNCONSTRAINED:
            out.append(UNCONSTRAINED)
            continue
        if t is NONZERO:
            # Cycle 47: preserve NONZERO through MUL (k*b!=0 => b!=0) and DIV (k/b!=0 => b!=0, ?/k!=0 => ?!=0)
            if op == "MUL":
                if k == 0:
                    return None  # contradiction: 0 * b != 0
                out.append(NONZERO)
            elif op == "DIV":
                if k == 0:
                    return None
                out.append(NONZERO)
            else:
                out.append(UNCONSTRAINED)
            continue
        if op == "ADD":
            out.append(t - k)
        elif op == "SUB":
            out.append((k - t) if side == "right" else (t + k))
        elif op == "MUL":
            if k == 0:
                if t != 0:
                    return None
                out.append(UNCONSTRAINED)
            else:
                out.append(t / k)
        elif op == "DIV":
            if side == "right":  # k / ? = t
                if t == 0:
                    if k != 0:
                        return None
                    out.append(NONZERO)  # Cycle 46 fix: denominator MUST be nonzero!
                else:
                    if k == 0:
                        return None
                    out.append(k / t)
            else:  # ? / k = t
                if k == 0:
                    return None
                out.append(t * k)
        else:
            return None
    return tuple(out)


def _arg_output_consistent(arg_vec: tuple[Fraction, ...], req_vec: tuple[Any, ...]) -> bool:
    if len(arg_vec) != len(req_vec):
        raise ValueError(f"vector_length_mismatch:{len(arg_vec)}!={len(req_vec)}")
    seen: dict[Fraction, Fraction] = {}
    for a, r in zip(arg_vec, req_vec):
        if r is UNCONSTRAINED or r is NONZERO:
            continue
        if a in seen and seen[a] != r:
            return False
        seen[a] = r
    return True


def _vec_matches(actual: tuple[Fraction, ...], req: tuple[Any, ...]) -> bool:
    if len(actual) != len(req):
        raise ValueError(f"vector_length_mismatch:{len(actual)}!={len(req)}")
    for a, r in zip(actual, req):
        if r is UNCONSTRAINED:
            continue
        if r is NONZERO:
            if a == 0:
                return False
            continue
        if a != r:
            return False
    return True


def _make_vector_backend(
    arg_map: dict[str, str],
    envs: list[dict[str, Any]],
    lib: Any,
    work: Work,
    memo: dict[Any, Any],
    eval_max_depth: int,
) -> SemanticBackend:
    ctx_cache: dict[tuple[str, tuple[Fraction, ...]], tuple[Fraction, ...] | None] = {}

    def _eval_tok(tid: str, arg_vec: tuple[Fraction, ...]) -> tuple[Fraction, ...] | None:
        ck = (tid, arg_vec)
        if ck in ctx_cache:
            return ctx_cache[ck]
        vals: list[Fraction] = []
        for e, av in zip(envs, arg_vec):
            if work.spent() >= work.primitive_limit:
                return None
            r = eval_math_expr(E("CALL", (tid, av)), e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
            if isinstance(r, MathError) or not isinstance(r, Fraction):
                ctx_cache[ck] = None
                return None
            vals.append(r)
        vt = tuple(vals)
        ctx_cache[ck] = vt
        return vt

    def _eval_known(node: Any, bindings: dict[str, str]) -> tuple[Fraction, ...] | None:
        if isinstance(node, bool):
            return None
        if isinstance(node, (int, Fraction)):
            return (Fraction(node),) * len(envs)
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
            return (Fraction(node.args[0]),) * len(envs)
        if node.op in ("ADD", "SUB", "MUL", "DIV") and len(node.args) == 2:
            l = _eval_known(node.args[0], bindings)
            r = _eval_known(node.args[1], bindings)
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
            av = _eval_known(node.args[1], bindings)
            return _eval_tok(tid, av) if av is not None else None
        return None

    return SemanticBackend(
        name="vector",
        eval_known=_eval_known,
        derive_child_req=lambda op, req, known, side: _inv_vec(op, req, known, side),
        matches=_vec_matches,
        eval_arg=_eval_known,
        is_identity_arg=lambda a: False,
        eval_tok_on_arg=_eval_tok,
        lookup_for_req=lambda req, a, dom, aset: None,
        check_arg_consistency=_arg_output_consistent,
        format_req=lambda req: [repr(r) if r in (UNCONSTRAINED, NONZERO) else str(r) for r in req],
    )


# ---------------------------------------------------------------------------
# Public API (unified + backwards-compatible entry points)
# ---------------------------------------------------------------------------

def _verify_and_wrap(
    template_tid: str,
    tok: Any,
    bindings: dict[str, str],
    call_ps: list[str],
    val_p: str,
    vname: str,
    envs: list[dict[str, Any]],
    target: tuple[Fraction, ...],
    lib: Any,
    work: Work,
    memo: dict[Any, Any],
    eval_max_depth: int,
) -> E | None:
    if any(p not in bindings for p in call_ps):
        return None
    if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
        return None
    bmap: dict[str, Any] = {**bindings, val_p: E("VAR", (vname,))}
    expr = E("CALL", (template_tid, *(bmap[p] for p in tok.param_names)))
    work.constructed += 1
    work.evaluated += 1
    for e, expected in zip(envs, target):
        if work.spent() >= work.primitive_limit:
            return None
        r = eval_math_expr(expr, e, lib, _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo)
        if isinstance(r, MathError) or r != expected:
            return None
    return expr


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
    """Symbolic polynomial backend on the unified recursive requirement core."""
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
    t_deg = len(t_poly) - 1
    ordered_ids = sorted(
        (t for t in allowed_ids if t in property_index.poly_by_tid),
        key=lambda t: (len(property_index.poly_by_tid[t]) - 1 != t_deg, t),
    )
    backend = _make_poly_backend({val_ps[0]: vname}, property_index, max_deg=max_deg)
    bindings, stats, trace = _run_unified_core(
        tok.template, t_poly, backend, call_ps, ordered_ids, work,
        max_propagations=max_propagations, max_anchor_trials=max_anchor_trials,
    )
    if bindings is None:
        return None, None
    if memo is None:
        memo = {}
    envs = [e for e, _ in demos]
    target = tuple(Fraction(y) for _, y in demos)
    expr = _verify_and_wrap(template_tid, tok, bindings, call_ps, val_ps[0], vname, envs, target, lib, work, memo, eval_max_depth)
    if expr is None:
        return None, None
    return expr, {
        "token": template_tid,
        "pattern": "general_recursive_requirement",
        "bindings": dict(bindings),
        "method": "recursive_req_propagation",
        "stats": stats,
        "propagation_trace": trace,
    }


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
    """Contextual behavior-vector backend on the SAME unified recursive requirement core."""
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
    target = tuple(Fraction(y) for _, y in demos)
    backend = _make_vector_backend({val_ps[0]: names[0]}, envs, lib, work, memo, eval_max_depth)
    bindings, stats, trace = _run_unified_core(
        tok.template, target, backend, call_ps, allowed_ids, work,
        max_propagations=max_propagations, max_anchor_trials=max_anchor_trials,
    )
    if bindings is None:
        return None, None
    expr = _verify_and_wrap(template_tid, tok, bindings, call_ps, val_ps[0], names[0], envs, target, lib, work, memo, eval_max_depth)
    if expr is None:
        return None, None
    return expr, {
        "token": template_tid,
        "pattern": "contextual_behavior_vector",
        "bindings": dict(bindings),
        "method": "contextual_req_propagation",
        "stats": stats,
        "propagation_trace": trace,
    }


def solve_unified_requirements(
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
) -> tuple[E | None, dict[str, Any] | None]:
    """Unified entry point: tries exact polynomial backend first, transitions seamlessly to contextual."""
    if property_index is not None:
        expr, tr = solve_template_requirements(
            template_tid, tok, lib, domains, demos, names, work,
            property_index=property_index, allowed_ids=allowed_ids,
            memo=memo, eval_max_depth=eval_max_depth,
        )
        if expr is not None:
            return expr, tr
    return solve_contextual_requirements(
        template_tid, tok, lib, domains, demos, names, work,
        allowed_ids=allowed_ids, memo=memo, eval_max_depth=eval_max_depth,
    )


def propagate_bool_req(op: str, target: bool, known_left: bool | None = None, known_right: bool | None = None) -> dict[str, Any]:
    """Boolean partial requirement propagation preserving relational ambiguity & contradictions."""
    if op == "NOT":
        return {"status": "exact", "required": not target}
    if op == "AND":
        if target is True:
            if known_left is False or known_right is False:
                return {"status": "contradiction"}
            return {"status": "exact", "required_left": True, "required_right": True}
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
        if known_left is False:
            return {"status": "exact", "required_right": True} if known_right is not False else {"status": "contradiction"}
        if known_right is False:
            return {"status": "exact", "required_left": True}
        if known_left is True or known_right is True:
            return {"status": "unconstrained"}
        return {"status": "ambiguous", "constraint": "at_least_one_true"}
    return {"status": "unsupported"}
