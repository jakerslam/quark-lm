"""Household energy reasoning using an acquired multiplication family."""

from fractions import Fraction as F
from hashlib import sha256
from itertools import permutations
from pathlib import Path

from concept.quantitative.bottom_up_synth import synthesize_bottom_up
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.world.knowledge_engine import ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec


# Dimension order is energy, time, currency. Wh is the energy unit used here.
DIMENSIONS = {"W": (1, -1, 0), "h": (0, 1, 0), "Wh": (1, 0, 0),
              "USD/Wh": (-1, 0, 1), "USD": (0, 0, 1)}


def dimension(node, scope):
    if isinstance(node, ParamVar):
        return scope[node.name]
    if not isinstance(node, ExprNode):
        if isinstance(node, (int, F)):
            return (0, 0, 0)
        raise ValueError("unsupported")
    a, b = (dimension(n, scope) for n in node.args)
    if node.op in ("ADD", "SUB") and a == b:
        return a
    if node.op == "MUL":
        return tuple(x + y for x, y in zip(a, b))
    if node.op == "DIV":
        return tuple(x - y for x, y in zip(a, b))
    raise ValueError("incompatible_dimensions")


def run(index, package_path: Path) -> dict:
    engine_file = Path(__file__).resolve().parents[1] / "world/knowledge_engine.py"
    before = sha256(engine_file.read_bytes()).hexdigest()
    lib = index.lib
    candidates = []
    for fid, family in index.families.items():
        if len(family.inputs) != 1 or len(family.parameters) != 1:
            continue
        tok = lib.tokens[fid]
        if all(eval_math_expr(ExprNode("CALL", (fid, x, k)), {}, lib) == x * k
               for x, k in ((2, 3), (4, 7), (F(1, 2), -2))):
            candidates.append(fid)
    if not candidates:
        return {"status": "blocked", "reason": "no_acquired_product_family"}
    fid = sorted(candidates)[0]
    family = index.families[fid]
    eng = MultiDomainKnowledgeEngine(lib)
    bindings = []
    tasks = [
        ("energy", ("power", "duration"), ("W", "h"), "Wh", [(20, 3, 60), (7, 4, 28)], (35, 2, 70)),
        ("cost", ("energy", "tariff"), ("Wh", "USD/Wh"), "USD",
         [(100, F(1, 5000), F(1, 50)), (300, F(1, 2500), F(3, 25))],
         (250, F(1, 5000), F(1, 20))),
    ]
    for goal, names, units, out_unit, examples, held in tasks:
        valid = []
        for order in permutations(range(2)):
            scope = {p: DIMENSIONS[units[i]] for p, i in zip(family.inputs + family.parameters, order)}
            try:
                if dimension(lib.tokens[fid].template, scope) != DIMENSIONS[out_unit]:
                    continue
            except ValueError:
                continue
            if all(eval_math_expr(ExprNode("CALL", (fid, *(row[i] for i in order))), {}, lib) == row[2]
                   for row in examples):
                valid.append(order)
        if not valid:
            bindings.append({"goal": goal, "status": "no_compatible_binding"})
            continue
        order = valid[0]
        expr = ExprNode("CALL", (fid, *(ParamVar(names[i], "number") for i in order)))
        held_ok = eval_math_expr(expr, dict(zip(names, held[:2])), lib) == held[2]
        baseline = synthesize_bottom_up(
            [(dict(zip(names, row[:2])), row[2]) for row in examples],
            var_names=names, const_pool=(), max_depth=1, max_candidates=100)
        if not held_ok:
            continue
        eng.register_principle(PrincipleSpec(
            f"pr:household:{goal}", "household_energy", goal, out_unit,
            tuple(PrincipleInput(n, u) for n, u in zip(names, units)) + (PrincipleInput("operational", "bool"),), expr=expr,
            conditions=(("operational", "==true"),), epistemic_status="acquired_validated",
        ))
        bindings.append({"goal": goal, "status": "validated", "family": fid, "order": order,
                         "heldout": held_ok, "baseline_candidates": baseline.candidates_evaluated,
                         "transfer_bindings_checked": 2, "expression": expr.to_dict()})
    for entity, power, duration, operational in (
        ("lamp", 20, 3, True), ("fan", 50, 2, True), ("meter", None, 2, True), ("off_lamp", 20, 3, False)
    ):
        props = {"duration": ExactQty(F(duration), "h"), "operational": ExactQty(operational, "bool"),
                 "tariff": ExactQty(F(1, 5000), "USD/Wh")}
        if power is not None:
            props["power"] = ExactQty(F(power), "W")
        eng.add_entity(entity, props)
        eng.add_relation("house", "has_device", entity)
    package_path.parent.mkdir(parents=True, exist_ok=True)
    size = eng.save_package(package_path)
    restored = MultiDomainKnowledgeEngine.load_package(package_path)
    rows = []
    known = F(0)
    unknown = []
    for entity in restored.get_relations("house", "has_device"):
        energy = restored.query(entity, "energy")
        cost = restored.query(entity, "cost")
        if cost.status == "derived" and cost.value:
            known += cost.value.value
        elif cost.status != "inapplicable":
            unknown.append(entity)
        rows.append({"entity": entity, "energy_status": energy.status, "cost_status": cost.status,
                     "cost": str(cost.value.value) if cost.value else None,
                     "tokens_called": cost.tokens_called, "trace": cost.trace, "missing": cost.missing})
    return {"status": "completed", "engine_hash_before": before,
            "engine_hash_after": sha256(engine_file.read_bytes()).hexdigest(), "package_bytes": size,
            "bindings": bindings, "devices": rows, "known_cost_usd": str(known), "unknown_devices": unknown,
            "complete_total": None if unknown else str(known),
            "checks": {"known_cost": known == F(4, 125), "unknown_preserved": unknown == ["meter"],
                       "disabled_blocked": rows[-1]["cost_status"] == "inapplicable",
                       "family_executed": all(fid in r["tokens_called"] for r in rows[:2])},
            "sources": ["https://www.eia.gov/energyexplained/electricity/measuring-electricity.php",
                        "https://www.nist.gov/pml/special-publication-330/sp-330-section-2"]}
