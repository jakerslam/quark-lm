"""Exploratory version-space experiment on the existing arithmetic scheduler."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.anti_unify import ExprNode as E
from time import perf_counter_ns as clock

from concept.benchmarks.post53_transitions import env, NAMES, discover
from concept.quantitative.engine import eval_math_expr, MathError
from concept.tokens.constructive_reasoner import Work, Exhausted
from concept.tokens.unified_scheduler import UnifiedScheduler


class Collect(UnifiedScheduler):
    """Keep exact fits at the evaluation boundary and let the agenda continue."""
    def _eval_expr(self, expr, envs, domain, w):
        values = super()._eval_expr(expr, envs, domain, w)
        if values == self.target:
            self.fits[expr.pretty()] = expr
            return None
        return values


def candidates(rows, keep):
    sc = Collect(None, {}, residual_join=True, keep_alternatives=keep)
    sc.target = tuple(Q(y) for s,a,y in rows)
    sc.fits = {}
    w = Work(400,100000)
    try:
        sc.solve([(env(s,a),Q(y)) for s,a,y in rows],NAMES,work=w)
    except Exhausted:
        pass
    return list(sc.fits.values()),dict(evals=w.evaluated,ops=w.spent())


TRAIN = [(1,0),(2,1),(-4,1),(5,0),(8,1)]
POOL = list(product((-2,0,3,6),(-2,-1,0,1,2)))
HELD = list(product((-9,-5,4,7,11),(-4,-3,0,1,3,4)))
# Same initial evidence in each pair. No oracle is passed to the planner.
CASES = {
    "add": lambda s,a:s+a,
    "add_square": lambda s,a:s+a*a,
    "subtract": lambda s,a:s-a,
    "subtract_square": lambda s,a:s-a*a,
    "multiply": lambda s,a:s*a,
    "multiply_square": lambda s,a:s*a*a,
    "unrepresented_step": lambda s,a:s+a+(a>1)*17,
}


def value(expr, pair, meter):
    v = eval_math_expr(expr,env(*pair),None,_on_op=meter.operation)
    return None if isinstance(v,MathError) else v


def prepare(rows, pool, keep=1):
    start = clock()
    fits, work = candidates(rows,keep)
    meter = Work(100000,1000000)
    groups = {}
    for expr in fits:
        key = tuple(value(expr,p,meter) for p in pool)
        groups.setdefault(key,[]).append(expr)
    work.update(scoring_ops=meter.spent(),fits=len(fits),classes=len(groups),
                prepare_ns=clock()-start)
    return groups,work


def choose(keys, available):
    # Minimize the largest surviving group. An undefined prediction is a distinct outcome.
    if len(keys)<2 or not available:
        return None
    def score(i):
        sizes = Counter(k[i] for k in keys).values()
        return max(sizes),sum(n*n for n in sizes),i
    return min(available,key=score)


def execute(groups, pool, observe, first=None):
    remaining = list(groups)
    available = list(range(len(pool)))
    history = []
    while remaining and len(history)<3:
        i = first if not history and first is not None else choose(remaining,available)
        if i is None:
            break
        available.remove(i)
        point = pool[i]
        predictions = Counter("undefined" if k[i] is None else str(k[i]) for k in remaining)
        outcome = Q(observe(*point))
        remaining = [k for k in remaining if k[i]==outcome]
        history.append(dict(point=point,predictions=predictions,outcome=str(outcome),left=len(remaining)))
    return remaining,history


def assess(fn,pool=POOL,keep=1):
    rows = [(s,a,fn(s,a)) for s,a in TRAIN]
    initial,baseline = discover(rows,True)
    groups,work = prepare(rows,pool,keep)
    keys = list(groups)
    start = clock()
    left,history = execute(groups,pool,fn)
    work["selection_update_ns"] = clock()-start
    validation = Work(100000,1000000)
    def correct(e):
        return sum(value(e,p,validation)==fn(*p) for p in HELD)
    # Pool equivalence does not establish agreement elsewhere. Retain every survivor.
    survivors = [e for k in left for e in groups[k]]
    first_left = []
    for i,p in enumerate(pool):
        # Exhaustive one-query random control. No counterfactual enters active learning.
        first_left.append(sum(k[i]==fn(*p) for k in keys))
    before = next((k for k in keys if initial in groups[k]),None)
    # Select before checking independent outcomes. Never try another candidate on the audit set.
    revision = dict(status="unresolved")
    if len(left)==1:
        proposed = min(survivors,key=lambda e:(len(e.pretty()),e.pretty()))
        revision["program"] = proposed.pretty()
        checks = [(-7,3),(10,-4),(0,1)]
        checks = [p for p in checks if p not in TRAIN and p not in pool]
        evidence = [(env(*p),Q(fn(*p))) for p in checks]
        lr = ConsolidatingLearner(incremental=True)
        tid = lr.promote("transition",proposed,NAMES,evidence)
        if tid:
            restored = ConsolidatingLearner.restore(lr.serialize(),incremental=True)
            call = E("CALL",(tid,E("VAR",("s",)),E("VAR",("a",))))
            hits = sum(eval_math_expr(call,env(*p),restored.graph.lib)==fn(*p) for p in HELD)
            revision.update(status="validated",restored_correct=hits)
        else:
            revision["status"]="rejected"
    initial_score = correct(initial) if initial else None
    scores = [correct(e) for e in survivors]
    def refit(i):
        point = pool[i]
        e,w = discover(rows+[(*point,fn(*point))],True)
        return dict(correct=correct(e) if e else 0,ops=w["ops"])
    controls = [refit(i) for i in range(len(pool))]
    active_refit = controls[pool.index(history[0]["point"])] if history else None
    return dict(revision=revision,refit=active_refit,random_refits=controls,
                rows=rows, baseline=baseline, baseline_correct=initial_score,work=work,
                eliminated_initial=before is not None and before not in left,
                experiments=history, surviving_classes=len(left),surviving_programs=len(scores),
                survivor_correct_histogram=dict(Counter(scores)),validation_ops=validation.spent(),
                representatives=[dict(expr=es[0].pretty(),copies=len(es),predictions=list(map(str,k)),
                                      survived=k in left) for k,es in groups.items()],
                first_query_random_survivors=first_left)


def run():
    cases={n:assess(f) for n,f in CASES.items()}
    restricted = list(product((-2,0,3,6),(0,1)))
    return dict(pool=POOL,held=HELD,cases=cases,restricted_pool=restricted,
                restricted=assess(CASES["add_square"],restricted),
                wider={n:assess(f,keep=3) for n,f in CASES.items()})


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
