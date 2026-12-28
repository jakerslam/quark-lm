"""Whole transition induction from raw observations. No transition-specific search code."""
from fractions import Fraction as Q
import json
from random import Random
from time import perf_counter_ns

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.unified_scheduler import UnifiedScheduler


NAMES = ("s", "a")
ORIGINAL = [(2,-2,6),(3,1,4),(8,2,12),(4,3,13),(10,-1,11)]
RULES = {
    "original": lambda s,a: s+a*a,
    "product": lambda s,a: s*a,
    "reverse": lambda s,a: a-s,
    "square_difference": lambda s,a: (s-a)**2,
    "interaction": lambda s,a: s*a-a*a,
    "cubic": lambda s,a: s+a**3,
    "coupled": lambda s,a: (s+a)*(s-a),
    "branch": lambda s,a: s+a if a>=0 else s-a,
}


def env(s,a):
    return {"s":Q(s),"a":Q(a)}


def discover(triples, join):
    demos = [(env(s,a),Q(y)) for s,a,y in triples]
    w = Work(400,100000)
    start = perf_counter_ns()
    solver = UnifiedScheduler(None, {}, residual_join=join)
    try:
        expr, metrics = solver.solve(demos,NAMES,work=w)
        trace = metrics.trace[-1:]
    except Exhausted:
        expr, trace = None, []
    return expr, dict(ns=perf_counter_ns()-start, evals=w.evaluated, ops=w.spent(),
                      inverse=w.inverse_ops, trace=trace, program=expr.pretty() if expr else None)


def check(triples, oracle, join):
    expr, result = discover(triples, join)
    if expr is None:
        return result
    used = {(s,a) for s,a,_ in triples}
    validation = [(env(s,a),Q(oracle(s,a))) for s,a in [(-9,6),(12,-7),(0,9)]]
    if not all(eval_math_expr(expr,e,None)==y for e,y in validation):
        return dict(result, rejected=True)
    learner = ConsolidatingLearner(incremental=True)
    tid = learner.promote("transition",expr,NAMES,validation)
    if not tid:
        return dict(result, promotion_failed=True)
    restored = ConsolidatingLearner.restore(learner.serialize(),incremental=True)
    call = E("CALL",(tid,E("VAR",("s",)),E("VAR",("a",))))
    def predict(s,a):
        return eval_math_expr(call,env(s,a),restored.graph.lib)
    grid = [(s,a) for s in range(-8,9) for a in range(-5,6) if (s,a) not in used]
    correct = sum(predict(s,a)==oracle(s,a) for s,a in grid)
    paths = []
    for initial,actions in [(5,[4,-3,5]),(-6,[1,0,-2,3]),(3,[-4,2,1,-1])]:
        pred = truth = initial
        path = []
        for action in actions:
            pred = predict(pred,action)
            truth = oracle(truth,action)
            path.append([action,str(pred),str(truth)])
            if pred != truth:
                break
        paths.append(path)
    return dict(result, token=tid,grid=[correct,len(grid)],paths=paths,
                passed=correct==len(grid) and all(p==y for path in paths for _,p,y in path))


def run():
    data = {}
    for seed in (None,53,54,55):
        pairs = Random(seed).sample([(s,a) for s in range(-6,7) for a in range(-5,6)],8) if seed else None
        for name,fn in RULES.items():
            if seed is None and name!="original":
                continue
            rows = [(s,a,fn(s,a)) for s,a in pairs] if pairs else ORIGINAL
            data[f"{name}/{seed}"] = dict(rows=rows,join=check(rows,fn,True),plain=check(rows,fn,False))
    # Identical observations under two different laws. The test oracle never enters search.
    rows = [(s,a,s+a) for s,a in [(1,0),(2,1),(-4,1),(5,0),(8,1)]]
    expr,info = discover(rows,True)
    info.update(rows=rows,at_s3_a2=str(eval_math_expr(expr,env(3,2),None)) if expr else None,
                linear_truth=5,quadratic_truth=7)
    # Post hoc diagnostic after a false product hypothesis on seed 53.
    extra = data["product/53"]["rows"] + [(0,0,0)]
    return dict(trials=data, ambiguity=info, boundary_followup=check(extra,RULES["product"],True))


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
