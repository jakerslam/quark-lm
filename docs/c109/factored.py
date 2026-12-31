"""Cycle 109 — Minimal Factored Preimage, Multi-Directional Propagator & Deferred Binding.

Post-audit hardened build:
- Exact integer ceil/floor arithmetic (zero float precision loss).
- Distinct `eq_sum_weighted` propagation (`sum F*x == p*sum F`, separate from `sum F*(x-p) == 0`).
- Generic data-driven `instantiate_template` for portable `requirements_pack.json` artifacts.
- Independent engine-side `classify_epistemic_engine` (uses zero-arm annihilation, no oracle import!).
- Full `pickle.dumps` size reported separately from structural tuple size.
"""
from __future__ import annotations

import itertools
import pickle
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Any

from worlds import ExtWorld


@dataclass(frozen=True)
class Constraint:
    """Ordinary compositional constraint over named finite variables."""
    cid: str
    op: str
    args: tuple[Any, ...]
    vars: frozenset[str]
    exactness: str = "exact"   # exact | overapprox | necessary | sufficient | hypothesis
    provenance: str = "model"

    def structural_key(self) -> tuple[Any, ...]:
        return (self.op, self.args)


@dataclass
class Preimage:
    """Structured family of candidate assignments without Cartesian enumeration."""
    domains: dict[str, frozenset[int]]
    constraints: tuple[Constraint, ...]
    exactness: str = "overapprox"
    alts: tuple[tuple[str, int, tuple[Constraint, ...]], ...] = ()
    unknown_vars: frozenset[str] = field(default_factory=frozenset)
    origin_hash: str = ""
    shared_refs: int = 0

    def dedup_stats(self) -> dict[str, int]:
        keys = [c.structural_key() for c in self.constraints]
        return {"distinct": len(set(keys)), "total": len(keys), "shared_refs": len(keys) - len(set(keys)) + self.shared_refs}

    def cartesian_size(self) -> int:
        prod = 1
        for k, d in self.domains.items():
            if k not in self.unknown_vars:
                prod *= max(0, len(d))
        return prod

    def serialized_bytes(self) -> int:
        """Full serialized Preimage object (matches solver state scoping honestly!)."""
        return len(pickle.dumps(self))


def instantiate_template(artifact: dict[str, Any], cid: str, role_bindings: dict[str, Any]) -> Constraint:
    """Data-driven instantiation of a portable JSON requirement template (zero hardcoded domain rules!)."""
    tmpl = artifact["template"]
    op = tmpl["op"]
    req_roles = artifact["roles"]
    for r in req_roles:
        if r not in role_bindings:
            raise ValueError(f"Missing role {r} for {artifact['id']}")
    if op == "eq_sum_weighted_diff":
        weights = role_bindings["weights"]
        positions = role_bindings["positions"]
        origin = role_bindings["origin"]
        assert len(weights) == len(positions)
        terms = tuple((int(w), str(v)) for w, v in zip(weights, positions))
        vset = {str(v) for v in positions}
        if isinstance(origin, str):
            vset.add(origin)
            return Constraint(cid, "eq_sum_moment", (terms, origin), frozenset(vset), artifact["exactness"], artifact["id"])
        # Constant integer origin `o`: sum w_i * x_i == o * sum w_i
        rhs = int(origin) * sum(int(w) for w in weights)
        return Constraint(cid, "eq_linear_sum", (terms, rhs), frozenset(vset), artifact["exactness"], artifact["id"])
    if op == "abs_le":
        v = str(role_bindings["var"])
        c0 = int(role_bindings["center"])
        r = int(role_bindings["radius"])
        return Constraint(cid, "abs_le", (v, c0, r), frozenset({v}), artifact["exactness"], artifact["id"])
    if op == "le_sum":
        costs = role_bindings["costs"]
        budget = int(role_bindings["budget"])
        terms = tuple((int(w), str(v)) for w, v in costs)
        vset = {str(v) for _, v in costs}
        return Constraint(cid, "le_linear_sum", (terms, budget), frozenset(vset), artifact["exactness"], artifact["id"])
    raise ValueError(f"Unsupported template op: {op}")


