"""General higher-order abstraction discovery, selection, and autonomous callable binding.

Pure Python, zero Rust, zero PyTorch.
Preserves exact structural equality constraints across repeated callable parameters
and value arguments (distinguishes F(x)+G(x), F(x)+F(y), F(G(x)), F(F(x)), F(x+y)).
"""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from typing import Any

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import NUMBER, Work, inverse
from concept.tokens.recursive_library import ast_node_count, digest


def _is_call(node: Any) -> bool:
    return isinstance(node, E) and node.op in ("CALL", "INVOKE") and bool(node.args)


def _node_key(node: Any) -> Any:
    if isinstance(node, E):
        return ("E", node.op, tuple(_node_key(a) for a in node.args))
    if isinstance(node, P):
        return ("P", node.name, node.param_type)
    if isinstance(node, Fraction):
        return ("F", node.numerator, node.denominator)
    return ("L", type(node).__name__, node)


def _generalize_pattern(expr: E, value_names: list[str] | None = None) -> tuple[str, E, tuple[str, ...], tuple[str, ...], dict[str, Any], list[tuple[str, Any]]] | None:
    """Anti-unify a single concrete expression into a typed higher-order skeleton.

    Returns (pattern_kind, template, param_names, constraints, meta, witnesses) where:
      - `callable` parameters share a single ParamVar whenever the SAME token ID repeats!
      - `value` parameters share a single ParamVar whenever the SAME argument node repeats!
      - `witnesses` maps each parameter name to its concrete binding in `expr`.
    """
    call_map: dict[str, str] = {}
    val_map: dict[Any, str] = {}
    call_order: list[str] = []
    val_order: list[str] = []
    witnesses: list[tuple[str, Any]] = []

    def _call_param(tid: str) -> P:
        if tid not in call_map:
            pname = f"operation_{len(call_map)}"
            call_map[tid] = pname
            call_order.append(pname)
            witnesses.append((pname, tid))
        return P(call_map[tid], "callable")

    def _val_param(vnode: Any) -> P:
        vk = _node_key(vnode)
        if vk not in val_map:
            pname = f"arg_{len(val_map)}"
            val_map[vk] = pname
            val_order.append(pname)
            witnesses.append((pname, vnode))
        return P(val_map[vk], "number")

    # Pattern 1: Parallel binary combination: OP(CALL(f, a), CALL(g, b))
    if expr.op in NUMBER and len(expr.args) == 2 and _is_call(expr.args[0]) and _is_call(expr.args[1]):
        l, r = expr.args[0], expr.args[1]
        if len(l.args) == 2 and len(r.args) == 2 and isinstance(l.args[0], str) and isinstance(r.args[0], str):
            lt = _call_param(l.args[0])
            rt = _call_param(r.args[0])
            la = _val_param(l.args[1])
            ra = _val_param(r.args[1])
            same_op = lt.name == rt.name
            same_arg = la.name == ra.name
            if same_op and same_arg:
                kind = "parallel_same_op_same_arg"
            elif same_op:
                kind = "parallel_same_op_diff_arg"
            elif same_arg:
                kind = "parallel_diff_op_same_arg"
            else:
                kind = "parallel_diff_op_diff_arg"
            tpl = E(expr.op, (E("INVOKE", (lt, la)), E("INVOKE", (rt, ra))))
            constraints = tuple(
                c for c, flag in (("same_callable", same_op), ("same_argument", same_arg)) if flag
            )
            params = tuple(val_order + call_order)
            meta = {"op": expr.op, "same_op": same_op, "same_arg": same_arg, "n_callables": len(call_order), "n_values": len(val_order)}
            return kind, tpl, params, constraints, meta, witnesses

    # Pattern 2: Nested sequential composition: CALL(f, CALL(g, a))
    if _is_call(expr) and len(expr.args) == 2 and isinstance(expr.args[0], str) and _is_call(expr.args[1]):
        inner = expr.args[1]
        if len(inner.args) == 2 and isinstance(inner.args[0], str):
            outer_p = _call_param(expr.args[0])
            inner_p = _call_param(inner.args[0])
            arg_p = _val_param(inner.args[1])
            same_op = outer_p.name == inner_p.name
            kind = "compose_self" if same_op else "compose_seq"
            tpl = E("INVOKE", (outer_p, E("INVOKE", (inner_p, arg_p))))
            constraints = (("same_callable",),) if same_op else ()
            params = tuple(val_order + call_order)
            meta = {"same_op": same_op, "n_callables": len(call_order), "n_values": len(val_order)}
            return kind, tpl, params, constraints, meta, witnesses

    # Pattern 3: Callable applied to binary expression: CALL(f, OP(a, b))
    if _is_call(expr) and len(expr.args) == 2 and isinstance(expr.args[0], str) and isinstance(expr.args[1], E) and expr.args[1].op in NUMBER and len(expr.args[1].args) == 2:
        op_p = _call_param(expr.args[0])
        inner = expr.args[1]
        la = _val_param(inner.args[0])
        ra = _val_param(inner.args[1])
        same_arg = la.name == ra.name
        kind = f"wrap_{inner.op.lower()}_same" if same_arg else f"wrap_{inner.op.lower()}"
        tpl = E("INVOKE", (op_p, E(inner.op, (la, ra))))
        constraints = (("same_argument",),) if same_arg else ()
        params = tuple(val_order + call_order)
        meta = {"inner_op": inner.op, "same_arg": same_arg, "n_callables": 1, "n_values": len(val_order)}
        return kind, tpl, params, constraints, meta, witnesses

    return None


