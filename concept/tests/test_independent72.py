from collections import Counter

from concept.benchmarks.independent72.ladder import (
    Implications, atom, projection, rule, r,
)
from concept.benchmarks.independent72.summary import lineage


def test_checked_graph_search_and_negative():
    leaves = [atom(w) for w in ("aa", "ba", "abb", "bbba")]
    leaves.sort(key=lambda x: x.pretty(), reverse=True)
    p = rule(leaves)
    graph = Implications(Counter())
    for k in range(1, len(leaves)):
        g = rule(leaves[:k])
        for method in (projection, graph.prove):
            assert r.verify_proof(p, g, method(p, g))[0]
    assert graph.prove(p, rule([atom("ab")])) is None


def test_three_transitions_require_same_proved_goal():
    row = {"waves": [{"links": [{"member": str(i+1), "helper": str(i), "goal": "a"}]}
                      for i in range(1, 4)]}
    assert lineage(row) == 3
    row["waves"][1]["links"][0]["goal"] = "b"
    assert lineage(row) == 1
