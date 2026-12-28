"""Prediction-only entry point. Run python3 -m concept.benchmarks.post53_initiative."""
import json
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.post53_disagreement import project, plan
from concept.benchmarks.post53_experiments import TRAIN, CASES, candidates, Work, value
from concept.benchmarks.post53_transitions import discover


def predict(rows, query, actions, observe, policy, seed):
    """No target label, law, ambiguity flag or instruction to query on a particular task."""
    start = clock()
    meter = Work(100000,1000000)
    expr, first = discover(rows,True)
    initial = value(expr,query,meter) if expr else None
    log = dict(first=first, initial=str(initial), observations=[], search_ops=first["ops"])
    def finish(reason, answer):
        return dict(log, reason=reason, answer=str(answer) if answer is not None else None,
                    check_ops=meter.spent(), ns=clock()-start)
    if policy=="stock":
        return finish("first_fit",initial)
    s,a = query
    legal = [b for b in actions if b!=a and all((s,b)!=(x,y) for x,y,_ in rows)]
    if policy=="always_random":
        if not legal:
            return finish("no_action",initial)
        b = Random(seed).choice(legal)
    else:
        fits,work = candidates(rows,3)
        log["collection"] = work
        log["search_ops"] += work["ops"]
        votes = {value(e,query,meter) for e in fits} - {None}
        log["predictions"] = sorted(map(str,votes))
        if len(votes)<2:
            return finish("no_disagreement" if votes else "no_fit",initial)
        if policy=="trigger_random":
            if not legal:
                return finish("no_action",None)
            b = Random(seed).choice(legal)
        else:
            groups = project(fits,s)
            projected = {value(es[0],query,meter) for es in groups.values()}
            log["projected_predictions"] = sorted(map(str,projected))
            if len(projected)<2:
                return finish("unsupported_disagreement",None)
            proposal = plan(groups,s,legal,"constraint")
            log["proposal"] = proposal
            if not proposal["chosen"]:
                return finish("no_separating_action",None)
            b = proposal["chosen"][0]
    result = observe(s,b)
    log["observations"].append([s,b,result])
    revised,refit = discover(rows+[(s,b,result)],True)
    log["refit"] = refit
    log["search_ops"] += refit["ops"]
    answer = value(revised,query,meter) if revised else None
    return finish("refit",answer)


def run():
    records = []
    for seed in (53,54,55):
        rng = Random(seed)
        # Different state coordinates, action support held fixed.
        states = rng.sample([-8,-6,-4,-3,1,2,5,7,8,9],5)
        tasks = [(name,kind) for name in CASES for kind in ("extrapolate","agreement","rich")]
        rng.shuffle(tasks)
        for name,kind in tasks:
            fn = CASES[name]
            acts = [-2,-1,0,1,2] if kind=="rich" else [a for _,a in TRAIN]
            rows = [(s,a,fn(s,a)) for s,a in zip(states,acts)]
            query = (3,1 if kind=="agreement" else 4)
            def observe(s,b):
                assert (s,b)!=query and s==3 and b in (0,1,2,3)
                return fn(s,b)
            policies = ["stock","always_random","trigger_random","initiative"]
            rng.shuffle(policies)
            arms = {p:predict(rows,query,range(4),observe,p,seed*100+tasks.index((name,kind))) for p in policies}
            for arm in arms.values():
                arm["correct"] = arm["answer"]==str(fn(*query))
            records.append(dict(seed=seed,law=name,kind=kind,rows=rows,query=query,
                                truth=fn(*query),arms=arms))
    rows = [(s,a,s+a*a) for s,a in TRAIN]
    def forbidden(*args):
        raise AssertionError("No valid distinguishing action")
    blocked = predict(rows,(3,4),range(2),forbidden,"initiative",0)
    # Follow-up control. The laws agree on every legal observation, including the rich training set.
    def invisible(s,a):
        return s+a+17*(a>3)
    rich = [(s,a,invisible(s,a)) for s,a in zip((1,2,-4,5,8),range(-2,3))]
    hidden = predict(rich,(3,4),range(4),invisible,"initiative",0)
    return dict(records=records,restricted=blocked,hidden=hidden,hidden_truth=invisible(3,4))


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
