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
