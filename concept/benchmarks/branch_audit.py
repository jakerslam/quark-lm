"""Matched recency-free branch retrieval with independent source synthesis."""
import json
from fractions import Fraction
from random import Random
from time import perf_counter
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work, Exhausted
from concept.tokens.unified_scheduler import UnifiedScheduler
from concept.tokens.branch_goals import find_pair, lift_pairs
from concept.tokens.anti_unify import ExprNode as E
from concept.quantitative.engine import eval_math_expr


def samples(f):
    return [({"x":Fraction(x)},Fraction(f(x))) for x in (-7,-3,1,2,4,8,11,13,17)]


def run(nonlinear=False):
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    funcs = [lambda x,k=k:(x+k)**2 for k in (1,2,3,-1)]
    ids = []
    for i,f in enumerate(funcs):
        rows = samples(f)
        expr,_ = UnifiedScheduler(residual_join=True).solve(rows[:6], ("x",))
        assert expr is not None, i
        ids.append(learner.promote(str(i),expr,("x",),rows[6:]))
        assert ids[-1]
    for k in range(20,50):
        body = E("ADD",(E("VAR",("x",)),k))
        if nonlinear:
            body = E("MUL",(body,body))
        learner.promote(str(k),body,("x",),samples(lambda x:(x+k)**(2 if nonlinear else 1))[6:])
    results = []
    for seed in (41,42,43):
        order = list(g.lib.tokens)
        Random(seed).shuffle(order)
        g.lib.tokens = {k:g.lib.tokens[k] for k in order}
        learner.refresh()
        for i,j in ((0,1),(2,3),(0,3),(1,2)):
            rows = samples(lambda x:funcs[i](x)+funcs[j](x))
            for mode in ("scheduler","pair","without_left","without_right"):
                w = Work(400,100000)
                solver = UnifiedScheduler(g.lib,g.domains,index=learner.index,recent_reserve=0,
                                          diversity_activation=True,residual_join=True)
                excluded = {"without_left":{ids[i]},"without_right":{ids[j]}}.get(mode,set())
                start = perf_counter()
                try:
                    if mode == "scheduler":
                        expr,_ = solver.solve(rows[:6],("x",),work=w)
                    else:
                        expr = find_pair(solver,rows[:6],("x",),w,excluded)
                except Exhausted:
                    expr = None
                calls = []
                ok = expr is not None and all(eval_math_expr(expr,e,g.lib,_on_call=calls.append)==y
                                              for e,y in rows[6:])
                results.append(dict(seed=seed,pair=[i,j],mode=mode,correct=ok,operations=w.spent(),
                                    candidates=w.evaluated,calls=sorted(set(calls)),ms=1000*(perf_counter()-start)))
    for i,j in ((0,1),(2,3)):
        rows = samples(lambda x:funcs[i](x)+funcs[j](x))
        expr = find_pair(UnifiedScheduler(g.lib,g.domains),rows[:6],("x",),Work(400,100000))
        assert learner.promote(f"pair{i}",expr,("x",),rows[6:])
    lifted = list(lift_pairs(g))
    assert len(lifted)==1
    restored = ConsolidatingLearner.restore(learner.serialize())
    checks = []
    for x in (-11,19,23):
        expr = E("CALL",(lifted[0],x,ids[0],ids[3]))
        calls = []
        y = eval_math_expr(expr,{},restored.graph.lib,_on_call=calls.append)
        checks.append(dict(x=x,result=str(y),correct=y==funcs[0](x)+funcs[3](x),calls=calls))
    return dict(ids=ids,results=results,template=g.lib.tokens[lifted[0]].template.pretty(),checks=checks)


if __name__ == "__main__":
    print(json.dumps({"affine":run(),"quadratic":run(True)},indent=2))
