"""Quark Concept — AutoResearch Cycle 25: Multi-Domain World Intelligence & Knowledge Expansion.

Executes ALL 3 mandatory gates on ONE shared `MultiDomainKnowledgeEngine` (zero PyTorch, zero Core):
  Gate A: Multi-entity `CUP_01 --contains--> WATER_01`, enforced applicability conditions,
          COMPLETE pure-JSON persistence (no manual principle reconstruction on reload!)
  Gate B: Autonomous relationship discovery in Chemistry, Economics, and Electricity
  Gate C: Practical cross-domain composition (Electricity x Economics = operating_cost),
          token ablation, and O(1) scaling across 0..1,000 unrelated principles!
"""

from __future__ import annotations

from fractions import Fraction
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

from concept.tokens.anti_unify import ExprNode
from concept.world.knowledge_engine import (
    ExactQty,
    MultiDomainKnowledgeEngine,
    PrincipleInput,
    PrincipleSpec,
)


def main() -> None:
    eng = MultiDomainKnowledgeEngine()

    # =====================================================================
    # Gate A: Everyday Multi-Entity Reasoning (`CUP_01 --contains--> WATER_01`)
    # =====================================================================
    eng.add_entity("CUP_01", {"capacity": ExactQty(Fraction(1, 2000), "m^3", "observed")})
    eng.add_entity("ZERO_CUP", {"capacity": ExactQty(Fraction(0), "m^3", "observed")})
    eng.add_entity("WATER_01", {"density": ExactQty(Fraction(1000), "kg/m^3", "supplied_fact")})
    eng.add_relation("CUP_01", "contains", "WATER_01")
    eng.add_relation("ZERO_CUP", "contains", "WATER_01")
    eng.register_principle(PrincipleSpec(
        principle_id="pr:contained_mass",
        domain="everyday",
        output_name="contained_mass",
        output_unit="kg",
        inputs=(PrincipleInput("capacity", "m^3"), PrincipleInput("density", "kg/m^3", rel_via="contains")),
        expr=ExprNode("MUL", (ExprNode("VAR", ("capacity",)), ExprNode("VAR", ("density",)))),
        conditions=(("capacity", ">0"),),
    ))
    cup_res = eng.query("CUP_01", "contained_mass")
    zero_res = eng.query("ZERO_CUP", "contained_mass")
    everyday_out = {
        "cup_status": cup_res.status,
        "cup_mass_kg": str(cup_res.value.value) if cup_res.value else None,
        "zero_cup_status": zero_res.status,
        "zero_cup_failed_condition": zero_res.failed_condition,
    }
    Path("docs/concept_everyday_reasoning.json").write_text(json.dumps(everyday_out, indent=2), encoding="utf-8")
    print(f"=== Gate A: Everyday Multi-Entity === CUP={cup_res.value.value} kg | ZERO_CUP={zero_res.status} ({zero_res.failed_condition})")

    # =====================================================================
    # Gate B: Autonomous Discovery in Chemistry, Economics & Electricity
    # =====================================================================
    # 1. Chemistry: discover moles = mass / molar_mass, chain with concentration = moles / volume
    sp_mol, st_mol, c_mol = eng.teach_relationship(
        [({"mass": 12, "molar_mass": 4}, 3), ({"mass": 10, "molar_mass": 5}, 2), ({"mass": 18, "molar_mass": 6}, 3)],
        [({"mass": 20, "molar_mass": 4}, 5), ({"mass": 9, "molar_mass": 2}, Fraction(9, 2))],
        domain="chemistry", var_names=("mass", "molar_mass"), input_units=("g", "g/mol"),
        output_name="moles", output_unit="mol", token_id="tok:chem_moles", principle_id="pr:chem_moles",
        conditions=(("molar_mass", ">0"),),
    )
    eng.register_principle(PrincipleSpec(
        principle_id="pr:chem_conc", domain="chemistry", output_name="concentration", output_unit="mol/L",
        inputs=(PrincipleInput("moles", "mol"), PrincipleInput("volume", "L")),
        expr=ExprNode("DIV", (ExprNode("VAR", ("moles",)), ExprNode("VAR", ("volume",)))),
        conditions=(("volume", ">0"),),
    ))
    eng.add_entity("SOL_NaCl", {
        "mass": ExactQty(Fraction(117, 2), "g"),
        "molar_mass": ExactQty(Fraction(117, 2), "g/mol"),  # 58.5 g/mol -> exact 1 mol
        "volume": ExactQty(Fraction(2), "L"),               # -> exact 1/2 mol/L
    })
    chem_res = eng.query("SOL_NaCl", "concentration")
    chem_out = {
        "moles_status": st_mol, "moles_cands": c_mol,
        "conc_status": chem_res.status, "conc_mol_L": str(chem_res.value.value) if chem_res.value else None,
        "tokens_called": chem_res.tokens_called,
    }
    Path("docs/concept_chemistry_intelligence.json").write_text(json.dumps(chem_out, indent=2), encoding="utf-8")
    print(f"=== Gate B1: Chemistry === conc={chem_res.value.value} mol/L | tokens={chem_res.tokens_called}")

    # 2. Economics: discover revenue = qty * unit_price, chain with profit = revenue - total_cost
    sp_rev, st_rev, c_rev = eng.teach_relationship(
        [({"qty": 3, "unit_price": 4}, 12), ({"qty": 5, "unit_price": 2}, 10), ({"qty": 4, "unit_price": 5}, 20)],
        [({"qty": 6, "unit_price": 3}, 18), ({"qty": Fraction(12, 5), "unit_price": Fraction(1, 5)}, Fraction(12, 25))],
        domain="economics", var_names=("qty", "unit_price"), input_units=("1", "$"),
        output_name="revenue", output_unit="$", token_id="tok:econ_revenue", principle_id="pr:econ_revenue",
    )
    eng.register_principle(PrincipleSpec(
        principle_id="pr:econ_profit", domain="economics", output_name="profit", output_unit="$",
        inputs=(PrincipleInput("revenue", "$"), PrincipleInput("total_cost", "$")),
        expr=ExprNode("SUB", (ExprNode("VAR", ("revenue",)), ExprNode("VAR", ("total_cost",)))),
    ))
    eng.add_entity("PROD_WIDGET", {
        "qty": ExactQty(Fraction(10), "1"),
        "unit_price": ExactQty(Fraction(15, 2), "$"),
        "total_cost": ExactQty(Fraction(50), "$"),
    })
    econ_res = eng.query("PROD_WIDGET", "profit")
    econ_cf = eng.counterfactual("PROD_WIDGET", "profit", {"unit_price": ExactQty(Fraction(4), "$")})
    econ_out = {
        "rev_status": st_rev, "rev_cands": c_rev,
        "profit": str(econ_res.value.value) if econ_res.value else None,
        "cf_lower_price": econ_cf,
        "tokens_called": econ_res.tokens_called,
    }
    Path("docs/concept_economic_intelligence.json").write_text(json.dumps(econ_out, indent=2), encoding="utf-8")
    print(f"=== Gate B2: Economics === profit=${econ_res.value.value} | cf=${econ_cf['after']} | tokens={econ_res.tokens_called}")

    # 3. Electricity: discover power = voltage * current
    sp_pow, st_pow, c_pow = eng.teach_relationship(
        [({"voltage": 10, "current": 2}, 20), ({"voltage": 5, "current": 3}, 15), ({"voltage": 12, "current": 4}, 48)],
        [({"voltage": 120, "current": 5}, 600)],
        domain="electricity", var_names=("voltage", "current"), input_units=("V", "A"),
        output_name="power", output_unit="W", token_id="tok:elec_power", principle_id="pr:elec_power",
    )

    # =====================================================================
    # Gate C: Cross-Domain Composition (Electricity x Economics = operating_cost!)
    # =====================================================================
    eng.register_principle(PrincipleSpec(
        principle_id="pr:elec_energy_wh", domain="electricity", output_name="energy_wh", output_unit="Wh",
        inputs=(PrincipleInput("power", "W"), PrincipleInput("duration", "h")),
        expr=ExprNode("MUL", (ExprNode("VAR", ("power",)), ExprNode("VAR", ("duration",)))),
        conditions=(("duration", ">=0"),),
    ))
    eng.register_principle(PrincipleSpec(
        principle_id="pr:unit_wh_to_kwh", domain="electricity", output_name="energy_kwh", output_unit="kWh",
        inputs=(PrincipleInput("energy_wh", "Wh"),),
        expr=ExprNode("DIV", (ExprNode("VAR", ("energy_wh",)), ExprNode("CONST", (1000,)))),
    ))
    eng.register_principle(PrincipleSpec(
        principle_id="pr:cross_operating_cost", domain="cross_domain", output_name="operating_cost", output_unit="$",
        inputs=(PrincipleInput("energy_kwh", "kWh"), PrincipleInput("energy_price", "$/kWh")),
        expr=ExprNode("MUL", (ExprNode("VAR", ("energy_kwh",)), ExprNode("VAR", ("energy_price",)))),
    ))
    eng.add_entity("HEATER_01", {
        "voltage": ExactQty(Fraction(120), "V"),
        "current": ExactQty(Fraction(5), "A"),
        "duration": ExactQty(Fraction(4), "h"),
        "energy_price": ExactQty(Fraction(1, 5), "$/kWh"),  # $0.20/kWh -> exact 12/25 = $0.48!
    })
    cross_res = eng.query("HEATER_01", "operating_cost")
    domains_used = list(dict.fromkeys(step["domain"] for step in cross_res.trace))

    # Causal ablation: remove tok:elec_power -> operating_cost MUST become unknown!
    eng.remove_principle_for_token("tok:elec_power")
    ablated = eng.query("HEATER_01", "operating_cost")
    assert sp_pow is not None
    eng.register_principle(sp_pow)

    # Complete pure-JSON persistence & fresh-subprocess restore (NO manual reconstruction!)
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "world_pkg.json"
        n_bytes = eng.save_package(jp)
        sub_code = (
            "import json, sys\n"
            "from concept.world.knowledge_engine import MultiDomainKnowledgeEngine\n"
            "E = MultiDomainKnowledgeEngine.load_package(sys.argv[1])\n"
            "q = E.query('HEATER_01', 'operating_cost')\n"
            "c = E.query('SOL_NaCl', 'concentration')\n"
            "print(json.dumps({'cost': str(q.value.value), 'cost_toks': q.tokens_called, 'conc': str(c.value.value), 'torch': 'torch' in sys.modules}))\n"
        )
        restored = json.loads(subprocess.run([sys.executable, "-c", sub_code, str(jp)], capture_output=True, text=True, check=True).stdout.strip())

    # Unrelated knowledge scaling (0, 10, 100, 1000 unrelated principles -> O(1) lookup!)
    scale_rows = []
    for n_unrel in (0, 10, 100, 1000):
        se = MultiDomainKnowledgeEngine(eng.lib)
        for pid, sp in eng.principles.items():
            se.register_principle(sp)
        for eid, props in eng.entities.items():
            se.add_entity(eid, props)
        for i in range(n_unrel):
            se.register_principle(PrincipleSpec(
                principle_id=f"unrel:{i}", domain="unrelated", output_name=f"dummy_out_{i}", output_unit="1",
                inputs=(PrincipleInput(f"x_{i}", "1"),),
                expr=ExprNode("ADD", (ExprNode("VAR", (f"x_{i}",)), 1)),
            ))
        t0 = time.perf_counter()
        qr = se.query("HEATER_01", "operating_cost")
        ms = (time.perf_counter() - t0) * 1000.0
        scale_rows.append({"unrelated_principles": n_unrel, "principles_examined": qr.principles_examined, "latency_ms": round(ms, 3), "value": str(qr.value.value)})

    cross_out = {
        "operating_cost_exact": str(cross_res.value.value),
        "operating_cost_usd": float(cross_res.value.value),
        "domains_chained": domains_used,
        "tokens_called": cross_res.tokens_called,
        "ablated_status": ablated.status,
        "trace": cross_res.trace,
    }
    Path("docs/concept_cross_domain_composition.json").write_text(json.dumps(cross_out, indent=2), encoding="utf-8")
    Path("docs/concept_grounded_persistence.json").write_text(json.dumps({"serialized_bytes": n_bytes, "restored_subprocess": restored}, indent=2), encoding="utf-8")
    Path("docs/concept_world_knowledge_scaling.json").write_text(json.dumps({"rows": scale_rows}, indent=2), encoding="utf-8")
    Path("docs/concept_autoresearch_cycle25.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_25",
        "everyday": everyday_out,
        "chemistry": chem_out,
        "economics": econ_out,
        "cross_domain": cross_out,
        "persistence": {"serialized_bytes": n_bytes, "restored": restored},
        "scaling": scale_rows,
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }, indent=2), encoding="utf-8")

    print(f"=== Gate C: Cross-Domain (Electricity x Economics) ===")
    print(f"cost={cross_res.value.value} (${float(cross_res.value.value):.2f}) | domains={domains_used} | toks={cross_res.tokens_called} | ablated={ablated.status}")
    print(f"Full JSON restore ({n_bytes} B, ZERO manual reconstruction): {restored}")
    print(f"O(1) Scaling (0->1000 unrelated): {[(r['unrelated_principles'], r['principles_examined']) for r in scale_rows]}")


if __name__ == "__main__":
    main()
