"""Cycle 110 — Solver-Independent Classical & Concept Backend Adapters.

Exposes uniform `(status, cost, assign_or_trace, stats)` interfaces across:
- `solve_factored_csp`: generic IR interval/bounds propagation + optional `networkx` CC + MRV B&B
- `solve_highs_milp`: native C++ HiGHS MILP (`scipy.optimize.milp`) for linear integer models
- `solve_dp_chain`: exact O(N * |D|^2) DP over path/chain factor graphs
- `solve_var_elim`: exact min-fill bucket elimination via `networkx` for bounded treewidth (tw <= 3)
- `solve_sequential_search`: standalone `heapq` Dijkstra over `TransitionDef` (inspired by `docs/f105/planner.py` semantics; does NOT call `f105.Search`)
"""
from __future__ import annotations

import itertools
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "f105",):
    s = str(p)
    if s not in sys.path:
        sys.path.insert(0, s)

from ir import FormulatedModel, IRConstraint, TransitionDef


def _iv(dom: frozenset[int]) -> tuple[int, int]:
    return min(dom), max(dom)


def _mul_iv(a0: int, a1: int, b0: int, b1: int) -> tuple[int, int]:
    ps = (a0 * b0, a0 * b1, a1 * b0, a1 * b1)
    return min(ps), max(ps)


def _fdiv(a: int, b: int) -> int:
    return a // b


