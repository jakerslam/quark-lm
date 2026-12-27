"""Autopsies, privileged ranking, typed domain fixtures and inspector measurements."""

from fractions import Fraction
import json
from pathlib import Path
import statistics
import time

from concept.benchmarks.cycle29_tasks import workloads
from concept.benchmarks.cycle28_cumulative import partitions
from concept.benchmarks.cycle28_families import printable
from concept.quantitative.engine import eval_math_expr
from concept.quantitative.lazy_search import Budget, search
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P, ast_node_count
from concept.tokens.autonomous_reasoner import AutonomousReasoner
from concept.tokens.cognitive_inspector import CognitiveInspector, separating_query, verify_query
from concept.tokens.recursive_library import RecursiveLibrary, encode, references, run_expression

ROOT = Path(__file__).resolve().parents[2]


def warm_reasoner(seed=2901):
    r = AutonomousReasoner()
    for i, task in enumerate(workloads()[0]):
        demos, held = task.samples(seed * 1000 + i)
        r.experience(task.name, demos, held, task.names)
    r.factor()
    return r


def autopsy():
    old = json.loads((ROOT / "docs/concept_cumulative_learning_tournament_v3.json").read_text())
    prior = old["seeds"][0]["checkpoints"]["100"]["hierarchical"]["frozen"]["tasks"]
    tasks = partitions()[1]
    rows = []
    for i, (task, previous) in enumerate(zip(tasks, prior)):
        demos, held = task.samples(2801 * 1000 + i)
        witness = all(eval_math_expr(task.expr, env, _max_depth=64) == y for env, y in demos + held)
        if previous["correct"]:
            classification = "previously_solved"
        elif previous["expression"] is not None:
            classification = "verification_or_ambiguity"
        elif previous["budget"]["evaluated"] >= 250:
            classification = "bounded_search_exhaustion"
        else:
            classification = "path_not_found"
        budget = Budget(candidates=1200, primitives=100000)
        # This privileged predicate tests exact syntax only. It never guides learners.
        found = search(demos, task.names, None, [], budget, depth=4, bank_limit=24,
                       schedule="flat", accept=lambda expr: expr == task.expr)
        normal_budget = Budget(candidates=1200, primitives=100000)
        normal = search(demos, task.names, None, [], normal_budget, depth=4, bank_limit=24, schedule="flat")
        normal_ok = normal is not None and all(eval_math_expr(normal, e, _max_depth=64) == y for e, y in held)
        oracle_budget = Budget(candidates=1200, primitives=100000)
        oracle = search(demos, task.names, None, [], oracle_budget, depth=4, bank_limit=24, schedule="flat",
                        accept=lambda expr: all(eval_math_expr(expr, e, _max_depth=64,
                                                               _on_op=oracle_budget.operation) == y for e, y in held))
        rows.append({"task": task.name, "cycle28_correct": previous["correct"],
                     "classification": classification, "witness_valid": witness,
                     "witness": encode(task.expr), "found_exact_in_bounded_stream": found is not None,
                     "oracle_supplied_path_candidates": 1 if witness else None,
                     "normal_correct": normal_ok, "normal_budget": normal_budget.snapshot(),
                     "oracle_ranked_correct": oracle is not None, "oracle_budget": oracle_budget.snapshot(),
                     "exact_stream_budget": budget.snapshot(),
                     "note": "Exact syntax reachability is a lower bound. Equivalent paths may exist."})
    return {"rows": rows, "method": "Cycle 28 seed 2801 checkpoint 100. Oracle ranking uses held-out answers to accept "
            "a generated candidate. A separate privileged witness supplies the known path directly. "
            "The exact-stream test checks syntax reachability. Ranking alone is established only when a valid path is reachable."}


def recursive_audit(path):
    r = warm_reasoner()
    graph = r.graph
    text = graph.serialized()
    path.write_text(text + "\n")
    path.with_name("concept_cycle29_learner_state.json").write_text(r.save() + "\n")
    restored = RecursiveLibrary.restore(text)
    checks = []
    for sid, source in restored.sources.items():
        env = {"x": Fraction(-7, 2), "y": 19}
        expected = run_expression(source.original, env, restored.lib, source.domain)
        actual = restored.execute(sid, env)
        checks.append({"source": sid, "correct": actual == expected, "dependencies": references(source.body)})
    events = [e for e in graph.events if e["kind"] == "factored"]
    undo = RecursiveLibrary.restore(text)
    reverted = 0
    while undo.undo():
        reverted += 1
    return {"state": r.snapshot(), "events": events, "checks": checks,
            "restored_correct": all(c["correct"] for c in checks), "reverted": reverted,
            "remaining_tokens_after_undo": len(undo.lib.tokens),
            "storage_bytes_on_disk": path.stat().st_size,
            "note": "The graph includes source identities, original programs, evidence and reversible history."}, graph


