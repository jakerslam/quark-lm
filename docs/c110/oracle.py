"""Cycle 110 — Independent Ground-Truth Verifier & Oracle (`oracle.py`).

ZERO imports from `binder.py`, `formulator.py`, `lowering.py`, `equiv.py`, `backends.py`, or `selector.py`.
Checks witnesses directly against raw `FactWorld` equations, domains, and transitions.
"""
from __future__ import annotations

import itertools
from typing import Any

from ir import FactWorld, FormulatedModel


def verify_model_witness_raw(fw: FactWorld, assign: dict[str, int] | None, cost: int | None, *, route_name: str | None = None) -> tuple[bool, str]:
    """Independently verify a candidate assignment (or route) against raw `FactWorld` semantics."""
    if route_name is not None:
        for obj in fw.objectives:
            for rn, rc in obj.routes:
                if rn == route_name:
                    if obj.limit is not None and rc > obj.limit:
                        return False, f"route_exceeds_limit:{rc}>{obj.limit}"
                    if cost is not None and cost != rc:
                        return False, f"route_cost_mismatch:{cost}!={rc}"
                    return True, "ok_route"
        return False, f"unknown_route:{route_name}"
    if assign is None:
        return False, "missing_assign"

    p_map = fw.prop_by_id()
    # Check domains for every assigned prop
    for pid, val in assign.items():
        if pid not in p_map:
            return False, f"unknown_prop:{pid}"
        p = p_map[pid]
        if p.kind == "fixed_fact" and val != p.value:
            return False, f"mutated_fixed:{pid}:{val}!={p.value}"
        if p.kind == "mutable_state" and p.domain and val not in p.domain:
            return False, f"out_of_domain:{pid}:{val}"
        if p.kind == "unknown_obs":
            return False, f"controlled_unknown_obs:{pid}"

    def val_of(pid: str, comp_assign: dict[str, int]) -> int:
        p = p_map[pid]
        if p.kind == "fixed_fact":
            assert p.value is not None
            return p.value
        return comp_assign[pid]

    # Enumerate unknown completions to verify robustness if any `unknown_obs` exists
    unk_props = [p for p in fw.props if p.kind == "unknown_obs"]
    completions = (
        [dict(zip([u.prop_id for u in unk_props], combo)) for combo in itertools.product(*(u.domain for u in unk_props))]
        if unk_props else [{}]
    )

    for obj in fw.objectives:
        for uvals in completions:
            ca = {**assign, **uvals}
            if obj.law_id == "law.weighted_balance.v1":
                for se in obj.scope_entities:
                    piv_ents = [e.dst for e in fw.edges if e.src == se and e.rel_tag == "has_origin"]
                    assert len(piv_ents) == 1
                    piv_p = [p for p in fw.props if p.entity_id == piv_ents[0] and p.unit == "m"][0]
                    pv = val_of(piv_p.prop_id, ca)
                    mems = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "member_of"]
                    mom = 0
                    for me in mems:
                        fp = [p for p in fw.props if p.entity_id == me and p.unit == "N"][0]
                        xp = [p for p in fw.props if p.entity_id == me and p.unit == "m"][0]
                        mom += val_of(fp.prop_id, ca) * (val_of(xp.prop_id, ca) - pv)
                    if mom != 0:
                        return False, f"unbalanced:{se}:{mom}"
                if "law.symmetric_clearance.v1" in obj.extra_law_ids:
                    for p in fw.props:
                        if p.unit == "m_bound":
                            xp = [q for q in fw.props if q.entity_id == p.entity_id and q.unit == "m"][0]
                            assert p.value is not None
                            if abs(val_of(xp.prop_id, ca)) > p.value:
                                return False, f"clearance:{xp.prop_id}"
                if "law.origin_distinct.v1" in obj.extra_law_ids:
                    for e in fw.edges:
                        if e.rel_tag == "exclusive_with":
                            pa = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.src and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0]
                            pb = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.dst and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0]
                            if val_of(pa.prop_id, ca) == val_of(pb.prop_id, ca):
                                return False, "origin_not_distinct"
                if "law.origin_equal.v1" in obj.extra_law_ids:
                    for e in fw.edges:
                        if e.rel_tag == "coupled_with":
                            pa = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.src and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0]
                            pb = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.dst and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0]
                            if val_of(pa.prop_id, ca) != val_of(pb.prop_id, ca):
                                return False, "origin_not_equal"
            elif obj.law_id == "law.linear_budget.v1":
                for se in obj.scope_entities:
                    cap_p = [p for p in fw.props if p.entity_id == se and p.unit == "cap"][0]
                    assert cap_p.value is not None
                    mems = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "member_of"]
                    tot = 0
                    for me in mems:
                        wp = [p for p in fw.props if p.entity_id == me and p.unit == "rate"][0]
                        ap = [p for p in fw.props if p.entity_id == me and p.unit == "qty"][0]
                        assert wp.value is not None
                        tot += wp.value * val_of(ap.prop_id, ca)
                    if tot > cap_p.value:
                        return False, f"budget:{tot}>{cap_p.value}"
            elif obj.law_id == "law.linear_conservation.v1":
                for se in obj.scope_entities:
                    ins = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "flows_into"]
                    outs = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "flows_out_of"]
                    s_in = sum(val_of([p for p in fw.props if p.entity_id == x and p.unit == "A"][0].prop_id, ca) for x in ins)
                    s_out = sum(val_of([p for p in fw.props if p.entity_id == x and p.unit == "A"][0].prop_id, ca) for x in outs)
                    if s_in != s_out:
                        return False, f"kcl:{s_in}!={s_out}"
                if "law.ohm_bilinear.v1" in obj.extra_law_ids:
                    for e in fw.entities:
                        vs = [p for p in fw.props if p.entity_id == e.entity_id and p.unit == "V"]
                        cs = [p for p in fw.props if p.entity_id == e.entity_id and p.unit == "A"]
                        rs = [p for p in fw.props if p.entity_id == e.entity_id and p.unit == "ohm"]
                        if vs and cs and rs:
                            if val_of(vs[0].prop_id, ca) != val_of(cs[0].prop_id, ca) * val_of(rs[0].prop_id, ca):
                                return False, f"ohm:{e.entity_id}"
                if "law.kvl_sum.v1" in obj.extra_law_ids:
                    for lp in fw.entities:
                        srcs = [p for p in fw.props if p.entity_id == lp.entity_id and p.unit == "V_src"]
                        if srcs:
                            mems = [ed.src for ed in fw.edges if ed.dst == lp.entity_id and ed.rel_tag == "in_loop"]
                            vsum = sum(val_of([p for p in fw.props if p.entity_id == m and p.unit == "V"][0].prop_id, ca) for m in mems)
                            if vsum != val_of(srcs[0].prop_id, ca):
                                return False, f"kvl:{vsum}!={val_of(srcs[0].prop_id, ca)}"
            elif obj.law_id == "law.ohm_bilinear.v1":
                for se in obj.scope_entities:
                    vp = [p for p in fw.props if p.entity_id == se and p.unit == "V"][0]
                    ip = [p for p in fw.props if p.entity_id == se and p.unit == "A"][0]
                    rp = [p for p in fw.props if p.entity_id == se and p.unit == "ohm"][0]
                    if val_of(vp.prop_id, ca) != val_of(ip.prop_id, ca) * val_of(rp.prop_id, ca):
                        return False, f"ohm:{se}"

    # Verify move cost matches ONLY when an objective requests minimizing moves!
    if cost is not None:
        has_min = any(o.minimize_moves for o in fw.objectives)
        if has_min:
            muts = [p for p in fw.props if p.kind == "mutable_state"]
            for p in muts:
                if p.prop_id not in assign:
                    return False, f"missing_mutable:{p.prop_id}"
            moves = sum(1 for p in muts if assign[p.prop_id] != (p.initial if p.initial is not None else p.domain[0]))
            has_routes = any(o.routes for o in fw.objectives)
            expected = moves + (1 if has_routes else 0)
        else:
            expected = 0
        if expected != cost:
            return False, f"cost_mismatch:{cost}!={expected}"
    return True, "ok"


