"""Matched search, interference, and latency experiments for Cycle 28."""

from __future__ import annotations

from dataclasses import asdict
from fractions import Fraction as F
import json
import statistics
import time
import tracemalloc

from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.engine import eval_math_expr
from concept.quantitative.lazy_search import Budget, search
from concept.quantitative.selective_synth import build_descriptor_index, synthesize_selective
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.benchmarks.cycle28_families import observations, digest, printable


def family_solution(index, demos, names, budget):
    start = time.perf_counter()
    budget.retrievals += 1
    results = index.retrieve(names, demos)
    budget.bindings += len(results)
    budget.descriptors += len(results)
    valid = sorted((r for r in results if r["status"] == "unique"),
                   key=lambda r: (len(index.families[r["family"]].parameters), r["family"]))
    if valid:
        r = valid[0]
        f = index.families[r["family"]]
        expr = ExprNode("CALL", (f.token_id, *(ExprNode("VAR", (n,)) for n in names),
                                 *(r["binding"][p] for p in f.parameters)))
        # This is a constructed and evaluated candidate, with the same budget.
        if budget.candidates > 0:
            budget.constructed += 1
            budget.evaluated += 1
            if all(eval_math_expr(expr, e, index.lib, _on_op=budget.operation) == y for e, y in demos):
                budget.generation_seconds += time.perf_counter() - start
                return expr
    budget.generation_seconds += time.perf_counter() - start
    return None


def stress_library(index, size):
    lib = CognitiveTokenLibrary()
    x = ParamVar("x", "number")
    # Fixed useful capabilities precede controlled synthetic distractors.
    useful = [tid for tid in index.lib.tokens if tid.startswith("tok:source:")]
    for tid in useful[:size]:
        lib.register(index.lib.tokens[tid])
    for i in range(max(0, size - len(useful))):
        if i % 4 == 0:
            expr = ExprNode("MUL", (x, 1000 + i))
        elif i % 4 == 1:
            expr = ExprNode("ADD", (ExprNode("MUL", (x, 1000 + i)), 5))
        else:
            expr = ExprNode("ADD", (x, 1000 + i))
        lib.register(CognitiveToken(f"tok:synthetic:{i}", expr, ("x",),
                                    "synthetic_incompatible_role"))
    return lib


def evaluate_mode(mode, lib, behavior, old_desc, family_index, demos, held, names=("x",), schedule="joint"):
    start = time.perf_counter()
    budget = Budget(candidates=250, primitives=20000)
    retrieval = {}
    if mode == "C_cycle27":
        r = synthesize_selective(demos, var_names=names, token_lib=lib, descriptors=old_desc,
                                 mode="adaptive_selective", max_depth=2, max_candidates=250,
                                 max_bank_per_level=20)
        expr = r.expr
        metrics = {"evaluated": r.candidates_evaluated, "primitive_execs": r.prim_executions,
                   "call_execs": r.call_executions, "constructed": r.candidates_constructed,
                   "discarded_without_evaluation": r.candidates_constructed - r.candidates_evaluated,
                   "generation_seconds": r.generation_ms / 1000, "peak_bank": r.peak_bank}
    else:
        ids = []
        if mode == "B_flat":
            ids = list(lib.tokens)
        elif mode in ("D_lazy", "E_hierarchical"):
            ids, retrieval = behavior.retrieve(demos, len(names))
            budget.descriptors += retrieval["visited"]
        expr = None
        if mode == "E_hierarchical":
            expr = family_solution(family_index, demos, names, budget)
        if expr is None:
            expr = search(demos, names, lib, ids, budget, depth=2, bank_limit=20, schedule=schedule,
                          allow_unverified=True)
        metrics = budget.snapshot()
    trace = []
    valid = expr is not None and all(eval_math_expr(expr, e, family_index.lib if mode == "E_hierarchical" and
                      expr.op == "CALL" and str(expr.args[0]).startswith("tok:family:") else lib, _trace=trace) == y
                      for e, y in held)
    return {"correct": valid, "expression": expr.to_dict() if expr else None,
            "metrics": metrics, "retrieval": retrieval, "seconds": time.perf_counter() - start,
            "validation_trace": trace}


def repeated(fn, trials=5):
    fn()  # warmup
    times = []
    last = None
    for _ in range(trials):
        t = time.perf_counter()
        last = fn()
        times.append(time.perf_counter() - t)
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return last, {"median_seconds": statistics.median(times), "p95_seconds": sorted(times)[-1],
                  "trials_seconds": times, "peak_python_bytes": peak, "warmups": 1}


