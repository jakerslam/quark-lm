"""Acquire, generalize and exercise independently synthesized capabilities."""

from __future__ import annotations

from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

from concept.quantitative.bottom_up_synth import synthesize_bottom_up, validate_and_register_token
from concept.quantitative.engine import eval_math_expr
from concept.tokens.abstraction import FamilyIndex, scoped, learn_composition, infer_operations
from concept.tokens.anti_unify import ExprNode
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary


def observations(fn, xs):
    return [({"x": x}, fn(x)) for x in xs]


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def printable(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, dict):
        return {str(k): printable(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [printable(v) for v in value]
    return value


def acquire_families(path: Path) -> tuple[FamilyIndex, dict]:
    start = time.perf_counter()
    lib = CognitiveTokenLibrary()
    sources, validation, records = {}, {}, []
    # These are independent observations of specific capabilities. Family
    # membership is determined by the discovered AST, not the role labels.
    tasks = [
        ("stock_adjust", lambda x: x + 2),
        ("calendar_shift", lambda x: x + 5),
        ("temperature_offset", lambda x: x + 9),
        ("length_scale", lambda x: 2 * x),
        ("cost_scale", lambda x: 3 * x),
        ("volume_scale", lambda x: 4 * x),
        ("sensor_a", lambda x: 2 * x + 5),
        ("sensor_b", lambda x: 3 * x + 7),
        ("sensor_c", lambda x: 4 * x + 9),
    ]
    for role, fn in tasks:
        demos = observations(fn, (2, 4, 8, 11))
        held = observations(fn, (F(1, 2), -3, 13))
        result = synthesize_bottom_up(demos, var_names=("x",), const_pool=tuple(range(1, 10)),
                                      max_depth=2, max_candidates=60000, max_bank_per_level=100)
        tid = f"tok:source:{role}"
        status = "discovery_failed"
        if result.expr is not None:
            status = validate_and_register_token(lib, tid, scoped(result.expr), ("x",), held,
                                                 provenance=f"grounded:{role}", strict=True)
        if status == "promoted_validated":
            sources[tid] = (("x",), role)
            validation[tid] = held
        records.append({"id": tid, "status": status, "candidates": result.candidates_evaluated,
                        "expression": result.expr.to_dict() if result.expr else None,
                        "training_hash": digest(demos), "validation_hash": digest(held)})
    index = FamilyIndex(lib)
    t0 = time.perf_counter()
    discovery = index.discover(sources, validation)
    discovery_seconds = time.perf_counter() - t0
    index.save(path)
    source_only = {"schema": 1, "tokens": [lib.tokens[t].to_dict() for t in sources], "families": []}
    source_bytes = len((json.dumps(source_only, indent=2) + "\n").encode())
    storage = {"source_library_bytes": source_bytes, "family_library_bytes": path.stat().st_size,
               "instance_templates_rewritten": 0,
               "note": "Specific templates are retained. Node savings are a projected shared encoding, not actual file compression."}
    restored = FamilyIndex.load(path)
    checks = []
    targets = [
        ("offset_17", lambda x: x + 17),
        ("offset_negative", lambda x: x - 4),
        ("offset_fraction", lambda x: x + F(3, 2)),
        ("scale_11", lambda x: 11 * x),
        ("scale_fraction", lambda x: F(3, 2) * x),
        ("affine_new", lambda x: 7 * x - 4),
    ]
    for name, fn in targets:
        demos = observations(fn, (2, 5, 8))
        candidates = restored.retrieve(("x",), demos)
        unique = sorted((r for r in candidates if r["status"] == "unique"),
                        key=lambda r: (len(restored.families[r["family"]].parameters), r["family"]))
        selected = unique[0] if unique else None
        trace = []
        outputs = []
        if selected:
            family = restored.families[selected["family"]]
            for x in (F(-7, 2), 0, 19):
                args = (x, *(selected["binding"][p] for p in family.parameters))
                outputs.append(eval_math_expr(ExprNode("CALL", (family.token_id, *args)), {}, restored.lib, _trace=trace))
        checks.append({"task": name, "selected": selected, "compatible_families": len(unique),
                       "correct": bool(selected) and outputs == [fn(x) for x in (F(-7, 2), 0, 19)],
                       "outputs": outputs, "trace": trace, "partition_hash": digest(demos)})
    from concept.tokens.abstraction import infer
    family = next(iter(restored.families.values()), None)
    edge = {}
    if family:
        tpl = restored.lib.tokens[family.token_id].template
        edge["insufficient"] = infer(tpl, family.inputs, family.parameters, [], restored.lib)[0]
        edge["single"] = infer(tpl, family.inputs, family.parameters, [({"x": 3}, 10)], restored.lib)[0]
        edge["contradictory"] = infer(tpl, family.inputs, family.parameters,
                                      [({"x": 3}, 10), ({"x": 3}, 11)], restored.lib)[0]
    report = {"sources": records, "discovery": discovery, "families": [f.to_dict() for f in restored.families.values()],
              "templates": {fid: restored.lib.tokens[fid].template.to_dict() for fid in restored.families},
              "unseen": checks, "edge_cases": edge, "restored": True,
              "discovery_seconds": discovery_seconds, "total_seconds": time.perf_counter() - start,
              "persistent_bytes": path.stat().st_size, "storage": storage}
    return restored, printable(report)


def composition_experiment(index: FamilyIndex) -> dict:
    lib = index.lib
    specs = [
        (("tok:source:length_scale", "tok:source:calendar_shift"), lambda x: 2 * (x + 5)),
        (("tok:source:cost_scale", "tok:source:temperature_offset"), lambda x: 3 * (x + 9)),
    ]
    programs = []
    records = []
    for ops, fn in specs:
        result = synthesize_bottom_up(observations(fn, (2, 4, 8, 11)), var_names=("x",),
                                      const_pool=(), ops=(), token_lib=lib, max_depth=2, max_candidates=1000)
        records.append({"expression": result.expr.to_dict() if result.expr else None,
                        "candidates": result.candidates_evaluated})
        if result.expr:
            programs.append(scoped(result.expr))
    validation = [(ops, x, fn(x)) for ops, fn in specs for x in (F(1, 2), -3, 13)]
    tid = learn_composition(programs, "x", lib, validation)
    held = lambda x: 4 * (x + 2)
    status, bindings = ("unavailable", [])
    if tid:
        operations = [f"tok:source:{n}" for n in ("stock_adjust", "calendar_shift", "temperature_offset",
                                                  "length_scale", "cost_scale", "volume_scale")]
        status, bindings = infer_operations(tid, ("x",), ("outer", "inner"),
                                             [(x, held(x)) for x in (2, 5, 8)], lib, operations)
    trace = []
    outputs = []
    if status == "unique":
        outputs = [eval_math_expr(ExprNode("CALL", (tid, x, *bindings[0])), {}, lib, _trace=trace)
                   for x in (F(-1, 2), 0, 19)]
    return printable({"programs": records, "token": tid, "status": status, "bindings": bindings,
                      "template": lib.tokens[tid].template.to_dict() if tid else None,
                      "outputs": outputs, "correct": outputs == [held(x) for x in (F(-1, 2), 0, 19)],
                      "trace": trace})


def marginal_reuse(index: FamilyIndex) -> dict:
    """Additional controlled fork experiment using inferred, unseen bindings."""
    from copy import deepcopy
    from concept.quantitative.bottom_up_synth import validate_and_register_token
    from concept.quantitative.lazy_search import Budget, search, shallow_composition_search
    from concept.tokens.anti_unify import ParamVar

    rows = []
    for k, multiplier in ((17, 2), (-4, 3), (11, 5)):
        fork = deepcopy(index)
        demos = observations(lambda x: x + k, (2, 5, 8))
        t = time.perf_counter()
        candidates = fork.retrieve(("x",), demos)
        candidates = sorted((r for r in candidates if r["status"] == "unique"),
                            key=lambda r: len(fork.families[r["family"]].parameters))
        if not candidates:
            rows.append({"offset": k, "status": "no_binding"})
            continue
        result = candidates[0]
        family = fork.families[result["family"]]
        args = tuple(int(result["binding"][p]) for p in family.parameters)
        template = ExprNode("CALL", (family.token_id, ParamVar("x", "number"), *args))
        tid = f"tok:marginal:{k}"
        held = observations(lambda x: x + k, (F(1, 2), -9, 21))
        budget = Budget(candidates=600, primitives=50000)
        status = validate_and_register_token(fork.lib, tid, template, ("x",), held,
                                             provenance="validated_inferred_binding", on_op=budget.operation, strict=True)
        acquisition_seconds = time.perf_counter() - t
        ids = [t for t in index.lib.tokens if t.startswith("tok:source:")]
        downstream = [({"x": x, "y": y}, multiplier * (x + k) * y)
                      for x, y in ((2, 3), (5, 7), (8, 4), (11, 2))]
        independent = [({"x": x, "y": y}, multiplier * (x + k) * y)
                       for x, y in ((F(1, 2), 9), (-7, 3), (19, -2))]
        comparisons = {}
        for label, lib, available in (("control", index.lib, ids), ("fork", fork.lib, [tid, *ids])):
            b = Budget(candidates=600, primitives=50000)
            expr = search(downstream, ("x", "y"), lib, available, b, depth=3, bank_limit=40, schedule="cost")
            trace = []
            correct = expr is not None and all(eval_math_expr(expr, env, lib, _trace=trace, _on_op=b.operation) == y
                                                for env, y in independent)
            comparisons[label] = {"correct": correct, "budget": b.snapshot(), "trace": trace,
                                  "expression": expr.to_dict() if expr else None,
                                  "new_token_executed": any(op == "CALL" and v.startswith(tid + "(") for op, v in trace)}
        # A separate exploratory follow-up uses a bounded shallow grammar and a
        # different downstream task. The original harder comparison remains above.
        shallow_demos = [({"x": x, "y": y}, (x + k) * y)
                         for x, y in ((2, 3), (5, 7), (8, 4), (11, 2))]
        shallow_held = [({"x": x, "y": y}, (x + k) * y)
                        for x, y in ((F(1, 2), 9), (-7, 3), (19, -2))]
        shallow = {}
        for label, lib, available in (("control", index.lib, ids), ("fork", fork.lib, [tid, *ids])):
            b = Budget(candidates=600, primitives=50000)
            expr = shallow_composition_search(shallow_demos, ("x", "y"), lib, available, b)
            trace = []
            correct = expr is not None and all(eval_math_expr(expr, env, lib, _trace=trace, _on_op=b.operation) == y
                                                for env, y in shallow_held)
            shallow[label] = {"correct": correct, "budget": b.snapshot(), "trace": trace,
                              "expression": expr.to_dict() if expr else None,
                              "new_token_executed": any(op == "CALL" and v.startswith(tid + "(") for op, v in trace)}
        rows.append({"offset": k, "status": status, "binding": result, "token": tid,
                     "acquisition_seconds": acquisition_seconds, "acquisition_budget": budget.snapshot(),
                     "comparisons": comparisons, "exploratory_shallow_followup": shallow})
    return printable({"design": "Supplemental controlled family-binding forks. Same downstream search and budgets.",
                      "rows": rows})
