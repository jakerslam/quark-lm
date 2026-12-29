from concept.benchmarks.autoresearch_cycle77 import _make_learner, _all_3node_graphs, _base_preds
from concept.tokens.relations import (
    _graph_signatures, _failed_at_budget, _synthesize_conjunction_guided, eval_rel_expr,
)


def test_graph_local_masks_match_scalar_and_warm():
    graphs = _all_3node_graphs()
    expressions = [expr for _, expr in _base_preds()]
    expected = {expr: sum(1 << i for i, (nodes, edges) in enumerate(graphs)
                          if eval_rel_expr(expr, {"R": edges}, nodes, shared=False))
                for expr in expressions}
    for warm in ({}, expected, {expressions[0]: expected[expressions[0]]}):
        assert _graph_signatures(expressions * 2, graphs, "R", warm) == expected


def test_history_view_matches_linear_after_restore():
    lr = _make_learner()
    for scope in ("", "s"):
        lr.dep_ledger.record_failed_proof("p", "q", scope, 10 if scope else 2, 3)
    for ledger in (lr.dep_ledger, lr.restore(lr.serialize()).dep_ledger):
        for scope in ("", "s", "other"):
            rows = ledger._failure_index(scope, {"q"}).get(("p", "q"), ())
            for steps in (2, 5, 20):
                for helpers in (1, 4):
                    assert _failed_at_budget(rows, steps, helpers) == ledger.should_skip_failed_proof(
                        "p", "q", scope, steps, helpers)


def test_custom_identity_and_scoped_promotion():
    lr = _make_learner()
    pos, neg = [], []
    for nodes, edges in _all_3node_graphs():
        (pos if all((y, x) in edges for x, y in edges) else neg).append((nodes, edges))
    def solve(scope="", dedup=True):
        return _synthesize_conjunction_guided(lr, pos, neg, promote=True, scope=scope,
                                              dedup_canonical=dedup)
    tid = "tok:b:sym"
    assert solve()["promoted_token_id"] == tid
    lr.dep_ledger.scopes[tid] = "s"
    assert solve()["promoted_token_id"] is None
    created = solve("s", False)["promoted_token_id"]
    assert created and created != tid
    assert lr.dep_ledger.scopes[created] == "s"
    lr.dep_ledger.revise_on_contradiction(created)
    assert solve("s", False)["promotion_status"] == "blocked_refuted"
