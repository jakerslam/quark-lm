import json

from concept.benchmarks import prerequisites69 as b
from concept.benchmarks.prerequisites69_stream import select


def test_discovery_and_corruption():
    predicates = [b.canon(t.template) for t in b.library().graph.lib.tokens.values()]
    archive, _ = b.discover(predicates)
    goal, group = b.restore_rules(predicates, json.dumps(archive))
    assert goal not in predicates and group == frozenset(range(5))
    archive = json.loads(json.dumps(archive))
    archive["proofs"][0][1][-1][0] = "INVALID"
    _, reduced = b.restore_rules(predicates, json.dumps(archive))
    assert reduced == group - {0}


def test_optimized_results_and_exceptions():
    lr = b.library()
    preds = [b.canon(t.template) for t in lr.graph.lib.tokens.values()]
    guard = b.compile_rows([b.E("SUBSET",(b.E("COMP",(b.R,b.R)),b.R))])[0]
    for edges in b.graphs():
        oracle = sum(1<<i for i,p in enumerate(preds)
                     if b.eval_rel_expr(p, {"R":edges}, set(range(3))))
        for mask in (127, 123, 96):
            assert select(edges,3,None,mask) == select(edges,3,guard,mask) == oracle & mask