def run(index):
    tasks = [
        ("unseen_offset", lambda x: x + 17),
        ("unseen_composition", lambda x: 2 * (x + 7)),
        ("nonlinear", lambda x: (x + 2) * (x + 2)),
        ("historical_100_target", lambda x: 2 * (x + 2)),
    ]
    rows = []
    for size in (0, 10, 30, 100, 300, 1000):
        lib = stress_library(index, size)
        active_families = index
        if size == 0:
            from concept.tokens.abstraction import FamilyIndex
            active_families = FamilyIndex(lib)
        behavior = BehaviorIndex(lib)
        old_desc, old_ms = build_descriptor_index(lib)
        for name, fn in tasks:
            demos = observations(fn, (2, 5, 8, 11))
            held = observations(fn, (F(1, 2), -3, 19))
            for mode in ("A_foundational", "B_flat", "C_cycle27", "D_lazy", "E_hierarchical"):
                # A sees the same primitives with no callable IDs.
                fn_run = lambda: evaluate_mode(mode, lib, behavior, old_desc, active_families, demos, held)
                result, timing = repeated(fn_run, trials=3)
                rows.append({"size": size, "task": name, "mode": mode,
                             "partition_hash": digest([demos, held]), "result": printable(result),
                             "timing": timing, "index_build_seconds": behavior.build_seconds,
                             "index_bytes": behavior.size_bytes(), "cycle27_descriptor_ms": old_ms,
                             "library_bytes": len(json.dumps([t.to_dict() for t in lib.tokens.values()],
                                                              default=str).encode())})
    # Compare scheduling on the same tasks and the same retrieved library.
    lib = stress_library(index, 30)
    bi = BehaviorIndex(lib)
    schedules = []
    for name, fn in tasks:
        demos = observations(fn, (2, 5, 8, 11))
        held = observations(fn, (F(1, 2), -3, 19))
        ids, _ = bi.retrieve(demos, 1)
        for schedule in ("flat", "fixed", "progressive", "joint", "cost"):
            def run_one():
                budget = Budget(candidates=250, primitives=20000)
                expr = search(demos, ("x",), lib, ids, budget, schedule=schedule, bank_limit=20,
                              allow_unverified=True)
                return {"correct": expr is not None and all(eval_math_expr(expr, e, lib) == y for e, y in held),
                        "metrics": budget.snapshot(), "expression": expr.to_dict() if expr else None}
            result, timing = repeated(run_one, trials=3)
            schedules.append({"task": name, "schedule": schedule, "result": printable(result), "timing": timing})
    cold = []
    from concept.tokens.abstraction import FamilyIndex
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        saved = Path(d) / "families.json"
        index.save(saved)
        for size in (0, 100, 1000):
            for mode in ("A_foundational", "B_flat", "C_cycle27", "D_lazy", "E_hierarchical"):
                def cold_run():
                    lib = stress_library(index, size)
                    bi = BehaviorIndex(lib) if mode in ("D_lazy", "E_hierarchical") else None
                    old = build_descriptor_index(lib)[0] if mode == "C_cycle27" else {}
                    fi = FamilyIndex.load(saved) if size else FamilyIndex(lib)
                    demos = observations(lambda x: x + 17, (2, 5, 8, 11))
                    held = observations(lambda x: x + 17, (F(1, 2), -3, 19))
                    return evaluate_mode(mode, lib, bi, old, fi, demos, held)
                result, timing = repeated(cold_run, trials=3)
                cold.append({"size": size, "mode": mode, "correct": result["correct"], "timing": timing})
    return {"stress": rows, "schedules": schedules, "cold": cold,
            "notes": ["Synthetic distractors are constructed, not acquired.",
                      "Cycle 27 has measurement hooks for construction counts. Python allocation peaks exclude native allocations.",
                      "Index construction is reported separately. Each warm trial executes the search again."]}


def historical_interference(index):
    """Run the Cycle 27 interference target and distractors with independent checks."""
    import random
    from concept.benchmarks.autoresearch_cycle27 import _make_demos
    from concept.tokens.abstraction import FamilyIndex

    rng = random.Random(2755)
    demos = _make_demos(lambda e: 2 * (e["x"] + 2), ("x",), rng, 4)
    _make_demos(lambda e: 2 * (e["x"] + 2), ("x",), rng, 3)
    held = observations(lambda x: 2 * (x + 2), (F(1, 2), -3, 19))
    rows = []
    x = ParamVar("x", "number")
    for size in (0, 10, 30, 100):
        lib = CognitiveTokenLibrary()
        if size:
            lib.register(CognitiveToken("tok:dbl", ExprNode("MUL", (x, 2)), ("x",), provenance="math"))
            lib.register(CognitiveToken("tok:plus2", ExprNode("ADD", (x, 2)), ("x",), provenance="math"))
            for i in range(size - 2):
                lib.register(CognitiveToken(f"tok:syn_{i}", ExprNode("ADD", (x, i + 3)), ("x",),
                                            provenance="synthetic_distractor"))
        behavior = BehaviorIndex(lib)
        old, _ = build_descriptor_index(lib)
        fi = index if size else FamilyIndex(lib)
        for mode in ("A_foundational", "B_flat", "C_cycle27", "D_lazy", "E_hierarchical"):
            fn = lambda: evaluate_mode(mode, lib, behavior, old, fi, demos, held)
            result, timing = repeated(fn, trials=3)
            rows.append({"size": size, "mode": mode, "result": printable(result), "timing": timing})
    return {"partition_hash": digest([demos, held]), "rows": rows,
            "method": "Cycle 27 seed, target, demonstrations and synthetic distractor definitions. Hierarchical mode also uses independently acquired families. Held-out inputs differ from Cycle 27."}
