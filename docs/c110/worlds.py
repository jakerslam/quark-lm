"""Cycle 110 — FactWorld Generators, Adversarial Panels, Larger Topologies (`N=8..32`),
Lowering Negative Controls, Hybrid Transport+Balance World & Held-Out DC Circuits Domain.

Strictly separates raw `FactWorld` data from independent oracle / ground-truth labels!
"""
from __future__ import annotations

import hashlib
import random
from typing import Any

from ir import (
    FactEdge,
    FactEntity,
    FactProp,
    FactWorld,
    FormulatedModel,
    IRConstraint,
    ObjectiveSpec,
    TransitionDef,
    VarSpec,
    compute_structural_features,
    inject_distractors,
    relabel_world,
)

TRACKS = ((-2, -1, 0), (1, 2), (-2, 0, 2), (-1, 0, 1))


# ---------------------------------------------------------------------------
# 1. Mechanics & Cross-Domain Raw FactWorlds (NO Constraint ASTs!)
# ---------------------------------------------------------------------------

def make_mechanics_factworld(stratum: str, seed: int, *, distractors: int = 0, relabel: bool = False) -> FactWorld:
    rng = random.Random(seed)
    ents: list[FactEntity] = []
    props: list[FactProp] = []
    edges: list[FactEdge] = []
    routes: tuple[tuple[str, int], ...] = ()
    extra_laws: list[str] = ["law.symmetric_clearance.v1"]

    if stratum == "indep_2":
        asems = ("main", "aux")
        parts = [(f"p{i}", (asems[i % 2],), rng.randrange(1, 5), TRACKS[i % 4]) for i in range(4)]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(3, 7)
        piv_rel = None
    elif stratum == "indep_3":
        asems = ("alpha", "beta", "gamma")
        parts = [(f"p{i}", (asems[i // 2],), rng.randrange(1, 5), TRACKS[i % 4]) for i in range(6)]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(4, 8)
        piv_rel = None
    elif stratum == "shared_comp":
        asems = ("main", "aux")
        parts = [
            ("shared0", ("main", "aux"), rng.randrange(1, 4), (-2, -1, 0, 1, 2)),
            ("m1", ("main",), rng.randrange(1, 5), TRACKS[rng.randrange(4)]),
            ("a1", ("aux",), rng.randrange(1, 5), TRACKS[rng.randrange(4)]),
            ("m2", ("main",), rng.randrange(1, 5), (-1, 0, 1)),
        ]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(3, 7)
        piv_rel = None
    elif stratum == "shared_res":
        asems = ("main", "aux")
        parts = [(f"p{i}", (asems[i % 2],), rng.randrange(1, 5), TRACKS[i % 4]) for i in range(4)]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(3, 7)
        piv_rel = "exclusive_with"
        extra_laws.append("law.origin_distinct.v1")
    elif stratum == "coupled_eq":
        asems = ("main", "aux")
        parts = [
            ("bridge", ("main", "aux"), rng.randrange(1, 5), (-2, -1, 0, 1, 2)),
            ("m1", ("main",), rng.randrange(1, 5), (1, 2)),
            ("m2", ("main",), rng.randrange(1, 5), (-2, -1)),
            ("a1", ("aux",), rng.randrange(1, 5), (-2, 0, 2)),
            ("a2", ("aux",), rng.randrange(1, 5), (1, 2)),
        ]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(3, 7)
        piv_rel = "coupled_with"
        extra_laws.append("law.origin_equal.v1")
    elif stratum == "alternatives":
        asems = ("main", "aux")
        parts = [
            ("bridge", ("main", "aux"), rng.randrange(1, 4), (-2, -1, 0, 1)),
            ("m1", ("main",), rng.randrange(1, 5), TRACKS[rng.randrange(4)]),
            ("a1", ("aux",), rng.randrange(1, 5), TRACKS[rng.randrange(4)]),
        ]
        clearance = rng.randrange(2, 4) - 1
        limit = rng.randrange(3, 6)
        piv_rel = None
        routes = (("bypass", rng.choice((2, 3, 4))), ("detour", rng.choice((3, 4, 5))))
    elif stratum == "unknown_force":
        asems = ("main",)
        parts = [
            ("u0", ("main",), None, (0, 1)),
            ("b", ("main",), 2, (1,)),
            ("c", ("main",), 2, (-1,)),
        ]
        clearance = 2
        limit = 2
        piv_rel = None
    else:
        raise ValueError(stratum)

    for a in asems:
        ents.append(FactEntity(f"asm_{a}", "assembly"))
        pe = f"piv_{a}"
        ents.append(FactEntity(pe, "fulcrum"))
        edges.append(FactEdge(f"asm_{a}", "has_origin", pe))
        p_dom = (0,) if stratum == "unknown_force" else (-1, 0, 1)
        props.append(FactProp(f"p:{a}", pe, "pivot_pos", "m", "mutable_state", domain=p_dom, initial=0))
    if piv_rel and len(asems) >= 2:
        edges.append(FactEdge(f"asm_{asems[0]}", piv_rel, f"asm_{asems[1]}"))

    for pid, mems, fval, pos_dom in parts:
        ents.append(FactEntity(f"c_{pid}", "body"))
        if fval is None:
            props.append(FactProp(f"f:{pid}", f"c_{pid}", "force_mag", "N", "unknown_obs", domain=(1, 2, 3, 4)))
        else:
            props.append(FactProp(f"f:{pid}", f"c_{pid}", "force_mag", "N", "fixed_fact", value=fval))
        props.append(FactProp(f"x:{pid}", f"c_{pid}", "coord_pos", "m", "mutable_state", domain=pos_dom, initial=pos_dom[0]))
        props.append(FactProp(f"cl:{pid}", f"c_{pid}", "clearance_lim", "m_bound", "fixed_fact", value=clearance))
        for a in mems:
            edges.append(FactEdge(f"c_{pid}", "member_of", f"asm_{a}"))

    obj = ObjectiveSpec(
        f"obj_{stratum}", "law.weighted_balance.v1", tuple(f"asm_{a}" for a in asems),
        minimize_moves=True, limit=limit, routes=routes, extra_law_ids=tuple(extra_laws),
    )
    fw = FactWorld(
        f"mech_{stratum}_{seed}", tuple(ents), tuple(props), tuple(edges), (obj,),
        meta={"domain": "mechanics", "stratum": stratum, "clearance_r": clearance, "has_unknown": stratum == "unknown_force"},
    )
    if distractors > 0:
        fw = inject_distractors(fw, distractors, seed + 1000)
    if relabel:
        fw, _ = relabel_world(fw, seed + 2000)
    return fw


def make_budget_factworld(domain_name: str, seed: int, n_items: int = 4, *, distractors: int = 0, relabel: bool = False) -> FactWorld:
    """Scheduling / resource allocation neutral `FactWorld` using `law.linear_budget.v1`."""
    rng = random.Random(seed)
    ents = [FactEntity("scope_b", "budget_group")]
    cap = rng.randrange(n_items * 2, n_items * 3 + 2)
    props = [FactProp("b_cap", "scope_b", "budget_cap", "cap", "fixed_fact", value=cap)]
    edges: list[FactEdge] = []
    for i in range(n_items):
        eid = f"job_{i}"
        ents.append(FactEntity(eid, "task"))
        w = rng.randrange(1, 4)
        dom = tuple(range(rng.randrange(1, 3), rng.randrange(3, 5)))
        props.append(FactProp(f"rate_{i}", eid, "weight_rate", "rate", "fixed_fact", value=w))
        props.append(FactProp(f"amt_{i}", eid, "amount_qty", "qty", "mutable_state", domain=dom, initial=dom[0]))
        edges.append(FactEdge(eid, "member_of", "scope_b"))
    obj = ObjectiveSpec(f"obj_{domain_name}", "law.linear_budget.v1", ("scope_b",), minimize_moves=True, limit=n_items)
    fw = FactWorld(f"{domain_name}_{seed}", tuple(ents), tuple(props), tuple(edges), (obj,), meta={"domain": domain_name})
    if distractors > 0:
        fw = inject_distractors(fw, distractors, seed + 3000)
    if relabel:
        fw, _ = relabel_world(fw, seed + 4000)
    return fw


# ---------------------------------------------------------------------------
# 2. Adversarial Role-Binding Suite (10 challenge classes!)
# ---------------------------------------------------------------------------

def make_binding_challenges(seed: int) -> list[tuple[str, FactWorld, str]]:
    """Returns `(challenge_kind, FactWorld, expected_status)` across 10 adversarial classes."""
    rng = random.Random(seed)
    out: list[tuple[str, FactWorld, str]] = []

    # 1. Standard
    out.append(("standard", make_mechanics_factworld("indep_2", seed), "unique"))
    # 2. Renamed symbols + reordered records (opaque bijection!)
    out.append(("renamed_reordered", make_mechanics_factworld("indep_2", seed, relabel=True), "unique"))
    # 3. Unfamiliar component count (N=2..12 in one assembly)
    n_u = rng.randrange(2, 13)
    ents = [FactEntity("asm0", "container"), FactEntity("org0", "origin")]
    props = [FactProp("pv0", "org0", "z_origin", "m", "mutable_state", domain=(-1, 0, 1), initial=0)]
    edges = [FactEdge("asm0", "has_origin", "org0")]
    for i in range(n_u):
        ents.append(FactEntity(f"u_{i}", "part"))
        props.append(FactProp(f"wf_{i}", f"u_{i}", "z_w", "N", "fixed_fact", value=rng.randrange(1, 5)))
        props.append(FactProp(f"px_{i}", f"u_{i}", "z_x", "m", "mutable_state", domain=(-1, 0, 1), initial=0))
        edges.append(FactEdge(f"u_{i}", "member_of", "asm0"))
    out.append(("unfamiliar_count", FactWorld(f"bind_n{n_u}", tuple(ents), tuple(props), tuple(edges), (ObjectiveSpec("o", "law.weighted_balance.v1", ("asm0",)),)), "unique"))
    # 4. Distractor properties on live entities
    out.append(("distractors", make_mechanics_factworld("indep_2", seed, distractors=15), "unique"))
    # 5. Reordered raw records
    fw_r = make_mechanics_factworld("shared_comp", seed)
    le, lp, led = list(fw_r.entities), list(fw_r.props), list(fw_r.edges)
    rng.shuffle(le); rng.shuffle(lp); rng.shuffle(led)
    out.append(("reordered", FactWorld("bind_reord", tuple(le), tuple(lp), tuple(led), fw_r.objectives), "unique"))
    # 6. Unit mismatch (weight property has unit "kg" instead of "N")
    fw_u = make_mechanics_factworld("unknown_force", seed)
    bad_p = tuple(
        FactProp(p.prop_id, p.entity_id, p.schema_tag, "kg" if p.unit == "N" else p.unit, p.kind, p.value, p.domain, p.initial)
        for p in fw_u.props
    )
    out.append(("unit_mismatch", FactWorld("bind_unit_err", fw_u.entities, bad_p, fw_u.edges, fw_u.objectives), "unit_mismatch"))
    # 7. Reversed edge direction (`asm -> component` instead of `component -> asm`)
    fw_d = make_mechanics_factworld("unknown_force", seed)
    bad_ed = tuple(FactEdge(e.dst, e.rel_tag, e.src) if e.rel_tag == "member_of" else e for e in fw_d.edges)
    out.append(("direction_mismatch", FactWorld("bind_dir_err", fw_d.entities, fw_d.props, bad_ed, fw_d.objectives), "direction_mismatch"))
    # 8. Missing required origin role
    fw_m = make_mechanics_factworld("unknown_force", seed)
    miss_p = tuple(p for p in fw_m.props if p.prop_id != "p:main")
    out.append(("missing_role", FactWorld("bind_miss", fw_m.entities, miss_p, fw_m.edges, fw_m.objectives), "missing_role"))
    # 9. Ambiguous dual candidate (two distinct `"N"` force properties on the same member!)
    fw_a = make_mechanics_factworld("unknown_force", seed)
    dup_p = fw_a.props + (FactProp("f:dup_decoy", "c_b", "force_alt", "N", "fixed_fact", value=3),)
    out.append(("ambiguous", FactWorld("bind_amb", fw_a.entities, dup_p, fw_a.edges, fw_a.objectives), "ambiguous"))
    # 10. Wrong variable kind (`unknown_obs` erroneously tagged on `"origin"` role which forbids `unknown_obs`!)
    fw_k = make_mechanics_factworld("unknown_force", seed)
    bad_k = tuple(
        FactProp(p.prop_id, p.entity_id, p.schema_tag, p.unit, "unknown_obs" if p.prop_id == "p:main" else p.kind, None if p.prop_id == "p:main" else p.value, (-1, 0, 1) if p.prop_id == "p:main" else p.domain, None if p.prop_id == "p:main" else p.initial)
        for p in fw_k.props
    )
    out.append(("kind_mismatch", FactWorld("bind_kind_err", fw_k.entities, bad_k, fw_k.edges, fw_k.objectives), "kind_mismatch"))
    return out


# ---------------------------------------------------------------------------
# 3. Transition Lowering Suite (2 safe + 9 unsafe negative controls + 1 opaque + 1 hybrid!)
# ---------------------------------------------------------------------------

def make_lowering_suite() -> list[tuple[str, FactWorld, str]]:
    """Returns `(case_id, FactWorld, expected_lowering_status)` — ZERO hidden flags!"""
    cases: list[tuple[str, FactWorld, str]] = []

    # Safe small: independent commuting reversible `set` moves (exhaustive check runs!)
    s_ts = (
        TransitionDef("set_x_0", (), ("x",), (), (("x", "set", 0),), cost=1),
        TransitionDef("set_x_1", (), ("x",), (), (("x", "set", 1),), cost=1),
        TransitionDef("set_y_0", (), ("y",), (), (("y", "set", 0),), cost=1),
        TransitionDef("set_y_1", (), ("y",), (), (("y", "set", 1),), cost=1),
    )
    s_ps = (
        FactProp("x", "ex", "x", "m", "mutable_state", domain=(0, 1), initial=0),
        FactProp("y", "ey", "y", "m", "mutable_state", domain=(0, 1), initial=0),
    )
    cases.append(("safe_small_commuting", FactWorld("low_safe_s", (FactEntity("ex", "b"), FactEntity("ey", "b")), s_ps, (), (), s_ts, initial_state=(("x", 0), ("y", 0))), "verified_factored"))

    # Safe large (N=16 -> symbolic sufficient-condition certificate!)
    l_ps = tuple(FactProp(f"x{i}", f"e{i}", "x", "m", "mutable_state", domain=(0, 1, 2), initial=0) for i in range(16))
    l_es = tuple(FactEntity(f"e{i}", "b") for i in range(16))
    l_ts = tuple(TransitionDef(f"set_x{i}_{v}", (), (f"x{i}",), (), ((f"x{i}", "set", v),), cost=1) for i in range(16) for v in (0, 1, 2))
    l_init = tuple((f"x{i}", 0) for i in range(16))
    cases.append(("safe_large_16", FactWorld("low_safe_16", l_es, l_ps, (), (), l_ts, initial_state=l_init), "verified_factored"))

    # Negative Control 1: Noncommuting writes (add + mul on same slot!)
    nc_ts = (
        TransitionDef("inc_a", ("a",), ("a",), (), (("a", "add", 2),), cost=1),
        TransitionDef("dbl_a", ("a",), ("a",), (), (("a", "mul", 2),), cost=1),
    )
    cases.append(("neg_noncommuting_writes", FactWorld("neg_nc", (), (), (), (), nc_ts, initial_state=(("a", 1),)), "unsound_lowering"))

    # Negative Control 2: Destructive interference (A writes gate=0 which B requires ==1!)
    di_ts = (
        TransitionDef("open_valve", (), ("gate",), (), (("gate", "set", 0),), cost=1),
        TransitionDef("pressurize", ("gate",), ("p",), (("gate", "eq", 1),), (("p", "set", 1),), cost=1),
    )
    cases.append(("neg_destructive_interference", FactWorld("neg_di", (), (), (), (), di_ts, initial_state=(("gate", 1), ("p", 0))), "unsound_lowering"))

    # Negative Control 3: Resource consumption + replenishment (single source of truth: `resource_delta`!)
    rc_ts = (
        TransitionDef("spend_move", (), ("loc",), (), (("loc", "set", 1),), cost=1, resource_slot="fuel", resource_delta=-2),
        TransitionDef("refuel", (), ("fuel",), (), (), cost=1, resource_slot="fuel", resource_delta=2),
    )
    cases.append(("neg_resource_replenish", FactWorld("neg_rc", (), (), (), (), rc_ts, initial_state=(("loc", 0), ("fuel", 2))), "unsound_lowering"))

    # Negative Control 4: Temporary intermediate configuration required
    tmp_ts = (
        TransitionDef("unlock_tmp", (), ("latch",), (), (("latch", "set", 1),), cost=1),
        TransitionDef("swap_core", ("latch",), ("core",), (("latch", "eq", 1),), (("core", "set", 1),), cost=1),
        TransitionDef("relock", (), ("latch",), (), (("latch", "set", 0),), cost=1),
    )
    cases.append(("neg_temp_config", FactWorld("neg_tmp", (), (), (), (), tmp_ts, initial_state=(("latch", 0), ("core", 0))), "unsound_lowering"))

    # Negative Control 5: Irreversible one-way transition
    irr_ts = (
        TransitionDef("weld_shut", (), ("seam",), (), (("seam", "set", 1),), cost=1, reversible=False),
    )
    cases.append(("neg_irreversible", FactWorld("neg_irr", (), (), (), (), irr_ts, initial_state=(("seam", 0),)), "unsound_lowering"))

    # Negative Control 6: Intermediate safety invariant hazard
    saf_ts = (
        TransitionDef("drop_a", (), ("load",), (), (("load", "add", 1),), cost=1),
        TransitionDef("raise_b", (), ("load",), (), (("load", "sub", 1),), cost=1),
    )
    cases.append(("neg_safety_invariant", FactWorld("neg_saf", (), (), (), (), saf_ts, safety_invariants=(("load", "le", 0),), initial_state=(("load", 0),)), "unsound_lowering"))

    # Negative Control 7: Time-expiring action availability
    tm_ts = (
        TransitionDef("flash_window", (), ("slot",), (), (("slot", "set", 1),), cost=1, available_steps=(0, 1)),
        TransitionDef("reset_slot", (), ("slot",), (), (("slot", "set", 0),), cost=1),
    )
    cases.append(("neg_time_expiring", FactWorld("neg_tm", (), (), (), (), tm_ts, initial_state=(("slot", 0),)), "unsound_lowering"))

    # Negative Control 8: State-dependent transition cost
    sd_ts = (
        TransitionDef("move_heavy", ("mode",), ("x",), (), (("x", "set", 1),), cost=3, cost_depends_on=("mode",)),
        TransitionDef("set_light", (), ("mode",), (), (("mode", "set", 1),), cost=1),
    )
    cases.append(("neg_state_dep_cost", FactWorld("neg_sd", (), (), (), (), sd_ts, initial_state=(("mode", 0), ("x", 0))), "unsound_lowering"))

    # Negative Control 9: Route preparation affecting another route
    rp_ts = (
        TransitionDef("prep_r1", (), ("bridge_open",), (), (("bridge_open", "set", 1),), cost=1, prep_for="r1", disables=("r2",)),
        TransitionDef("go_r1", ("bridge_open",), ("done",), (("bridge_open", "eq", 1),), (("done", "set", 1),), cost=1),
    )
    cases.append(("neg_route_prep_interference", FactWorld("neg_rp", (), (), (), (), rp_ts, initial_state=(("bridge_open", 0), ("done", 0))), "unsound_lowering"))

    # Insufficient evidence: opaque transition effect!
    op_ts = (
        TransitionDef("black_box", ("x",), ("x",), (), (("x", "opaque", None),), cost=1, opaque=True),
    )
    cases.append(("insufficient_opaque", FactWorld("neg_op", (), (), (), (), op_ts, initial_state=(("x", 0),)), "insufficient_evidence"))

    # Hybrid world: clean factored config (`cfg_y` constrained to valid configuration) + sequential transport/prep/replenish!
    hy_ps = (
        FactProp("cfg_x", "ec", "x", "m", "mutable_state", domain=(-1, 0, 1), initial=1),
        FactProp("cfg_y", "ec2", "y", "m", "mutable_state", domain=(-1, 0, 1), initial=1),
    )
    hy_ts = (
        TransitionDef("set_cfg_x_-1", (), ("cfg_x",), (), (("cfg_x", "set", -1),), cost=1),
        TransitionDef("set_cfg_x_0", (), ("cfg_x",), (), (("cfg_x", "set", 0),), cost=1),
        TransitionDef("set_cfg_x_1", (), ("cfg_x",), (), (("cfg_x", "set", 1),), cost=1),
        TransitionDef("set_cfg_y_-1", (), ("cfg_y",), (), (("cfg_y", "set", -1),), cost=1),
        TransitionDef("set_cfg_y_0", (), ("cfg_y",), (), (("cfg_y", "set", 0),), cost=1),
        TransitionDef("set_cfg_y_1", (), ("cfg_y",), (), (("cfg_y", "set", 1),), cost=1),
        TransitionDef("refuel_cart", (), ("fuel",), (), (), cost=1, resource_slot="fuel", resource_delta=2),
        TransitionDef("prep_ramp", ("cfg_x",), ("ramp",), (("cfg_x", "eq", -1),), (("ramp", "set", 1),), cost=1, prep_for="deliver"),
        TransitionDef("deliver_eq", ("ramp", "fuel"), ("delivered",), (("ramp", "eq", 1), ("fuel", "ge", 2)), (("delivered", "set", 1),), cost=1, resource_slot="fuel", resource_delta=-2),
    )
    hy_fw = FactWorld(
        "hybrid_balance_transport",
        (FactEntity("ec", "b"), FactEntity("ec2", "b")),
        hy_ps, (), (), hy_ts,
        initial_state=(("cfg_x", 1), ("cfg_y", 1), ("fuel", 0), ("ramp", 0), ("delivered", 0)),
        meta={"goal_preds": (("delivered", "eq", 1),)},
    )
    cases.append(("hybrid_config_plus_transport", hy_fw, "hybrid_split"))
    return cases


# ---------------------------------------------------------------------------
# 4. Larger-Scale Structural Topology Suite (`N ∈ {8, 12, 16, 24, 32}`)
# ---------------------------------------------------------------------------

def make_topology_model(topology: str, n_vars: int, seed: int, *, dom_size: int = 3) -> FormulatedModel:
    """Build structurally diverse `FormulatedModel`s for `N=8,12,16,24,32` benchmarks & selection."""
    rng = random.Random(seed)
    dom = tuple(range(dom_size))
    vspecs: dict[str, VarSpec] = {}
    cost_vars: dict[str, int] = {}
    for i in range(n_vars):
        vid = f"v{i}"
        init_v = rng.choice(dom)
        vspecs[vid] = VarSpec(vid, frozenset(dom), "decision_var", "1", init_v, vid, "topology_gen")
        cost_vars[vid] = init_v
    cons: list[IRConstraint] = []

    if topology == "independent":
        # Pairs (v_{2k}, v_{2k+1}) completely decoupled: v0 + v1 == target
        for k in range(0, n_vars - 1, 2):
            rhs = rng.randrange(1, 2 * (dom_size - 1))
            cons.append(IRConstraint(f"ind_{k}", "eq_linear_sum", (((1, f"v{k}"), (1, f"v{k+1}")), rhs), frozenset({f"v{k}", f"v{k+1}"}), "law.linear_budget.v1"))
    elif topology == "chain":
        # Pure path/chain: v_i + v_{i+1} == target (exact DP optimal O(N*|D|^2) even at N=32!)
        # Construct guaranteed-feasible solution first so instances are richly non-trivial
        sol = [rng.choice(dom) for _ in range(n_vars)]
        for i in range(n_vars - 1):
            rhs = sol[i] + sol[i + 1]
            cons.append(IRConstraint(f"ch_{i}", "eq_linear_sum", (((1, f"v{i}"), (1, f"v{i+1}")), rhs), frozenset({f"v{i}", f"v{i+1}"}), "law.linear_budget.v1"))
    elif topology == "tree":
        sol = [rng.choice(dom) for _ in range(n_vars)]
        for i in range(1, n_vars):
            par = (i - 1) // 2
            rhs = sol[par] + sol[i]
            cons.append(IRConstraint(f"tr_{i}", "eq_linear_sum", (((1, f"v{par}"), (1, f"v{i}")), rhs), frozenset({f"v{par}", f"v{i}"}), "law.linear_budget.v1"))
    elif topology == "bounded_tw_ladder":
        # 2-row ladder graph: treewidth == 2 (prime target for min-fill variable elimination!)
        sol = [rng.choice(dom) for _ in range(n_vars)]
        half = n_vars // 2
        for i in range(half):
            if i + 1 < half:
                cons.append(IRConstraint(f"lr_{i}", "eq_linear_sum", (((1, f"v{i}"), (1, f"v{i+1}")), sol[i] + sol[i + 1]), frozenset({f"v{i}", f"v{i+1}"}), "law.linear_budget.v1"))
                cons.append(IRConstraint(f"lb_{i}", "eq_linear_sum", (((1, f"v{half+i}"), (1, f"v{half+i+1}")), sol[half + i] + sol[half + i + 1]), frozenset({f"v{half+i}", f"v{half+i+1}"}), "law.linear_budget.v1"))
            cons.append(IRConstraint(f"lg_{i}", "neq_var", (f"v{i}", f"v{half+i}"), frozenset({f"v{i}", f"v{half+i}"}), "law.origin_distinct.v1")) if sol[i] != sol[half + i] else cons.append(
                IRConstraint(f"lg_{i}", "eq_linear_sum", (((1, f"v{i}"), (1, f"v{half+i}")), sol[i] + sol[half + i]), frozenset({f"v{i}", f"v{half+i}"}), "law.linear_budget.v1")
            )
    elif topology == "sparse_cycle":
        sol = [rng.choice(dom) for _ in range(n_vars)]
        for i in range(n_vars):
            j = (i + 1) % n_vars
            cons.append(IRConstraint(f"sc_{i}", "eq_linear_sum", (((1, f"v{i}"), (1, f"v{j}")), sol[i] + sol[j]), frozenset({f"v{i}", f"v{j}"}), "law.linear_budget.v1"))
    elif topology == "dense_coupled":
        # Overlapping 4-var linear sums across sliding windows (high treewidth -> HiGHS shines!)
        sol = [rng.choice(dom) for _ in range(n_vars)]
        step = 1 if n_vars <= 12 else 2
        for i in range(0, n_vars - 3, step):
            vs = [f"v{i}", f"v{i+1}", f"v{i+2}", f"v{i+3}"]
            rhs = sum(sol[i + k] for k in range(4))
            cons.append(IRConstraint(f"dn_{i}", "eq_linear_sum", (tuple((1, v) for v in vs), rhs), frozenset(vs), "law.linear_budget.v1"))
        # Add wrap-around coupling
        vs = [f"v0", f"v{n_vars//2}", f"v{n_vars-1}"]
        rhs = sol[0] + sol[n_vars // 2] + sol[n_vars - 1]
        cons.append(IRConstraint("dn_wrap", "eq_linear_sum", (tuple((1, v) for v in vs), rhs), frozenset(vs), "law.linear_budget.v1"))
    elif topology == "bilinear_nonlin":
        # Variable pairs (I_k, R_k) with fixed V_k = I_k * R_k (MILP ineligible!)
        for k in range(0, n_vars - 1, 2):
            i_v = rng.randrange(1, 4)
            r_v = rng.randrange(1, 4)
            prod = i_v * r_v
            vv = f"V_const_{k}"
            vspecs[f"v{k}"] = VarSpec(f"v{k}", frozenset({1, 2, 3, 4}), "decision_var", "A", rng.randrange(1, 5), f"v{k}")
            vspecs[f"v{k+1}"] = VarSpec(f"v{k+1}", frozenset({1, 2, 3, 4}), "decision_var", "ohm", rng.randrange(1, 5), f"v{k+1}")
            vspecs[vv] = VarSpec(vv, frozenset({prod}), "fixed_fact", "V", prod, vv)
            cons.append(IRConstraint(f"bl_{k}", "bilinear_eq", (vv, f"v{k}", f"v{k+1}"), frozenset({vv, f"v{k}", f"v{k+1}"}), "law.ohm_bilinear.v1"))
    else:
        raise ValueError(topology)

    m = FormulatedModel(f"topo_{topology}_n{n_vars}_{seed}", vspecs, tuple(cons), cost_vars, objective_kind="min_moves")
    m.structural_features = compute_structural_features(m)
    return m


# ---------------------------------------------------------------------------
# 5. Held-Out New Synthetic Domain: DC Electrical Circuits (`circuits`)
# ---------------------------------------------------------------------------

def make_circuit_factworld(variant: str, seed: int, *, relabel: bool = False, distractors: int = 8) -> FactWorld:
    """Build raw DC electrical circuit `FactWorld` (ZERO engine edits — data-only domain!).

    Variants:
      - `linear_kcl_kvl`: fixed resistors + variable branch currents & source voltage (HiGHS eligible!)
      - `bilinear_var_r`: variable resistor + variable current -> Ohm `V = I*R` (MILP ineligible -> CSP!)
      - `unknown_fault`: unobserved fault branch current (`unknown_obs` epistemic check!)
    """
    rng = random.Random(seed)
    ents: list[FactEntity] = []
    props: list[FactProp] = []
    edges: list[FactEdge] = []
    objs: list[ObjectiveSpec] = []

    if variant == "linear_kcl_kvl":
        # Node `n1`: branch `b_in` flows into `n1`, branches `b_o1`, `b_o2` flow out!
        # Fixed resistors R1=2, R2=1, Loop KVL: V1 + V2 == V_src
        ents.extend([FactEntity("n1", "junction"), FactEntity("loop1", "loop")])
        ents.extend([FactEntity("b_in", "branch"), FactEntity("b_o1", "branch"), FactEntity("b_o2", "branch")])
        edges.extend([
            FactEdge("b_in", "flows_into", "n1"),
            FactEdge("b_o1", "flows_out_of", "n1"),
            FactEdge("b_o2", "flows_out_of", "n1"),
            FactEdge("b_o1", "in_loop", "loop1"),
            FactEdge("b_o2", "in_loop", "loop1"),
        ])
        r1 = rng.choice((1, 2))
        r2 = rng.choice((1, 2))
        i1 = rng.choice((1, 2, 3))
        i2 = rng.choice((1, 2, 3))
        vsrc = i1 * r1 + i2 * r2
        props.extend([
            FactProp("I_in", "b_in", "curr", "A", "mutable_state", domain=(1, 2, 3, 4, 5, 6), initial=1),
            FactProp("I_1", "b_o1", "curr", "A", "mutable_state", domain=(1, 2, 3, 4), initial=1),
            FactProp("I_2", "b_o2", "curr", "A", "mutable_state", domain=(1, 2, 3, 4), initial=1),
            FactProp("V_1", "b_o1", "vdrop", "V", "mutable_state", domain=tuple(range(1, 9)), initial=1),
            FactProp("V_2", "b_o2", "vdrop", "V", "mutable_state", domain=tuple(range(1, 9)), initial=1),
            FactProp("R_1", "b_o1", "res", "ohm", "fixed_fact", value=r1),
            FactProp("R_2", "b_o2", "res", "ohm", "fixed_fact", value=r2),
            FactProp("V_src", "loop1", "vsrc", "V_src", "fixed_fact", value=vsrc),
        ])
        objs.append(ObjectiveSpec("obj_kcl", "law.linear_conservation.v1", ("n1",), minimize_moves=True, extra_law_ids=("law.ohm_bilinear.v1", "law.kvl_sum.v1")))
    elif variant == "bilinear_var_r":
        # Single branch with tunable current I and tunable resistor R producing required V_drop
        i_sol = rng.choice((2, 3))
        r_sol = rng.choice((2, 3, 4))
        v_tgt = i_sol * r_sol
        ents.append(FactEntity("br0", "branch"))
        props.extend([
            FactProp("V_0", "br0", "vdrop", "V", "fixed_fact", value=v_tgt),
            FactProp("I_0", "br0", "curr", "A", "mutable_state", domain=(1, 2, 3, 4), initial=1),
            FactProp("R_0", "br0", "res", "ohm", "mutable_state", domain=(1, 2, 3, 4), initial=1),
        ])
        objs.append(ObjectiveSpec("obj_ohm", "law.ohm_bilinear.v1", ("br0",), minimize_moves=True))
    elif variant == "unknown_fault":
        # Node conservation with unobserved fault current `I_fault` (`unknown_obs`!)
        ents.extend([FactEntity("n_f", "junction"), FactEntity("b_sup", "branch"), FactEntity("b_flt", "branch"), FactEntity("b_out", "branch")])
        edges.extend([
            FactEdge("b_sup", "flows_into", "n_f"),
            FactEdge("b_flt", "flows_into", "n_f"),
            FactEdge("b_out", "flows_out_of", "n_f"),
        ])
        props.extend([
            FactProp("I_sup", "b_sup", "curr", "A", "mutable_state", domain=(1, 2, 3, 4), initial=1),
            FactProp("I_flt", "b_flt", "curr", "A", "unknown_obs", domain=(0, 1, 2)),
            FactProp("I_out", "b_out", "curr", "A", "fixed_fact", value=3),
        ])
        objs.append(ObjectiveSpec("obj_flt", "law.linear_conservation.v1", ("n_f",), minimize_moves=True))
    elif variant == "unknown_fault_robust":
        # Positive robust circuit case: isolated fault branch (`I_flt` unknown) decoupled from load branch by `sw=0` -> `V_flt = I_flt * sw = 0`!
        ents.append(FactEntity("br_iso", "branch"))
        props.extend([
            FactProp("V_iso", "br_iso", "vdrop", "V", "fixed_fact", value=0),
            FactProp("I_flt", "br_iso", "curr", "A", "unknown_obs", domain=(0, 1, 2, 3)),
            FactProp("R_sw", "br_iso", "res", "ohm", "mutable_state", domain=(0, 1, 2), initial=1),
        ])
        objs.append(ObjectiveSpec("obj_iso", "law.ohm_bilinear.v1", ("br_iso",), minimize_moves=True))
    else:
        raise ValueError(variant)

    fw = FactWorld(f"circuit_{variant}_{seed}", tuple(ents), tuple(props), tuple(edges), tuple(objs), meta={"domain": "circuits", "variant": variant})
    if distractors > 0:
        fw = inject_distractors(fw, distractors, seed + 5000)
    if relabel:
        fw, _ = relabel_world(fw, seed + 6000)
    return fw


def build_seeds(tag: str, n: int) -> list[int]:
    return [
        int.from_bytes(hashlib.sha256(f"{tag}:{i}".encode()).digest()[:8], "big") % (2**31 - 1)
        for i in range(n)
    ]


PILOT_SEEDS = list(range(6))