def oracle_solve_factworld_exact(fw: FactWorld) -> tuple[str, int | None, dict[str, int] | None]:
    """Brute-force independent ground-truth solver for small `FactWorld` instances."""
    muts = [p for p in fw.props if p.kind == "mutable_state"]
    best_c: int | None = None
    best_a: dict[str, int] | None = None
    has_routes = any(o.routes for o in fw.objectives)
    limit = min((o.limit for o in fw.objectives if o.limit is not None), default=10**9)

    for vals in itertools.product(*(p.domain for p in muts)):
        assign = {p.prop_id: v for p, v in zip(muts, vals)}
        moves = sum(1 for p, v in zip(muts, vals) if v != (p.initial if p.initial is not None else p.domain[0]))
        cost = moves + (1 if has_routes else 0)
        if cost > limit or (best_c is not None and cost >= best_c):
            continue
        ok, _ = verify_model_witness_raw(fw, assign, cost)
        if ok:
            best_c = cost
            best_a = assign

    for obj in fw.objectives:
        for rn, rc in obj.routes:
            if rc <= limit and (best_c is None or rc < best_c):
                best_c = rc
                best_a = {"__route__": rn}  # type: ignore[dict-item]
    if best_a is None:
        return "impossible", None, None
    return "solved", best_c, best_a


