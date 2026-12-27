"""Exploratory registration-only control. No source expansion or consolidation."""
from fractions import Fraction
from functools import partial, lru_cache
from unittest.mock import patch
import json

from concept.benchmarks.dependency_replay import Cache, scheduler, ConsolidatingLearner, Work, Exhausted, _make_chain
from concept.quantitative import bottom_up_synth as synth
from concept.quantitative.engine import eval_math_expr
from concept.tokens.recursive_library import scope_math
from concept.tokens.anti_unify import ExprNode as E


def probe(a,b,limit):
    learner = ConsolidatingLearner()
    graph = learner.graph
    rows = []
    for i,(name,fn) in enumerate(_make_chain(a,b,32)):
        data = [({"x":Fraction(x)}, Fraction(fn({"x":x}))) for x in range(-1,6)]
        sc = scheduler.UnifiedScheduler(graph.lib,graph.domains,index=learner.index,
                                      acquisition_order=graph.acquisition_order,residual_join=True)
        latest = graph.acquisition_order[-1] if graph.acquisition_order else None
        sc._select_diverse_unary = lambda items,limit: sorted(
            items,key=lambda x:(x[0]!=latest,x[1],x[0]))[:limit]
        w = Work(400,100000)
        cost = scheduler.expanded_op_cost

        @lru_cache(None)
        def cached(expr,seen):
            return cost(expr,graph.lib,seen)

        def lookup(expr,lib,seen=frozenset()):
            return cached(expr,seen)

        with patch.object(scheduler,"expanded_op_cost",lookup), patch.object(
                scheduler,"eval_math_expr",partial(eval_math_expr,_memo=Cache())):
            try:
                expr,_ = sc.solve(data[:4],("x",),"number",w)
            except Exhausted:
                expr = None
        row = dict(stage=i,candidates=w.evaluated,spent=w.spent(),status="search_failed")
        rows.append(row)
        if expr is None:
            break
        tid = f"tok:probe:{i}"
        body = scope_math(expr)
        graph.validate_tree(body,"number",{"x"})
        validation = Work(400,100000)
        def check(*args, **kwargs):
            result = eval_math_expr(*args, **kwargs, _memo=Cache())
            if hasattr(result, "reason"):
                row["error"] = result.reason
            return result
        with patch.object(synth,"eval_math_expr",check):
            status = synth.validate_and_register_token(graph.lib,tid,body,("x",),data[4:6],
                         strict=True,max_depth=limit,on_op=validation.operation)
        row.update(status=status,validation=validation.spent(),program=expr.pretty())
        if status != "promoted_validated":
            break
        graph.domains[tid]="number"
        graph.record_acquisition(tid)
        learner.refresh()
        row["extra"] = eval_math_expr(E("CALL",(tid,5)),{},graph.lib,_max_depth=limit,_memo=Cache()) == data[-1][1]
        assert row["extra"]
    return rows


if __name__ == "__main__":
    print(json.dumps({str((limit,pair)):probe(*pair,limit) for limit in (64,65,66) for pair in ((2,3),(3,1),(2,1))},indent=2))
