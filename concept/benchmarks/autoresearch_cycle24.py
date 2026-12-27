"""Quark Concept — AutoResearch Cycle 24: Unified Causal Reasoning & Executable World Intelligence.

Executes:
  Gate A: Exact (M, L, T) dimensional algebra & unified ExecutablePrinciple representation
  Gate B: Autonomous backward-chaining pathways, alternative pathway selection, flat-dict
          dependency-derived relevance, and non-mutating counterfactuals
  Gate C: DECISIVE 7-stage learned-density integration (withhold -> before=unknown ->
          discover DIV(mass, volume) -> auto-scope & validate -> after=floats/sinks with live
          CALL(tok:learned_density) -> causal ablation=unknown -> fresh subprocess JSON restore)
          + second physical family (weight = mass * gravity -> potential_energy)!
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.world.causal_world import DimensionError
from concept.world.principle_engine import (
    CausalReasoner,
    DIM_ACCEL,
    DIM_DENSITY,
    DIM_ENERGY,
    DIM_FORCE,
    DIM_LENGTH,
    DIM_MASS,
    DIM_VOLUME,
    DimQuantity,
    ExecutablePrinciple,
    UnifiedEntity,
    acquire_and_ground_law,
)


def _buoyancy_classifier(args: dict) -> str:
    rho_obj = args["density"].value
    rho_fluid = args["fluid_density"].value
    return "floats" if rho_obj < rho_fluid else ("sinks" if rho_obj > rho_fluid else "neutrally_buoyant")


def main() -> None:
    # --- Gate A: Dimensional Algebra ---
    dim_checks = {
        "mass_div_vol_is_density": DIM_MASS.div(DIM_VOLUME).matches(DIM_DENSITY),
        "mass_mul_accel_is_force": DIM_MASS.mul(DIM_ACCEL).matches(DIM_FORCE),
        "force_mul_len_is_energy": DIM_FORCE.mul(DIM_LENGTH).matches(DIM_ENERGY),
    }
    incompat_rejected = False
    try:
        DimQuantity(1.0, DIM_MASS).add(DimQuantity(2.0, DIM_LENGTH))
    except DimensionError:
        incompat_rejected = True
    dim_checks["incompatible_add_rejected"] = incompat_rejected
    Path("docs/concept_executable_physical_principles.json").write_text(json.dumps(dim_checks, indent=2), encoding="utf-8")

    # --- Setup unified world (ALL props including distractors live in ONE flat dict!) ---
    lib = CognitiveTokenLibrary()
    reasoner = CausalReasoner(lib)
    env_water = {
        "fluid_density": DimQuantity(1000.0, DIM_DENSITY, "supplied_fact"),
        "gravity": DimQuantity(9.81, DIM_ACCEL, "supplied_fact"),
        "ambient_temp_note": "room_temp",
    }
    reasoner.add_entity(UnifiedEntity("ZORB_001", "concept:entity/unfamiliar", {
        "mass": DimQuantity(0.6, DIM_MASS, "observed"),
        "volume": DimQuantity(0.002, DIM_VOLUME, "observed"),
        "color": "orange",
        "owner": "Alex",
        "brand": "Acme",
    }))
    reasoner.add_entity(UnifiedEntity("ROCK_001", "concept:material/granite", {
        "mass": DimQuantity(2.5, DIM_MASS, "observed"),
        "volume": DimQuantity(0.001, DIM_VOLUME, "observed"),
        "color": "gray",
    }))

    # Register ONLY the buoyancy comparison principle (NO density calculation!)
    reasoner.register_principle(ExecutablePrinciple(
        principle_id="pr:buoyancy_cmp",
        output_name="buoyancy",
        inputs=(("density", DIM_DENSITY), ("fluid_density", DIM_DENSITY)),
        output_dim=None,
        classifier=_buoyancy_classifier,
        epistemic_status="supplied_principle",
        cost=1,
    ))

    # --- Gate C Stage 2: BEFORE learning ---
    before_zorb = reasoner.query("ZORB_001", "buoyancy", env_props=env_water)
    assert before_zorb.status == "unknown"

    # --- Gate C Stage 3 & 4: Autonomous discovery & grounding of density law ---
    density_demos = [
        ({"mass": 6, "volume": 2}, 3),
        ({"mass": 10, "volume": 5}, 2),
        ({"mass": 12, "volume": 3}, 4),
        ({"mass": 8, "volume": 4}, 2),
    ]
    density_val = [({"mass": 15, "volume": 3}, 5), ({"mass": 3, "volume": 2}, 1.5)]
    pr_rho, st_rho, c_rho = acquire_and_ground_law(
        density_demos, density_val,
        var_names=("mass", "volume"), output_name="density",
        input_dims=(DIM_MASS, DIM_VOLUME), output_dim=DIM_DENSITY,
        token_id="tok:learned_density", principle_id="pr:acquired_density",
        token_lib=lib, max_depth=1,
    )
    assert pr_rho is not None and st_rho == "promoted_validated"
    reasoner.register_principle(pr_rho)

    # --- Gate C Stage 5: AFTER learning ---
    after_zorb = reasoner.query("ZORB_001", "buoyancy", env_props=env_water)
    after_rock = reasoner.query("ROCK_001", "buoyancy", env_props=env_water)

    # --- Gate B: Counterfactual & dependency-derived relevance from ONE flat dict ---
    cf_mass = reasoner.counterfactual("ZORB_001", "buoyancy", {"mass": DimQuantity(3.0, DIM_MASS, "observed")}, env_props=env_water)
    cf_color = reasoner.counterfactual("ZORB_001", "buoyancy", {"color": "purple", "owner": "Sam"}, env_props=env_water)

    # --- Gate C Stage 6: Causal ablation ---
    removed_n = reasoner.remove_principle_for_token("tok:learned_density")
    ablated_zorb = reasoner.query("ZORB_001", "buoyancy", env_props=env_water)
    reasoner.register_principle(pr_rho)
    restored_zorb = reasoner.query("ZORB_001", "buoyancy", env_props=env_water)

    # --- Gate C Stage 7: Fresh subprocess JSON restore (zero PyTorch!) ---
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "world_lib.json"
        n_bytes = lib.save_json(jp)
        sub_code = (
            "import json, sys\n"
            "from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary\n"
            "from concept.world.principle_engine import CausalReasoner, ExecutablePrinciple, UnifiedEntity, DimQuantity, DIM_MASS, DIM_VOLUME, DIM_DENSITY\n"
            "lib = CognitiveTokenLibrary.load_json(sys.argv[1])\n"
            "r = CausalReasoner(lib)\n"
            "r.register_principle(ExecutablePrinciple('pr:buoy', 'buoyancy', (('density', DIM_DENSITY), ('fluid_density', DIM_DENSITY)), None, classifier=lambda a: 'floats' if a['density'].value < a['fluid_density'].value else 'sinks'))\n"
            "r.register_principle(ExecutablePrinciple('pr:rho', 'density', (('mass', DIM_MASS), ('volume', DIM_VOLUME)), DIM_DENSITY, token_id='tok:learned_density', token_param_map=('mass', 'volume'), epistemic_status='acquired_validated'))\n"
            "r.add_entity(UnifiedEntity('UNSEEN_CUBE', 'concept:entity/cube', {'mass': DimQuantity(1.2, DIM_MASS), 'volume': DimQuantity(0.004, DIM_VOLUME), 'color': 'blue'}))\n"
            "qr = r.query('UNSEEN_CUBE', 'buoyancy', env_props={'fluid_density': DimQuantity(1000.0, DIM_DENSITY)})\n"
            "print(json.dumps({'status': qr.status, 'value': qr.value, 'relevant': qr.relevant_leaf_props, 'used_tok': qr.trace[0].get('token_call'), 'torch': 'torch' in sys.modules}))\n"
        )
        cross_res = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp)], capture_output=True, text=True, check=True).stdout.strip())

    # --- Second Physical Family: weight = mass * gravity -> potential_energy = weight * height ---
    w_demos = [({"mass": 2, "gravity": 10}, 20), ({"mass": 3, "gravity": 5}, 15), ({"mass": 4, "gravity": 10}, 40)]
    w_val = [({"mass": 5, "gravity": 2}, 10)]
    pr_w, st_w, c_w = acquire_and_ground_law(
        w_demos, w_val,
        var_names=("mass", "gravity"), output_name="weight",
        input_dims=(DIM_MASS, DIM_ACCEL), output_dim=DIM_FORCE,
        token_id="tok:learned_weight", principle_id="pr:acquired_weight",
        token_lib=lib, max_depth=1,
    )
    assert pr_w is not None and st_w == "promoted_validated"
    reasoner.register_principle(pr_w)

    # PE via weight * height (acquired weight principle chained into supplied PE!)
    pe_demos = [({"weight": 2, "height": 5}, 10), ({"weight": 3, "height": 4}, 12), ({"weight": 6, "height": 2}, 12)]
    pe_val = [({"weight": 5, "height": 3}, 15)]
    pr_pe, st_pe, _ = acquire_and_ground_law(
        pe_demos, pe_val,
        var_names=("weight", "height"), output_name="potential_energy",
        input_dims=(DIM_FORCE, DIM_LENGTH), output_dim=DIM_ENERGY,
        token_id="tok:learned_pe", principle_id="pr:acquired_pe",
        token_lib=lib, max_depth=1,
    )
    assert pr_pe is not None
    reasoner.register_principle(pr_pe)
    pe_env = dict(env_water)
    pe_env["height"] = DimQuantity(2.0, DIM_LENGTH, "observed")
    pe_res = reasoner.query("ZORB_001", "potential_energy", env_props=pe_env)

    # --- Save artifacts ---
    gate_c = {
        "before_learning_status": before_zorb.status,
        "before_learning_missing": before_zorb.missing_prerequisites,
        "density_discovered_cands": c_rho,
        "density_status": st_rho,
        "density_template": lib.tokens["tok:learned_density"].template.pretty(),
        "after_zorb_value": after_zorb.value,
        "after_zorb_relevant_props": after_zorb.relevant_leaf_props,
        "after_zorb_trace": after_zorb.trace,
        "after_rock_value": after_rock.value,
        "ablated_removed_count": removed_n,
        "ablated_status": ablated_zorb.status,
        "restored_value": restored_zorb.value,
        "serialized_json_bytes": n_bytes,
        "cross_process_unseen_cube": cross_res,
        "second_family_weight_status": st_w,
        "zorb_potential_energy_j": pe_res.value.value if isinstance(pe_res.value, DimQuantity) else None,
        "zorb_pe_trace_tokens": [t.get("token_call") for t in pe_res.trace],
    }
    Path("docs/concept_learned_density_integration.json").write_text(json.dumps(gate_c, indent=2), encoding="utf-8")
    Path("docs/concept_counterfactual_dependency_reasoning.json").write_text(json.dumps({"cf_mass": cf_mass, "cf_color": cf_color}, indent=2), encoding="utf-8")
    Path("docs/concept_autoresearch_cycle24.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_24",
        "gate_a_dimensions": dim_checks,
        "gate_c_learned_density": gate_c,
        "counterfactuals": {"cf_mass": cf_mass, "cf_color": cf_color},
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")

    print("=== Gate A: Dimensional Algebra ===")
    print(dim_checks)
    print("=== Gate C: Decisive 7-Stage Learned-Density Integration ===")
    print(f"BEFORE={before_zorb.status} (missing={before_zorb.missing_prerequisites})")
    print(f"LEARN ={lib.tokens['tok:learned_density'].template.pretty()} ({c_rho}c, {st_rho})")
    print(f"AFTER =ZORB:{after_zorb.value} | ROCK:{after_rock.value} | relevant={after_zorb.relevant_leaf_props}")
    print(f"ABLATE={ablated_zorb.status} -> RESTORE={restored_zorb.value}")
    print(f"CROSS ={cross_res}")
    print(f"2ND FAM (PE): {pe_res.value.value} J | tokens_used={gate_c['zorb_pe_trace_tokens']}")
    print(f"CF: mass_0.6->3.0 changed={cf_mass['changed']} ({cf_mass['before_value']}->{cf_mass['after_value']}) | color changed={cf_color['changed']}")


if __name__ == "__main__":
    main()
