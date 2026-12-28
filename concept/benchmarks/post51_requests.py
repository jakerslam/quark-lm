"""Run python3 -m concept.benchmarks.post51_requests on ee343b9."""
from collections import Counter, defaultdict
from fractions import Fraction
import inspect
import json
from random import Random
from textwrap import dedent
from time import perf_counter_ns as clock

from concept.benchmarks.autoresearch_cycle51 import (
    E, Work, ConsolidatingLearner, HierarchicalPropertyIndex, _goal_select,
    _samples_1d, eval_math_expr, UnifiedScheduler,
)
from concept.tokens.property_index import fit_poly_hypothesis
from concept.tokens import unified_scheduler as scheduler
from concept.tokens.constructive_reasoner import inverse, Term, Exhausted


# Install a single bank-miss extension in a private copy of the pinned method.
class Probe(UnifiedScheduler):
    def request(self, wanted, anchor, op, side, envs, w):
        self.requests += 1
        if wanted in self.answers:
            return self.answers[wanted]
        self.answers[wanted] = None
        for tid in self.postings.get(wanted[:3], ()):
            if w.evaluated >= w.limit:
                break
            w.retrieved += 1
            call = E("CALL", (tid, E("VAR", ("x",))))
            w.charge()
            vals = self._eval_expr(call, envs, "number", w)
            if vals == wanted:
                self.hits.append((anchor,op,side,tid))
                self.answers[wanted] = [Term(call, vals, scheduler.expanded_op_cost(call,self.lib),1)]
                break
        return self.answers[wanted]


def install():
    src = dedent(inspect.getsource(UnifiedScheduler.solve))
    key = "matches = bank_by_vals.get(wanted_vec)"
    assert src.count(key) == 1
    space = " " * next(line.index(key) for line in src.splitlines() if key in line)
    src = src.replace(key, key+"\n"+space+"if not matches:\n"+space+
                      "    matches = self.request(wanted_vec, expr, op, side, envs, w)")
    namespace = vars(scheduler).copy()
    exec(src, namespace)
    Probe.solve = namespace["solve"]


def build(n, offset):
    start = clock()
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    for k in range(offset,offset+n):
        rows = _samples_1d(lambda v:Fraction(1,v+k))
        lr.promote(str(k),E("DIV",(1,E("ADD",(x,k)))),("x",),rows[5:])
    g = lr.graph
    pi = HierarchicalPropertyIndex(g.lib,g.domains)
    t = clock()
    postings = defaultdict(list)
    w = Work(400,100000)
    for tid in pi.by_arity[1]:
        call = E("CALL",(tid,x))
        sig = tuple(eval_math_expr(call,env,g.lib,_on_op=w.operation)
                    for env,_ in rows[:3])
        postings[sig].append(tid)
    return (g,pi,postings), dict(base_ns=t-start,index_ns=clock()-t,
                                  index_ops=w.spent(),index_calls=w.calls,keys=len(postings))


def context(state, rows):
    if tuple(y for e,y in rows[:3]) in state[2]:
        return "posting"
    poly = fit_poly_hypothesis(rows[:5],"x")
    return str(len(poly)-1) if poly else "unfit"


