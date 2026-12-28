"""Query-specific identifiability under unanimous arithmetic predictions."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from time import perf_counter_ns as clock

from concept.benchmarks.post53_experiments import candidates, value, Work
from concept.benchmarks.post53_transitions import env, discover, E, NAMES
from concept.tokens.abstraction import infer
from concept.tokens.recursive_library import substitute
from concept.tokens.anti_unify import ParamVar
from concept.quantitative.engine import eval_math_expr


def basis(degree):
    names = []
    expr = None
    for d in range(degree+1):
        for i in range(d+1):
            name = f"c_{i}_{d-i}"
            names.append(name)
            term = ParamVar(name,"number")
            for var in "s"*i+"a"*(d-i):
                term = E("MUL",(term,E("VAR",(var,))))
            expr = term if expr is None else E("ADD",(expr,term))
    return expr,tuple(names)


def audit(rows,q,pred,legal,observe,degree=2):
    """No alternate formula, test label or experiment outcome supplied to inference."""
    start = clock()
    expr,names = basis(degree)
    work = Work(100000,10000000)
    def solve(data):
        return infer(expr,NAMES,names,[(env(s,a),Q(y)) for s,a,y in data],None,on_step=work.symbolic)
    def apply(binding,p):
        return eval_math_expr(substitute(expr,binding),env(*p),None,_max_depth=32)
    status,_ = solve(rows)
    base,ref = solve(rows+[(*q,pred)])
    other,witness = solve(rows+[(*q,pred+Q(7,3))])
    log = dict(status=status,base=base,alternative=other,degree=degree)
    def end(reason):
        return dict(log,reason=reason,steps=work.spent(),ns=clock()-start)
    if base not in ("unique","underdetermined"):
        return end("outside_model")
    if other=="inconsistent":
        return end("identified_in_family")
    if other!="unique":
        return end("unresolved" if other=="underdetermined" else "unsupported")
    log["witness"] = {n:str(v) for n,v in witness.items()}
    assert all(apply(witness,(s,a))==y for s,a,y in rows)
    assert apply(witness,q)==pred+Q(7,3)
    for point in legal:
        assert point!=q and point not in [r[:2] for r in rows]
        # The two feasible bindings differ along the only unconstrained direction.
        if apply(witness,point)==apply(ref,point):
            continue
        observed = observe(*point)
        new,fit = solve(rows+[(*point,observed)])
        log.update(experiment=point,observed=str(observed),post=new)
        if new=="unique":
            log.update(revised=str(apply(fit,q)),coefficients={n:str(v) for n,v in fit.items()})
            return end("revised_in_family")
        return end("unresolved")
    return end("no_accessible_test")


def run():
    results = []
    for radius in (2,3,5):
        corners = list(product((-radius,radius),repeat=2))+[(0,0)]
        for extra in (False,True):
            points = corners+([(0,1)] if extra else [])
            for q in ((1,0),(1,1)):
                for b in (0,1):
                    def law(s,a):
                        return s+a+b*(s*s-a*a)
                    results.append(test(points,q,law,f"r{radius}_extra{extra}_b{b}"))
        # Exploratory translation after the unshifted off-diagonal case produced dissent.
        shifted = [(s+4,a+5) for s,a in corners]
        for q in ((5,5),(5,6)):
            for b in (0,1):
                def translated(s,a):
                    return s+a+b*((s-4)**2-(a-5)**2)
                results.append(test(shifted,q,translated,f"translated{radius}_b{b}",range(4,8)))
    original = list(zip((1,2,-4,5,8),range(-2,3)))
    for hidden in (False,True):
        results.append(test(original,(3,4),lambda s,a:s+a+17*(hidden and a>3),f"hidden{hidden}"))
    return results


def test(points,q,fn,label,actions=range(4)):
    rows = [(s,a,fn(s,a)) for s,a in points]
    first,work = discover(rows,True)
    fits,collection = candidates(rows,3)
    meter = Work(100000,1000000)
    pred = value(first,q,meter) if first else None
    votes = Counter(str(value(e,q,meter)) for e in fits)
    log = dict(label=label,rows=rows,query=q,baseline=str(pred),first=work,votes=votes,
               collection=collection,truth=str(fn(*q)))
    if pred is not None and fits and set(votes)=={str(pred)}:
        legal = [(q[0],a) for a in actions if a!=q[1] and (q[0],a) not in points]
        log["audit"] = [audit(rows,q,pred,legal,fn,d) for d in (1,2,3)]
        fit = log["audit"][1]
        if "coefficients" in fit:
            expression = substitute(basis(2)[0],{n:Q(v) for n,v in fit["coefficients"].items()})
            grid = list(product((-7,-3,11,13),(-3,0,1,4,8)))
            fit["audit_correct"] = sum(eval_math_expr(expression,env(*p),None,_max_depth=32)==fn(*p) for p in grid)
    log["audit_meter"] = meter.spent()
    return log


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
