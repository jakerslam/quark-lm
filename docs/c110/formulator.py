"""Cycle 110 — Autonomous Model Formulator & Matched Control Formulators.

Turns raw neutral `FactWorld` + declarative `laws_pack.json` + `rewrite_pack.json`
into a backend-independent `FormulatedModel` (ZERO hardcoded problem ASTs!).
Also provides clean matched control arms:
- `conventional_general_scan`: unindexed full-world relational scan + same laws
- `formulate_concept`: indexed local traversal + epistemic var-ID + typed/unit/direction binding + lowering + rewrite
- Ablation switches: `enable_var_id`, `enable_indexed`, `enable_lowering`, `enable_equiv`, `use_names_only`, `supplied_roles`
"""
from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from binder import (
    BindingResult,
    bind_law_roles,
    bind_pair_law,
    classify_variable,
    retrieve_relevant_subgraph,
)
from equiv import derive_moment_certificate_runtime
from ir import (
    FactProp,
    FactWorld,
    FormulatedModel,
    IRConstraint,
    ObjectiveSpec,
    ProvenanceEntry,
    VarSpec,
    compute_structural_features,
)
from lowering import LoweringResult, analyze_and_verify_lowering


@dataclass
class FormulationOutcome:
    status: str  # ok | ambiguous | missing_role | unit_mismatch | direction_mismatch | kind_mismatch | lowering_refused
    model: FormulatedModel | None
    bindings: list[BindingResult]
    lowering: LoweringResult | None
    metrics: dict[str, Any]
    timings_ms: dict[str, float] = field(default_factory=dict)


def _var_or_const(prop: FactProp, vs: VarSpec) -> int | str:
    if vs.var_class == "fixed_fact" and prop.value is not None:
        return int(prop.value)
    return prop.prop_id


def _compile_binding_to_constraint(
    law: dict[str, Any],
    br: BindingResult,
    var_specs: dict[str, VarSpec],
    cid: str,
) -> IRConstraint | None:
    op = law["op"]
    if op == "eq_sum_moment":
        vp = br.scalar_bindings["origin"].prop_id
        terms = tuple((_var_or_const(row["weights"], var_specs[row["weights"].prop_id]), row["positions"].prop_id) for row in br.member_bindings)
        vset = {vp} | {row["positions"].prop_id for row in br.member_bindings}
        for f_ref, _ in terms:
            if isinstance(f_ref, str):
                vset.add(f_ref)
        return IRConstraint(cid, "eq_sum_moment", (terms, vp), frozenset(vset), law["id"], law["exactness"], "derived_formulation")
    if op == "abs_le":
        vx = br.scalar_bindings["coord"].prop_id
        bd = br.scalar_bindings["bound"]
        assert bd.value is not None
        return IRConstraint(cid, "abs_le", (vx, 0, int(bd.value)), frozenset({vx}), law["id"], law["exactness"], "derived_formulation")
    if op in ("neq_var", "eq_var"):
        va = br.scalar_bindings["a"].prop_id
        vb = br.scalar_bindings["b"].prop_id
        return IRConstraint(cid, op, (va, vb), frozenset({va, vb}), law["id"], law["exactness"], "derived_formulation")
    if op == "le_linear_sum":
        cap = br.scalar_bindings["cap"]
        assert cap.value is not None
        terms = tuple((int(row["weights"].value), row["amounts"].prop_id) for row in br.member_bindings)  # type: ignore[arg-type]
        vset = {row["amounts"].prop_id for row in br.member_bindings}
        return IRConstraint(cid, "le_linear_sum", (terms, int(cap.value)), frozenset(vset), law["id"], law["exactness"], "derived_formulation")
    if op == "kcl_balance":
        ins = tuple(p.prop_id for p in br.vector_bindings.get("inflows", ()))
        outs = tuple(p.prop_id for p in br.vector_bindings.get("outflows", ()))
        return IRConstraint(cid, "kcl_balance", (ins, outs), frozenset(ins) | frozenset(outs), law["id"], law["exactness"], "derived_formulation")
    if op == "bilinear_eq":
        vv = br.scalar_bindings["voltage"].prop_id
        vi = br.scalar_bindings["current"].prop_id
        vr = br.scalar_bindings["resistance"].prop_id
        # If resistance is fixed_fact, still keep uniform `bilinear_eq` OR specialize linearly when fixed!
        r_spec = var_specs[vr]
        if r_spec.var_class == "fixed_fact" and len(r_spec.domain) == 1:
            r_val = next(iter(r_spec.domain))
            return IRConstraint(cid, "eq_linear_sum", (((1, vv), (-r_val, vi)), 0), frozenset({vv, vi}), law["id"], law["exactness"], "derived_formulation")
        return IRConstraint(cid, "bilinear_eq", (vv, vi, vr), frozenset({vv, vi, vr}), law["id"], law["exactness"], "derived_formulation")
    if op == "eq_linear_sum":
        src = br.scalar_bindings["source"]
        if src.value is not None:
            terms = tuple((1, row["drops"].prop_id) for row in br.member_bindings)
            vset = {row["drops"].prop_id for row in br.member_bindings}
            return IRConstraint(cid, "eq_linear_sum", (terms, int(src.value)), frozenset(vset), law["id"], law["exactness"], "derived_formulation")
        # Variable voltage source: sum(drops) - src == 0
        terms = tuple((1, row["drops"].prop_id) for row in br.member_bindings) + ((-1, src.prop_id),)
        vset = {row["drops"].prop_id for row in br.member_bindings} | {src.prop_id}
        return IRConstraint(cid, "eq_linear_sum", (terms, 0), frozenset(vset), law["id"], law["exactness"], "derived_formulation")
    return None


