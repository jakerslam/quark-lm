from collections import Counter
from itertools import product
from concept.tokens.relations import E, eval_rel_expr


def test_call_local():
    x = E("REL", ("x",))
    y = E("REL", ("y",))
    z = E("COMP", (x, y))
    pair = E("COMP", (z, E("COMP", (E("REL", ("x",)), y))))
    nodes = set("abc")
    env = dict(x={("a", "b")}, y={("b", "a")})
    hits = Counter()
    result = eval_rel_expr(pair, env, nodes, stats=hits)
    assert hits["COMP"] == 2 and hits["hits"] == 1
    assert result == {("a", "a")}
    result.clear()
    assert eval_rel_expr(pair, env, nodes) == {("a", "a")}
    env["y"].clear()
    assert not eval_rel_expr(pair, env, nodes)
    assert eval_rel_expr(E("ID", ()), env, set()) == set()


def test_finite():
    x, y = [E("REL", (v,)) for v in "xy"]
    exprs = [E(op, (x, y)) for op in ["COMP", "INTER", "SUBSET"]]
    exprs.extend(
        [E("CONV", (x,)), E("ID", ()), E("COMP", (y, x)), E("SUBSET", (exprs[0], x))]
    )
    arcs = list(product("ab", repeat=2))
    graphs = [{a for i, a in enumerate(arcs) if mask >> i & 1} for mask in range(16)]
    for a, b, expr in product(graphs, graphs, exprs):
        env = {"x": a, "y": b}
        assert eval_rel_expr(expr, env, set("ab")) == eval_rel_expr(
            expr, env, set("ab"), shared=False
        )


def test_verified_steps_and_revocation():
    import pytest
    from concept.tokens.relations import eval_rel_token
    from concept.benchmarks.astra62.integrity import seed, Learner
    from concept.benchmarks.astra62.pressure import task, probe

    lr, root = seed()
    for k in (2, 4, 8):
        data = task(64291, k)
        key = probe(lr, data, str(k))["tid"]
        lr = Learner.restore(lr.serialize())
        token = lr.graph.lib.tokens[key]
        for n, e, b in sum(data, []):
            stats = Counter()
            assert (
                eval_rel_token(lr, key, e, n, stats=stats)
                == b
                == eval_rel_expr(token.template, {str(k): e}, n, shared=False)
            )
            assert stats["steps"] == k.bit_length()
        with pytest.raises(ValueError):
            eval_rel_token(lr, key, e, n, scope="other")
    p, c = token.dependencies
    token.dependencies = (root, c)
    stats = Counter()
    assert eval_rel_token(lr, key, e, n, stats=stats) == b
    assert stats["steps"] == 1
    token.dependencies = (p, c)
    lr.dep_ledger.revise_on_contradiction(root)
    with pytest.raises(ValueError):
        eval_rel_token(lr, key, e, n)
    lr.dep_ledger.add_independent_evidence(key, "independent")
    stats = Counter()
    assert eval_rel_token(lr, key, e, n, stats=stats) == b
    assert stats["steps"] == 1
    lr.dep_ledger.revise_on_contradiction("independent")
    with pytest.raises(ValueError):
        eval_rel_token(Learner.restore(lr.serialize()), key, e, n)
    assert eval_rel_expr(token.template, {str(k): e}, n) == b


def test_scope_isolation_for_equal_bodies():
    import pytest
    from concept.tokens.relations import eval_rel_token
    from concept.benchmarks.astra62.integrity import Learner, POS, NEG

    lr = Learner(incremental=True)
    ids = [
        lr.resolve(dict(pos_graphs=[POS], neg_graphs=[NEG], scope=scope))["token_id"]
        for scope in ("a", "b")
    ]
    assert lr.graph.lib.tokens[ids[0]].template == lr.graph.lib.tokens[ids[1]].template
    for scope, tid in zip(("a", "b"), ids):
        assert eval_rel_token(lr, tid, POS[1], POS[0], scope=scope)
        assert not eval_rel_token(lr, tid, NEG[1], NEG[0], scope=scope)
    lr.resolve(dict(scope="a", counterexample_graphs=[NEG]))
    lr = Learner.restore(lr.serialize())
    with pytest.raises(ValueError):
        eval_rel_token(lr, ids[0], POS[1], POS[0], scope="a")
    assert eval_rel_token(lr, ids[1], POS[1], POS[0], scope="b")
