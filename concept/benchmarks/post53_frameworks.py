"""Trace-derived challenges to unanimous predictions. Run as a module."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.post53_experiments import Collect, Work, Exhausted, value
from concept.benchmarks.post53_transitions import E, NAMES, env
from concept.tokens.anti_unify import ParamVar
from concept.tokens.abstraction import infer


class Trace(Collect):
    def _eval_expr(self, expr, envs, domain, w):
        self.seen.setdefault(expr,None)
        return super()._eval_expr(expr,envs,domain,w)


def mine(rows):
    sc = Trace(None,{},residual_join=True,keep_alternatives=3)
    sc.seen,sc.fits = {},{}
    sc.target = tuple(F(y) for s,a,y in rows)
    w = Work(400,100000)
    try:
        sc.solve([(env(s,a),F(y)) for s,a,y in rows],NAMES,work=w)
    except Exhausted:
        pass
    return list(sc.fits.values()),list(sc.seen),dict(ops=w.spent(),evals=w.evaluated)


def size(e):
    return 1+sum(size(t) for t in e.args if isinstance(t,E))


def challenge(rows,query,baseline,terms,legal,observe,mode):
    start = clock()
    meter = Work(100000,10000000)
    leaves = [E("CONST",(1,))]+[E("VAR",(v,)) for v in NAMES]
    if mode=="leaves":
        terms = []
    elif mode=="shuffled":
        terms = Random(53).sample(terms,len(terms))
    else:
        terms = sorted(terms,key=size)
    basis = []
    template = None
    log = dict(attempts=0)
    def finish(status):
        return dict(log,status=status,ns=clock()-start,work=meter.spent())
    def evaluate(e,p):
        return value(e,p,meter)
    for candidate in leaves+terms:
        vals = [evaluate(candidate,(s,a)) for s,a,_ in rows]
        if None in vals:
            continue
        if basis:
            names = tuple(f"k{i}" for i in range(len(basis)))
            status,fit = infer(template,NAMES,names,[(env(s,a),y) for (s,a,_),y in zip(rows,vals)],
                               None,on_step=meter.symbolic)
            log["attempts"]+=1
            if status=="unique":
                residual = candidate
                for e,k in zip(basis,names):
                    if fit[k]:
                        residual = E("SUB",(residual,E("MUL",(fit[k],e))))
                gap = evaluate(residual,query)
                if not gap:
                    continue
                assert all(evaluate(residual,(s,a))==0 for s,a,_ in rows)
                log.update(residual=residual.pretty(),query_effect=str(gap),basis=[e.pretty() for e in basis])
                for p in legal:
                    delta = evaluate(residual,p)
                    y = evaluate(baseline,p)
                    if not delta or y is None:
                        continue
                    result = observe(*p)
                    scale = (F(result)-y)/delta
                    revised = E("ADD",(baseline,E("MUL",(scale,residual))))
                    log.update(probe=p,outcome=str(result),scale=str(scale),program=revised.pretty(),
                               prediction=str(evaluate(revised,query)))
                    if mode=="followup":
                        # Test whether effects rescaled by a measured input give different laws.
                        versions = [revised]
                        for var in leaves[1:]:
                            for op in ("MUL","DIV"):
                                effect = E(op,(residual,var))
                                d = evaluate(effect,p)
                                if not d or any(evaluate(effect,(s,a))!=0 for s,a,_ in rows):
                                    continue
                                version = E("ADD",(baseline,E("MUL",((F(result)-y)/d,effect))))
                                if evaluate(version,query) is not None:
                                    versions.append(version)
                        for test in product(range(1,10),range(-3,9)):
                            if test in [query,p]+[r[:2] for r in rows]:
                                continue
                            predictions = [evaluate(v,test) for v in versions]
                            if None in predictions or len(set(predictions))<2:
                                continue
                            observed = observe(*test)
                            log.update(second=test,second_result=str(observed),
                                       predictions=list(map(str,predictions)))
                            remaining = [v for v,t in zip(versions,predictions) if t==observed]
                            if not remaining:
                                return finish("rejected"),None
                            revised = remaining[0]
                            log.update(program=revised.pretty(),prediction=str(evaluate(revised,query)),
                                       survivors=len(remaining))
                            break
                    return finish("tested"),revised
                return finish("no_accessible_probe"),None
            if status!="inconsistent":
                continue
        # Leave one observation beyond fitted rank. Never accept arbitrary interpolation.
        if len(basis)<len(rows)-1:
            term = E("MUL",(ParamVar(f"k{len(basis)}","number"),candidate))
            template = term if template is None else E("ADD",(template,term))
            basis.append(candidate)
    return finish("no_witness"),None


def trial(label,points,q,law):
    rows = [(s,a,law(s,a)) for s,a in points]
    start = clock()
    fits,terms,work = mine(rows)
    meter = Work(100000,1000000)
    votes = Counter(str(value(e,q,meter)) for e in fits)
    log = dict(label=label,rows=rows,query=q,votes=votes,work=work,terms=len(terms),
               mine_ns=clock()-start,truth=str(law(*q)))
    if len(votes)!=1 or "None" in votes:
        return log
    baseline = min(fits,key=lambda e:len(e.pretty()))
    log["baseline"] = baseline.pretty()
    legal = [(q[0],a) for a in range(-3,9) if (q[0],a) not in points+[q]]
    for mode in ("leaves","shuffled","trace","followup"):
        record,program = challenge(rows,q,baseline,terms,legal,law,mode)
        held = list(product((11,12,13,14),(-4,-2,1,3,7)))
        record["held"] = sum(value(program or baseline,p,meter)==law(*p) for p in held)
        log[mode]=record
    return log


def run():
    out=[]
    for r in (2,3,5):
        corners=[(4+s,5+a) for s,a in list(product((-r,r),repeat=2))+[(0,0)]]
        for b in (0,1):
            out.append(trial(f"prior_{r}_{b}",corners,(5,5),lambda s,a:s+a+b*((s-4)**2-(a-5)**2)))
    for seed in (53,54,55):
        states=Random(seed).sample([1,2,3,4,5,6,7,8,9,10],8)
        for name,action in (("square",lambda s:s*s+3*s+7),
                            ("reciprocal",lambda s:F(7,s)+3),
                            ("interaction",lambda s:F(5*s+7,s-2) if s!=2 else None)):
            pts=[(s,action(s)) for s in states if action(s) is not None]
            def gap(s,a):
                return (s-2)*a-5*s-7 if name=="interaction" else a-action(s)
            for b in (0,2):
                out.append(trial(f"{name}_{seed}_{b}",pts,(6,4),lambda s,a:s+a+b*gap(s,a)))
        out.append(trial(f"miss_{seed}",[(s,s*s+3*s+7) for s in states],(6,4),
                         lambda s,a:s+a+(a-s*s-3*s-7)**2))
        out.append(trial(f"rich_{seed}",list(zip(states,[6,2,-1,4,7,3,5,0])),(6,4),lambda s,a:s+a))
    return out


if __name__=="__main__":
    print(json.dumps(run(),indent=2,default=str))