def _cdiv(a: int, b: int) -> int:
    return -((-a) // b)


def _div_iv(w: int, lo_t: int, hi_t: int) -> tuple[int, int]:
    if w > 0:
        return _cdiv(lo_t, w), _fdiv(hi_t, w)
    return _cdiv(-hi_t, -w), _fdiv(-lo_t, -w)


def eval_ir_constraint(c: IRConstraint, assign: dict[str, int]) -> bool:
    op = c.op
    if op == "abs_le":
        v, ctr, r = c.args
        return abs(assign[v] - ctr) <= r
    if op == "eq_var":
        return assign[c.args[0]] == assign[c.args[1]]
    if op == "neq_var":
        return assign[c.args[0]] != assign[c.args[1]]
    if op == "eq_sum_moment":
        terms, vp = c.args
        p = assign[vp]
        return sum((assign[f] if isinstance(f, str) else f) * (assign[vx] - p) for f, vx in terms) == 0
    if op == "eq_sum_weighted":
        terms, vp = c.args
        p = assign[vp]
        return sum((assign[f] if isinstance(f, str) else f) * assign[vx] for f, vx in terms) == p * sum(
            (assign[f] if isinstance(f, str) else f) for f, _ in terms
        )
    if op == "eq_linear_sum":
        return sum(w * assign[v] for w, v in c.args[0]) == c.args[1]
    if op == "le_linear_sum":
        return sum(w * assign[v] for w, v in c.args[0]) <= c.args[1]
    if op == "bilinear_eq":
        vr, va, vb = c.args
        return assign[vr] == assign[va] * assign[vb]
    if op == "kcl_balance":
        ins, outs = c.args
        return sum(assign[v] for v in ins) == sum(assign[v] for v in outs)
    if op == "eq_add":
        return assign[c.args[0]] + assign[c.args[1]] == assign[c.args[2]]
    if op == "sq_eq":
        return assign[c.args[0]] ** 2 == assign[c.args[1]]
    raise ValueError(f"Unknown IRConstraint op: {op}")


def assignment_cost(model: FormulatedModel, assign: dict[str, int]) -> int:
    if model.objective_kind == "satisfy":
        return 0
    if model.objective_kind == "min_weighted":
        return sum(w * assign[v] for v, w in model.cost_weights.items())
    return sum(1 for v, init_v in model.cost_vars.items() if assign[v] != init_v)


def _var_partial_cost(model: FormulatedModel, dom: dict[str, frozenset[int]]) -> int:
    if model.objective_kind == "satisfy":
        return 0
    if model.objective_kind == "min_weighted":
        tot = 0
        for v, w in model.cost_weights.items():
            lo, hi = _iv(dom[v])
            tot += w * lo if w >= 0 else w * hi
        return tot
    return sum(1 for v, init_v in model.cost_vars.items() if v in dom and len(dom[v]) == 1 and next(iter(dom[v])) != init_v)


def _shrink(dom: dict[str, frozenset[int]], v: str, nd: frozenset[int], unknown_vars: frozenset[str]) -> bool:
    """Safely shrink `dom[v]` ONLY if `v` is NOT an `unknown_obs` variable!

    Never deletes candidate observations from `unknown_obs` domains (preserves C1/C6 robustness).
    """
    if v in unknown_vars:
        return False
    if len(nd) < len(dom[v]):
        dom[v] = nd
        return True
    return False


def propagate_ir(
    domains: dict[str, frozenset[int]],
    constraints: tuple[IRConstraint, ...],
    unknown_vars: frozenset[str] = frozenset(),
    stats: Counter[str] | None = None,
    max_passes: int = 64,
) -> tuple[dict[str, frozenset[int]] | None, tuple[IRConstraint, ...]]:
    """Generic multi-directional bounds/domain propagation over `IRConstraint`.

    CRITICAL SOUNDNESS INVARIANT: never narrows `unknown_obs` domains in `unknown_vars`.
    """
    dom = dict(domains)
    changed = True
    passes = 0
    while changed and passes < max_passes:
        changed = False
        passes += 1
        if stats is not None:
            stats["prop_passes"] += 1
        for c in constraints:
            op = c.op
            if op == "abs_le":
                v, ctr, r = c.args
                if v in unknown_vars:
                    if not any(abs(x - ctr) <= r for x in dom[v]):
                        return None, constraints
                    continue
                nd = frozenset(x for x in dom[v] if abs(x - ctr) <= r)
                if not nd:
                    return None, constraints
                if _shrink(dom, v, nd, unknown_vars):
                    changed = True
            elif op == "eq_var":
                u, v = c.args
                inter = dom[u] & dom[v]
                if not inter:
                    return None, constraints
                if _shrink(dom, u, inter, unknown_vars):
                    changed = True
                if _shrink(dom, v, inter, unknown_vars):
                    changed = True
            elif op == "neq_var":
                u, v = c.args
                if len(dom[u]) == 1:
                    nd = dom[v] - dom[u]
                    if not nd:
                        return None, constraints
                    if _shrink(dom, v, nd, unknown_vars):
                        changed = True
                if len(dom[v]) == 1:
                    nd = dom[u] - dom[v]
                    if not nd:
                        return None, constraints
                    if _shrink(dom, u, nd, unknown_vars):
                        changed = True
            elif op == "eq_sum_moment":
                terms, vp = c.args
                p_lo, p_hi = _iv(dom[vp])
                tb = []
                for f_ref, vx in terms:
                    xl, xh = _iv(dom[vx])
                    dl, dh = xl - p_hi, xh - p_lo
                    if isinstance(f_ref, str):
                        if dl == 0 and dh == 0:
                            tb.append((0, 0))
                            if stats is not None:
                                stats["zero_arm_annihilations"] += 1
                        else:
                            tb.append(_mul_iv(*_iv(dom[f_ref]), dl, dh))
                    else:
                        tb.append(_mul_iv(f_ref, f_ref, dl, dh))
                tl, th = sum(b[0] for b in tb), sum(b[1] for b in tb)
                if tl > 0 or th < 0:
                    return None, constraints
                for idx, (f_ref, vx) in enumerate(terms):
                    ol, oh = tl - tb[idx][0], th - tb[idx][1]
                    if isinstance(f_ref, str):
                        if ol == 0 and oh == 0 and 0 not in dom[f_ref] and len(dom[vp]) == 1:
                            nd = dom[vx] & dom[vp]
                            if not nd:
                                return None, constraints
                            if _shrink(dom, vx, nd, unknown_vars):
                                changed = True
                        continue
                    if f_ref == 0:
                        continue
                    drl, drh = _div_iv(f_ref, -oh, -ol)
                    nd = frozenset(x for x in dom[vx] if drl + p_lo <= x <= drh + p_hi)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, vx, nd, unknown_vars):
                        changed = True
                if all(not isinstance(f_ref, str) for f_ref, _ in terms):
                    sf = sum(f_ref for f_ref, _ in terms)
                    if sf > 0:
                        fxl = sum(f_ref * _iv(dom[vx])[0] for f_ref, vx in terms)
                        fxh = sum(f_ref * _iv(dom[vx])[1] for f_ref, vx in terms)
                        npl, nph = _div_iv(sf, fxl, fxh)
                        ndp = frozenset(p for p in dom[vp] if npl <= p <= nph)
                        if not ndp:
                            return None, constraints
                        if _shrink(dom, vp, ndp, unknown_vars):
                            changed = True
            elif op == "eq_sum_weighted":
                terms, vp = c.args
                p_lo, p_hi = _iv(dom[vp])
                fb = [_iv(dom[f]) if isinstance(f, str) else (f, f) for f, _ in terms]
                sfl, sfh = sum(b[0] for b in fb), sum(b[1] for b in fb)
                fxt = [_mul_iv(*fb[i], *_iv(dom[vx])) for i, (_, vx) in enumerate(terms)]
                fxl, fxh = sum(b[0] for b in fxt), sum(b[1] for b in fxt)
                pfl, pfh = _mul_iv(p_lo, p_hi, sfl, sfh)
                if fxh < pfl or fxl > pfh:
                    return None, constraints
                for idx, (f_ref, vx) in enumerate(terms):
                    if isinstance(f_ref, str) or f_ref == 0:
                        continue
                    ol, oh = fxl - fxt[idx][0], fxh - fxt[idx][1]
                    nxl, nxh = _div_iv(f_ref, pfl - oh, pfh - ol)
                    nd = frozenset(x for x in dom[vx] if nxl <= x <= nxh)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, vx, nd, unknown_vars):
                        changed = True
                if sfl == sfh and sfl > 0:
                    npl, nph = _div_iv(sfl, fxl, fxh)
                    ndp = frozenset(p for p in dom[vp] if npl <= p <= nph)
                    if not ndp:
                        return None, constraints
                    if _shrink(dom, vp, ndp, unknown_vars):
                        changed = True
            elif op == "eq_linear_sum":
                wterms, rhs = c.args
                tb = [_mul_iv(w, w, *_iv(dom[v])) for w, v in wterms]
                tl, th = sum(x[0] for x in tb), sum(x[1] for x in tb)
                if tl > rhs or th < rhs:
                    return None, constraints
                for idx, (wv, vv) in enumerate(wterms):
                    if wv == 0:
                        continue
                    ol, oh = tl - tb[idx][0], th - tb[idx][1]
                    nlo, nhi = _div_iv(wv, rhs - oh, rhs - ol)
                    nd = frozenset(x for x in dom[vv] if nlo <= x <= nhi)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, vv, nd, unknown_vars):
                        changed = True
            elif op == "le_linear_sum":
                wterms, rhs = c.args
                tb = [_mul_iv(w, w, *_iv(dom[v])) for w, v in wterms]
                tl = sum(x[0] for x in tb)
                if tl > rhs:
                    return None, constraints
                for idx, (wv, vv) in enumerate(wterms):
                    if wv == 0:
                        continue
                    ol = tl - tb[idx][0]
                    if wv > 0:
                        nhi = _fdiv(rhs - ol, wv)
                        nd = frozenset(x for x in dom[vv] if x <= nhi)
                    else:
                        nlo = _cdiv(-(rhs - ol), -wv)
                        nd = frozenset(x for x in dom[vv] if x >= nlo)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, vv, nd, unknown_vars):
                        changed = True
            elif op == "bilinear_eq":
                vr, va, vb = c.args
                if len(dom[va]) * len(dom[vb]) <= 64:
                    prods = frozenset(x * y for x in dom[va] for y in dom[vb])
                    nr = dom[vr] & prods
                else:
                    pl, ph = _mul_iv(*_iv(dom[va]), *_iv(dom[vb]))
                    nr = frozenset(r for r in dom[vr] if pl <= r <= ph)
                if not nr:
                    return None, constraints
                if _shrink(dom, vr, nr, unknown_vars):
                    changed = True
                na = frozenset(a for a in dom[va] if any((a * b) in dom[vr] for b in dom[vb]))
                if not na:
                    return None, constraints
                if _shrink(dom, va, na, unknown_vars):
                    changed = True
                nb = frozenset(b for b in dom[vb] if any((a * b) in dom[vr] for a in dom[va]))
                if not nb:
                    return None, constraints
                if _shrink(dom, vb, nb, unknown_vars):
                    changed = True
            elif op == "kcl_balance":
                ins, outs = c.args
                in_b = [_iv(dom[v]) for v in ins]
                out_b = [_iv(dom[v]) for v in outs]
                il, ih = sum(x[0] for x in in_b), sum(x[1] for x in in_b)
                ol, oh = sum(x[0] for x in out_b), sum(x[1] for x in out_b)
                if ih < ol or il > oh:
                    return None, constraints
                for i, v in enumerate(ins):
                    o_l, o_h = il - in_b[i][0], ih - in_b[i][1]
                    nlo, nhi = ol - o_h, oh - o_l
                    nd = frozenset(x for x in dom[v] if nlo <= x <= nhi)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, v, nd, unknown_vars):
                        changed = True
                in_b = [_iv(dom[v]) for v in ins]
                il, ih = sum(x[0] for x in in_b), sum(x[1] for x in in_b)
                for i, v in enumerate(outs):
                    o_l, o_h = ol - out_b[i][0], oh - out_b[i][1]
                    nlo, nhi = il - o_h, ih - o_l
                    nd = frozenset(x for x in dom[v] if nlo <= x <= nhi)
                    if not nd:
                        return None, constraints
                    if _shrink(dom, v, nd, unknown_vars):
                        changed = True
            elif op == "eq_add":
                a, b, r = c.args
                for dst, s1, s2, sgn in ((r, a, b, 1), (a, r, b, -1), (b, r, a, -1)):
                    vals = frozenset(x + sgn * y for x in dom[s1] for y in dom[s2])
                    inter = dom[dst] & vals
                    if not inter:
                        return None, constraints
                    if _shrink(dom, dst, inter, unknown_vars):
                        changed = True
            elif op == "sq_eq":
                vx, vy = c.args
                ny = dom[vy] & frozenset(x * x for x in dom[vx])
                if not ny:
                    return None, constraints
                if _shrink(dom, vy, ny, unknown_vars):
                    changed = True
                nx = frozenset(x for x in dom[vx] if x * x in dom[vy])
                if not nx:
                    return None, constraints
                if _shrink(dom, vx, nx, unknown_vars):
                    changed = True
    active = tuple(
        c for c in constraints
        if any(len(dom[v]) > 1 for v in c.vars) or any(v in unknown_vars for v in c.vars)
    )
    return dom, active