def world_to_preimage(w: ExtWorld, *, equiv_mode: str = "signed_moment") -> Preimage:
    """Compile an `ExtWorld` into a factored Preimage (O(|V| + |C|), zero Cartesian product!)."""
    domains: dict[str, frozenset[int]] = {}
    unknowns: set[str] = set()
    constraints: list[Constraint] = []
    seen_struct: dict[tuple[Any, ...], str] = {}
    shared = 0

    def add_c(cid: str, op: str, args: tuple[Any, ...], vnames: set[str], prov: str = "mechanics") -> None:
        nonlocal shared
        c = Constraint(cid, op, args, frozenset(vnames), "exact", prov)
        sk = c.structural_key()
        if sk in seen_struct:
            shared += 1
            return
        seen_struct[sk] = cid
        constraints.append(c)

    for c in w.components:
        v_pos = f"x:{c.identity}"
        domains[v_pos] = frozenset(c.positions)
        add_c(f"clr:{c.identity}", "abs_le", (v_pos, 0, w.clearance - 1), {v_pos}, "clearance")
        if c.force is None:
            v_f = f"f:{c.identity}"
            domains[v_f] = frozenset(range(c.force_bounds[0], c.force_bounds[1] + 1))
            unknowns.add(v_f)

    for a in w.assemblies():
        v_piv = f"p:{a}"
        domains[v_piv] = frozenset(w.pivots)
        terms = []
        vset = {v_piv}
        for c in w.components:
            if a in c.assemblies:
                v_pos = f"x:{c.identity}"
                vset.add(v_pos)
                if c.force is None:
                    v_f = f"f:{c.identity}"
                    vset.add(v_f)
                    terms.append((v_f, v_pos))
                else:
                    terms.append((c.force, v_pos))
        op_name = "eq_sum_weighted" if equiv_mode == "expanded_torque" else "eq_sum_moment"
        add_c(f"bal:{a}", op_name, (tuple(terms), v_piv), vset, equiv_mode)

    asems = w.assemblies()
    if w.pivot_rel == "all_distinct" and len(asems) >= 2:
        for i in range(len(asems)):
            for j in range(i + 1, len(asems)):
                add_c(f"pneq:{asems[i]}:{asems[j]}", "neq_var", (f"p:{asems[i]}", f"p:{asems[j]}"), {f"p:{asems[i]}", f"p:{asems[j]}"}, "shared_resource")
    elif w.pivot_rel == "all_equal" and len(asems) >= 2:
        for i in range(len(asems) - 1):
            add_c(f"peq:{asems[i]}:{asems[i+1]}", "eq_var", (f"p:{asems[i]}", f"p:{asems[i+1]}"), {f"p:{asems[i]}", f"p:{asems[i+1]}"}, "coupled_pivot")

    alts = tuple((rname, rcost, ()) for rname, rcost in w.routes)
    return Preimage(domains, tuple(constraints), "exact", alts, frozenset(unknowns), w.dep_hash(), shared)


def _interval(dom: frozenset[int]) -> tuple[int, int]:
    return min(dom), max(dom)


def _mul_bounds(lo1: int, hi1: int, lo2: int, hi2: int) -> tuple[int, int]:
    prods = (lo1 * lo2, lo1 * hi2, hi1 * lo2, hi1 * hi2)
    return min(prods), max(prods)


def _fdiv(a: int, b: int) -> int:
    """Exact integer floor division (works for signed `a`, positive `b`)."""
    assert b > 0
    return a // b