def domains():
    g = RecursiveLibrary()
    p, q, r, s = (P(n, "bool") for n in ("p", "q", "r", "s"))
    base = E("AND", (E("OR", (p, q)), E("NOT", (r,))))
    for i in range(12):
        body = E(("AND", "OR")[i % 2], (base, s if i < 2 else
                 E(("AND", "OR")[(i // 2) % 2], (s, bool(i % 3)))))
        # Distinct program structures retain distinct semantic identities.
        if i >= 2:
            body = E("AND", (body, bool(i % 2))) if i >= 6 else body
        examples = []
        for pv, qv, rv, sv in ((True, False, False, True), (False, True, True, False), (False, False, False, True)):
            env = dict(zip(("p", "q", "r", "s"), (pv, qv, rv, sv)))
            v = (pv or qv) and not rv
            v = (v and sv) if i % 2 == 0 else (v or sv)
            if i >= 2:
                # Match the independently specified outer boolean operation.
                v0 = ((pv or qv) and not rv)
                t = (sv and bool(i % 3)) if (i // 2) % 2 == 0 else (sv or bool(i % 3))
                v = (v0 and t) if i % 2 == 0 else (v0 or t)
                if i >= 6:
                    v = v and bool(i % 2)
            examples.append((env, v))
        g.add_source(f"logic:{i}", body, "logic", f"logic_fixture:{i}", examples)
    from concept.perception.spatial_ops import SPATIAL_PRIMITIVES
    grid = ((1, 2, 0), (0, 3, 4))
    spatial = E("SEQ", (E("PRIM", ("rot90",)), E("PRIM", ("flip_h",))))
    for name in ("rot180", "rot270", "flip_v", "transpose", "shift_down_1", "shift_up_1", "shift_left_1"):
        body = E("SEQ", (spatial, E("PRIM", (name,))))
        expected = SPATIAL_PRIMITIVES[name](SPATIAL_PRIMITIVES["flip_h"](SPATIAL_PRIMITIVES["rot90"](grid)))
        g.add_source("spatial:" + name, body, "spatial", "spatial_fixture:" + name,
                     [({"grid": grid}, expected)])
    result = g.factor(max_new=12)
    restored = RecursiveLibrary.restore(g.serialized())
    checks = {d: {"tokens": [t for t in restored.lib.tokens if restored.domains[t] == d],
                  "sources": sum(s.domain == d for s in restored.sources.values())}
              for d in ("logic", "spatial")}
    invalid_rejected = False
    try:
        g.add_source("invalid", E("NOT", (p,)), "logic", "bad", [({"p": True}, True)])
    except ValueError:
        invalid_rejected = True
    return {"domains": checks, "events": result["promoted"], "invalid_rejected": invalid_rejected,
            "note": "Typed logical and spatial source fixtures are supplied. Autonomous source synthesis is numeric only."}


def inspector_experiment(graph):
    inspector = CognitiveInspector(graph)
    sid = max(graph.sources, key=lambda s: max(
        (graph.lib.dependency_depth(t) for t in references(graph.sources[s].body)), default=0))
    source = graph.sources[sid]
    env = {"x": Fraction(3, 2), "y": 4}
    record = inspector.execute(source.body, env, "full")
    timings = {}
    for detail in ("none", "summary", "full"):
        batches = []
        for _ in range(5):
            t = time.perf_counter()
            for _ in range(100):
                inspector.execute(source.body, env, detail)
            batches.append(time.perf_counter() - t)
        timings[detail] = {"median_seconds_per_100": statistics.median(batches), "trials": batches}
    x = E("VAR", ("x",))
    candidates = [x, E("MUL", (x, x))]
    proposal = separating_query(candidates, [{"x": 0}, {"x": 1}, {"x": -2}], graph.lib)
    verification = verify_query(proposal, lambda e: e["x"] ** 2)
    reasoner = AutonomousReasoner(guide=True)
    demos = [({"x": 0}, 0), ({"x": 1}, 1)]
    held = [({"x": -2}, 4), ({"x": 3}, 9)]
    first = reasoner.experience("ambiguous", demos, held, ("x",))
    second = reasoner.experience("ambiguous", demos, held, ("x",))
    return {"record": record, "decomposition": inspector.decomposition(sid, 3),
            "history": inspector.history(), "counterfactual": inspector.counterfactual(source.body, {"x": -3, "y": 2}),
            "profile": inspector.profile(record), "timings": timings,
            "gap_proposal": proposal, "external_verification": verification,
            "scoped_failure": {"first_correct": first["correct"], "second_correct": second["correct"],
                               "records": reasoner.failures},
            "note": "Counterfactuals are replays. External oracle supplies the verification result."}


def reuse_ablation():
    """Post hoc paired removal on unchanged workloads and seeds."""
    from concept.benchmarks.cycle29_tasks import stream
    rows = []
    for seed in (2901, 2902, 2903):
        for mode in ("D_autonomous", "E_guided"):
            learner = AutonomousReasoner(guide=mode == "E_guided")
            learner.rank_enabled = False
            for i, task in enumerate(workloads()[0]):
                demos, held = task.samples(seed * 1000 + i)
                learner.experience(task.name, demos, held, task.names)
            learner.factor()
            learner.rank_enabled = True
            warm_tokens = set(learner.graph.lib.tokens)
            seen_tasks = {t.name for t in workloads()[0]}
            for i, task in enumerate(stream(seed)):
                unfamiliar = task.name not in seen_tasks
                seen_tasks.add(task.name)
                demos, held = task.samples(seed * 2000 + i)
                postwarm = set(learner.graph.lib.tokens) - warm_tokens
                expr, budget, _, _ = learner.solve(demos, task.names, scope=task.name)
                calls = []
                correct = expr is not None and all(
                    eval_math_expr(expr, e, learner.graph.lib, _on_call=calls.append, _max_depth=64) == y
                    for e, y in held)
                used = set(calls) & postwarm
                if correct and used:
                    alternate, ab, _, _ = learner.solve(demos, task.names, scope=task.name,
                                                         exclude=frozenset(used))
                    alt_ok = alternate is not None and all(
                        eval_math_expr(alternate, e, learner.graph.lib, _max_depth=64) == y for e, y in held)
                    rows.append({"seed": seed, "mode": mode, "episode": i, "task": task.name,
                                 "first_occurrence": unfamiliar,
                                 "removed": sorted(used), "correct": correct, "control_correct": alt_ok,
                                 "normal_budget": budget.snapshot(), "ablated_budget": ab.snapshot(),
                                 "candidate_saving": ab.evaluated - budget.evaluated,
                                 "primitive_saving": ab.primitive_execs - budget.primitive_execs})
                learner.experience(task.name, demos, held, task.names)
    return {"rows": rows, "method": "Exploratory post hoc replay. On each verified ordinary episode using post-warmup definitions, "
            "remove the executed definitions and dependent candidates from an otherwise identical search. "
            "Only independently validated outcomes count. Retrieval still inspects the original index."}


def grounded_transfer(graph):
    """Bind an actually learned recursive definition to two supplied practical roles."""
    from concept.world.knowledge_engine import ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec
    probes = ((1, 2), (3, 4), (Fraction(1, 2), 3))
    candidates = []
    for tid, tok in graph.lib.tokens.items():
        if len(tok.param_names) == 2 and graph.lib.dependency_depth(tid) >= 2:
            if all(eval_math_expr(E("CALL", (tid, x, k)), {}, graph.lib) == k * (2 * x + 3)
                   for x, k in probes):
                candidates.append(tid)
    if not candidates:
        return {"status": "blocked", "reason": "no_matching_recursive_definition"}
    tid = sorted(candidates)[0]
    engine = MultiDomainKnowledgeEngine(graph.lib)
    records = []
    for domain, x_role, k_role, x_unit, k_unit, out_unit, x, k in (
        ("packaging", "item_price", "packages", "USD/item", "package", "USD", Fraction(7, 2), 4),
        ("energy", "phase_energy", "runs", "Wh/phase", "run", "Wh", Fraction(11, 2), 3),
    ):
        expr = E("CALL", (tid, P(x_role, "number"), P(k_role, "number")))
        engine.register_principle(PrincipleSpec("pr:c29:" + domain, domain, "total", out_unit,
            (PrincipleInput(x_role, x_unit), PrincipleInput(k_role, k_unit)), expr=expr,
            conditions=((x_role, ">=0"), (k_role, ">=0")), epistemic_status="acquired_validated"))
        engine.add_entity(domain, {x_role: ExactQty(x, x_unit), k_role: ExactQty(Fraction(k), k_unit)})
        result = engine.query(domain, "total")
        expected = k * (2 * x + 3)
        records.append({"domain": domain, "roles": [x_role, k_role], "units": [x_unit, k_unit, out_unit],
                        "status": result.status, "value": str(result.value.value) if result.value else None,
                        "expected": str(expected), "correct": bool(result.value and result.value.value == expected),
                        "calls": result.tokens_called, "trace": result.trace})
    return {"status": "completed", "definition": tid, "records": records,
            "assumptions": ["Each package contains two items and incurs a fixed 3 USD fee.",
                            "Each run has two equal energy phases and a fixed 3 Wh startup cost.",
                            "Package and run counts are supplied nonnegative integers."],
            "note": "Role and unit bindings are supplied. The knowledge engine checks input units and nonnegative guards. "
                    "The fixed constants carry domain-specific units by assumption. Automatic semantic binding and "
                    "a matched transfer-efficiency comparison remain unproven."}


def operation_parameters(graph):
    """Lift differing calls from independently synthesized compositions."""
    from concept.quantitative.bottom_up_synth import synthesize_bottom_up
    from concept.tokens.abstraction import infer_operations
    g = RecursiveLibrary.restore(graph.serialized())
    first = next((t for t in g.lib.tokens if g.lib.dependency_depth(t) == 1 and
                  len(g.lib.tokens[t].param_names) == 2 and
                  all(eval_math_expr(E("CALL", (t, x, k)), {}, g.lib) == 2 * x + k
                      for x, k in ((2, 1), (4, 5)))), None)
    if first is None:
        return {"status": "blocked", "reason": "no_compatible_definition"}
    one = g.bind_operation("tok:bound:one", first, (None, 1), [({"x": x}, 2 * x + 1) for x in (4, 9)])
    three = g.bind_operation("tok:bound:three", first, (None, 3), [({"x": x}, 2 * x + 3) for x in (4, 9)])
    programs, validation = [], []
    for outer, inner, fn in ((one, three, lambda x: 2 * (2 * x + 3) + 1),
                             (three, one, lambda x: 2 * (2 * x + 1) + 3)):
        demos = [({"x": x}, fn(x)) for x in (2, 5, 8)]
        result = synthesize_bottom_up(demos, var_names=("x",), const_pool=(), ops=(), token_lib=g.lib,
                                      max_depth=2, max_candidates=500)
        if result.expr is None:
            return {"status": "blocked", "reason": "composition_search_failed"}
        from concept.tokens.recursive_library import scope_math
        programs.append(scope_math(result.expr))
        validation.extend([((outer, inner), x, fn(x)) for x in (Fraction(1, 2), -3, 11)])
    tid = g.learn_operations(programs, validation)
    if not tid:
        return {"status": "blocked", "reason": "operation_abstraction_rejected"}
    token = g.lib.tokens[tid]
    operation_names = tuple(p for p in token.param_names if p.startswith("operation_"))
    status, bindings = infer_operations(tid, ("x",), operation_names,
                                         [(x, 2 * (2 * x + 3) + 3) for x in (2, 5, 8)], g.lib, [one, three])
    trace = []
    outputs = [eval_math_expr(E("CALL", (tid, x, *bindings[0])), {}, g.lib, _trace=trace)
               for x in (Fraction(1, 2), -3, 11)] if status == "unique" else []
    restored = RecursiveLibrary.restore(g.serialized())
    return {"status": status, "definition": tid, "template": encode(token.template), "bindings": bindings,
            "outputs": outputs, "correct": outputs == [2 * (2 * x + 3) + 3 for x in (Fraction(1, 2), -3, 11)],
            "restored": tid in restored.lib.tokens, "trace": trace,
            "note": "Bound unary wrappers expose verified learned definitions. Composition programs are synthesized from calls."}
