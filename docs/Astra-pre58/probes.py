"""Read-only retrospective probes. Run from quark-lm with PYTHONPATH=."""

import json
from fractions import Fraction as F
from itertools import combinations, islice, product
from statistics import median
from time import perf_counter_ns as now
from unittest.mock import patch
from concept.benchmarks import autoresearch_cycle56 as b, autoresearch_cycle57 as c
from concept.ontology.registry import ConceptRegistry
from concept.ontology.schema import (
    Rule,
    RelationshipEdge,
    RelationType,
    ConceptEntry,
    SemanticClass,
    TruthStatus,
)
from concept.world.knowledge_engine import (
    MultiDomainKnowledgeEngine as Engine,
    PrincipleInput,
    PrincipleSpec,
    ExactQty,
)
from concept.operators.logic import multi_hop_reachable
from concept.tokens.anti_unify import ExprNode as E

stock = b.foundation


def reorder(domain):
    # Only a prefix experiment. Enough for the 96-slot test.
    yield from b.BOOL
    ops = ["AND", "OR"]
    for pair in combinations(b.BOOL, 2):
        for op in ops:
            yield E(op, pair)
    for triple in combinations(b.BOOL, 3):
        for inner, outer in product(ops, repeat=2):
            for i in range(1) if inner == outer else range(3):
                z = triple[i]
                x, y = [v for v in triple if v != z]
                yield E(outer, (E(inner, (x, y)), z))


def boolean():
    result = {}
    for name, gen, limit in [
        ("stock", stock, 96),
        ("reorder", reorder, 96),
        ("coverage", stock, 555),
    ]:
        exprs = list(islice(gen("logic"), limit))
        grid = [dict(zip("uvwxy", v)) for v in product((False, True), repeat=5)]

        def key(x):
            return tuple(c.run_expression(x, e, None, "logic") for e in grid)

        table = {key(x) for x in exprs}
        per = []
        for seed in range(81, 86):
            sources, tests = c.workload(seed, "logic")

            def signature(task):
                labels = {tuple(e.values()): y for split in task for e, y in split}
                return tuple(labels[tuple(e.values())] for e in grid)

            row = {"expressible": sum(signature(task) in table for task in sources)}
            if limit == 96:
                with patch.object(b, "foundation", gen):
                    items, log = c.acquire(sources, "logic", "contract", c.Random(seed))
                roots = [x for x in items if x.pretty() in log["solutions"]]
                row.update(
                    promoted=len(log["solutions"]),
                    source_ops=log["source_work"],
                    acquire_ns=log["acquire_ns"],
                    audit_compatible=sum(
                        key(x) in {signature(t) for t in sources} for x in roots
                    ),
                )
                exact = 0
                with patch.object(b, "foundation", gen):
                    for task in sources:
                        x = c.solve(
                            c.Store(),
                            "fresh",
                            "logic",
                            task[0],
                            b.Counter(),
                            c.Random(seed),
                        )
                        exact += int(x is not None and key(x) == signature(task))
                points = [e for e, y in sources[0][0][:3]]
                idx, anchors, _ = c.prepare(items, points, "logic", "contract")
                queries = [
                    c.search(items, idx, anchors, t, "logic", "contract")[0]
                    for t in tests
                ]
                basis = {key(x) for x in items}
                pool = basis | {
                    key(E(op, (x, y)))
                    for x, y, op in product(items, items, ("AND", "OR"))
                }
                row["oracle_joins"] = sum(signature(q) in pool for q in tests)
                oracle_only = sum(
                    signature(q) in pool and not z["correct"]
                    for q, z in zip(tests, queries)
                )
                row["missed_reachable"] = oracle_only
                row["wrong_fit"] = sum(
                    bool(z["answer"]) and not z["correct"] for z in queries
                )
                row["correct_in_hits"] = 0
                row["unique_demo_behavior"] = 0
                for task in tests:
                    pairs = list(
                        c.hits(
                            idx,
                            task[0][:3],
                            anchors,
                            "logic",
                            1,
                            c.Work(96, 4500),
                            b.Counter(),
                        )
                    )
                    row["correct_in_hits"] += int(
                        any(
                            key(c.rebuild(path, x)) == signature(task)
                            for x, path in pairs
                        )
                    )
                    compatible = [
                        f
                        for f in pool
                        if all(f[grid.index(e)] == v for e, v in task[0])
                    ]
                    row["unique_demo_behavior"] += int(compatible == [signature(task)])
                row["rejected_true"] = (
                    sum(signature(q) in table for q in sources) - exact
                )
                row.update(
                    exact_first=exact, downstream=sum(q["correct"] for q in queries)
                )
            per.append(row)
        result[name] = dict(unique=len(table), per_seed=per)
    return result