def _cdiv(a: int, b: int) -> int:
    """Exact integer ceil division (works for signed `a`, positive `b`)."""
    assert b > 0
    return -((-a) // b)


def _div_bounds_for_signed(w: int, lo_t: int, hi_t: int) -> tuple[int, int]:
    """Exact integer `[ceil, floor]` bounds for `w * x in [lo_t, hi_t]`, `w != 0`."""
    if w > 0:
        return _cdiv(lo_t, w), _fdiv(hi_t, w)
    return _cdiv(-hi_t, -w), _fdiv(-lo_t, -w)


def propagate(
    domains: dict[str, frozenset[int]],
    constraints: tuple[Constraint, ...],
    unknown_vars: frozenset[str] = frozenset(),
    stats: Counter[str] | None = None,
    max_passes: int = 64,
) -> tuple[dict[str, frozenset[int]] | None, tuple[Constraint, ...], int]:
    """Generic multi-directional bounds & domain propagator (standard CSP theory!)."""
    dom = dict(domains)
    narrowed_total = 0
    passes = 0
    changed = True
    while changed and passes < max_passes:
        changed = False
        passes += 1
        if stats is not None:
            stats["prop_passes"] += 1
        for c in constraints:
            if stats is not None:
                stats["constraint_checks"] += 1
            op = c.op
            if op == "abs_le":
                v, center, r = c.args
                nd = frozenset(x for x in dom[v] if abs(x - center) <= r)
                if not nd:
                    return None, constraints, narrowed_total
                if len(nd) < len(dom[v]):
                    narrowed_total += len(dom[v]) - len(nd); dom[v] = nd; changed = True
            elif op == "eq_var":
                u, v = c.args
                inter = dom[u] & dom[v]
                if not inter:
                    return None, constraints, narrowed_total
                if len(inter) < len(dom[u]):
                    narrowed_total += len(dom[u]) - len(inter); dom[u] = inter; changed = True
                if len(inter) < len(dom[v]):
                    narrowed_total += len(dom[v]) - len(inter); dom[v] = inter; changed = True
            elif op == "neq_var":
                u, v = c.args
                if len(dom[u]) == 1:
                    nd = dom[v] - dom[u]
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[v]):
                        narrowed_total += 1; dom[v] = nd; changed = True
                if len(dom[v]) == 1:
                    nd = dom[u] - dom[v]
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[u]):
                        narrowed_total += 1; dom[u] = nd; changed = True
            elif op == "eq_sum_moment":
                # Centered moment form: `sum_i F_i * (x_i - p) == 0`
                terms, vp = c.args
                p_lo, p_hi = _interval(dom[vp])
                t_bounds: list[tuple[int, int]] = []
                for f_ref, vx in terms:
                    x_lo, x_hi = _interval(dom[vx])
                    d_lo, d_hi = x_lo - p_hi, x_hi - p_lo
                    if isinstance(f_ref, str):
                        if d_lo == 0 and d_hi == 0:
                            t_bounds.append((0, 0))
                            if stats is not None:
                                stats["zero_arm_annihilations"] += 1
                        else:
                            t_bounds.append(_mul_bounds(*_interval(dom[f_ref]), d_lo, d_hi))
                    else:
                        t_bounds.append(_mul_bounds(f_ref, f_ref, d_lo, d_hi))
                tot_lo = sum(b[0] for b in t_bounds)
                tot_hi = sum(b[1] for b in t_bounds)
                if tot_lo > 0 or tot_hi < 0:
                    return None, constraints, narrowed_total
                for idx, (f_ref, vx) in enumerate(terms):
                    other_lo = tot_lo - t_bounds[idx][0]
                    other_hi = tot_hi - t_bounds[idx][1]
                    if isinstance(f_ref, str):
                        # Converse zero-arm rule: if other terms sum strictly to 0 and 0 not in F -> x == p!
                        if other_lo == 0 and other_hi == 0 and 0 not in dom[f_ref] and len(dom[vp]) == 1:
                            nd = dom[vx] & dom[vp]
                            if not nd:
                                return None, constraints, narrowed_total
                            if len(nd) < len(dom[vx]):
                                narrowed_total += len(dom[vx]) - len(nd); dom[vx] = nd; changed = True
                        continue
                    d_req_lo, d_req_hi = _div_bounds_for_signed(f_ref, -other_hi, -other_lo)
                    nx_lo, nx_hi = d_req_lo + p_lo, d_req_hi + p_hi
                    nd = frozenset(x for x in dom[vx] if nx_lo <= x <= nx_hi)
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[vx]):
                        narrowed_total += len(dom[vx]) - len(nd); dom[vx] = nd; changed = True
                if all(not isinstance(f_ref, str) for f_ref, _ in terms):
                    sum_f = sum(f_ref for f_ref, _ in terms)
                    if sum_f > 0:
                        fx_lo = sum(f_ref * _interval(dom[vx])[0] for f_ref, vx in terms)
                        fx_hi = sum(f_ref * _interval(dom[vx])[1] for f_ref, vx in terms)
                        np_lo, np_hi = _div_bounds_for_signed(sum_f, fx_lo, fx_hi)
                        ndp = frozenset(p for p in dom[vp] if np_lo <= p <= np_hi)
                        if not ndp:
                            return None, constraints, narrowed_total
                        if len(ndp) < len(dom[vp]):
                            narrowed_total += len(dom[vp]) - len(ndp); dom[vp] = ndp; changed = True
            elif op == "eq_sum_weighted":
                # GENUINELY DISTINCT expanded algebraic form: `sum_i F_i * x_i - p * sum_i F_i == 0`!
                # Interval bounds over `sum(F_i*x_i)` and `p*sum(F_i)` can be wider than centered form when `p` varies.
                terms, vp = c.args
                p_lo, p_hi = _interval(dom[vp])
                f_bounds = [_interval(dom[f]) if isinstance(f, str) else (f, f) for f, _ in terms]
                sf_lo = sum(b[0] for b in f_bounds)
                sf_hi = sum(b[1] for b in f_bounds)
                fx_terms = [_mul_bounds(*f_bounds[i], *_interval(dom[vx])) for i, (_, vx) in enumerate(terms)]
                fx_lo = sum(b[0] for b in fx_terms)
                fx_hi = sum(b[1] for b in fx_terms)
                pf_lo, pf_hi = _mul_bounds(p_lo, p_hi, sf_lo, sf_hi)
                if fx_hi < pf_lo or fx_lo > pf_hi:
                    return None, constraints, narrowed_total
                # Narrow `x_i` from `F_i * x_i in [pf_lo - other_fx_hi, pf_hi - other_fx_lo]`
                for idx, (f_ref, vx) in enumerate(terms):
                    if isinstance(f_ref, str) or f_ref == 0:
                        continue
                    o_lo = fx_lo - fx_terms[idx][0]
                    o_hi = fx_hi - fx_terms[idx][1]
                    nx_lo, nx_hi = _div_bounds_for_signed(f_ref, pf_lo - o_hi, pf_hi - o_lo)
                    nd = frozenset(x for x in dom[vx] if nx_lo <= x <= nx_hi)
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[vx]):
                        narrowed_total += len(dom[vx]) - len(nd); dom[vx] = nd; changed = True
                # Narrow `p` from `p * sum_F in [fx_lo, fx_hi]` when `sf_lo > 0`
                if sf_lo == sf_hi and sf_lo > 0:
                    np_lo, np_hi = _div_bounds_for_signed(sf_lo, fx_lo, fx_hi)
                    ndp = frozenset(p for p in dom[vp] if np_lo <= p <= np_hi)
                    if not ndp:
                        return None, constraints, narrowed_total
                    if len(ndp) < len(dom[vp]):
                        narrowed_total += len(dom[vp]) - len(ndp); dom[vp] = ndp; changed = True
            elif op == "eq_add":
                a, b, r = c.args
                for dst, s1, s2, sign in ((r, a, b, 1), (a, r, b, -1), (b, r, a, -1)):
                    vals = frozenset(x + sign * y for x in dom[s1] for y in dom[s2])
                    inter = dom[dst] & vals
                    if not inter:
                        return None, constraints, narrowed_total
                    if len(inter) < len(dom[dst]):
                        narrowed_total += len(dom[dst]) - len(inter); dom[dst] = inter; changed = True
            elif op == "sq_eq":
                vx, vy = c.args
                ny = dom[vy] & frozenset(x * x for x in dom[vx])
                if not ny:
                    return None, constraints, narrowed_total
                if len(ny) < len(dom[vy]):
                    narrowed_total += len(dom[vy]) - len(ny); dom[vy] = ny; changed = True
                nx = frozenset(x for x in dom[vx] if x * x in dom[vy])
                if not nx:
                    return None, constraints, narrowed_total
                if len(nx) < len(dom[vx]):
                    narrowed_total += len(dom[vx]) - len(nx); dom[vx] = nx; changed = True
            elif op == "eq_linear_sum":
                wterms, rhs = c.args
                tb = [_mul_bounds(w, w, *_interval(dom[v])) for w, v in wterms]
                tl, th = sum(x[0] for x in tb), sum(x[1] for x in tb)
                if tl > rhs or th < rhs:
                    return None, constraints, narrowed_total
                for idx, (wv, vv) in enumerate(wterms):
                    if wv == 0:
                        continue
                    ol, oh = tl - tb[idx][0], th - tb[idx][1]
                    nlo, nhi = _div_bounds_for_signed(wv, rhs - oh, rhs - ol)
                    nd = frozenset(x for x in dom[vv] if nlo <= x <= nhi)
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[vv]):
                        narrowed_total += len(dom[vv]) - len(nd); dom[vv] = nd; changed = True
            elif op == "le_linear_sum":
                wterms, rhs = c.args
                tb = [_mul_bounds(w, w, *_interval(dom[v])) for w, v in wterms]
                tl = sum(x[0] for x in tb)
                if tl > rhs:
                    return None, constraints, narrowed_total
                for idx, (wv, vv) in enumerate(wterms):
                    if wv == 0:
                        continue
                    ol = tl - tb[idx][0]
                    # Need wv * x <= rhs - ol
                    if wv > 0:
                        nhi = _fdiv(rhs - ol, wv)
                        nd = frozenset(x for x in dom[vv] if x <= nhi)
                    else:
                        nlo = _cdiv(-(rhs - ol), -wv)
                        nd = frozenset(x for x in dom[vv] if x >= nlo)
                    if not nd:
                        return None, constraints, narrowed_total
                    if len(nd) < len(dom[vv]):
                        narrowed_total += len(dom[vv]) - len(nd); dom[vv] = nd; changed = True
            elif op == "bool_and":
                va, vb, vr = c.args
                nr = dom[vr] & frozenset(int(bool(x) and bool(y)) for x in dom[va] for y in dom[vb])
                if not nr:
                    return None, constraints, narrowed_total
                if len(nr) < len(dom[vr]):
                    narrowed_total += len(dom[vr]) - len(nr); dom[vr] = nr; changed = True
                if dom[vr] == frozenset({1}):
                    for s in (va, vb):
                        ns = dom[s] & frozenset({1})
                        if not ns:
                            return None, constraints, narrowed_total
                        if len(ns) < len(dom[s]):
                            narrowed_total += len(dom[s]) - len(ns); dom[s] = ns; changed = True
                elif dom[vr] == frozenset({0}):
                    if dom[va] == frozenset({1}) and 1 in dom[vb]:
                        nd = dom[vb] - {1}
                        if not nd:
                            return None, constraints, narrowed_total
                        narrowed_total += 1; dom[vb] = nd; changed = True
                    if dom[vb] == frozenset({1}) and 1 in dom[va]:
                        nd = dom[va] - {1}
                        if not nd:
                            return None, constraints, narrowed_total
                        narrowed_total += 1; dom[va] = nd; changed = True
            elif op == "box_intersect":
                vx, lo1, hi1, lo2, hi2 = c.args
                lo, hi = max(lo1, lo2), min(hi1, hi2)
                nd = frozenset(x for x in dom[vx] if lo <= x <= hi)
                if not nd:
                    return None, constraints, narrowed_total
                if len(nd) < len(dom[vx]):
                    narrowed_total += len(dom[vx]) - len(nd); dom[vx] = nd; changed = True
            elif op == "lossy_reset":
                vx, vy = c.args
                ny = dom[vy] & frozenset({0})
                if not ny:
                    return None, constraints, narrowed_total
                if len(ny) < len(dom[vy]):
                    narrowed_total += len(dom[vy]) - len(ny); dom[vy] = ny; changed = True
            else:
                raise ValueError(f"Unknown constraint op: {op}")

    active = tuple(
        c for c in constraints
        if any(len(dom[v]) > 1 for v in c.vars) or (c.op in ("eq_sum_moment", "eq_sum_weighted") and any(v in unknown_vars for v in c.vars))
    )
    return dom, active, narrowed_total


