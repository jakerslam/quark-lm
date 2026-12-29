"""Find constant expressions on unlabeled groups via small arithmetic trees."""
from fractions import Fraction as F
from itertools import product
import json
from concept.tokens.anti_unify import ExprNode as E
from concept.quantitative.engine import eval_math_expr


def evaluate(t,x,y):
    return eval_math_expr(t,dict(x=F(x),y=F(y)),None)


def discover(groups):
    levels = [[E('VAR',(v,)) for v in 'xy']]
    hits = {}
    for size in (1,2):
        level = []
        for i in range(size):
            for l,r,op in product(levels[i],levels[size-1-i],('ADD','SUB','MUL','DIV')):
                t = E(op,(l,r))
                level.append(t)
                constants = {}
                for k,points in enumerate(groups):
                    vals = [evaluate(t,x,y) for x,y in points]
                    if all(isinstance(v,F) and v==vals[0] for v in vals):
                        constants[k] = vals[0]
                if len(set(constants.values()))>=3:
                    hits.setdefault(tuple(constants),t)
        levels.append(level)
    return hits


def run():
    results = []
    for offset in (0,1):
        def law(x,k):
            return F(k,x)-offset*x
        xs = [1,2,3,4,6]
        groups = [[(x,law(x,k)) for x in xs] for k in (12,10,60)]
        groups.insert(1,[(x,2*x) for x in xs])
        groups.append([(x,x*x) for x in (-3,-1,1,2,3)])
        for indices,t in discover(groups).items():
            c = evaluate(t,3,law(3,24))
            def predict(x):
                return [y for y in range(-100,101) if evaluate(t,x,y)==c]
            results.append(dict(offset=offset,group=indices,rule=t.pretty(),
                predictions={x:predict(x) for x in (0,1,2,4,6,8,12,24)}))
    return results


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
