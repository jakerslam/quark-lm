from random import Random

from concept.benchmarks.post61_audit import sabotage
from concept.benchmarks.relational_controls import transfer
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.relations import eval_rel_expr


def test_unique_separating_graphs():
    b = E("REL", ("B",))
    overlap = E("COMP", (b, E("CONV", (b,))))
    def transitive(expr, nodes, edges):
        predicate = E("SUBSET", (E("COMP", (expr, expr)), expr))
        return eval_rel_expr(predicate, {"B": edges}, nodes)
    for seed,n,count in [(801,7,10),(777,7,12),(61,6,10)]:
        pos, neg = transfer(Random(seed),n,count)
        assert len({frozenset(es) for _,es in pos+neg}) == 2*count
        for label,group in [(True,pos),(False,neg)]:
            for nodes,edges in group:
                assert not transitive(b,nodes,edges)
                assert transitive(overlap,nodes,edges) == label


def test_acceptance_detects_shortcuts():
    assert sabotage("normal")["passed"]
    for mode in ("disabled","raw","blind"):
        assert not sabotage(mode)["passed"]