def _eval_constraint_ground(c: Constraint, assign: dict[str, int]) -> bool:
    op = c.op
    if op == "abs_le":
        v, center, r = c.args
        return abs(assign[v] - center) <= r
    if op == "eq_var":
        return assign[c.args[0]] == assign[c.args[1]]
    if op == "neq_var":
        return assign[c.args[0]] != assign[c.args[1]]
    if op in ("eq_sum_moment", "eq_sum_weighted"):
        terms, vp = c.args
        p = assign[vp]
        if op == "eq_sum_moment":
            return sum((assign[f] if isinstance(f, str) else f) * (assign[vx] - p) for f, vx in terms) == 0
        return sum((assign[f] if isinstance(f, str) else f) * assign[vx] for f, vx in terms) == p * sum(
            (assign[f] if isinstance(f, str) else f) for f, _ in terms
        )
    if op == "eq_add":
        return assign[c.args[0]] + assign[c.args[1]] == assign[c.args[2]]
    if op == "sq_eq":
        return assign[c.args[0]] ** 2 == assign[c.args[1]]
    if op == "eq_linear_sum":
        return sum(w * assign[v] for w, v in c.args[0]) == c.args[1]
    if op == "le_linear_sum":
        return sum(w * assign[v] for w, v in c.args[0]) <= c.args[1]
    if op == "bool_and":
        return int(bool(assign[c.args[0]]) and bool(assign[c.args[1]])) == assign[c.args[2]]
    if op == "box_intersect":
        vx, lo1, hi1, lo2, hi2 = c.args
        return max(lo1, lo2) <= assign[vx] <= min(hi1, hi2)
    if op == "lossy_reset":
        return assign[c.args[1]] == 0
    raise ValueError(op)