def _nx_components(domains: dict[str, frozenset[int]], constraints: tuple[IRConstraint, ...]) -> list[tuple[list[str], tuple[IRConstraint, ...]]]:
    g = nx.Graph()
    for v in domains:
        g.add_node(v)
    for c in constraints:
        vs = [v for v in c.vars if v in domains]
        for u in vs[1:]:
            g.add_edge(vs[0], u)
    comps: list[tuple[list[str], tuple[IRConstraint, ...]]] = []
    for cset in sorted((sorted(c) for c in nx.connected_components(g)), key=lambda x: x[0] if x else ""):
        cs = set(cset)
        sub_c = tuple(c for c in constraints if c.vars & cs)
        comps.append((cset, sub_c))
    return comps


def solve_factored_csp(
    model: FormulatedModel,
    *,
    decompose: bool = True,
    use_prop: bool = True,
    init_domains: dict[str, frozenset[int]] | None = None,
    max_nodes: int = 40000,
    stats: Counter[str] | None = None,
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    """Solve `FormulatedModel` via propagation + optional `networkx` CC decomposition + MRV B&B."""
    st = stats if stats is not None else Counter()
    dom0 = dict(init_domains) if init_domains is not None else model.domains_map()
    unk = model.unknown_vars()

    if use_prop:
        dp, _ = propagate_ir(dom0, model.constraints, unk, stats=st)
        if dp is None:
            return _with_routes(model, "impossible", None, None, st)
        dom0 = dp

    # Handle unknown_obs epistemic check: robust decision assignment must satisfy ALL completions!
    if unk:
        return _solve_epistemic_robust(model, dom0, unk, max_nodes, st)

    cost_cap = (model.limit - 1) if (model.limit is not None and model.objective_kind == "min_moves" and model.routes) else (
        model.limit if model.limit is not None else 10**9
    )
    if cost_cap < 0:
        return _with_routes(model, "impossible", None, None, st)

    comps = _nx_components(dom0, model.constraints) if decompose else [(sorted(dom0.keys()), model.constraints)]
    st["n_components"] = len(comps)
    merged: dict[str, int] = {}
    tot_cost = 0
    rem_cap = cost_cap
    for cvars, ccs in comps:
        sdom = {v: dom0[v] for v in cvars}
        sub_model = FormulatedModel(
            model.model_id,
            {v: model.variables[v] for v in cvars},
            ccs,
            {v: model.cost_vars[v] for v in cvars if v in model.cost_vars},
            {v: model.cost_weights[v] for v in cvars if v in model.cost_weights},
            model.objective_kind,
        )
        stat, sc, sa = _solve_single_comp(sub_model, sdom, rem_cap, use_prop, max_nodes, st)
        if stat == "budget":
            return "budget", None, None, st
        if stat != "solved" or sa is None or sc is None:
            return _with_routes(model, "impossible", None, None, st)
        merged.update(sa)
        tot_cost += sc
        rem_cap -= sc

    # Include +1 terminal `pass` cost only for unit-move mechanics models when routes exist
    final_cost = tot_cost + (1 if model.objective_kind == "min_moves" and model.routes else 0)
    return _with_routes(model, "solved", final_cost, merged, st)


def _solve_single_comp(
    sub: FormulatedModel,
    dom0: dict[str, frozenset[int]],
    cost_cap: int,
    use_prop: bool,
    max_nodes: int,
    st: Counter[str],
) -> tuple[str, int | None, dict[str, int] | None]:
    best_cost: int | None = None
    best_assign: dict[str, int] | None = None
    budget = [max_nodes]

    def dfs(dom: dict[str, frozenset[int]], active: tuple[IRConstraint, ...]) -> None:
        nonlocal best_cost, best_assign
        if budget[0] <= 0:
            st["budget_hit"] = 1
            return
        budget[0] -= 1
        st["branch_nodes"] += 1
        pc = _var_partial_cost(sub, dom)
        eff = cost_cap if best_cost is None else min(cost_cap, best_cost - 1)
        if pc > eff:
            return
        free = [v for v, d in dom.items() if len(d) > 1]
        if not free:
            assign = {v: next(iter(d)) for v, d in dom.items()}
            st["leaf_checks"] += 1
            if all(eval_ir_constraint(c, assign) for c in sub.constraints):
                cval = assignment_cost(sub, assign)
                if cval <= eff:
                    best_cost = cval
                    best_assign = assign
            return
        var = min(free, key=lambda v: (len(dom[v]), v))
        vals = sorted(dom[var], key=lambda x: (0 if (var in sub.cost_vars and x == sub.cost_vars[var]) else 1, x))
        for val in vals:
            if budget[0] <= 0:
                st["budget_hit"] = 1
                return
            nd = dict(dom)
            nd[var] = frozenset({val})
            if use_prop:
                pd, na = propagate_ir(nd, active, stats=st)
                if pd is None:
                    continue
                dfs(pd, na)
            else:
                dfs(nd, active)

    dfs(dom0, sub.constraints)
    if st["budget_hit"]:
        return "budget", best_cost, best_assign
    if best_assign is not None:
        return "solved", best_cost, best_assign
    return "impossible", None, None


def _solve_epistemic_robust(
    model: FormulatedModel,
    dom_p: dict[str, frozenset[int]],
    unk: frozenset[str],
    max_nodes: int,
    st: Counter[str],
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    """Classify unknown-observation problem strictly without controlling `unknown_obs` vars!"""
    unk_list = sorted(unk)
    ctrl_vars = [v for v in sorted(dom_p) if v not in unk]
    completions = list(itertools.product(*(sorted(dom_p[u]) for u in unk_list)))
    has_pass = (model.objective_kind == "min_moves" and bool(model.routes))
    cost_cap = (model.limit - 1) if (model.limit is not None and has_pass) else (
        model.limit if model.limit is not None else 10**9
    )
    best_cost: int | None = None
    best_assign: dict[str, int] | None = None
    checked = 0
    for cvals in itertools.product(*(sorted(dom_p[v]) for v in ctrl_vars)):
        checked += 1
        if checked > max_nodes:
            st["budget_hit"] = 1
            return "budget", None, None, st
        ac = dict(zip(ctrl_vars, cvals))
        cost = assignment_cost(model, ac)
        if cost > cost_cap:
            continue
        if best_cost is not None and cost >= best_cost:
            continue
        if all(all(eval_ir_constraint(c, {**ac, **dict(zip(unk_list, fv))}) for c in model.constraints) for fv in completions):
            best_cost = cost
            best_assign = ac
    if best_assign is not None:
        return _with_routes(model, "solved", best_cost + (1 if has_pass else 0), best_assign, st)
    return _with_routes(model, "impossible", None, None, st)


def _with_routes(
    model: FormulatedModel,
    status: str,
    cost: int | None,
    assign: dict[str, int] | None,
    st: Counter[str],
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    cands: list[tuple[int, dict[str, int] | None]] = []
    if status == "solved" and cost is not None:
        if model.limit is None or cost <= model.limit:
            cands.append((cost, assign))
    for rname, rcost in model.routes:
        if model.limit is None or rcost <= model.limit:
            cands.append((rcost, {"__route__": rname}))  # type: ignore[dict-item]
    if not cands:
        return "impossible", None, None, st
    best_c, best_a = min(cands, key=lambda t: (t[0], 0 if (t[1] and "__route__" not in t[1]) else 1))
    return "solved", best_c, best_a, st


# ---------------------------------------------------------------------------
# Native C++ HiGHS MILP Backend (`scipy.optimize.milp`)
# ---------------------------------------------------------------------------

def solve_highs_milp(
    model: FormulatedModel,
    *,
    init_domains: dict[str, frozenset[int]] | None = None,
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    """Exact integer linear formulation solved by native C++ HiGHS (`scipy.optimize.milp`).

    Strictly refuses bilinear/nonlinear or unknown-observation models (`ineligible`).
    """
    st: Counter[str] = Counter()
    sf = model.structural_features
    if model.unknown_vars() or (sf and not sf.get("is_linear_milp_ok", False)):
        return "ineligible", None, None, st

    doms = init_domains if init_domains is not None else model.domains_map()
    if any(not d for d in doms.values()):
        return _with_routes(model, "impossible", None, None, st)

    # Encode each variable `v` via one-hot binary indicators `z[(v, val)]` -> supports exact `abs_le`, `neq_var`, unit move cost!
    var_order = sorted(doms.keys())
    z_idx: dict[tuple[str, int], int] = {}
    for v in var_order:
        for val in sorted(doms[v]):
            z_idx[(v, val)] = len(z_idx)
    n_z = len(z_idx)
    # Continuous/integer alias `x_v = sum(val * z[(v, val)])` represented implicitly in linear rows!
    c_obj = np.zeros(n_z, dtype=float)
    if model.objective_kind == "min_moves":
        for v, init_v in model.cost_vars.items():
            for val in doms[v]:
                if val != init_v:
                    c_obj[z_idx[(v, val)]] = 1.0
    elif model.objective_kind == "min_weighted":
        for v, w in model.cost_weights.items():
            for val in doms[v]:
                c_obj[z_idx[(v, val)]] = float(w * val)

    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    lbs: list[float] = []
    ubs: list[float] = []

    def add_row(terms: dict[int, float], lb: float, ub: float) -> None:
        r = len(lbs)
        for ci, coeff in terms.items():
            if coeff != 0.0:
                rows.append(r); cols.append(ci); vals.append(coeff)
        lbs.append(lb); ubs.append(ub)

    def add_var_coeff(terms: dict[int, float], v: str, coeff: float) -> None:
        for val in doms[v]:
            k = z_idx[(v, val)]
            terms[k] = terms.get(k, 0.0) + coeff * float(val)

    # One-hot constraints: sum_val z_{v,val} == 1
    for v in var_order:
        add_row({z_idx[(v, val)]: 1.0 for val in doms[v]}, 1.0, 1.0)

    # Encode constraints
    for c in model.constraints:
        op = c.op
        if op == "abs_le":
            v, ctr, r = c.args
            for val in doms[v]:
                if abs(val - ctr) > r:
                    add_row({z_idx[(v, val)]: 1.0}, 0.0, 0.0)
        elif op == "eq_var":
            u, v = c.args
            t: dict[int, float] = {}
            add_var_coeff(t, u, 1.0)
            add_var_coeff(t, v, -1.0)
            add_row(t, 0.0, 0.0)
        elif op == "neq_var":
            u, v = c.args
            for val in doms[u] & doms[v]:
                add_row({z_idx[(u, val)]: 1.0, z_idx[(v, val)]: 1.0}, 0.0, 1.0)
        elif op in ("eq_sum_moment", "eq_sum_weighted"):
            cterms, vp = c.args
            if any(isinstance(f, str) for f, _ in cterms):
                return "ineligible", None, None, st
            t = {}
            sum_f = 0
            for f_ref, vx in cterms:
                sum_f += int(f_ref)
                add_var_coeff(t, vx, float(f_ref))
            add_var_coeff(t, vp, -float(sum_f))
            add_row(t, 0.0, 0.0)
        elif op == "eq_linear_sum":
            cterms, rhs = c.args
            t = {}
            for w, v in cterms:
                add_var_coeff(t, v, float(w))
            add_row(t, float(rhs), float(rhs))
        elif op == "le_linear_sum":
            cterms, rhs = c.args
            t = {}
            for w, v in cterms:
                add_var_coeff(t, v, float(w))
            add_row(t, -np.inf, float(rhs))
        elif op == "kcl_balance":
            ins, outs = c.args
            t = {}
            for v in ins:
                add_var_coeff(t, v, 1.0)
            for v in outs:
                add_var_coeff(t, v, -1.0)
            add_row(t, 0.0, 0.0)
        elif op == "eq_add":
            a, b, r = c.args
            t = {}
            add_var_coeff(t, a, 1.0)
            add_var_coeff(t, b, 1.0)
            add_var_coeff(t, r, -1.0)
            add_row(t, 0.0, 0.0)
        else:
            return "ineligible", None, None, st

    if model.limit is not None and model.objective_kind == "min_moves":
        cap = model.limit - (1 if model.routes else 0)
        if cap < 0:
            return _with_routes(model, "impossible", None, None, st)
        t_cap = {z_idx[(v, val)]: 1.0 for v, iv in model.cost_vars.items() for val in doms[v] if val != iv}
        if t_cap:
            add_row(t_cap, 0.0, float(cap))

    A = csc_matrix((vals, (rows, cols)), shape=(len(lbs), n_z))
    res = milp(
        c=c_obj,
        integrality=np.ones(n_z, dtype=int),
        bounds=Bounds(np.zeros(n_z), np.ones(n_z)),
        constraints=LinearConstraint(A, lb=np.array(lbs), ub=np.array(ubs)),
        options={"time_limit": 5.0},
    )
    st["milp_called"] = 1
    if res.status == 1:
        return "budget", None, None, st
    if not res.success or res.status != 0 or res.x is None:
        return _with_routes(model, "impossible", None, None, st)
    assign: dict[str, int] = {}
    for v in var_order:
        best_val = max(sorted(doms[v]), key=lambda val: float(res.x[z_idx[(v, val)]]))
        assign[v] = best_val
    # Verify decoded integer assignment strictly satisfies every constraint!
    if not all(eval_ir_constraint(c, assign) for c in model.constraints):
        return "error_rounding", None, None, st
    cost = assignment_cost(model, assign) + (1 if model.objective_kind == "min_moves" and model.routes else 0)
    return _with_routes(model, "solved", cost, assign, st)


# ---------------------------------------------------------------------------
# Exact Chain Dynamic Programming (`O(N * |D|^2)`)
# ---------------------------------------------------------------------------

def solve_dp_chain(
    model: FormulatedModel,
    *,
    init_domains: dict[str, frozenset[int]] | None = None,
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    """Exact forward min-cost DP for path/chain binary-constraint factor graphs."""
    st: Counter[str] = Counter()
    doms = init_domains if init_domains is not None else model.domains_map()
    if model.routes or model.unknown_vars():
        return "ineligible", None, None, st
    active = [v for v in sorted(doms) if len(doms[v]) > 1]
    fixed_assign = {v: next(iter(doms[v])) for v in doms if len(doms[v]) == 1}
    if not active:
        if all(eval_ir_constraint(c, fixed_assign) for c in model.constraints):
            return "solved", assignment_cost(model, fixed_assign), fixed_assign, st
        return "impossible", None, None, st

    g = nx.Graph()
    for v in active:
        g.add_node(v)
    pair_cs: dict[tuple[str, str], list[IRConstraint]] = defaultdict(list)
    unary_cs: dict[str, list[IRConstraint]] = defaultdict(list)
    for c in model.constraints:
        av = sorted(c.vars & set(active))
        if len(av) == 0:
            if not eval_ir_constraint(c, fixed_assign):
                return "impossible", None, None, st
        elif len(av) == 1:
            unary_cs[av[0]].append(c)
        elif len(av) == 2:
            g.add_edge(av[0], av[1])
            pair_cs[(av[0], av[1])].append(c)
        else:
            return "ineligible", None, None, st

    if not nx.is_connected(g) or any(d > 2 for _, d in g.degree()):
        return "ineligible", None, None, st
    ends = [n for n, d in g.degree() if d <= 1]
    if not ends:
        return "ineligible", None, None, st
    order: list[str] = []
    cur = ends[0]
    prev = None
    while True:
        order.append(cur)
        nxts = [u for u in g.neighbors(cur) if u != prev]
        if not nxts:
            break
        prev, cur = cur, nxts[0]

    def u_cost(v: str, val: int) -> int:
        if model.objective_kind == "satisfy":
            return 0
        if model.objective_kind == "min_weighted":
            return model.cost_weights.get(v, 0) * val
        return 1 if (v in model.cost_vars and val != model.cost_vars[v]) else 0

    def u_ok(v: str, val: int) -> bool:
        a = {**fixed_assign, v: val}
        return all(eval_ir_constraint(c, a) for c in unary_cs[v])

    def p_ok(u: str, vu: int, v: str, vv: int) -> bool:
        key = (u, v) if u < v else (v, u)
        a = {**fixed_assign, u: vu, v: vv}
        return all(eval_ir_constraint(c, a) for c in pair_cs[key])

    dp: list[dict[int, tuple[int, int | None]]] = []
    v0 = order[0]
    cur_layer: dict[int, tuple[int, int | None]] = {}
    for x in sorted(doms[v0]):
        if u_ok(v0, x):
            cur_layer[x] = (u_cost(v0, x), None)
    if not cur_layer:
        return "impossible", None, None, st
    dp.append(cur_layer)

    for i in range(1, len(order)):
        vp, vn = order[i - 1], order[i]
        nxt_layer: dict[int, tuple[int, int | None]] = {}
        for y in sorted(doms[vn]):
            if not u_ok(vn, y):
                continue
            yc = u_cost(vn, y)
            best_t: tuple[int, int] | None = None
            for x, (xc, _) in dp[-1].items():
                st["dp_transitions"] += 1
                if p_ok(vp, x, vn, y):
                    cand = xc + yc
                    if best_t is None or cand < best_t[0]:
                        best_t = (cand, x)
            if best_t is not None:
                nxt_layer[y] = best_t
        if not nxt_layer:
            return "impossible", None, None, st
        dp.append(nxt_layer)

    last_val = min(dp[-1], key=lambda y: (dp[-1][y][0], y))
    assign = dict(fixed_assign)
    cur_v = last_val
    for i in range(len(order) - 1, -1, -1):
        assign[order[i]] = cur_v
        cur_v = dp[i][cur_v][1]  # type: ignore[assignment]
    tot = assignment_cost(model, assign)
    if model.limit is not None and tot > model.limit:
        return "impossible", None, None, st
    return "solved", tot, assign, st


# ---------------------------------------------------------------------------
# Exact Min-Fill Variable / Bucket Elimination (Bounded Treewidth)
# ---------------------------------------------------------------------------

def solve_var_elim(
    model: FormulatedModel,
    *,
    max_tw: int = 3,
    init_domains: dict[str, frozenset[int]] | None = None,
) -> tuple[str, int | None, dict[str, int] | None, Counter[str]]:
    """Exact min-cost bucket elimination using `networkx` min-fill treewidth ordering."""
    st: Counter[str] = Counter()
    doms = init_domains if init_domains is not None else model.domains_map()
    if model.routes or model.unknown_vars():
        return "ineligible", None, None, st
    active = [v for v in sorted(doms) if len(doms[v]) > 1]
    fixed_assign = {v: next(iter(doms[v])) for v in doms if len(doms[v]) == 1}
    if not active:
        if all(eval_ir_constraint(c, fixed_assign) for c in model.constraints):
            return "solved", assignment_cost(model, fixed_assign), fixed_assign, st
        return "impossible", None, None, st

    g = nx.Graph()
    for v in active:
        g.add_node(v)
    for c in model.constraints:
        av = sorted(c.vars & set(active))
        for i in range(len(av)):
            for j in range(i + 1, len(av)):
                g.add_edge(av[i], av[j])
    tw, _ = nx.approximation.treewidth_min_fill_in(g) if g.number_of_edges() else (0, None)
    st["est_tw"] = tw
    if tw > max_tw:
        return "ineligible", None, None, st

    # Build min-fill elimination order greedily
    gh = g.copy()
    elim_order: list[str] = []
    while gh.number_of_nodes() > 0:
        def fill_score(u: str) -> tuple[int, int, str]:
            nbrs = list(gh.neighbors(u))
            miss = sum(1 for i in range(len(nbrs)) for j in range(i + 1, len(nbrs)) if not gh.has_edge(nbrs[i], nbrs[j]))
            return (miss, len(nbrs), u)
        pick = min(gh.nodes(), key=fill_score)
        nbrs = list(gh.neighbors(pick))
        for i in range(len(nbrs)):
            for j in range(i + 1, len(nbrs)):
                gh.add_edge(nbrs[i], nbrs[j])
        gh.remove_node(pick)
        elim_order.append(pick)

    # Represent each factor as `(scope_tuple, table_dict: tuple[int,...] -> min_cost)`
    factors: list[tuple[tuple[str, ...], dict[tuple[int, ...], int]]] = []
    for v in active:
        tbl: dict[tuple[int, ...], int] = {}
        for val in sorted(doms[v]):
            if model.objective_kind == "satisfy":
                c0 = 0
            elif model.objective_kind == "min_weighted":
                c0 = model.cost_weights.get(v, 0) * val
            else:
                c0 = 1 if (v in model.cost_vars and val != model.cost_vars[v]) else 0
            tbl[(val,)] = c0
        factors.append(((v,), tbl))

    for c in model.constraints:
        scope = tuple(sorted(c.vars & set(active)))
        if not scope:
            if not eval_ir_constraint(c, fixed_assign):
                return "impossible", None, None, st
            continue
        tbl = {}
        for vals_t in itertools.product(*(sorted(doms[v]) for v in scope)):
            a = {**fixed_assign, **dict(zip(scope, vals_t))}
            if eval_ir_constraint(c, a):
                tbl[vals_t] = 0
        if not tbl:
            return "impossible", None, None, st
        factors.append((scope, tbl))

    # Bucket elimination with backpointers
    back: list[tuple[str, tuple[str, ...], dict[tuple[int, ...], int]]] = []
    for v in elim_order:
        bucket = [f for f in factors if v in f[0]]
        rest = [f for f in factors if v not in f[0]]
        if not bucket:
            continue
        union_scope = tuple(sorted({u for sc, _ in bucket for u in sc}))
        rem_scope = tuple(u for u in union_scope if u != v)
        if len(union_scope) > max_tw + 2:
            return "ineligible", None, None, st
        pos_in_union = {u: i for i, u in enumerate(union_scope)}
        new_tbl: dict[tuple[int, ...], int] = {}
        argmax_v: dict[tuple[int, ...], int] = {}
        # Join bucket tables iteratively on overlapping assignments
        cur_scope = bucket[0][0]
        cur_tbl = dict(bucket[0][1])
        for sc2, t2 in bucket[1:]:
            merged_sc = tuple(sorted(set(cur_scope) | set(sc2)))
            idx1 = [cur_scope.index(u) if u in cur_scope else -1 for u in merged_sc]
            idx2 = [sc2.index(u) if u in sc2 else -1 for u in merged_sc]
            shared = [(cur_scope.index(u), sc2.index(u)) for u in cur_scope if u in sc2]
            t2_idx: dict[tuple[int, ...], list[tuple[tuple[int, ...], int]]] = defaultdict(list)
            for k2, c2 in t2.items():
                key = tuple(k2[j] for _, j in shared)
                t2_idx[key].append((k2, c2))
            joined: dict[tuple[int, ...], int] = {}
            for k1, c1 in cur_tbl.items():
                key = tuple(k1[i] for i, _ in shared)
                for k2, c2 in t2_idx.get(key, ()):
                    mk = tuple(k1[idx1[m]] if idx1[m] >= 0 else k2[idx2[m]] for m in range(len(merged_sc)))
                    st["ve_joins"] += 1
                    joined[mk] = c1 + c2
            cur_scope, cur_tbl = merged_sc, joined
            if not cur_tbl:
                return "impossible", None, None, st
        vi = cur_scope.index(v)
        rem_sc = tuple(u for i, u in enumerate(cur_scope) if i != vi)
        for kt, cv in cur_tbl.items():
            rk = tuple(kt[i] for i in range(len(kt)) if i != vi)
            vv = kt[vi]
            if rk not in new_tbl or cv < new_tbl[rk]:
                new_tbl[rk] = cv
                argmax_v[rk] = vv
        back.append((v, rem_sc, argmax_v))
        rest.append((rem_sc, new_tbl))
        factors = rest

    assign = dict(fixed_assign)
    for v, rem_sc, amap in reversed(back):
        rk = tuple(assign[u] for u in rem_sc)
        assign[v] = amap[rk]
    tot = assignment_cost(model, assign)
    if model.limit is not None and tot > model.limit:
        return "impossible", None, None, st
    return "solved", tot, assign, st


# ---------------------------------------------------------------------------
# Sequential Transition Planner (Pinned `docs/f105/planner.py::Search`)
# ---------------------------------------------------------------------------

def solve_sequential_search(
    model: FormulatedModel,
    *,
    goal_preds: tuple[tuple[str, str, Any], ...] = (),
    max_states: int = 10000,
    fixed_overrides: dict[str, int] | None = None,
) -> tuple[str, int | None, list[str], Counter[str]]:
    """Standalone `heapq` Dijkstra over `TransitionDef` (inspired by `docs/f105/planner.py` semantics).

    Does NOT call `f105.Search` directly; enforces `available_steps`, `disables`, `resource_slot >= 0`,
    and `safety_invariants`, and refuses arbitrary `cost_depends_on` (`ineligible`).
    """
    import heapq
    from lowering import _apply_trans, _eval_pred, _safety_ok

    st: Counter[str] = Counter()
    if not model.transitions:
        return "ineligible", None, [], st
    if any(t.cost_depends_on for t in model.transitions):
        return "ineligible", None, [], st
    init = dict(model.initial_state)
    if fixed_overrides:
        init.update(fixed_overrides)
    if not _safety_ok(init, model.safety_invariants):
        return "impossible", None, [], st

    has_step = any(t.available_steps is not None for t in model.transitions)
    slots = sorted(init.keys())
    if has_step and "__step__" not in slots:
        slots.append("__step__")
        init["__step__"] = 0

    def to_key(sd: dict[str, int], disabled: frozenset[str]) -> tuple[tuple[int, ...], frozenset[str]]:
        return (tuple(sd[k] for k in slots), disabled)

    start_k = to_key(init, frozenset())
    pq: list[tuple[int, int, tuple[tuple[int, ...], frozenset[str]], list[str]]] = [(0, 0, start_k, [])]
    best_dist: dict[tuple[tuple[int, ...], frozenset[str]], int] = {start_k: 0}
    counter = 0
    while pq:
        cost, _, (sk, disabled), trace = heapq.heappop(pq)
        st["seq_expanded"] += 1
        if st["seq_expanded"] > max_states:
            return "budget", None, [], st
        if model.limit is not None and cost > model.limit:
            continue
        sd = dict(zip(slots, sk))
        if goal_preds and all(_eval_pred(p, sd) for p in goal_preds):
            return "solved", cost, trace, st
        step_now = sd.get("__step__", 0)
        for t in model.transitions:
            if t.opaque or t.tid in disabled:
                continue
            if t.available_steps is not None:
                lo_s, hi_s = t.available_steps
                if not (lo_s <= step_now <= hi_s):
                    continue
            nxt = _apply_trans(t, sd)
            if nxt is None:
                continue
            if has_step:
                nxt["__step__"] = step_now + 1
            if not _safety_ok(nxt, model.safety_invariants):
                continue
            if t.resource_slot is not None and nxt.get(t.resource_slot, 0) < 0:
                continue
            nc = cost + t.cost
            if model.limit is not None and nc > model.limit:
                continue
            ndis = disabled | frozenset(t.disables)
            nk = to_key(nxt, ndis)
            if nk not in best_dist or nc < best_dist[nk]:
                best_dist[nk] = nc
                counter += 1
                heapq.heappush(pq, (nc, counter, nk, [*trace, t.tid]))
    return "impossible", None, [], st
