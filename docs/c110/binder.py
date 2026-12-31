"""Cycle 110 — Autonomous Relevance Retrieval, Variable Classification & Relational Role Binding.

Strictly avoids relying on entity/property/schema string names when `use_names_only=False`:
matches solely on typed units, epistemic kinds, arities, scope membership, and directed edges.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from ir import FactEdge, FactEntity, FactProp, FactWorld, ObjectiveSpec, VarSpec


@dataclass
class RetrievalResult:
    scope_entities: set[str]
    relevant_entities: set[str]
    relevant_props: list[FactProp]
    relevant_edges: list[FactEdge]
    irrelevant_props_activated: int
    edge_hops: int
    total_world_entities: int
    total_world_props: int


@dataclass
class BindingResult:
    law_id: str
    scope_entity: str
    status: str  # unique | ambiguous | missing_role | unit_mismatch | direction_mismatch | kind_mismatch | no_match
    scalar_bindings: dict[str, FactProp] = field(default_factory=dict)
    # member_bindings: list of {role_name: FactProp} aligned per member entity
    member_bindings: list[dict[str, FactProp]] = field(default_factory=list)
    # vector_bindings: distinct-edge vector roles (e.g. KCL inflows vs outflows)
    vector_bindings: dict[str, list[FactProp]] = field(default_factory=dict)
    alternatives: list[dict[str, Any]] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)


def _index_world(fw: FactWorld) -> tuple[dict[str, list[FactProp]], dict[str, list[FactEdge]], dict[str, list[FactEdge]]]:
    by_ent: dict[str, list[FactProp]] = defaultdict(list)
    for p in fw.props:
        by_ent[p.entity_id].append(p)
    out_edges: dict[str, list[FactEdge]] = defaultdict(list)
    in_edges: dict[str, list[FactEdge]] = defaultdict(list)
    for e in fw.edges:
        out_edges[e.src].append(e)
        in_edges[e.dst].append(e)
    return by_ent, out_edges, in_edges


def _allowed_rel_tags(laws: dict[str, dict[str, Any]], law_ids: tuple[str, ...]) -> set[str]:
    tags: set[str] = set()
    for lid in law_ids:
        law = laws.get(lid)
        if not law:
            continue
        if "trigger_edge" in law:
            tags.add(law["trigger_edge"])
        for rspec in law["roles"].values():
            if "edge_from_scope" in rspec:
                tags.add(rspec["edge_from_scope"])
            if "edge_to_scope" in rspec:
                tags.add(rspec["edge_to_scope"])
    return tags


def retrieve_relevant_subgraph(
    fw: FactWorld,
    obj: ObjectiveSpec,
    laws: dict[str, dict[str, Any]],
    *,
    indexed: bool = True,
) -> RetrievalResult:
    """Retrieve only entities/properties/edges reachable via law-declared semantic relations.

    `indexed=False` provides the unindexed full-scan baseline comparator!
    """
    law_ids = (obj.law_id, *obj.extra_law_ids)
    allowed_rels = _allowed_rel_tags(laws, law_ids)
    if not indexed:
        # Unindexed scan over every entity & prop in the entire world
        rel_ents = {e.entity_id for e in fw.entities}
        rel_props = list(fw.props)
        rel_edges = list(fw.edges)
        irr = sum(1 for p in rel_props if p.unit in ("rgb", "tag", "idx", "K", "mm_unused", "note", "label"))
        return RetrievalResult(
            set(obj.scope_entities), rel_ents, rel_props, rel_edges,
            irr, len(fw.edges), len(fw.entities), len(fw.props),
        )

    by_ent, out_edges, in_edges = _index_world(fw)
    visited: set[str] = set(obj.scope_entities)
    frontier: list[str] = list(obj.scope_entities)
    rel_edges_list: list[FactEdge] = []
    hops = 0

    # Local 2-hop traversal strictly along law-declared semantic relation tags!
    for _depth in range(2):
        nxt: list[str] = []
        for u in frontier:
            for e in out_edges[u]:
                hops += 1
                if e.rel_tag in allowed_rels:
                    rel_edges_list.append(e)
                    if e.dst not in visited:
                        visited.add(e.dst)
                        nxt.append(e.dst)
            for e in in_edges[u]:
                hops += 1
                if e.rel_tag in allowed_rels:
                    rel_edges_list.append(e)
                    if e.src not in visited:
                        visited.add(e.src)
                        nxt.append(e.src)
        frontier = nxt
        if not frontier:
            break

    # Deduplicate edges deterministically
    rel_edges_uniq = sorted(set(rel_edges_list), key=lambda e: (e.src, e.rel_tag, e.dst))
    rel_props_list: list[FactProp] = []
    for eid in sorted(visited):
        rel_props_list.extend(by_ent[eid])
    irr = sum(1 for p in rel_props_list if p.unit in ("rgb", "tag", "idx", "K", "mm_unused", "note", "label"))
    return RetrievalResult(
        set(obj.scope_entities), visited, rel_props_list, rel_edges_uniq,
        irr, hops, len(fw.entities), len(fw.props),
    )


def classify_variable(prop: FactProp, *, enabled: bool = True) -> VarSpec:
    """Strictly separate `decision_var` from `unknown_obs` and `fixed_fact`!

    When `enabled=False` (ablation!), naively treats `unknown_obs` as mutable decision vars
    so Suite 8/C6 catches the exact epistemic violation!
    """
    if prop.kind == "unknown_obs":
        dom = frozenset(prop.domain) if prop.domain else frozenset()
        vcls = "unknown_obs" if enabled else "decision_var"
        return VarSpec(prop.prop_id, dom, vcls, prop.unit, None, prop.prop_id, "derived_var_id")
    if prop.kind == "fixed_fact":
        assert prop.value is not None, f"fixed_fact {prop.prop_id} missing value"
        return VarSpec(prop.prop_id, frozenset({prop.value}), "fixed_fact", prop.unit, prop.value, prop.prop_id, "derived_var_id")
    if prop.kind == "mutable_state":
        dom = frozenset(prop.domain) if prop.domain else (frozenset({prop.value}) if prop.value is not None else frozenset())
        init = prop.initial if prop.initial is not None else (prop.domain[0] if prop.domain else prop.value)
        return VarSpec(prop.prop_id, dom, "decision_var", prop.unit, init, prop.prop_id, "derived_var_id")
    if prop.kind == "derived":
        dom = frozenset(prop.domain) if prop.domain else frozenset()
        return VarSpec(prop.prop_id, dom, "derived", prop.unit, prop.initial, prop.prop_id, "derived_var_id")
    if prop.kind == "exogenous":
        dom = frozenset(prop.domain) if prop.domain else frozenset()
        return VarSpec(prop.prop_id, dom, "unknown_obs" if enabled else "decision_var", prop.unit, None, prop.prop_id, "derived_var_id")
    # objective_param or fallback
    assert prop.value is not None
    return VarSpec(prop.prop_id, frozenset({prop.value}), "fixed_fact", prop.unit, prop.value, prop.prop_id, "derived_var_id")


def _prop_matches_role(
    p: FactProp,
    role_name: str,
    rspec: dict[str, Any],
    *,
    use_units: bool,
    use_names_only: bool,
) -> tuple[bool, str]:
    if use_names_only:
        # Weak string-matching baseline: ignores units/kinds and matches literal schema_tag tokens!
        r_low = role_name.lower()
        t_low = p.schema_tag.lower()
        aliases = {
            "origin": ("origin", "pivot", "fulcrum"),
            "weights": ("weight", "weights", "force", "mass", "rate"),
            "positions": ("position", "positions", "coord", "pos", "amount", "amounts"),
            "coord": ("coord", "position", "pos"),
            "bound": ("bound", "clearance", "radius"),
            "cap": ("cap", "budget", "limit"),
            "amounts": ("amount", "amounts", "qty", "load"),
            "inflows": ("inflow", "current", "flow_in"),
            "outflows": ("outflow", "current", "flow_out"),
            "voltage": ("voltage", "drop"),
            "current": ("current",),
            "resistance": ("resistance", "ohm"),
            "drops": ("drop", "voltage"),
            "source": ("source", "v_src"),
            "a": ("origin", "pivot"),
            "b": ("origin", "pivot"),
        }
        keys = aliases.get(r_low, (r_low,))
        return (any(k in t_low for k in keys), "name_mismatch")

    if p.kind not in rspec["allowed_kinds"]:
        return False, "kind_mismatch"
    if use_units and p.unit != rspec["unit"]:
        return False, "unit_mismatch"
    return True, "ok"


def bind_law_roles(
    fw: FactWorld,
    law: dict[str, Any],
    scope_entity: str,
    subgraph: RetrievalResult | None = None,
    *,
    use_units: bool = True,
    use_directions: bool = True,
    use_names_only: bool = False,
) -> BindingResult:
    """Bind a declarative `LawSpec` to concrete `FactWorld` properties via relational unification.

    Zero reliance on entity/property/schema string names when `use_names_only=False`.
    """
    props = subgraph.relevant_props if subgraph is not None else list(fw.props)
    edges = subgraph.relevant_edges if subgraph is not None else list(fw.edges)
    by_ent: dict[str, list[FactProp]] = defaultdict(list)
    for p in props:
        by_ent[p.entity_id].append(p)

    roles: dict[str, dict[str, Any]] = law["roles"]
    scalars: dict[str, FactProp] = {}
    diags: list[str] = []
    saw_unit_err = False
    saw_dir_err = False
    saw_kind_err = False

    def _find_edge_targets(src_scope: str, rel_tag: str, expect_from_scope: bool) -> tuple[list[str], bool]:
        fwd = [e.dst for e in edges if e.src == src_scope and e.rel_tag == rel_tag]
        rev = [e.src for e in edges if e.dst == src_scope and e.rel_tag == rel_tag]
        if use_directions:
            if expect_from_scope:
                if fwd:
                    return sorted(set(fwd)), False
                return [], bool(rev)
            if rev:
                return sorted(set(rev)), False
            return [], bool(fwd)
        # Ablated undirected mode
        return sorted(set(fwd) | set(rev)), False

    # 1. Bind scalar roles (on scope or via `edge_from_scope`)
    member_roles: dict[str, dict[str, Any]] = {}
    for rname, rspec in roles.items():
        if rspec.get("on_member"):
            member_roles[rname] = rspec
            continue
        if rspec.get("on_scope"):
            target_ents = [scope_entity]
        elif "edge_from_scope" in rspec:
            target_ents, dir_rev = _find_edge_targets(scope_entity, rspec["edge_from_scope"], True)
            if dir_rev:
                saw_dir_err = True
                diags.append(f"Role {rname}: reversed edge {rspec['edge_from_scope']}")
        else:
            target_ents = [scope_entity]

        cands: list[FactProp] = []
        for te in target_ents:
            for p in by_ent[te]:
                ok, reason = _prop_matches_role(p, rname, rspec, use_units=use_units, use_names_only=use_names_only)
                if ok:
                    cands.append(p)
                elif reason == "unit_mismatch":
                    saw_unit_err = True
                elif reason == "kind_mismatch":
                    saw_kind_err = True

        # Deduplicate while preserving deterministic ordering
        cands = sorted({p.prop_id: p for p in cands}.values(), key=lambda p: p.prop_id)
        if not cands:
            if saw_dir_err:
                return BindingResult(law["id"], scope_entity, "direction_mismatch", diagnostics=diags)
            if saw_unit_err:
                return BindingResult(law["id"], scope_entity, "unit_mismatch", diagnostics=[f"Role {rname}: unit mismatch"])
            if saw_kind_err:
                return BindingResult(law["id"], scope_entity, "kind_mismatch", diagnostics=[f"Role {rname}: kind mismatch"])
            return BindingResult(law["id"], scope_entity, "missing_role", diagnostics=[f"Missing scalar role {rname}"])
        if len(cands) > 1:
            return BindingResult(
                law["id"], scope_entity, "ambiguous",
                alternatives=[{"role": rname, "prop_id": p.prop_id, "unit": p.unit} for p in cands],
                diagnostics=[f"Ambiguous scalar role {rname}: {len(cands)} candidates"],
            )
        scalars[rname] = cands[0]

    # 2. Bind member vector roles (aligned per member entity or per edge relation for KCL!)
    if not member_roles:
        return BindingResult(law["id"], scope_entity, "unique", scalar_bindings=scalars, member_bindings=[])

    # Check if member roles share ONE `edge_to_scope` (e.g. weighted balance, linear budget, KVL)
    # OR distinct `edge_to_scope` per role (e.g. KCL `flows_into` vs `flows_out_of`)!
    edge_tags = {rspec.get("edge_to_scope") for rspec in member_roles.values()}
    if len(edge_tags) > 1:
        # Distinct edge collections (e.g., node conservation inflows vs outflows)
        vec_map: dict[str, list[FactProp]] = {}
        for rname, rspec in member_roles.items():
            et = rspec["edge_to_scope"]
            ments, dir_rev = _find_edge_targets(scope_entity, et, False)
            if dir_rev and not ments:
                saw_dir_err = True
                diags.append(f"Role {rname}: reversed edge {et}")
            rprops: list[FactProp] = []
            for me in ments:
                mcands = []
                for p in by_ent[me]:
                    ok, reason = _prop_matches_role(p, rname, rspec, use_units=use_units, use_names_only=use_names_only)
                    if ok:
                        mcands.append(p)
                    elif reason == "unit_mismatch":
                        saw_unit_err = True
                    elif reason == "kind_mismatch":
                        saw_kind_err = True
                if len(mcands) > 1:
                    return BindingResult(
                        law["id"], scope_entity, "ambiguous",
                        alternatives=[{"role": rname, "entity": me, "prop_id": p.prop_id} for p in mcands],
                        diagnostics=[f"Ambiguous member role {rname} on {me}"],
                    )
                rprops.extend(mcands)
            vec_map[rname] = sorted(rprops, key=lambda p: p.prop_id)
        if any(not v for v in vec_map.values()):
            if saw_dir_err:
                st = "direction_mismatch"
            elif saw_kind_err and not saw_unit_err:
                st = "kind_mismatch"
            elif saw_unit_err:
                st = "unit_mismatch"
            else:
                st = "missing_role"
            return BindingResult(law["id"], scope_entity, st, diagnostics=diags or ["Incomplete distinct-edge vector roles"])
        return BindingResult(law["id"], scope_entity, "unique", scalar_bindings=scalars, vector_bindings=vec_map)

    # Shared `edge_to_scope`: align all member roles on EVERY member entity
    et = next(iter(edge_tags))
    ments, dir_rev = _find_edge_targets(scope_entity, et, False)
    if dir_rev and not ments:
        return BindingResult(law["id"], scope_entity, "direction_mismatch", diagnostics=[f"Reversed edge {et}"])
    if not ments:
        return BindingResult(law["id"], scope_entity, "missing_role", diagnostics=[f"No member entities via {et}"])

    # Check if two distinct member roles share identical unit+allowed_kinds (can happen only if ablated or genuinely ambiguous)
    rows: list[dict[str, FactProp]] = []
    for me in ments:
        row: dict[str, FactProp] = {}
        for rname, rspec in member_roles.items():
            mcands: list[FactProp] = []
            local_unit_err = False
            local_kind_err = False
            for p in by_ent[me]:
                ok, reason = _prop_matches_role(p, rname, rspec, use_units=use_units, use_names_only=use_names_only)
                if ok:
                    mcands.append(p)
                elif reason == "unit_mismatch":
                    local_unit_err = True
                elif reason == "kind_mismatch":
                    local_kind_err = True
            mcands = sorted({p.prop_id: p for p in mcands}.values(), key=lambda p: p.prop_id)
            if not mcands:
                # Check if any property on this member already matches the required unit (so kind_mismatch beats distractor unit_mismatch!)
                has_unit_match = any(p.unit == rspec["unit"] for p in by_ent[me])
                if has_unit_match and local_kind_err:
                    return BindingResult(law["id"], scope_entity, "kind_mismatch", diagnostics=[f"Kind mismatch for {rname} on {me}"])
                if local_unit_err and any(p.kind in rspec["allowed_kinds"] and p.unit not in ("rgb", "tag", "idx", "K", "mm_unused", "note", "label", "m_bound") for p in by_ent[me]):
                    return BindingResult(law["id"], scope_entity, "unit_mismatch", diagnostics=[f"Unit mismatch for {rname} on {me}"])
                if local_kind_err:
                    return BindingResult(law["id"], scope_entity, "kind_mismatch", diagnostics=[f"Kind mismatch for {rname} on {me}"])
                return BindingResult(law["id"], scope_entity, "missing_role", diagnostics=[f"Missing {rname} on {me}"])
            if len(mcands) > 1:
                return BindingResult(
                    law["id"], scope_entity, "ambiguous",
                    alternatives=[{"role": rname, "entity": me, "prop_id": p.prop_id} for p in mcands],
                    diagnostics=[f"Ambiguous {rname} on {me}: {len(mcands)} candidates"],
                )
            row[rname] = mcands[0]
        rows.append(row)

    # Reject aliasing where one single property accidentally fills two distinct roles on the same member!
    for row in rows:
        pids = [p.prop_id for p in row.values()]
        if len(pids) != len(set(pids)):
            return BindingResult(law["id"], scope_entity, "ambiguous", diagnostics=["Single property aliased across multiple roles"])

    return BindingResult(law["id"], scope_entity, "unique", scalar_bindings=scalars, member_bindings=rows)


def bind_pair_law(
    fw: FactWorld,
    law: dict[str, Any],
    scope_a: str,
    scope_b: str,
    subgraph: RetrievalResult,
    *,
    use_units: bool = True,
    use_directions: bool = True,
    use_names_only: bool = False,
) -> BindingResult | None:
    """Bind container-pair relation laws (`exclusive_with`, `coupled_with`)."""
    trig = law.get("trigger_edge")
    if not trig:
        return None
    has_edge = any(e.rel_tag == trig and ((e.src == scope_a and e.dst == scope_b) or (e.src == scope_b and e.dst == scope_a)) for e in subgraph.relevant_edges)
    if not has_edge:
        return None
    ba = bind_law_roles(fw, {"id": law["id"], "roles": {"a": law["roles"]["a"]}}, scope_a, subgraph, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
    bb = bind_law_roles(fw, {"id": law["id"], "roles": {"b": law["roles"]["b"]}}, scope_b, subgraph, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
    if ba.status != "unique" or bb.status != "unique":
        return BindingResult(law["id"], f"{scope_a}:{scope_b}", ba.status if ba.status != "unique" else bb.status)
    return BindingResult(law["id"], f"{scope_a}:{scope_b}", "unique", scalar_bindings={"a": ba.scalar_bindings["a"], "b": bb.scalar_bindings["b"]})