def lookup(n):
    r = ConceptRegistry()
    k = Engine()
    t = now()
    for i in range(n + 1):
        rel = RelationType.CONTAINS if i == 0 else RelationType.RELATED_TO
        r.add_edge(RelationshipEdge("hub", rel, str(i)))
    reg = now() - t
    t = now()
    for edge in r.edges:
        k.add_relation(edge.source_id, edge.relation.value, edge.target_id)
    build = now() - t
    out = {}
    for mode, fn in [
        (
            "concept",
            lambda: [
                e.target_id
                for e in r.neighbors("hub")
                if e.relation == RelationType.CONTAINS
            ],
        ),
        (
            "relation",
            lambda: [e.target_id for e in r.neighbors("hub", RelationType.CONTAINS)],
        ),
        ("indexed", lambda: k.get_relations("hub", "CONTAINS")),
    ]:
        times = []
        for _ in range(51):
            t = now()
            assert fn() == ["0"]
            times.append(now() - t)
        out[mode] = median(times[1:])
    return dict(n=n, registry_build=reg, world_build=build, lookup_ns=out)


def semantics():
    r = ConceptRegistry()
    r.add_concept(
        ConceptEntry("i", "i", "1", SemanticClass.ENTITY, primitive_ids={"v"})
    )
    k = Engine()
    k.add_entity("i", {"v": ExactQty(True, "bool")})
    for x, y in [("v", "w"), ("w", "z")]:
        r.add_rule(Rule(x, x, (x,), consequence_primitive=y, status=TruthStatus.TRUE))
        k.register_principle(
            PrincipleSpec(
                x,
                "toy",
                y,
                "bool",
                (PrincipleInput(x, "bool"),),
                kind="qualitative",
                qual_rules=({"if": [(x, "==", True)], "then": True},),
            )
        )
    k.add_entity("j", {"z": ExactQty(True, "bool")})
    k.add_entity("n", {"v": ExactQty(False, "bool")})
    out = dict(
        registry=[f.conclusion for f in r.derive_for_concept("i")],
        forward=k.query("i", "z").status,
        reverse=k.query("j", "v").status,
        negative=k.query("n", "z").status,
        mixed_path=multi_hop_reachable([("v", "w"), ("w", "z")], "v", "z"),
    )
    for cause in ("x", "u"):
        k = Engine()
        for name, parent in [("x", "u"), ("y", cause)]:
            k.register_principle(
                PrincipleSpec(
                    name,
                    "toy",
                    name,
                    "scalar",
                    (PrincipleInput(parent, "scalar"),),
                    expr=E("VAR", (parent,)),
                )
            )
        data = []
        for v in (0, 1):
            k.add_entity("i", {"u": ExactQty(F(v), "scalar")})
            data.append([str(k.query("i", name).value.value) for name in ("x", "y")])
        out[cause] = dict(
            observed=data,
            do_x_zero_when_u_one=k.counterfactual(
                "i", "y", {"x": ExactQty(F(0), "scalar")}
            ),
        )
    from concept.benchmarks.post53_disagreement import project, plan

    hypotheses = [E("VAR", ("a",)), E("VAR", ("s",))]
    out["planner"] = plan(project(hypotheses, 1), 1, [1, 0], "constraint")
    k = Engine()
    k.add_entity("source", {})
    for label, val in [("no", False), ("yes", True)]:
        k.add_entity(label, {"v": ExactQty(val, "bool")})
    k.register_principle(
        PrincipleSpec(
            "see",
            "toy",
            "w",
            "bool",
            (PrincipleInput("v", "bool", rel_via="r"),),
            kind="qualitative",
            qual_rules=({"if": [("v", "==", True)], "then": True},),
        )
    )
    for label in ("no", "yes"):
        k.add_relation("source", "r", label)
    out["two_targets"] = [k.get_relations("source", "r"), k.query("source", "w").status]
    k.add_relation("other", "r", "yes")
    k.add_relation("other", "r", "no")
    out["reversed_targets"] = [
        k.get_relations("other", "r"),
        k.query("other", "w").status,
    ]
    return out


print(
    json.dumps(
        dict(
            boolean=boolean(),
            selection=[lookup(n) for n in (10, 1000, 10000)],
            semantics=semantics(),
        ),
        indent=2,
    )
)