def run(state, rows, mode, rule=None, policy=None):
    t = clock()
    if mode == "policy":
        mode = policy.get(context(state,rows),"all")
    g,pi,postings = state
    demos = rows[:5]
    envs = [e for e,_ in demos]
    w = Work(400,100000)
    sc = (Probe if mode in ("request","learned","direct") else UnifiedScheduler)(
        g.lib,g.domains,index=None,recent_reserve=0,diversity_activation=True,
        residual_join=True,memoize_calls=True,goal_directed_complement=True,
        retrieval_rounds=1,property_index=pi)
    sc.postings,sc.requests,sc.answers,sc.hits = postings,0,{},[]
    sc._memo = {}
    expr = None
    replay = False
    try:
        if mode == "direct":
            hit = sc.request(tuple(y for e,y in demos),None,None,0,envs,w)
            if hit:
                expr = hit[0].expr
        if mode == "learned" and rule:
            anchor,op,side = rule
            w.charge()
            vals = sc._eval_expr(anchor,envs,"number",w)
            w.inverse(len(demos))
            target = tuple(y for _,y in demos)
            for want in inverse(op,target,vals,side,"number"):
                found = sc.request(want,anchor,op,side,envs,w)
                if found:
                    pair = (anchor,found[0].expr)
                    candidate = E(op, pair[::-1] if side else pair)
                    w.charge()
                    if sc._eval_expr(candidate,envs,"number",w) == target:
                        expr,replay = candidate,True
                        break
        if expr is None:
            off = frozenset() if mode=="all" else frozenset(pi.by_arity[1].difference(_goal_select(pi,demos)))
            expr,_ = sc.solve(demos,("x",),work=w,deactivated=off,
                              resumable_activation=mode!="all",expand_after_evals=80,expand_after_ops=20000)
    except Exhausted:
        expr = None
    calls = []
    verify = Work(400,100000)
    ok = expr is not None and all(eval_math_expr(expr,e,g.lib,_on_call=calls.append,
        _on_op=verify.operation)==y for e,y in rows[5:])
    elapsed = clock()-t
    evidence = None
    for a,o,s,tid in sc.hits:
        if ok and tid in calls and expr == E(o, ((a,E("CALL",(tid,E("VAR",("x",)))))[::(-1 if s else 1)])):
            evidence = (a,o,s)
    return dict(mode=mode,ok=ok,ns=elapsed,ops=w.spent(),evals=w.evaluated,verify_ops=verify.spent(),
                calls=calls,search_calls=w.calls,requests=sc.requests,distinct=len(sc.answers),
                hits=[h[-1] for h in sc.hits],program=expr.pretty() if expr else None,replay=replay), evidence


def main():
    install()
    t = clock()
    state,setup = build(6,11)
    training = []
    counts = Counter()
    for k in (12,14,16):
        rows = _samples_1d(lambda x:x*x-Fraction(1,x+k))
        r,rule = run(state,rows,"request")
        training.append(r)
        if rule:
            counts[rule]+=1
    rule = counts.most_common(1)[0][0] if counts else None
    model = [(a.pretty(),op,side,c) for (a,op,side),c in counts.items()]
    result = dict(training=training,setup=setup,model=model,training_ns=clock()-t,tests=[])
    start = clock()
    scores = defaultdict(Counter)
    logs = []
    for k in (11,13,15):
        for fn in (lambda x:x*x-Fraction(1,x+k),lambda x:x*x+Fraction(1,x+k),
                   lambda x:Fraction(1,x+k),lambda x:x*x-x):
            rows = _samples_1d(fn)
            key = context(state,rows)
            for arm in ("all","global","request","learned","direct"):
                r,_ = run(state,rows,arm,rule)
                scores[key][arm] += r["ops"] + (0 if r["ok"] else 100001)
                logs.append(dict(context=key,**r))
    policy = {k:min(v,key=v.get) for k,v in scores.items()}
    result.update(policy=policy, calibration=logs, policy_ns=clock()-start)
    rng = Random(51)
    for n in (2,8,32):
        state,setup = build(n,41)
        tasks = dict(same=lambda x,k:x*x-Fraction(1,x+k),
                     changed=lambda x,k:x*x+Fraction(1,x+k),
                     easy=lambda x,k:x*x+x, direct=lambda x,k:Fraction(1,x+k))
        for name,fn in tasks.items():
            for k in (41,40+n):
                rows = _samples_1d(lambda x:fn(x,k),(-3,-1,1,3,7,9,13))
                trials = []
                for _ in range(4):
                    modes = ["all","global","request","learned","direct","policy"]
                    rng.shuffle(modes)
                    trials.append({m:run(state,rows,m,rule,policy)[0] for m in modes})
                result["tests"].append(dict(n=n,setup=setup,task=name,k=k,trials=trials))
    return result


if __name__ == "__main__":
    print(json.dumps(main(),indent=2))
