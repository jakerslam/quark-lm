"""Cycle 110 — Neutral Fact Graph, Law/Transition Specs & Backend-Independent IR.

Zero domain-name assumptions in IR types or structural feature extraction.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field, replace
from typing import Any

import networkx as nx


# ---------------------------------------------------------------------------
# Neutral Structured Environment (`FactWorld`) — inputs allowed to Concept
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FactProp:
    prop_id: str
    entity_id: str
    schema_tag: str        # semantic property schema token (opaque under relabeling!)
    unit: str              # physical/abstract unit ("N", "m", "A", "V", "ohm", "W", "t", "1", ...)
    kind: str              # fixed_fact | mutable_state | unknown_obs | derived | exogenous | objective_param
    value: int | None = None
    domain: tuple[int, ...] = ()   # finite integer domain (domain[0] is initial if mutable_state)
    initial: int | None = None


@dataclass(frozen=True)
class FactEdge:
    src: str
    rel_tag: str           # directed semantic edge token (opaque under relabeling!)
    dst: str


@dataclass(frozen=True)
class FactEntity:
    entity_id: str
    type_tag: str          # opaque entity type token under relabeling


@dataclass(frozen=True)
class ObjectiveSpec:
    obj_id: str
    law_id: str            # target law schema to satisfy on `scope_entities`
    scope_entities: tuple[str, ...]
    minimize_moves: bool = True
    limit: int | None = None
    routes: tuple[tuple[str, int], ...] = ()
    # Optional extra laws (e.g. clearance + resource distinct + KVL) that apply globally or per entity
    extra_law_ids: tuple[str, ...] = ()
    # Optional relation-token binding table (maps abstract schema edge tags ONLY when relabeling symbols;
    # NEVER maps concrete entity or property IDs to law roles!)
    rel_vocab: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TransitionDef:
    """Explicit symbolic transition definition (NO hidden `is_factorable` label!)."""
    tid: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    # precondition: list of (slot, op, val) where op in ("eq", "neq", "ge", "le", "in")
    preconditions: tuple[tuple[str, str, Any], ...]
    # effect: list of (slot, kind, arg) where kind in ("set", "add", "sub", "mul", "toggle", "opaque")
    effects: tuple[tuple[str, str, Any], ...]
    cost: int = 1
    cost_depends_on: tuple[str, ...] = ()
    resource_slot: str | None = None
    resource_delta: int = 0
    reversible: bool | None = None       # inferred from transitions if None
    available_steps: tuple[int, int] | None = None  # (min_step, max_step) inclusive if time-bounded
    prep_for: str | None = None          # optional route ID this prepares
    disables: tuple[str, ...] = ()       # optional route/action IDs invalidated
    opaque: bool = False                 # True = unknown transition semantics -> insufficient_evidence!


@dataclass(frozen=True)
class FactWorld:
    """Raw neutral structured problem supplied to Concept (no Constraint AST!)."""
    world_id: str
    entities: tuple[FactEntity, ...]
    props: tuple[FactProp, ...]
    edges: tuple[FactEdge, ...]
    objectives: tuple[ObjectiveSpec, ...]
    transitions: tuple[TransitionDef, ...] = ()
    safety_invariants: tuple[tuple[str, str, Any], ...] = ()  # (slot, op, val) required at EVERY state
    initial_state: tuple[tuple[str, int], ...] = ()
    # Metadata ONLY for independent oracle / provenance reporting (NEVER read by Concept arms!)
    meta: dict[str, Any] = field(default_factory=dict)

    def prop_by_id(self) -> dict[str, FactProp]:
        return {p.prop_id: p for p in self.props}

    def entity_by_id(self) -> dict[str, FactEntity]:
        return {e.entity_id: e for e in self.entities}

    def content_hash(self) -> str:
        payload = json.dumps({
            "id": self.world_id,
            "e": [(e.entity_id, e.type_tag) for e in self.entities],
            "p": [(p.prop_id, p.entity_id, p.schema_tag, p.unit, p.kind, p.value, p.domain, p.initial) for p in self.props],
            "ed": [(e.src, e.rel_tag, e.dst) for e in self.edges],
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


def relabel_world(fw: FactWorld, seed: int) -> tuple[FactWorld, dict[str, str]]:
    """Apply a seeded opaque bijection to every entity, property, and property schema name.

    Preserves units, kinds, values, domains, and directed edge topology so any solver relying
    on string names (`force`, `pivot`, `position`, `main`) fails!
    """
    rng = random.Random(seed)
    ent_map = {e.entity_id: f"e_{rng.randrange(10**8):08x}_{i}" for i, e in enumerate(fw.entities)}
    prop_map = {p.prop_id: f"q_{rng.randrange(10**8):08x}_{i}" for i, p in enumerate(fw.props)}
    tag_set = sorted({p.schema_tag for p in fw.props} | {e.type_tag for e in fw.entities})
    tag_map = {t: f"t_{rng.randrange(10**8):08x}_{i}" for i, t in enumerate(tag_set)}

    new_entities = tuple(FactEntity(ent_map[e.entity_id], tag_map[e.type_tag]) for e in fw.entities)
    new_props = tuple(
        FactProp(
            prop_map[p.prop_id], ent_map[p.entity_id], tag_map[p.schema_tag],
            p.unit, p.kind, p.value, p.domain, p.initial,
        )
        for p in fw.props
    )
    new_edges = tuple(FactEdge(ent_map[e.src], e.rel_tag, ent_map[e.dst]) for e in fw.edges)
    new_objs = tuple(
        replace(o, scope_entities=tuple(ent_map[x] for x in o.scope_entities))
        for o in fw.objectives
    )
    # Shuffle order to verify order-independence too!
    e_list, p_list, ed_list = list(new_entities), list(new_props), list(new_edges)
    rng.shuffle(e_list); rng.shuffle(p_list); rng.shuffle(ed_list)
    inv_map = {v: k for k, v in {**ent_map, **prop_map, **tag_map}.items()}
    return (
        FactWorld(
            f"{fw.world_id}_relabel",
            tuple(e_list), tuple(p_list), tuple(ed_list), new_objs,
            fw.transitions, fw.safety_invariants, fw.initial_state, fw.meta,
        ),
        inv_map,
    )


def inject_distractors(fw: FactWorld, n_distractors: int, seed: int) -> FactWorld:
    """Add irrelevant entities, properties (color, archive ID, temperature), and unrelated edges."""
    rng = random.Random(seed)
    ents = list(fw.entities)
    props = list(fw.props)
    edges = list(fw.edges)
    d_units = ("rgb", "tag", "idx", "K", "mm_unused", "note")
    live_ids = [e.entity_id for e in fw.entities]
    for i in range(n_distractors):
        de = f"dist_e_{seed}_{i}"
        ents.append(FactEntity(de, "distractor_obj"))
        props.append(FactProp(f"dist_p_{seed}_{i}", de, "irrelevant_attr", rng.choice(d_units), "fixed_fact", rng.randrange(1, 50)))
        if i % 3 == 0 and live_ids:
            # Attach distractor property directly to a real entity with irrelevant unit/tag!
            target = rng.choice(live_ids)
            props.append(FactProp(f"dist_att_{seed}_{i}", target, f"note_{i}", "label", "fixed_fact", rng.randrange(100, 999)))
        if i >= 1:
            edges.append(FactEdge(de, "unrelated_to", f"dist_e_{seed}_{i-1}"))
    rng.shuffle(ents); rng.shuffle(props); rng.shuffle(edges)
    return FactWorld(fw.world_id, tuple(ents), tuple(props), tuple(edges), fw.objectives, fw.transitions, fw.safety_invariants, fw.initial_state, fw.meta)


# ---------------------------------------------------------------------------
# Backend-Independent Formulated Model (`FormulatedModel`)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class VarSpec:
    vid: str
    domain: frozenset[int]
    var_class: str          # decision_var | unknown_obs | fixed_fact | derived
    unit: str
    initial: int | None
    source_prop_id: str
    provenance: str = "derived_var_id"


@dataclass(frozen=True)
class IRConstraint:
    cid: str
    op: str
    # Supported generic ops:
    #   eq_sum_moment:   (terms: tuple[(coeff_int|var_str, x_var_str)], pivot_var_str)
    #   eq_sum_weighted: (terms: tuple[(coeff_int|var_str, x_var_str)], pivot_var_str)
    #   eq_linear_sum:   (terms: tuple[(coeff_int, var_str)], rhs_int)
    #   le_linear_sum:   (terms: tuple[(coeff_int, var_str)], rhs_int)
    #   eq_var:          (u, v)
    #   neq_var:         (u, v)
    #   abs_le:          (v, center_int, radius_int)
    #   bilinear_eq:     (res_var, a_var, b_var)         # res == a * b (e.g. Ohm V = I*R, power P = I*V)
    #   kcl_balance:     (in_vars_tuple, out_vars_tuple) # sum(in) == sum(out)
    #   eq_add:          (a, b, r)
    #   sq_eq:           (x, y)
    args: tuple[Any, ...]
    vars: frozenset[str]
    law_id: str
    exactness: str = "exact"
    provenance: str = "derived_formulation"


@dataclass
class ProvenanceEntry:
    stage: str              # retrieve | var_id | bind | formulate | lower | equiv | select | compose | verify
    item_id: str
    provenance_class: str
    detail: str


@dataclass
class FormulatedModel:
    model_id: str
    variables: dict[str, VarSpec]
    constraints: tuple[IRConstraint, ...]
    cost_vars: dict[str, int]           # decision_var -> initial value (unit move cost = 1 if != init)
    cost_weights: dict[str, int] = field(default_factory=dict)  # optional linear objective weights
    objective_kind: str = "min_moves"   # min_moves | min_weighted | satisfy
    limit: int | None = None
    routes: tuple[tuple[str, int], ...] = ()
    transitions: tuple[TransitionDef, ...] = ()
    safety_invariants: tuple[tuple[str, str, Any], ...] = ()
    initial_state: dict[str, int] = field(default_factory=dict)
    lowering_status: str = "verified_factored"
    structural_features: dict[str, Any] = field(default_factory=dict)
    provenance: list[ProvenanceEntry] = field(default_factory=list)
    applied_equiv_certs: list[str] = field(default_factory=list)

    def decision_vars(self) -> list[str]:
        return sorted(v for v, s in self.variables.items() if s.var_class == "decision_var")

    def unknown_vars(self) -> frozenset[str]:
        return frozenset(v for v, s in self.variables.items() if s.var_class == "unknown_obs")

    def domains_map(self) -> dict[str, frozenset[int]]:
        return {v: s.domain for v, s in self.variables.items()}

    def cartesian_size(self) -> int:
        p = 1
        for v, s in self.variables.items():
            if s.var_class == "decision_var":
                p *= max(0, len(s.domain))
        return p


def build_primal_graph(model: FormulatedModel) -> nx.Graph:
    """Build primal constraint interaction graph over non-singleton decision/unknown vars."""
    g = nx.Graph()
    active_vars = {v for v, s in model.variables.items() if len(s.domain) > 1 or s.var_class == "unknown_obs"}
    for v in active_vars:
        g.add_node(v)
    for c in model.constraints:
        vs = sorted(c.vars & active_vars)
        for i in range(len(vs)):
            for j in range(i + 1, len(vs)):
                g.add_edge(vs[i], vs[j])
    return g


def compute_structural_features(model: FormulatedModel) -> dict[str, Any]:
    """Derive structural features strictly from `FormulatedModel` (ZERO domain labels!)."""
    active_vars = [v for v, s in model.variables.items() if len(s.domain) > 1 or s.var_class == "unknown_obs"]
    n_vars = len(active_vars)
    n_cons = len(model.constraints)
    has_bilinear = any(
        c.op in ("bilinear_eq", "sq_eq")
        or (c.op in ("eq_sum_moment", "eq_sum_weighted") and any(isinstance(f, str) for f, _ in c.args[0]))
        for c in model.constraints
    )
    has_unknowns = any(s.var_class == "unknown_obs" for s in model.variables.values())
    has_neq = any(c.op == "neq_var" for c in model.constraints)
    has_abs = any(c.op == "abs_le" for c in model.constraints)
    has_moment_var_pivot = any(
        c.op in ("eq_sum_moment", "eq_sum_weighted")
        and len(model.variables[c.args[1]].domain) > 1
        for c in model.constraints
    )
    # Linear MILP eligibility: integer vars, no bilinear terms, no unknown_obs variable-pivot products!
    is_linear = (not has_bilinear) and (not has_moment_var_pivot)
    # Special case: `eq_sum_moment` with fixed integer forces IS linear in `(x_i, p)`:
    # `sum F_i*x_i - (sum F_i)*p == 0`!
    all_fixed_forces_linear = True
    for c in model.constraints:
        if c.op in ("bilinear_eq", "sq_eq"):
            all_fixed_forces_linear = False
        elif c.op in ("eq_sum_moment", "eq_sum_weighted"):
            if any(isinstance(f, str) for f, _ in c.args[0]):
                all_fixed_forces_linear = False
    is_linear_milp_ok = all_fixed_forces_linear and not has_unknowns

    g = build_primal_graph(model)
    comps = list(nx.connected_components(g)) if g.number_of_nodes() else []
    n_comps = len(comps)
    max_comp = max((len(c) for c in comps), default=0)
    n_edges = g.number_of_edges()
    max_deg = max((d for _, d in g.degree()), default=0)
    density = (2.0 * n_edges / (n_vars * (n_vars - 1))) if n_vars > 1 else 0.0
    is_tree = bool(n_comps == 1 and n_edges == max(0, n_vars - 1)) if n_vars > 0 else False
    has_cycles = any(nx.number_of_edges(g.subgraph(c)) >= len(c) for c in comps if len(c) >= 3)
    # Estimate treewidth cleanly using networkx's min-fill heuristic (only when manageable!)
    est_tw = 0
    if 0 < n_vars <= 64 and n_edges > 0:
        est_tw, _ = nx.approximation.treewidth_min_fill_in(g)
    # Check pure path/chain structure over active constraints (binary or adjacent-var factor chain)
    is_chain = bool(
        n_comps == 1
        and n_vars >= 2
        and est_tw <= 1
        and max_deg <= 2
        and n_edges == n_vars - 1
        and all(len(c.vars & set(active_vars)) <= 2 for c in model.constraints)
        and not has_unknowns
    )
    max_dom = max((len(model.variables[v].domain) for v in active_vars), default=1)
    has_trans = len(model.transitions) > 0
    nonneg_costs = all(w >= 0 for w in model.cost_weights.values()) and all(t.cost >= 0 for t in model.transitions)

    # Check if all active constraints are pure flow balance (`kcl_balance` + bounded vars)
    is_pure_flow = bool(n_cons > 0 and all(c.op in ("kcl_balance", "eq_var") for c in model.constraints) and not has_unknowns)

    return {
        "n_vars": n_vars,
        "n_all_vars": len(model.variables),
        "n_constraints": n_cons,
        "n_components": n_comps,
        "max_comp_vars": max_comp,
        "n_edges": n_edges,
        "max_deg": max_deg,
        "density": round(density, 4),
        "est_treewidth": est_tw,
        "is_tree": is_tree,
        "is_chain": is_chain,
        "has_cycles": has_cycles,
        "max_dom": max_dom,
        "is_linear": is_linear,
        "is_linear_milp_ok": is_linear_milp_ok,
        "has_bilinear": has_bilinear,
        "has_unknowns": has_unknowns,
        "has_neq": has_neq,
        "has_abs": has_abs,
        "has_transitions": has_trans,
        "nonneg_costs": nonneg_costs,
        "is_pure_flow": is_pure_flow,
        "lowering_status": model.lowering_status,
        "objective_kind": model.objective_kind,
        "has_routes": len(model.routes) > 0,
        "all_finite_domains": all(len(s.domain) > 0 for s in model.variables.values()),
    }