def formulate_problem(
    fw: FactWorld,
    laws: dict[str, dict[str, Any]],
    rewrites: list[dict[str, Any]] | None = None,
    *,
    indexed: bool = True,
    enable_var_id: bool = True,
    enable_lowering: bool = True,
    enable_equiv: bool = False,
    use_units: bool = True,
    use_directions: bool = True,
    use_names_only: bool = False,
    equiv_cache: dict[str, Any] | None = None,
) -> FormulationOutcome:
    """Autonomously derive a `FormulatedModel` from raw `FactWorld` + `laws_pack.json`."""
    prov: list[ProvenanceEntry] = []
    bindings: list[BindingResult] = []
    var_specs: dict[str, VarSpec] = {}
    constraints: list[IRConstraint] = []
    seen_struct: set[tuple[Any, ...]] = set()
    cost_vars: dict[str, int] = {}
    cost_weights: dict[str, int] = {}
    t_ret = 0.0
    t_bind = 0.0
    t_low = 0.0
    t_eq = 0.0
    irr_total = 0
    hops_total = 0
    retrieved_ents: set[str] = set()
    limit: int | None = None
    routes: list[tuple[str, int]] = []
    obj_kind = "min_moves"
    applied_certs: list[str] = []

    for obj in fw.objectives:
        if obj.limit is not None:
            limit = obj.limit if limit is None else min(limit, obj.limit)
        routes.extend(obj.routes)
        if not obj.minimize_moves:
            obj_kind = "satisfy"

        # 1. Relevance retrieval
        t0 = time.perf_counter()
        sub = retrieve_relevant_subgraph(fw, obj, laws, indexed=indexed)
        t_ret += (time.perf_counter() - t0) * 1000.0
        irr_total += sub.irrelevant_props_activated
        hops_total += sub.edge_hops
        retrieved_ents.update(sub.relevant_entities)
        prov.append(ProvenanceEntry("retrieve", obj.obj_id, "derived_formulation", f"ents={len(sub.relevant_entities)}/{sub.total_world_entities}"))

        # 2. Variable identification
        for p in sub.relevant_props:
            vs = classify_variable(p, enabled=enable_var_id)
            var_specs[p.prop_id] = vs
            if vs.var_class == "decision_var" and vs.initial is not None and obj.minimize_moves:
                cost_vars[p.prop_id] = vs.initial

        # 3. Primary law binding per scope entity
        t0 = time.perf_counter()
        primary_law = laws.get(obj.law_id)
        if primary_law is None:
            t_bind += (time.perf_counter() - t0) * 1000.0
            return FormulationOutcome(
                "missing_law", None, bindings, None,
                {"irrelevant_props": irr_total, "edge_hops": hops_total, "retrieved_ents": len(retrieved_ents)},
                {"retrieve_ms": t_ret, "bind_ms": t_bind, "lower_ms": t_low, "equiv_ms": t_eq},
            )
        for se in obj.scope_entities:
            br = bind_law_roles(fw, primary_law, se, sub, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
            bindings.append(br)
            if br.status != "unique":
                t_bind += (time.perf_counter() - t0) * 1000.0
                return FormulationOutcome(
                    br.status, None, bindings, None,
                    {"irrelevant_props": irr_total, "edge_hops": hops_total, "retrieved_ents": len(retrieved_ents)},
                    {"retrieve_ms": t_ret, "bind_ms": t_bind, "lower_ms": t_low, "equiv_ms": t_eq},
                )
            ir_c = _compile_binding_to_constraint(primary_law, br, var_specs, f"{obj.obj_id}:{se}")
            if ir_c is not None:
                sk = (ir_c.op, ir_c.args)
                if sk not in seen_struct:
                    seen_struct.add(sk)
                    constraints.append(ir_c)
                    prov.append(ProvenanceEntry("bind", ir_c.cid, "derived_role_binding", f"law={primary_law['id']}"))

        # 4. Extra laws (automatically bind matching element/container/pair scopes inside retrieved subgraph!)
        for elid in obj.extra_law_ids:
            elaw = laws.get(elid)
            if elaw is None:
                continue
            skind = elaw["scope_kind"]
            if skind == "element":
                for eid in sorted(sub.relevant_entities):
                    ebr = bind_law_roles(fw, elaw, eid, sub, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
                    if ebr.status == "unique":
                        bindings.append(ebr)
                        ir_c = _compile_binding_to_constraint(elaw, ebr, var_specs, f"{elid}:{eid}")
                        if ir_c is not None and (ir_c.op, ir_c.args) not in seen_struct:
                            seen_struct.add((ir_c.op, ir_c.args))
                            constraints.append(ir_c)
                            prov.append(ProvenanceEntry("bind", ir_c.cid, "derived_role_binding", f"law={elid}"))
                    elif ebr.status == "ambiguous":
                        # Surface genuine ambiguity on retrieved entities instead of silently swallowing it!
                        bindings.append(ebr)
                        t_bind += (time.perf_counter() - t0) * 1000.0
                        return FormulationOutcome(
                            ebr.status, None, bindings, None,
                            {"irrelevant_props": irr_total, "edge_hops": hops_total, "retrieved_ents": len(retrieved_ents)},
                            {"retrieve_ms": t_ret, "bind_ms": t_bind, "lower_ms": t_low, "equiv_ms": t_eq},
                        )
            elif skind == "container":
                for eid in sorted(sub.relevant_entities):
                    ebr = bind_law_roles(fw, elaw, eid, sub, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
                    if ebr.status == "unique":
                        bindings.append(ebr)
                        ir_c = _compile_binding_to_constraint(elaw, ebr, var_specs, f"{elid}:{eid}")
                        if ir_c is not None and (ir_c.op, ir_c.args) not in seen_struct:
                            seen_struct.add((ir_c.op, ir_c.args))
                            constraints.append(ir_c)
                            prov.append(ProvenanceEntry("bind", ir_c.cid, "derived_role_binding", f"law={elid}"))
                    elif ebr.status == "ambiguous":
                        bindings.append(ebr)
                        t_bind += (time.perf_counter() - t0) * 1000.0
                        return FormulationOutcome(
                            ebr.status, None, bindings, None,
                            {"irrelevant_props": irr_total, "edge_hops": hops_total, "retrieved_ents": len(retrieved_ents)},
                            {"retrieve_ms": t_ret, "bind_ms": t_bind, "lower_ms": t_low, "equiv_ms": t_eq},
                        )
            elif skind == "pair_container":
                ses = sorted(obj.scope_entities)
                for i in range(len(ses)):
                    for j in range(i + 1, len(ses)):
                        pbr = bind_pair_law(fw, elaw, ses[i], ses[j], sub, use_units=use_units, use_directions=use_directions, use_names_only=use_names_only)
                        if pbr is not None and pbr.status == "unique":
                            bindings.append(pbr)
                            ir_c = _compile_binding_to_constraint(elaw, pbr, var_specs, f"{elid}:{ses[i]}:{ses[j]}")
                            if ir_c is not None and (ir_c.op, ir_c.args) not in seen_struct:
                                seen_struct.add((ir_c.op, ir_c.args))
                                constraints.append(ir_c)
                                prov.append(ProvenanceEntry("bind", ir_c.cid, "derived_role_binding", f"law={elid}"))
        t_bind += (time.perf_counter() - t0) * 1000.0

    # Filter variable specs strictly to variables referenced by derived constraints (plus decision vars for cost)!
    used_vids = {v for c in constraints for v in c.vars}
    kept_vars = {v: var_specs[v] for v in sorted(used_vids) if v in var_specs}
    kept_cost_vars = {v: cost_vars[v] for v in sorted(kept_vars) if v in cost_vars and kept_vars[v].var_class == "decision_var"}

    # 5. Optional autonomous equivalence rewrite (runtime-derived moment cert, zero hardcoded cert!)
    if enable_equiv and rewrites:
        t0 = time.perf_counter()
        if any(c.op == "eq_sum_moment" for c in constraints):
            cache_key = "eq.centered_to_expanded_moment"
            if equiv_cache is not None and cache_key in equiv_cache:
                cert = equiv_cache[cache_key]
            else:
                cert = derive_moment_certificate_runtime(rewrites)
                if equiv_cache is not None:
                    equiv_cache[cache_key] = cert
            if cert.status == "verified" and cert.sympy_verified:
                applied_certs.append(cert.task_id)
                constraints = [
                    IRConstraint(c.cid, "eq_sum_weighted", c.args, c.vars, c.law_id, c.exactness, "derived_equivalence")
                    if c.op == "eq_sum_moment" else c
                    for c in constraints
                ]
                prov.append(ProvenanceEntry("equiv", cert.task_id, "derived_equivalence", "->".join(cert.rewrite_chain)))
        t_eq += (time.perf_counter() - t0) * 1000.0

    # 6. Lowering verification over transitions (ZERO hidden flags!)
    t0 = time.perf_counter()
    low_res = analyze_and_verify_lowering(fw, decision_var_slots=sorted(kept_cost_vars.keys()), enabled=enable_lowering)
    t_low = (time.perf_counter() - t0) * 1000.0
    prov.append(ProvenanceEntry("lower", fw.world_id, "derived_formulation", f"{low_res.status} ({low_res.proof_kind})"))

    model = FormulatedModel(
        model_id=fw.world_id,
        variables=kept_vars,
        constraints=tuple(constraints),
        cost_vars=kept_cost_vars,
        cost_weights=cost_weights,
        objective_kind=obj_kind,
        limit=limit,
        routes=tuple(routes),
        transitions=fw.transitions if low_res.status != "verified_factored" else (),
        safety_invariants=fw.safety_invariants,
        initial_state=dict(fw.initial_state),
        lowering_status=low_res.status,
        provenance=prov,
        applied_equiv_certs=applied_certs,
    )
    model.structural_features = compute_structural_features(model)
    return FormulationOutcome(
        "ok", model, bindings, low_res,
        {
            "irrelevant_props": irr_total,
            "edge_hops": hops_total,
            "retrieved_ents": len(retrieved_ents),
            "n_vars_kept": len(kept_vars),
            "n_constraints": len(constraints),
            "unknown_count": sum(1 for v in kept_vars.values() if v.var_class == "unknown_obs"),
            "decision_count": sum(1 for v in kept_vars.values() if v.var_class == "decision_var"),
        },
        {"retrieve_ms": t_ret, "bind_ms": t_bind, "lower_ms": t_low, "equiv_ms": t_eq},
    )
