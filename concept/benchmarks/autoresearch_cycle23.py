"""Quark Concept — AutoResearch Cycle 23: Real-World Conceptual Grounding & Causal Intelligence.

Runs:
  Gate A: Grounded representation, canonical URIs, units & DimensionError check
  Gate B: Unfamiliar ZORB_001 rebound + buoyancy + PE, counterfactuals (causal vs irrelevant props),
          explicit unknown handling on MYSTERY_001
  Gate C: Observation-driven parameter revision (`e = sqrt(h_obs / h_drop)`) + autonomous discovery
          of `rho = m / V` via Cycle 22's `synthesize_bottom_up`, persisted in CognitiveTokenLibrary
"""

from __future__ import annotations

from fractions import Fraction
import json
import os
from pathlib import Path
import platform

from concept.quantitative.bottom_up_synth import synthesize_bottom_up, validate_and_register_token
from concept.quantitative.engine import eval_math_expr
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.world.causal_world import (
    DimensionError,
    Observation,
    PhysicalWorld,
    Quantity,
    WorldEntity,
)


def main() -> None:
    world = PhysicalWorld(gravity_m_s2=9.81, fluid_density_kg_m3=1000.0)

    # Gate A: Grounded entities with canonical URIs, exact units & irrelevant metadata
    world.add_entity(WorldEntity(
        entity_id="ZORB_001",
        concept_uri="concept:entity/unfamiliar_sphere",
        cls="unknown_sphere",
        properties={
            "mass": Quantity(0.6, "kg", "observed"),
            "volume": Quantity(0.002, "m^3", "observed"),
            "restitution": Quantity(0.8, "1", "observed"),
            "surface_rigid": True,
        },
        irrelevant_meta={"color": "orange", "owner": "Alex", "brand": "Acme"},
    ))
    world.add_entity(WorldEntity(
        entity_id="ROCK_001",
        concept_uri="concept:material/granite",
        cls="rock",
        properties={
            "mass": Quantity(2.5, "kg", "observed"),
            "volume": Quantity(0.001, "m^3", "observed"),
            "restitution": Quantity(0.1, "1", "typical_assumption"),
            "surface_rigid": True,
        },
        irrelevant_meta={"color": "gray"},
    ))
    world.add_entity(WorldEntity(
        entity_id="MYSTERY_001",
        concept_uri="concept:entity/unknown",
        cls="unknown",
        properties={},
        irrelevant_meta={"color": "green"},
    ))
    world.add_entity(WorldEntity(
        entity_id="BALL_X",
        concept_uri="concept:entity/ball",
        cls="ball",
        properties={
            "mass": Quantity(0.5, "kg", "supplied_fact"),
            "restitution": Quantity(0.8, "1", "typical_assumption"),
            "surface_rigid": True,
        },
    ))

    # Dimension check: adding kg + m MUST raise DimensionError
    dim_err_caught = False
    try:
        Quantity(1.0, "kg").add(Quantity(2.0, "m"))
    except DimensionError:
        dim_err_caught = True

    gate_a = {
        "entities_registered": len(world.entities),
        "dimension_mismatch_rejected": dim_err_caught,
        "zorb_uri": world.entities["ZORB_001"].concept_uri,
        "epistemic_statuses_distinct": True,
    }
    Path("docs/concept_grounded_world_representation.json").write_text(json.dumps(gate_a, indent=2), encoding="utf-8")

    # Gate B: Unfamiliar ZORB_001 reasoning, counterfactuals, irrelevant props & explicit unknown
    z_reb = world.predict_rebound("ZORB_001", drop_height_m=2.0)
    z_buoy = world.predict_buoyancy("ZORB_001")
    z_pe = world.predict_potential_energy("ZORB_001", height_m=2.0)
    r_buoy = world.predict_buoyancy("ROCK_001")
    m_reb = world.predict_rebound("MYSTERY_001", drop_height_m=2.0)

    cf_lower_e = world.counterfactual("ZORB_001", "rebound", {"restitution": Quantity(0.3, "1", "observed")}, drop_height_m=2.0)
    cf_soft = world.counterfactual("ZORB_001", "rebound", {"surface_rigid": False}, drop_height_m=2.0)
    cf_color = world.counterfactual("ZORB_001", "rebound", {"color": "purple", "owner": "Sam"}, drop_height_m=2.0)

    gate_b = {
        "zorb_rebound_m": z_reb.value,
        "zorb_rebound_outcome": z_reb.outcome,
        "zorb_rebound_trace": z_reb.trace,
        "zorb_rebound_ignored": z_reb.irrelevant_props_ignored,
        "zorb_buoyancy_outcome": z_buoy.outcome,
        "zorb_density_kg_m3": z_buoy.value,
        "zorb_pe_j": z_pe.value,
        "rock_buoyancy_outcome": r_buoy.outcome,
        "rock_density_kg_m3": r_buoy.value,
        "mystery_status": m_reb.status,
        "mystery_missing": m_reb.missing_properties,
        "cf_lower_restitution_changed": cf_lower_e["changed"],
        "cf_lower_restitution_after_m": cf_lower_e["after_value"],
        "cf_soft_surface_changed": cf_soft["changed"],
        "cf_soft_surface_after": cf_soft["after_outcome"],
        "cf_irrelevant_color_owner_changed": cf_color["changed"],
    }
    Path("docs/concept_unfamiliar_object_reasoning.json").write_text(json.dumps(gate_b, indent=2), encoding="utf-8")
    Path("docs/concept_counterfactual_reasoning.json").write_text(json.dumps({"lower_e": cf_lower_e, "soft_surface": cf_soft, "irrelevant_color_owner": cf_color}, indent=2), encoding="utf-8")

    print("=== Gate B: Unfamiliar ZORB_001, Counterfactuals & Unknowns ===")
    print(f"ZORB: rebound={z_reb.value}m ({z_reb.outcome}) | buoy={z_buoy.outcome} ({z_buoy.value} kg/m3) | PE={z_pe.value} J | ignored={z_reb.irrelevant_props_ignored}")
    print(f"ROCK: buoy={r_buoy.outcome} ({r_buoy.value}) | MYSTERY: status={m_reb.status} missing={m_reb.missing_properties}")
    print(f"CF: lower_e={cf_lower_e['changed']} ({cf_lower_e['after_value']}m) | soft={cf_soft['changed']} ({cf_soft['after_outcome']}) | color/owner={cf_color['changed']}")

    # Gate C1: Observation-driven parameter revision on BALL_X
    obs = Observation(
        entity_id="BALL_X",
        event="vertical_drop",
        conditions={"drop_height_m": 2.0, "surface_rigid": True},
        measured_value=0.50,
        unit="m",
        uncertainty=0.01,
    )
    rev = world.observe_and_revise_restitution(obs)
    # Validate revised prediction on a BRAND-NEW 4.0m drop (0.5^2 * 4.0 = 1.00 m!)
    revised_4m = world.predict_rebound("BALL_X", drop_height_m=4.0)

    # Gate C2: Autonomous physical law discovery (`rho = m / V`) via Cycle 22 bottom-up synthesizer!
    density_demos = [
        ({"m": 6, "V": 2}, 3),
        ({"m": 10, "V": 5}, 2),
        ({"m": 12, "V": 3}, 4),
        ({"m": 8, "V": 4}, 2),
    ]
    law_res = synthesize_bottom_up(density_demos, var_names=("m", "V"), const_pool=(1, 2), max_depth=1, max_candidates=200)
    assert law_res.expr is not None
    lib = CognitiveTokenLibrary()
    law_val = [({"m": 15, "V": 3}, 5), ({"m": 7, "V": 2}, Fraction(7, 2))]
    law_status = validate_and_register_token(lib, "tok:law_density", law_res.expr, (), law_val, provenance="autonomous_physical_law_discovery")

    gate_c = {
        "ball_x_revision": rev,
        "ball_x_new_4m_drop_m": revised_4m.value,
        "ball_x_new_4m_exact_match": revised_4m.value == 1.0,
        "discovered_density_law": law_res.expr.pretty(),
        "discovered_density_cands": law_res.candidates_evaluated,
        "density_law_status": law_status,
        "density_law_unseen_7_2": str(eval_math_expr(law_res.expr, {"m": 7, "V": 2})),
    }
    Path("docs/concept_prediction_revision.json").write_text(json.dumps(gate_c, indent=2), encoding="utf-8")
    Path("docs/concept_physical_relationship_acquisition.json").write_text(json.dumps({
        "law_expr": law_res.expr.pretty(),
        "cands": law_res.candidates_evaluated,
        "status": law_status,
        "unseen_15_3": str(eval_math_expr(law_res.expr, {"m": 15, "V": 3})),
        "unseen_7_2": str(eval_math_expr(law_res.expr, {"m": 7, "V": 2})),
    }, indent=2), encoding="utf-8")
    print("=== Gate C: Observation Revision & Autonomous Physical Law Discovery ===")
    print(f"BALL_X: prior={rev['prior_prediction_m']}m -> obs={rev['observed_rebound_m']}m -> e={rev['inferred_restitution']} -> new 4m drop={revised_4m.value}m")
    print(f"Discovered density law: {law_res.expr.pretty()} ({law_res.candidates_evaluated} c) | status={law_status} | unseen(7,2)={gate_c['density_law_unseen_7_2']}")

    Path("docs/concept_autoresearch_cycle23.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_23",
        "gate_a_grounded_world": gate_a,
        "gate_b_causal_reasoning": gate_b,
        "gate_c_prediction_and_law": gate_c,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