def verify_topology_witness(model: FormulatedModel, assign: dict[str, int] | None, cost: int | None) -> tuple[bool, str]:
    """Independently re-evaluate topology model constraints & cost without propagator code."""
    if assign is None or cost is None:
        return False, "missing"
    for v, vs in model.variables.items():
        if v not in assign:
            return False, f"unassigned:{v}"
        if assign[v] not in vs.domain:
            return False, f"dom:{v}"
    for c in model.constraints:
        op = c.op
        if op == "eq_linear_sum":
            if sum(w * assign[v] for w, v in c.args[0]) != c.args[1]:
                return False, f"fail:{c.cid}"
        elif op == "le_linear_sum":
            if sum(w * assign[v] for w, v in c.args[0]) > c.args[1]:
                return False, f"fail:{c.cid}"
        elif op == "neq_var":
            if assign[c.args[0]] == assign[c.args[1]]:
                return False, f"fail:{c.cid}"
        elif op == "eq_var":
            if assign[c.args[0]] != assign[c.args[1]]:
                return False, f"fail:{c.cid}"
        elif op == "abs_le":
            v, ctr, r = c.args
            if abs(assign[v] - ctr) > r:
                return False, f"fail:{c.cid}"
        elif op == "bilinear_eq":
            if assign[c.args[0]] != assign[c.args[1]] * assign[c.args[2]]:
                return False, f"fail:{c.cid}"
        elif op == "kcl_balance":
            ins, outs = c.args
            if sum(assign[v] for v in ins) != sum(assign[v] for v in outs):
                return False, f"fail:{c.cid}"
        elif op == "eq_sum_moment":
            terms, vp = c.args
            p = assign[vp]
            if sum((assign[f] if isinstance(f, str) else f) * (assign[vx] - p) for f, vx in terms) != 0:
                return False, f"fail:{c.cid}"
        elif op == "eq_sum_weighted":
            terms, vp = c.args
            p = assign[vp]
            if sum((assign[f] if isinstance(f, str) else f) * assign[vx] for f, vx in terms) != p * sum((assign[f] if isinstance(f, str) else f) for f, _ in terms):
                return False, f"fail:{c.cid}"
        elif op == "eq_add":
            if assign[c.args[0]] + assign[c.args[1]] != assign[c.args[2]]:
                return False, f"fail:{c.cid}"
        elif op == "sq_eq":
            if assign[c.args[0]] ** 2 != assign[c.args[1]]:
                return False, f"fail:{c.cid}"
        else:
            raise ValueError(f"oracle.verify_topology_witness unsupported op: {op}")
    actual_cost = sum(1 for v, iv in model.cost_vars.items() if assign[v] != iv)
    if actual_cost != cost:
        return False, f"cost:{actual_cost}!={cost}"
    return True, "ok"


def oracle_verify_transitions(fw: FactWorld, trace: list[str], goal_preds: tuple[tuple[str, str, Any], ...]) -> tuple[bool, int, str]:
    """Independently replay sequential action trace against raw `TransitionDef` semantics."""
    state = dict(fw.initial_state)
    t_map = {t.tid: t for t in fw.transitions}
    disabled: set[str] = set()
    tot = 0

    def _p_ok(sl: str, op: str, val: Any, d: dict[str, int]) -> bool:
        c = d.get(sl)
        if c is None:
            return False
        if op == "eq":
            return c == val
        if op == "neq":
            return c != val
        if op == "ge":
            return c >= val
        if op == "le":
            return c <= val
        if op == "lt":
            return c < val
        if op == "in":
            return c in val
        raise ValueError(f"Unsupported predicate op: {op}")

    for step, tid in enumerate(trace):
        if tid not in t_map:
            return False, tot, f"unknown_tid:{tid}"
        if tid in disabled:
            return False, tot, f"disabled:{tid}"
        t = t_map[tid]
        if t.opaque:
            return False, tot, f"opaque:{tid}"
        if t.available_steps is not None and not (t.available_steps[0] <= step <= t.available_steps[1]):
            return False, tot, f"expired:{tid}"
        for sl, op, val in t.preconditions:
            if not _p_ok(sl, op, val, state):
                return False, tot, f"pre:{tid}:{sl}"
        for sl, kind, arg in t.effects:
            if kind == "set":
                state[sl] = int(arg)
            elif kind == "add":
                state[sl] = state.get(sl, 0) + int(arg)
            elif kind == "sub":
                state[sl] = state.get(sl, 0) - int(arg)
            elif kind == "mul":
                state[sl] = state.get(sl, 0) * int(arg)
            elif kind == "toggle":
                state[sl] = 0 if state.get(sl, 0) else 1
        if t.resource_slot is not None:
            if not any(sl == t.resource_slot for sl, _, _ in t.effects):
                state[t.resource_slot] = state.get(t.resource_slot, 0) + t.resource_delta
            if state[t.resource_slot] < 0:
                return False, tot, f"neg_res:{t.resource_slot}"
        for sl, op, val in fw.safety_invariants:
            if not _p_ok(sl, op, val, state):
                return False, tot, f"safety:{sl}"
        disabled.update(t.disables)
        tot += t.cost
    for sl, op, val in goal_preds:
        if not _p_ok(sl, op, val, state):
            return False, tot, f"goal:{sl}"
    return True, tot, "ok"
