"""Hierarchical Requirement / Property Index with O(1) exact polynomial complement lookup.

Pure Python, zero Rust, zero PyTorch.
Explicitly separates:
  - PROVEN symbolic structural properties (`epistemic_tag="proven_symbolic"`),
    derived from the expression AST using exact Fraction polynomial arithmetic (degree <= 2).
  - OBSERVATIONAL hypotheses (`epistemic_tag="observational_hypothesis"`),
    fitted from finite task demonstrations via exact Lagrange interpolation.
Every retrieved candidate MUST still be independently verified by `eval_math_expr`.
"""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import time
from typing import Any

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P


def _poly_add(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    n = max(len(a), len(b))
    out = [Fraction(0)] * n
    for i, c in enumerate(a):
        out[i] += c
    for i, c in enumerate(b):
        out[i] += c
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def _poly_sub(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    n = max(len(a), len(b))
    out = [Fraction(0)] * n
    for i, c in enumerate(a):
        out[i] += c
    for i, c in enumerate(b):
        out[i] -= c
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def _poly_mul(a: tuple[Fraction, ...], b: tuple[Fraction, ...], max_deg: int = 2) -> tuple[Fraction, ...] | None:
    if (len(a) - 1) + (len(b) - 1) > max_deg:
        return None
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        for j, cb in enumerate(b):
            out[i + j] += ca * cb
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return tuple(out)


def derive_exact_poly(expr: Any, var_name: str, lib: Any = None, *, max_deg: int = 2, _seen: frozenset[str] = frozenset()) -> tuple[Fraction, ...] | None:
    """Symbolically derive exact univariate polynomial coefficients `(c0, c1, ..., cd)` in Fraction arithmetic.

    Returns None if `expr` is not a provable polynomial of degree <= `max_deg` (e.g., division,
    higher degree, unknown variable, or cyclic call). Zero observational guessing!
    """
    if isinstance(expr, bool):
        return None
    if isinstance(expr, (int, Fraction)):
        return (Fraction(expr),)
    if isinstance(expr, P):
        if expr.name == var_name and expr.param_type == "number":
            return (Fraction(0), Fraction(1))
        return None
    if not isinstance(expr, E):
        return None
    if expr.op == "VAR" and len(expr.args) == 1:
        return (Fraction(0), Fraction(1)) if str(expr.args[0]) == var_name else None
    if expr.op == "CONST" and len(expr.args) == 1:
        v = expr.args[0]
        return (Fraction(v),) if isinstance(v, (int, Fraction)) and not isinstance(v, bool) else None
    if expr.op == "ADD" and len(expr.args) == 2:
        a = derive_exact_poly(expr.args[0], var_name, lib, max_deg=max_deg, _seen=_seen)
        b = derive_exact_poly(expr.args[1], var_name, lib, max_deg=max_deg, _seen=_seen)
        return _poly_add(a, b) if a is not None and b is not None else None
    if expr.op == "SUB" and len(expr.args) == 2:
        a = derive_exact_poly(expr.args[0], var_name, lib, max_deg=max_deg, _seen=_seen)
        b = derive_exact_poly(expr.args[1], var_name, lib, max_deg=max_deg, _seen=_seen)
        return _poly_sub(a, b) if a is not None and b is not None else None
    if expr.op == "MUL" and len(expr.args) == 2:
        a = derive_exact_poly(expr.args[0], var_name, lib, max_deg=max_deg, _seen=_seen)
        b = derive_exact_poly(expr.args[1], var_name, lib, max_deg=max_deg, _seen=_seen)
        return _poly_mul(a, b, max_deg=max_deg) if a is not None and b is not None else None
    if expr.op == "CALL" and lib is not None and len(expr.args) == 2:
        tid = str(expr.args[0])
        if tid in _seen or tid not in lib.tokens:
            return None
        tok = lib.tokens[tid]
        if len(tok.param_names) != 1:
            return None
        arg_p = derive_exact_poly(expr.args[1], var_name, lib, max_deg=max_deg, _seen=_seen)
        if arg_p is None:
            return None
        tok_p = derive_exact_poly(tok.template, tok.param_names[0], lib, max_deg=max_deg, _seen=_seen | {tid})
        if tok_p is None:
            return None
        # Compose tok_p(arg_p) using explicit term positions (never compare coeff values!)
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
                    # Higher-degree term could only stay within max_deg if all remaining coeffs are 0
                    if any(c != 0 for c in tok_p[idx + 1:]):
                        return None
                    break
                power = nxt
        return acc
    return None


def fit_poly_hypothesis(demos: list[tuple[dict[str, Any], Any]], var_name: str, *, max_deg: int = 2) -> tuple[Fraction, ...] | None:
    """Fit an observational hypothesis polynomial (degree <= 2) from demos via exact Fraction Lagrange interpolation.

    ALWAYS labeled observational_hypothesis — never treated as proof without independent verification!
    """
    pts: list[tuple[Fraction, Fraction]] = []
    seen_x: set[Fraction] = set()
    for env, y in demos:
        if var_name not in env or isinstance(y, bool) or isinstance(env[var_name], bool):
            return None
        x = Fraction(env[var_name])
        if x in seen_x:
            continue
        seen_x.add(x)
        pts.append((x, Fraction(y)))
    if len(pts) < 2:
        return None
    # Try degree 1 if 2+ points, degree 2 if 3+ points
    use_pts = pts[: min(len(pts), max_deg + 1)]
    k = len(use_pts)
    coeffs = [Fraction(0)] * k
    for i in range(k):
        xi, yi = use_pts[i]
        num = [Fraction(1)]
        den = Fraction(1)
        for j in range(k):
            if i == j:
                continue
            xj, _ = use_pts[j]
            den *= (xi - xj)
            nxt = [Fraction(0)] * (len(num) + 1)
            for idx, c in enumerate(num):
                nxt[idx] -= c * xj
                nxt[idx + 1] += c
            num = nxt
        scale = yi / den
        for idx, c in enumerate(num):
            coeffs[idx] += c * scale
    # Verify hypothesis agrees with ALL provided demos!
    for x, y in pts:
        val = sum(c * (x ** p) for p, c in enumerate(coeffs))
        if val != y:
            return None
    while len(coeffs) > 1 and coeffs[-1] == 0:
        coeffs.pop()
    return tuple(coeffs)


class HierarchicalPropertyIndex:
    """Inverted overlapping property index + O(1) exact polynomial complement lookup."""

    def __init__(self, lib: Any = None, domains: dict[str, str] | None = None) -> None:
        t0 = time.perf_counter()
        self.by_domain: dict[str, set[str]] = defaultdict(set)
        self.by_arity: dict[int, set[str]] = defaultdict(set)
        self.by_family: dict[str, set[str]] = defaultdict(set)
        self.by_poly: dict[tuple[Fraction, ...], list[str]] = defaultdict(list)
        self.poly_by_tid: dict[str, tuple[Fraction, ...]] = {}
        self.by_degree: dict[int, list[str]] = defaultdict(list)
        self.domains = domains or {}
        if lib is not None:
            for tid, tok in lib.tokens.items():
                self.add_token(tid, tok, lib, self.domains.get(tid, "number"))
        self.build_seconds = time.perf_counter() - t0

    def add_token(self, tid: str, tok: Any, lib: Any, domain: str) -> None:
        arity = len(tok.param_names)
        self.by_domain[domain].add(tid)
        self.by_arity[arity].add(tid)
        vtypes = dict(tok.template.variables_typed())
        if any(t == "callable" for t in vtypes.values()):
            self.by_family["higher_order"].add(tid)
            return
        if domain == "logic":
            self.by_family["boolean"].add(tid)
            return
        if arity == 1 and domain == "number":
            poly = derive_exact_poly(tok.template, tok.param_names[0], lib, max_deg=2)
            if poly is not None:
                deg = len(poly) - 1
                self.poly_by_tid[tid] = poly
                self.by_poly[poly].append(tid)
                self.by_degree[deg].append(tid)
                fam = "constant" if deg == 0 else "affine" if deg == 1 else "quadratic"
                self.by_family[fam].add(tid)
                self.by_family["polynomial"].add(tid)
            else:
                self.by_family["non_polynomial"].add(tid)
        else:
            self.by_family["composite"].add(tid)

    def intersect(self, *, domain: str | None = None, arity: int | None = None, family: str | None = None) -> set[str]:
        sets = []
        if domain is not None:
            sets.append(self.by_domain.get(domain, set()))
        if arity is not None:
            sets.append(self.by_arity.get(arity, set()))
        if family is not None:
            sets.append(self.by_family.get(family, set()))
        if not sets:
            return set()
        return set.intersection(*sets)

    def find_poly_pair(
        self,
        demos: list[tuple[dict[str, Any], Any]],
        var_name: str,
        *,
        excluded: frozenset[str] = frozenset(),
        blocked_fn: Any = None,
        allow_mixed_degree: bool = True,
        required_op: str | None = None,
        right_weight: Fraction | int = 1,
    ) -> tuple[tuple[str, str, str] | None, dict[str, int]]:
        """Exact polynomial complement lookup for T(x) = A(x) +/- c * B(x) with transitive exclusion safety.

        Supports operator-specific filtering (`required_op="ADD"` or `"SUB"`) so a SUB template
        never terminates early on an ADD match, and arbitrary nonzero `right_weight = c`.
        NEVER claims certainty without caller verifying against `eval_math_expr`.
        """
        stats = {"index_entries_examined": 0, "complement_lookups": 0, "exact_hit": 0}
        w_f = Fraction(right_weight)
        if w_f == 0:
            return None, stats

        def _blocked(tid: str) -> bool:
            if tid in excluded:
                return True
            return bool(blocked_fn(tid)) if blocked_fn is not None else False

        def _scale(poly: tuple[Fraction, ...], inv_w: Fraction) -> tuple[Fraction, ...]:
            if inv_w == 1:
                return poly
            scaled = tuple(c * inv_w for c in poly)
            return scaled

        t_poly = fit_poly_hypothesis(demos, var_name, max_deg=2)
        if t_poly is None:
            return None, stats
        inv_w = Fraction(1) / w_f
        deg = len(t_poly) - 1
        ordered_degs = [deg] + ([d for d in sorted(self.by_degree, reverse=True) if d != deg] if allow_mixed_degree else [])
        check_add = required_op in (None, "ADD")
        check_sub = required_op in (None, "SUB")
        for cur_deg in ordered_degs:
            for tid in self.by_degree.get(cur_deg, ()):
                if _blocked(tid):
                    continue
                stats["index_entries_examined"] += 1
                p = self.poly_by_tid[tid]
                if check_add:
                    want_add = _scale(_poly_sub(t_poly, p), inv_w)
                    stats["complement_lookups"] += 1
                    for other in self.by_poly.get(want_add, ()):
                        if not _blocked(other):
                            stats["exact_hit"] = 1
                            return ("ADD", tid, other), stats
                if check_sub:
                    want_sub = _scale(_poly_sub(p, t_poly), inv_w)
                    stats["complement_lookups"] += 1
                    for other in self.by_poly.get(want_sub, ()):
                        if not _blocked(other):
                            stats["exact_hit"] = 1
                            return ("SUB", tid, other), stats
        return None, stats
