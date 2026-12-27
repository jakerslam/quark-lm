"""Exact rational polynomial comparison for arithmetic benchmark partitions."""

from fractions import Fraction

from concept.tokens.anti_unify import ExprNode, ParamVar


def add(a, b, sign=1):
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, 0) + sign * v
        if not out[k]:
            del out[k]
    return out


def mul(a, b):
    out = {}
    for ka, va in a.items():
        for kb, vb in b.items():
            key = tuple(sorted(ka + kb))
            if len(key) > 12:
                raise ValueError("degree_limit")
            out[key] = out.get(key, 0) + va * vb
    if len(out) > 256:
        raise ValueError("term_limit")
    return {k: v for k, v in out.items() if v}


ONE = {(): Fraction(1)}


def rational(node, lib=None, scope=None, depth=0):
    if depth > 20:
        raise ValueError("depth")
    scope = scope or {}
    if isinstance(node, (int, Fraction)):
        return {(): Fraction(node)}, ONE
    if isinstance(node, ParamVar):
        return scope.get(node.name, ({(node.name,): Fraction(1)}, ONE))
    if not isinstance(node, ExprNode):
        raise ValueError("unsupported")
    if node.op == "VAR":
        return scope.get(str(node.args[0]), ({(str(node.args[0]),): Fraction(1)}, ONE))
    if node.op == "CONST":
        return rational(node.args[0], lib, scope, depth + 1)
    if node.op == "CALL" and lib:
        tok = lib.tokens[str(node.args[0])]
        values = [rational(a, lib, scope, depth + 1) for a in node.args[1:]]
        if len(values) != len(tok.param_names):
            raise ValueError("arity")
        return rational(tok.template, lib, dict(zip(tok.param_names, values)), depth + 1)
    a, b = (rational(n, lib, scope, depth + 1) for n in node.args)
    if node.op in ("ADD", "SUB"):
        return add(mul(a[0], b[1]), mul(b[0], a[1]), 1 if node.op == "ADD" else -1), mul(a[1], b[1])
    if node.op == "MUL":
        return mul(a[0], b[0]), mul(a[1], b[1])
    if node.op == "DIV" and b[0]:
        return mul(a[0], b[1]), mul(a[1], b[0])
    raise ValueError("unsupported")


def equivalent(a, b, lib=None):
    try:
        an, ad = rational(a, lib)
        bn, bd = rational(b, lib)
        return bool(ad and bd) and mul(an, bd) == mul(bn, ad)
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        return None
