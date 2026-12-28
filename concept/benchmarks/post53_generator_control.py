"""Paired structure-source ablation. Run with python3 -m concept.benchmarks.post53_generator_control."""
import json
from fractions import Fraction as F
from itertools import product
from random import Random
from time import perf_counter_ns as clock
from unittest.mock import patch

from concept.benchmarks import post53_frameworks as fw
from concept.benchmarks.post53_frameworks import E, NAMES, env, Work, Exhausted, value
from concept.tokens.unified_scheduler import UnifiedScheduler, NUMBER


class Ordinary(UnifiedScheduler):
    def _eval_expr(self, expr, *args):
        result = super()._eval_expr(expr, *args)
        self.seen.setdefault(expr, None)
        return result


def breadth():
    levels = [[E("VAR", (v,)) for v in NAMES] + [E("CONST", (i,)) for i in (1,2,3)]]
    while True:
        level = []
        for i, left in enumerate(levels):
            j = len(levels)-1-i
            for x, a in enumerate(left):
                for y, b in enumerate(levels[j]):
                    for op in NUMBER:
                        if op in ("ADD","MUL") and (i,x) > (j,y):
                            continue
                        expr = E(op, (a,b))
                        yield expr
                        level.append(expr)
        levels.append(level)


def generate(kind, points, limits, labels=None):
    start = clock()
    w = Work(*limits)
    solution = None
    sc = (fw.Trace if kind=="extended" else Ordinary)(
        None, {}, residual_join=labels is not None,
        keep_alternatives=3 if kind=="extended" else 1)
    sc.seen = {}
    try:
        if kind=="breadth":
            environments = [env(*p) for p in points]
            sc._memo = {}
            for _ in range(5):
                w.charge()
            stream = breadth()
            while w.evaluated < w.limit:
                w.charge()
                sc._eval_expr(next(stream), environments, "number", w)
        else:
            # No residual joins or acquired library for the blind scheduler.
            target = tuple(map(F, labels)) if labels is not None else (F(10**50),)*len(points)
            sc.target, sc.fits = target, {}
            solution, _ = sc.solve([(env(*p),y) for p,y in zip(points,target)], NAMES, work=w)
            if labels is None:
                assert solution is None
    except Exhausted:
        pass
    terms = list(sc.seen)
    assert w.evaluated <= limits[0] and w.spent() <= limits[1]
    return solution, terms, dict(ns=clock()-start, candidates=w.evaluated, work=w.spent(),
                                 terms=len(terms), solution=solution.pretty() if solution else None)


def trial(label, points, q, law):
    rows = [(s,a,law(s,a)) for s,a in points]
    legal = [(q[0],a) for a in range(-3,9) if (q[0],a) not in points+[q]]
    held = list(product((11,12,13,14),(-4,-2,1,3,7)))
    full = (400,100000)
    base, trace, cost = generate("ordinary", points, full, [y for _,_,y in rows])
    assert base is not None
    def score(expr):
        return sum(value(expr,p,Work(100,100000))==law(*p) for p in held)
    record = dict(label=label, baseline=score(base), arms={})
    separate = [(2,-2),(3,1),(8,2),(4,3),(10,-1)]
    for name, coords, source in (
        ("ordinary",points,(base,trace,cost)),
        ("extended",points,generate("extended", points, full, [y for _,_,y in rows])),
        ("transfer",separate,generate("ordinary", separate, full, [s+a**3 for s,a in separate]))):
        limits = full if name=="extended" else (source[2]["candidates"],source[2]["work"])
        for kind in ("trace","breadth","forward"):
            _, terms, generation = source if kind=="trace" else generate(kind,coords,limits)
            # Retrospective diagnostic only, never fed into selection.
            def factors(e):
                if e.op == "MUL":
                    return sum(map(factors, e.args))
                return 1 if e == E("VAR", ("s",)) else 100
            cube_rank = next((i for i,e in enumerate(sorted(terms,key=fw.size),1)
                              if factors(e)==3), None)
            meter = Work(100000,50000)
            probes = []
            def observe(s,a):
                probes.append((s,a))
                return law(s,a)
            with patch.object(fw,"Work",lambda *_:meter):
                start = clock()
                try:
                    log, program = fw.challenge(rows,q,base,terms,legal,observe,"trace")
                except Exhausted:
                    log, program = dict(status="exhausted",ns=clock()-start,work=meter.spent()),None
            assert len(probes)<=1 and meter.spent()<=50000
            record["arms"][name+"_"+kind] = dict(generation=generation, limits=limits, cube_rank=cube_rank,
                challenge=log, probes=probes, held=score(program or base))
    return record


def run():
    with patch.object(fw,"trial",trial):
        results = fw.run()
    for seed in (56,57,58):
        states = Random(seed).sample(range(1,11),8)
        for name, action in (("cube",lambda s:s**3+2*s+5),
                             ("inverse2",lambda s:F(7,s*s)+3)):
            for b in (0,2):
                results.append(trial(f"{name}_{seed}_{b}",[(s,action(s)) for s in states],
                                     (6,4),lambda s,a:s+a+b*(a-action(s))))
    return results


if __name__=="__main__":
    print(json.dumps(run(),indent=2,default=str))
