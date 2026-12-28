"""Find a discriminating action without scoring the action space. Python 3, b0611fe."""
from fractions import Fraction as Q
from itertools import combinations
from math import isqrt
from random import Random
from time import perf_counter_ns as clock
import json

from concept.benchmarks.post53_experiments import candidates, TRAIN, CASES, HELD, value, Work
from concept.benchmarks.post53_transitions import discover
from concept.tokens.property_index import derive_exact_poly, _poly_sub
from concept.tokens.recursive_library import scope_math, substitute
from concept.tokens.req_solver import NONZERO, _vec_matches


def roots(poly):
    """Exact integer zeros of a nonzero polynomial of degree at most two."""
    if len(poly)==1:
        if not poly[0]:
            raise ValueError("identical polynomials")
        return set()
    if len(poly)==2:
        xs = [-poly[0]/poly[1]]
    else:
        c,b,a = poly
        d = b*b-4*a*c
        if d<0:
            return set()
        r = Q(isqrt(d.numerator),isqrt(d.denominator))
        if r*r!=d:
            return set()
        xs = [(-b+t)/(2*a) for t in (r,-r)]
    return {int(x) for x in xs if x.denominator==1}


def project(fits,state):
    groups = {}
    for e in sorted(fits,key=lambda x:len(x.pretty())):
        poly = derive_exact_poly(substitute(scope_math(e),{"s":Q(state)}),"a")
        if poly is not None:
            groups.setdefault(poly,[]).append(e)
    return groups


def plan(groups,state,actions,mode):
    start = clock()
    w = Work(1000000,10000000)
    pairs = list(combinations(groups,2))
    banned = set()
    tested = 0
    chosen = None
    if mode=="constraint":
        for p,q in pairs:
            banned.update(roots(_poly_sub(p,q)))
        actions = (x for x in actions if x not in banned)
    if pairs:
        for a in actions:
            tested += 1
            vals = {p:value(es[0],(state,a),w) for p,es in groups.items()}
            if all(_vec_matches((vals[p]-vals[q],),(NONZERO,)) for p,q in pairs):
                if chosen is None:
                    chosen = (a,list(map(str,vals.values())))
                if mode!="exhaustive":
                    break
    return dict(ns=clock()-start,checked=tested,ops=w.spent(),chosen=chosen,
                equations=len(pairs) if mode=="constraint" else 0,excluded=sorted(banned))


def run():
    out = {}
    for family in ("add","subtract","multiply"):
        rows = [(s,a,CASES[family](s,a)) for s,a in TRAIN]
        start = clock()
        fits,work = candidates(rows,3)
        work["ns"]=clock()-start
        start = clock()
        groups = project(fits,3)
        info = dict(generation=work,projection_ns=clock()-start,fits=len(fits),
                    unsupported=len(fits)-sum(map(len,groups.values())),
                    representatives=[dict(poly=list(map(str,p)),expr=es[0].pretty(),count=len(es))
                                     for p,es in groups.items()],timings={})
        for n in (2,20,1000,10**9):
            modes = ["constraint","early","exhaustive"] if n<=1000 else ["constraint","early"]
            trials = []
            for i in range(6):
                trials.append({m:plan(groups,3,range(n),m) for m in Random(i).sample(modes,len(modes))})
            info["timings"][n]=trials
        selected = info["timings"][20][0]["constraint"]["chosen"]
        assert selected and selected[0] not in (0,1)
        point = (3,selected[0])
        info["outcomes"] = {}
        for name in (family,family+"_square"):
            fn = CASES[name]
            assert all(fn(s,a)==y for s,a,y in rows)
            y = fn(*point)
            meter = Work(100000,1000000)
            surviving = [e for e in fits if value(e,point,meter)==y]
            expr,refit = discover(rows+[(*point,y)],True)
            info["outcomes"][name] = dict(observation=y,consistent=len(surviving),
                filter_ops=meter.spent(),refit=refit,
                held_correct=sum(value(expr,p,meter)==fn(*p) for p in HELD) if expr else 0)
        out[family] = info
        info["original_pool"] = []
        for state in (-2,0,3,6):
            result = plan(project(fits,state),state,range(-2,3),"constraint")
            info["original_pool"].append(dict(state=state,**result))
            if result["chosen"]:
                break
        info["random_order"] = []
        for seed in range(30):
            actions = Random(seed).sample(range(20),20)
            info["random_order"].append(plan(groups,3,actions,"early"))
    # Fresh observations chosen to move the points of agreement.
    out["shifted"] = []
    for lo,hi in [(-1,1),(0,2),(1,2)]:
        rows = [(s,hi if a else lo,s+(hi if a else lo)**2) for s,a in TRAIN]
        fits,work = candidates(rows,3)
        groups = project(fits,3)
        out["shifted"].append(dict(rows=rows,classes=len(groups),generation=work,
            result=plan(groups,3,range(20),"constraint")))
    return out


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