def _var_move_cost(v: str, val: int, init_map: dict[str, int]) -> int:
    return 1 if val != init_map[v] else 0


def solve_component_deferred(
    domains: dict[str, frozenset[int]],
    constraints: tuple[Constraint, ...],
    init_map: dict[str, int],
    cost_cap: int,
    *,
    use_prop: bool = True,
    max_nodes: int = 20000,
    stats: Counter[str] | None = None,
) -> tuple[str, int | None, dict[str, int] | None]:
    """Deferred-binding MRV branch-and-bound over one factored constraint component."""
    st = stats if stats is not None else Counter()
    dom0 = dict(domains)
    active0 = constraints
    if use_prop:
        dom_p, active_p, nar = propagate(dom0, active0, stats=st)
        st["vars_narrowed_init"] += nar
        if dom_p is None:
            return "impossible", None, None
        dom0, active0 = dom_p, active_p

    best_cost: int | None = None
    best_assign: dict[str, int] | None = None
    node_budget = [max_nodes]

    def dfs(dom: dict[str, frozenset[int]], active: tuple[Constraint, ...], partial_cost: int) -> None:
        nonlocal best_cost, best_assign
        if node_budget[0] <= 0:
            st["budget_hit"] = 1
            return
        node_budget[0] -= 1
        st["branch_nodes"] += 1
        eff_cap = cost_cap if best_cost is None else min(cost_cap, best_cost - 1)
        if partial_cost > eff_cap:
            return
        free = [v for v, d in dom.items() if len(d) > 1]
        if not free:
            assign = {v: next(iter(d)) for v, d in dom.items()}
            st["materialized_bindings"] += 1
            if all(_eval_constraint_ground(c, assign) for c in constraints):
                cost = sum(_var_move_cost(v, assign[v], init_map) for v in init_map)
                if cost <= cost_cap and (best_cost is None or cost < best_cost):
                    best_cost = cost
                    best_assign = assign
            return
        var = min(free, key=lambda v: (len(dom[v]), v))
        vals = sorted(dom[var], key=lambda x: (0 if (var in init_map and x == init_map[var]) else 1, x))
        for val in vals:
            if node_budget[0] <= 0:
                return
            ndom = dict(dom)
            ndom[var] = frozenset({val})
            ncost = sum(1 for v in init_map if len(ndom[v]) == 1 and next(iter(ndom[v])) != init_map[v])
            eff = cost_cap if best_cost is None else min(cost_cap, best_cost - 1)
            if ncost > eff:
                continue
            if use_prop:
                pdom, nact, nar = propagate(ndom, active, stats=st)
                st["vars_narrowed_search"] += nar
                if pdom is None:
                    continue
                ncost2 = sum(1 for v in init_map if len(pdom[v]) == 1 and next(iter(pdom[v])) != init_map[v])
                if ncost2 > eff:
                    continue
                dfs(pdom, nact, ncost2)
            else:
                dfs(ndom, active, ncost)

    init_forced = sum(1 for v in init_map if len(dom0[v]) == 1 and next(iter(dom0[v])) != init_map[v])
    dfs(dom0, active0, init_forced)
    if best_assign is not None:
        return "solved", best_cost, best_assign
    if st["budget_hit"]:
        return "budget", None, None
    return "impossible", None, None


