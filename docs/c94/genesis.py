"""Original Genesis evaluator and an explicitly external inflationary closure."""

import json
from itertools import product

from concept.ontology.registry import ConceptRegistry, build_genesis_registry
from concept.ontology.schema import ConceptEntry, Rule, SemanticClass, TruthStatus
from concept.operators.logic import multi_hop_reachable


def new_registry():
    registry = ConceptRegistry()
    registry.add_concept(ConceptEntry("s", "subject", "1", SemanticClass.ENTITY))
    return registry


def clause(registry, target, positive=(), absent=()):
    uid = str(len(registry.rules))
    registry.add_rule(
        Rule(uid, uid, tuple(positive), tuple(absent), target, status=TruthStatus.TRUE)
    )


def step(registry, active):
    return {
        fact.conclusion
        for fact in registry.derive_for_concept("s", active)
        if fact.exact
    }


def reach_test(depth):
    registry = new_registry()
    for i in range(depth):
        clause(registry, str(i + 1), [str(i)])
    # Cache hits do not change the subject or previously supplied context.
    first = step(registry, {"0"})
    assert first == step(registry, {"0"}) == {"1"}
    active = {"0"}
    rounds = []
    while delta := step(registry, active) - active:
        rounds.append(sorted(delta))
        active.update(delta)
    assert rounds == [[str(i)] for i in range(1, depth + 1)]
    assert not registry.concepts["s"].primitive_ids
    return dict(depth=depth, native=sorted(first), externally_fed_deltas=rounds)


def gates():
    registry = new_registry()
    clause(registry, "not", absent=["a"])
    clause(registry, "and", ["a", "b"])
    for var in "ab":
        clause(registry, "or", [var])
    clause(registry, "xor", ["a"], ["b"])
    clause(registry, "xor", ["b"], ["a"])
    clause(registry, "eq", ["a", "b"])
    clause(registry, "eq", absent=["a", "b"])
    clause(registry, "nor", absent=["a", "b"])
    for var in "ab":
        clause(registry, "nand", absent=[var])
    clause(registry, "mux", ["s", "a"])
    clause(registry, "mux", ["b"], ["s"])
    rows = []
    for a, b, s in product((False, True), repeat=3):
        active = {name for name, bit in zip("abs", (a, b, s)) if bit}
        result = step(registry, active)
        expected = dict(
            zip(
                ("not", "and", "or", "xor", "eq", "nor", "nand", "mux"),
                (
                    not a,
                    a and b,
                    a or b,
                    a != b,
                    a == b,
                    not (a or b),
                    not (a and b),
                    a if s else b,
                ),
            )
        )
        assert result == {k for k, v in expected.items() if v}
        rows.append(dict(input=[a, b, s], positive=sorted(result)))
    return rows


if __name__ == "__main__":
    base = build_genesis_registry()
    assert not multi_hop_reachable([("a", "b"), ("b", "c")], "c", "a")
    assert multi_hop_reachable([("a", "b"), ("b", "c")], "a", "c")
    r = new_registry()
    clause(r, "q", ["p"])
    clause(r, "z", absent=["q"])
    rounds = [step(r, {"p"}), step(r, {"p", "q", "z"})]
    assert rounds == [{"q", "z"}, {"q"}]
    print(
        json.dumps(
            dict(
                descriptors=len(list(base.primitives.all_primitives())),
                native_gates=gates(),
                chain=[reach_test(d) for d in (1, 4, 16)],
                absent_guard_rounds=[sorted(x) for x in rounds],
            ),
            indent=2,
        )
    )