def _mdl_score(programs: list[E], template: E, call_params: list[str]) -> dict[str, int]:
    """Simple MDL accounting: compare total concrete AST nodes vs template + per-instance bindings."""
    raw_nodes = sum(ast_node_count(p) for p in programs)
    tpl_nodes = ast_node_count(template)
    binding_nodes = len(programs) * len(call_params)
    compressed_nodes = tpl_nodes + binding_nodes
    return {
        "raw_nodes": raw_nodes,
        "template_nodes": tpl_nodes,
        "binding_nodes": binding_nodes,
        "compressed_nodes": compressed_nodes,
        "nodes_saved": raw_nodes - compressed_nodes,
    }


def discover_higher_order(
    graph: Any,
    *,
    min_support: int = 2,
    require_positive_savings: bool = False,
) -> list[dict[str, Any]]:
    """Autonomously discover and validate generalized higher-order abstractions across `graph.sources`.

    Preserves repeated callable/argument equality constraints and never invents an
    abstraction without verified executable evidence across its supporting sources.
    """
    buckets: dict[tuple[str, Any], list[dict[str, Any]]] = defaultdict(list)
    for sid, source in graph.sources.items():
        if source.domain != "number" or not isinstance(source.original, E):
            continue
        gen = _generalize_pattern(source.original)
        if gen is None:
            continue
        kind, tpl, params, constraints, meta, witnesses = gen
        sig = (kind, _node_key(tpl))
        buckets[sig].append({
            "sid": sid,
            "body": source.original,
            "validation": source.validation,
            "kind": kind,
            "template": tpl,
            "params": params,
            "constraints": constraints,
            "meta": meta,
            "witnesses": dict(witnesses),
        })

    discovered: list[dict[str, Any]] = []
    for (kind, _), group in sorted(buckets.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        if len(group) < min_support:
            continue
        tpl = group[0]["template"]
        params = group[0]["params"]
        meta = group[0]["meta"]
        call_params = [p for p in params if p.startswith("operation_")]
        val_params = [p for p in params if not p.startswith("operation_")]

        # Require at least one callable parameter to actually vary across supporting sources
        # (otherwise a fixed composite function is a better abstraction granularity!).
        varies = any(len({g["witnesses"][cp] for g in group}) > 1 for cp in call_params)
        if not varies:
            continue

        mdl = _mdl_score([g["body"] for g in group], tpl, call_params)
        if require_positive_savings and mdl["nodes_saved"] <= 0:
            continue

        tid = "tok:ho:" + digest(("ho", kind, tpl, params))
        if tid in graph.lib.tokens:
            discovered.append({
                "token": tid,
                "kind": kind,
                "status": "already_exists",
                "support_sources": [g["sid"] for g in group],
                "mdl": mdl,
            })
            continue

        # Validate the generalized higher-order token directly on ALL supporting source evidence!
        tok = CognitiveToken(
            immutable_id=tid,
            template=graph.intern(tpl),
            param_names=params,
            provenance=f"higher_order_discovery:{kind}",
            dependencies=(),
            epistemic_status="validated",
            validation_count=0,
        )
        # Temporarily register so CALL(tid, ...) executes through the real evaluator
        graph.lib.tokens[tid] = tok
        valid_checks = 0
        ok = True
        memo: dict[Any, Any] = {}
        for g in group:
            wmap = g["witnesses"]
            for env, expected in g["validation"]:
                call_args = []
                for p in params:
                    if p in call_params:
                        call_args.append(wmap[p])
                    else:
                        wnode = wmap[p]
                        if isinstance(wnode, P):
                            if wnode.name not in env:
                                ok = False
                                break
                            call_args.append(env[wnode.name])
                        elif isinstance(wnode, E) and wnode.op == "VAR":
                            vname = str(wnode.args[0])
                            if vname not in env:
                                ok = False
                                break
                            call_args.append(env[vname])
                        else:
                            val = eval_math_expr(wnode, env, graph.lib, _max_depth=64, _memo=memo)
                            if isinstance(val, MathError):
                                ok = False
                                break
                            call_args.append(val)
                if not ok:
                    break
                res = eval_math_expr(E("CALL", (tid, *call_args)), env, graph.lib, _max_depth=64, _memo=memo)
                if isinstance(res, MathError) or res != expected:
                    ok = False
                    break
                valid_checks += 1
            if not ok:
                break

        if not ok or valid_checks == 0:
            del graph.lib.tokens[tid]
            continue

        tok.validation_count = valid_checks
        graph.domains[tid] = "number"
        graph.record_acquisition(tid)
        graph.events.append({
            "kind": "higher_order_discovered",
            "token": tid,
            "pattern": kind,
            "constraints": list(group[0]["constraints"]),
            "support": [g["sid"] for g in group],
            "mdl": mdl,
            "validation_count": valid_checks,
        })
        discovered.append({
            "token": tid,
            "kind": kind,
            "template": tpl.pretty(),
            "params": list(params),
            "callable_params": call_params,
            "value_params": val_params,
            "constraints": list(group[0]["constraints"]),
            "support_sources": [g["sid"] for g in group],
            "validation_count": valid_checks,
            "mdl": mdl,
            "status": "promoted_validated",
        })
    return discovered


def anti_unify_higher_order(expr_a: E, expr_b: E) -> tuple[E, tuple[str, ...], dict[str, Any], dict[str, Any]] | None:
    """Recursive typed anti-unification of two expressions into a higher-order skeleton.

    Preserves shared operators, constants, repeated argument identities, and repeated
    callable identities WITHOUT requiring predefined pattern templates.
    Example:
      ADD(CALL(A, x), MUL(CALL(B, x), 2))  and  ADD(CALL(C, x), MUL(CALL(D, x), 2))
      -> ADD(INVOKE(?operation_0, ?arg_0), MUL(INVOKE(?operation_1, ?arg_0), 2))
    """
    call_pair_map: dict[tuple[str, str], str] = {}
    val_pair_map: dict[tuple[Any, Any], str] = {}
    call_params: list[str] = []
    val_params: list[str] = []
    bind_a: dict[str, Any] = {}
    bind_b: dict[str, Any] = {}

    def _au(a: Any, b: Any) -> Any:
        if _node_key(a) == _node_key(b) and not isinstance(a, E):
            if isinstance(a, P):
                pair = (_node_key(a), _node_key(b))
                if pair not in val_pair_map:
                    pname = f"arg_{len(val_pair_map)}"
                    val_pair_map[pair] = pname
                    val_params.append(pname)
                    bind_a[pname] = a
                    bind_b[pname] = b
                return P(val_pair_map[pair], a.param_type)
            return a
        if isinstance(a, E) and isinstance(b, E) and a.op == b.op and len(a.args) == len(b.args):
            if a.op in ("CALL", "INVOKE") and a.args and isinstance(a.args[0], str) and isinstance(b.args[0], str):
                pair = (a.args[0], b.args[0])
                if pair not in call_pair_map:
                    pname = f"operation_{len(call_pair_map)}"
                    call_pair_map[pair] = pname
                    call_params.append(pname)
                    bind_a[pname] = a.args[0]
                    bind_b[pname] = b.args[0]
                op_param = P(call_pair_map[pair], "callable")
                rest = tuple(_au(x, y) for x, y in zip(a.args[1:], b.args[1:]))
                return E("INVOKE", (op_param, *rest))
            return E(a.op, tuple(_au(x, y) for x, y in zip(a.args, b.args)))
        pair = (_node_key(a), _node_key(b))
        if pair not in val_pair_map:
            pname = f"arg_{len(val_pair_map)}"
            val_pair_map[pair] = pname
            val_params.append(pname)
            bind_a[pname] = a
            bind_b[pname] = b
        return P(val_pair_map[pair], "number")

    tpl = _au(expr_a, expr_b)
    if not call_params or not isinstance(tpl, E):
        return None
    params = tuple(val_params + call_params)
    return tpl, params, bind_a, bind_b


def discover_recursive_abstractions(
    graph: Any,
    *,
    min_support: int = 2,
) -> list[dict[str, Any]]:
    """Operational recursive typed anti-unification over verified `graph.sources`.

    Compares pairs of structurally compatible sources (same root op & arity) using
    `anti_unify_higher_order()`, extracts properly typed callable & value parameters,
    validates on ALL supporting source evidence via `eval_math_expr`, and registers
    native schema-v32 `CognitiveToken`s with full provenance & MDL accounting.
    """
    by_root: dict[tuple[str, int], list[tuple[str, Any]]] = defaultdict(list)
    for sid, src in sorted(graph.sources.items()):
        if src.domain != "number" or not isinstance(src.original, E):
            continue
        by_root[(src.original.op, len(src.original.args))].append((sid, src))

    discovered: list[dict[str, Any]] = []
    seen_tpls: set[Any] = set()
    for _key, items in sorted(by_root.items()):
        if len(items) < min_support:
            continue
        for i in range(len(items)):
            sid_a, src_a = items[i]
            for j in range(i + 1, len(items)):
                sid_b, src_b = items[j]
                au = anti_unify_higher_order(src_a.original, src_b.original)
                if au is None:
                    continue
                tpl, params, bind_a, bind_b = au
                call_ps = [p for p in params if p.startswith("operation_")]
                # Only generalize when at least one callable actually differs
                if not any(bind_a[p] != bind_b[p] for p in call_ps):
                    continue
                tpl_key = (_node_key(tpl), params)
                if tpl_key in seen_tpls:
                    continue
                seen_tpls.add(tpl_key)
                mdl = _mdl_score([src_a.original, src_b.original], tpl, call_ps)
                tid = "tok:ho:au:" + digest(("ho_au", tpl, params))
                if tid in graph.lib.tokens:
                    discovered.append({"token": tid, "template": tpl.pretty(), "status": "already_exists", "mdl": mdl})
                    continue

                tok = CognitiveToken(
                    immutable_id=tid,
                    template=graph.intern(tpl),
                    param_names=params,
                    provenance=f"recursive_anti_unify:{sid_a}+{sid_b}",
                    dependencies=(),
                    epistemic_status="validated",
                    validation_count=0,
                )
                graph.lib.tokens[tid] = tok
                ok = True
                checks = 0
                memo: dict[Any, Any] = {}
                for src, bmap in ((src_a, bind_a), (src_b, bind_b)):
                    for env, expected in src.validation:
                        call_args = []
                        for p in params:
                            val = bmap[p]
                            if p in call_ps:
                                call_args.append(val)
                            elif isinstance(val, P):
                                if val.name not in env:
                                    ok = False
                                    break
                                call_args.append(env[val.name])
                            elif isinstance(val, E) and val.op == "VAR":
                                vn = str(val.args[0])
                                if vn not in env:
                                    ok = False
                                    break
                                call_args.append(env[vn])
                            else:
                                ev = eval_math_expr(val, env, graph.lib, _max_depth=64, _memo=memo)
                                if isinstance(ev, MathError):
                                    ok = False
                                    break
                                call_args.append(ev)
                        if not ok:
                            break
                        res = eval_math_expr(E("CALL", (tid, *call_args)), env, graph.lib, _max_depth=64, _memo=memo)
                        if isinstance(res, MathError) or res != expected:
                            ok = False
                            break
                        checks += 1
                    if not ok:
                        break
                if not ok or checks == 0:
                    del graph.lib.tokens[tid]
                    continue
                tok.validation_count = checks
                graph.domains[tid] = "number"
                graph.record_acquisition(tid)
                graph.events.append({
                    "kind": "recursive_ho_discovered",
                    "token": tid,
                    "template": tpl.pretty(),
                    "support": [sid_a, sid_b],
                    "mdl": mdl,
                    "validation_count": checks,
                })
                discovered.append({
                    "token": tid,
                    "template": tpl.pretty(),
                    "params": list(params),
                    "callable_params": call_ps,
                    "support_sources": [sid_a, sid_b],
                    "validation_count": checks,
                    "mdl": mdl,
                    "status": "promoted_validated",
                })
    return discovered


def _eligible_unary_tokens(lib: Any, domains: dict[str, str], excluded: frozenset[str]) -> list[str]:
    """Return all validated, non-higher-order unary numeric tokens eligible for binding."""
    def _ok(tid: str, stack: frozenset[str] = frozenset()) -> bool:
        if tid in stack or tid in excluded or domains.get(tid) != "number":
            return False
        tok = lib.tokens.get(tid)
        if tok is None or tok.epistemic_status != "validated":
            return False
        return all(_ok(d, stack | {tid}) for d in tok.dependencies if d.startswith("tok:"))

    out = []
    for tid in sorted(lib.tokens):
        tok = lib.tokens[tid]
        if len(tok.param_names) != 1:
            continue
        if any(t != "number" for _, t in tok.template.variables_typed()):
            continue
        if _ok(tid):
            out.append(tid)
    return out


def bind_higher_order_autonomously(
    lib: Any,
    domains: dict[str, str],
    demos: list[tuple[dict[str, Any], Any]],
    names: tuple[str, ...],
    work: Work,
    *,
    excluded: frozenset[str] = frozenset(),
    specific_template: str | None = None,
    memo: dict[Any, Any] | None = None,
    eval_max_depth: int = 64,
    property_index: Any = None,
) -> tuple[E | None, dict[str, Any] | None]:
    """Autonomously select a validated higher-order abstraction and bind its callable params.

    When `specific_template` is None (autonomous mode), NO template ID, NO operation ID,
    and NO acquisition-order hint is supplied. Uses complement lookup and exact constraint
    matching rather than blind Cartesian enumeration where applicable.
    """
    if lib is None or not demos:
        return None, None
    envs = [e for e, _ in demos]
    target = tuple(Fraction(y) for _, y in demos)
    if memo is None:
        memo = {}

    ho_tokens = []
    for tid in sorted(lib.tokens):
        if tid in excluded or domains.get(tid) != "number":
            continue
        if specific_template is not None and tid != specific_template:
            continue
        tok = lib.tokens[tid]
        if tok.epistemic_status != "validated":
            continue
        vtypes = dict(tok.template.variables_typed())
        call_ps = [p for p in tok.param_names if vtypes.get(p) == "callable"]
        if call_ps:
            ho_tokens.append((tid, tok, call_ps, [p for p in tok.param_names if p not in call_ps]))

    if not ho_tokens:
        return None, None
    # Prioritize more-constrained templates (fewer free callable params, e.g. compose_self before compose_seq)
    ho_tokens.sort(key=lambda item: (len(item[2]), len(item[3]), item[0]))

    unary_ids = _eligible_unary_tokens(lib, domains, excluded)
    if not unary_ids:
        return None, None

    def _verify_ho_expr(expr: E) -> bool:
        if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
            return False
        work.constructed += 1
        work.evaluated += 1
        for e, expected in zip(envs, target):
            if work.spent() >= work.primitive_limit:
                return False
            r = eval_math_expr(
                expr, e, lib,
                _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo,
            )
            if isinstance(r, MathError) or r != expected:
                return False
        return True

    # Cycle 42/43: Generalized indexed descriptor-space HO binding BEFORE eager behavior-bank construction!
    # Resolves parallel ADD/SUB templates AND weighted F(x) +/- c*G(x) templates via exact
    # operator-specific polynomial complement lookup with full transitive exclusion enforcement.
    def _extract_weighted_call(node: Any) -> tuple[P, P, Fraction] | None:
        if _is_call(node) and len(node.args) == 2 and isinstance(node.args[0], P) and isinstance(node.args[1], P):
            return node.args[0], node.args[1], Fraction(1)
        if isinstance(node, E) and node.op == "MUL" and len(node.args) == 2:
            a, b = node.args
            if isinstance(a, (int, Fraction)) and not isinstance(a, bool) and _is_call(b) and len(b.args) == 2 and isinstance(b.args[0], P) and isinstance(b.args[1], P):
                return b.args[0], b.args[1], Fraction(a)
            if isinstance(b, (int, Fraction)) and not isinstance(b, bool) and _is_call(a) and len(a.args) == 2 and isinstance(a.args[0], P) and isinstance(a.args[1], P):
                return a.args[0], a.args[1], Fraction(b)
        return None

    if property_index is not None and names:
        allowed_set = set(unary_ids)
        def _blocked_ho(tid: str) -> bool:
            return tid not in allowed_set
        for tid, tok, call_ps, val_ps in ho_tokens:
            tpl = tok.template
            if isinstance(tpl, E) and tpl.op in ("ADD", "SUB") and len(tpl.args) == 2 and len(val_ps) == 1 and len(call_ps) == 2:
                lw = _extract_weighted_call(tpl.args[0])
                rw = _extract_weighted_call(tpl.args[1])
                if lw is not None and rw is not None:
                    lp, la, lc = lw
                    rp, ra, rc = rw
                    if la.name == ra.name and lp.name != rp.name and lc == 1 and rc != 0:
                        vname = names[0]
                        match, pstats = property_index.find_poly_pair(
                            demos, vname, excluded=excluded, blocked_fn=_blocked_ho,
                            required_op=tpl.op, right_weight=rc,
                        )
                        work.retrieved += pstats["index_entries_examined"]
                        if match is not None and match[0] == tpl.op:
                            _, ltid, rtid = match
                            bmap = {lp.name: ltid, rp.name: rtid, la.name: E("VAR", (vname,))}
                            expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                            if _verify_ho_expr(expr):
                                return expr, {
                                    "token": tid,
                                    "pattern": f"parallel_diff_{tpl.op.lower()}_w{rc}_indexed",
                                    "bindings": {lp.name: ltid, rp.name: rtid},
                                    "method": "property_index_ho_weighted" if rc != 1 else "property_index_ho_complement",
                                    "index_entries_examined": pstats["index_entries_examined"],
                                }

    # Build contextual unary behavior bank per input variable name (keeps alternatives!)
    # Every eval_math_expr call passes _on_op=work.operation and enforces resource budgets!
    banks: dict[str, dict[tuple[Fraction, ...], list[str]]] = {}
    outputs_by_var_tid: dict[tuple[str, str], tuple[Fraction, ...]] = {}
    for vname in names:
        vbank: dict[tuple[Fraction, ...], list[str]] = defaultdict(list)
        for tid in unary_ids:
            if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
                break
            work.retrieved += 1
            work.retrieved_ids.append(tid)
            work.constructed += 1
            work.evaluated += 1
            vals = []
            ok = True
            for e in envs:
                if work.spent() >= work.primitive_limit:
                    ok = False
                    break
                r = eval_math_expr(
                    E("CALL", (tid, e[vname])), e, lib,
                    _max_depth=eval_max_depth, _on_op=work.operation, _memo=memo,
                )
                if isinstance(r, MathError) or not isinstance(r, Fraction):
                    ok = False
                    break
                vals.append(r)
            if ok:
                vt = tuple(vals)
                outputs_by_var_tid[(vname, tid)] = vt
                if tid not in vbank[vt]:
                    vbank[vt].append(tid)
        banks[vname] = vbank

    for tid, tok, call_ps, val_ps in ho_tokens:
        tpl = tok.template
        # Case A: OP(INVOKE(f, a), INVOKE(g, b)) — parallel binary (1 or 2 callables, 1 or 2 args)
        if isinstance(tpl, E) and tpl.op in NUMBER and len(tpl.args) == 2 and _is_call(tpl.args[0]) and _is_call(tpl.args[1]):
            opname = tpl.op
            l, r = tpl.args[0], tpl.args[1]
            lp, la = l.args[0], l.args[1]
            rp, ra = r.args[0], r.args[1]
            if isinstance(lp, P) and isinstance(rp, P) and isinstance(la, P) and isinstance(ra, P):
                if len(val_ps) == 1 and len(names) >= 1 and la.name == ra.name:
                    vname = names[0]
                    vbank = banks[vname]
                    if lp.name == rp.name:
                        # Repeated callable F(x) op F(x) -> O(N) exact check!
                        for utid in unary_ids:
                            fvals = outputs_by_var_tid.get((vname, utid))
                            if fvals is None:
                                continue
                            bmap = {lp.name: utid, la.name: E("VAR", (vname,))}
                            expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                            if _verify_ho_expr(expr):
                                return expr, {"token": tid, "pattern": "parallel_same_op_same_arg", "bindings": {lp.name: utid}, "method": "exact_equality_scan"}
                    else:
                        # Distinct callables F(x) op G(x) -> O(N) complement lookup!
                        for utid in unary_ids:
                            fvals = outputs_by_var_tid.get((vname, utid))
                            if fvals is None:
                                continue
                            for side in ((0,) if opname in ("ADD", "MUL") else (0, 1)):
                                work.inverse(len(demos))
                                wanted = inverse(opname, target, fvals, side, "number")
                                if not wanted or wanted[0] not in vbank:
                                    continue
                                for gtid in vbank[wanted[0]]:
                                    bmap = {
                                        lp.name: (gtid if side else utid),
                                        rp.name: (utid if side else gtid),
                                        la.name: E("VAR", (vname,)),
                                    }
                                    expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                                    if _verify_ho_expr(expr):
                                        return expr, {
                                            "token": tid,
                                            "pattern": "parallel_diff_op_same_arg",
                                            "bindings": {lp.name: bmap[lp.name], rp.name: bmap[rp.name]},
                                            "method": "complement_lookup",
                                        }
                elif len(val_ps) == 2 and len(names) == 2 and la.name != ra.name:
                    va, vb = names[0], names[1]
                    if lp.name == rp.name:
                        # F(x) op F(y) — repeated callable equality constraint -> O(N)!
                        for utid in unary_ids:
                            bmap = {lp.name: utid, la.name: E("VAR", (va,)), ra.name: E("VAR", (vb,))}
                            expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                            if _verify_ho_expr(expr):
                                return expr, {
                                    "token": tid,
                                    "pattern": "parallel_same_op_diff_arg",
                                    "bindings": {lp.name: utid},
                                    "method": "repeated_callable_constraint",
                                }
                    else:
                        # F(x) op G(y) — complement lookup across the two argument banks!
                        vbank_b = banks[vb]
                        for utid in unary_ids:
                            fvals = outputs_by_var_tid.get((va, utid))
                            if fvals is None:
                                continue
                            for side in ((0,) if opname in ("ADD", "MUL") else (0, 1)):
                                work.inverse(len(demos))
                                wanted = inverse(opname, target, fvals, side, "number")
                                if not wanted or wanted[0] not in vbank_b:
                                    continue
                                for gtid in vbank_b[wanted[0]]:
                                    bmap = {
                                        lp.name: (gtid if side else utid),
                                        rp.name: (utid if side else gtid),
                                        la.name: E("VAR", (va,)),
                                        ra.name: E("VAR", (vb,)),
                                    }
                                    expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                                    if _verify_ho_expr(expr):
                                        return expr, {
                                            "token": tid,
                                            "pattern": "parallel_diff_op_diff_arg",
                                            "bindings": {lp.name: bmap[lp.name], rp.name: bmap[rp.name]},
                                            "method": "cross_arg_complement_lookup",
                                        }

        # Case B: INVOKE(f, INVOKE(g, a)) — sequential or self composition
        if isinstance(tpl, E) and tpl.op == "INVOKE" and len(tpl.args) == 2 and _is_call(tpl.args[1]) and len(val_ps) == 1 and names:
            fp, inner = tpl.args[0], tpl.args[1]
            gp, ap = inner.args[0], inner.args[1]
            vname = names[0]
            if isinstance(fp, P) and isinstance(gp, P) and isinstance(ap, P):
                if fp.name == gp.name:
                    # F(F(x)) — O(N) exact scan preserving callable equality!
                    for utid in unary_ids:
                        bmap = {fp.name: utid, ap.name: E("VAR", (vname,))}
                        expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                        if _verify_ho_expr(expr):
                            return expr, {
                                "token": tid,
                                "pattern": "compose_self",
                                "bindings": {fp.name: utid},
                                "method": "repeated_callable_compose",
                            }
                else:
                    # F(G(x)) — bounded composition over unary bank!
                    for gtid in unary_ids:
                        if (vname, gtid) not in outputs_by_var_tid:
                            continue
                        for ftid in unary_ids:
                            bmap = {fp.name: ftid, gp.name: gtid, ap.name: E("VAR", (vname,))}
                            expr = E("CALL", (tid, *(bmap[p] for p in tok.param_names)))
                            if _verify_ho_expr(expr):
                                return expr, {
                                    "token": tid,
                                    "pattern": "compose_seq",
                                    "bindings": {fp.name: ftid, gp.name: gtid},
                                    "method": "sequential_compose_bind",
                                }
                            if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
                                return None, None

    return None, None