def classify_epistemic_engine(w: ExtWorld) -> dict[str, Any]:
    """Engine-side epistemic classifier (uses factored preimage + zero-arm annihilation, ZERO oracle imports!)."""
    pre = world_to_preimage(w)
    st_p: Counter[str] = Counter()
    dom_p, _, _ = propagate(pre.domains, pre.constraints, pre.unknown_vars, stats=st_p)
    # 1. Check non-mechanical routes valid unconditionally across all unknown force completions
    route_ok = any(rcost <= w.limit for _, rcost in w.routes)
    if dom_p is None and not route_ok:
        return {"class": "impossible_all_completions", "zero_arm_annihilations": st_p["zero_arm_annihilations"]}
    if route_ok:
        return {"class": "robust_valid", "zero_arm_annihilations": st_p["zero_arm_annihilations"]}

    unk_vars = sorted(pre.unknown_vars)
    if not unk_vars:
        s, c, _ = solve_component_deferred(pre.domains, pre.constraints, init_cost_map(w), w.limit - 1)
        return {"class": "known_solved" if s == "solved" else "known_impossible", "zero_arm_annihilations": 0}

    # Enumerate completions strictly over the engine's factored `pre.unknown_vars` domains
    init_m = init_cost_map(w)
    ctrl_vars = [v for v in sorted(dom_p) if v not in pre.unknown_vars]
    completions = list(itertools.product(*(sorted(dom_p[u]) for u in unk_vars)))
    comp_sols: list[bool] = []
    for fvals in completions:
        cdom = dict(dom_p)
        for u, fv in zip(unk_vars, fvals):
            cdom[u] = frozenset({fv})
        st, _, _ = solve_component_deferred(cdom, pre.constraints, init_m, w.limit - 1)
        comp_sols.append(st == "solved")
    if not any(comp_sols):
        return {"class": "impossible_all_completions", "zero_arm_annihilations": st_p["zero_arm_annihilations"]}
    if not all(comp_sols):
        return {"class": "contingent_mixed", "zero_arm_annihilations": st_p["zero_arm_annihilations"]}

    # Check if there exists a single controllable assignment valid under ALL completions (zero-arm fast check!)
    zero_arm_hits = 0
    for cvals in itertools.product(*(sorted(dom_p[v]) for v in ctrl_vars)):
        assign_c = dict(zip(ctrl_vars, cvals))
        cost = sum(_var_move_cost(v, assign_c[v], init_m) for v in init_m)
        if cost + 1 > w.limit:
            continue
        # Test propagation with fixed controllable vars & unknown force domain intact!
        tdom = {**dom_p, **{v: frozenset({assign_c[v]}) for v in ctrl_vars}}
        st_z: Counter[str] = Counter()
        zdom, _, _ = propagate(tdom, pre.constraints, pre.unknown_vars, stats=st_z)
        if zdom is None:
            continue
        all_sat = True
        for fvals in completions:
            full = {**assign_c, **dict(zip(unk_vars, fvals))}
            if not all(_eval_constraint_ground(c, full) for c in pre.constraints):
                all_sat = False
                break
        if all_sat:
            zero_arm_hits = st_z["zero_arm_annihilations"]
            is_zero_arm = zero_arm_hits > 0
            return {
                "class": "zero_arm_irrelevant" if is_zero_arm else "robust_valid",
                "zero_arm_annihilations": zero_arm_hits,
            }
    return {"class": "conditional_only", "zero_arm_annihilations": st_p["zero_arm_annihilations"]}


def assign_to_trace(w: ExtWorld, assign: dict[str, int]) -> list[str]:
    init_p = w.init_pivot_map()
    moves: list[str] = []
    for a in w.assemblies():
        v = assign[f"p:{a}"]
        if v != init_p[a]:
            moves.append(f"pivot/{a}/{v}")
    for c in w.components:
        v = assign[f"x:{c.identity}"]
        if v != c.positions[0]:
            moves.append(f"place/{c.identity}/{v}")
    moves.append("pass")
    return moves


def init_cost_map(w: ExtWorld) -> dict[str, int]:
    m = {f"x:{c.identity}": c.positions[0] for c in w.components}
    for a, p in w.init_pivot_map().items():
        m[f"p:{a}"] = p
    return m
