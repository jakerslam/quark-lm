"""Paired verified dependency transfer experiment. Run as a module."""
import json
from collections import Counter
from itertools import product, islice
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.post53_generator_control import (
    generate, breadth, E, NUMBER, Work, Exhausted, value,
)
from concept.benchmarks.post53_transitions import RULES

S, A = (E("VAR", (name,)) for name in ("s","a"))
LEAVES = [S,A] + [E("CONST",(i,)) for i in (1,2,3)]
VERIFY = list(product(range(7,11), (-5,-2,0,3,6)))
HELD = list(product(range(15,21), (-7,-3,1,4,8)))
GRID = list(product(range(-5,6), repeat=2))


def nodes(expr):
    if expr.op in NUMBER:
        yield expr
        for child in expr.args:
            yield from nodes(child)


def intervene(expr, part, delta):
    if expr == part:
        return E("ADD",(part,E("CONST",(delta,))))
    if expr.op not in NUMBER:
        return expr
    return E(expr.op, tuple(intervene(x,part,delta) for x in expr.args))


def learn(seed):
    start = clock()
    points = Random(seed).sample(GRID,8)
    support, coverage = Counter(), Counter()
    traces, roots, logs = {}, set(), {}
    meter = Work(100000,800000)
    for name, rule in RULES.items():
        root, trace, log = generate("ordinary",points,(400,100000),[rule(*p) for p in points])
        logs[name] = log
        traces.update(dict.fromkeys(trace))
        if root is None:
            continue
        roots.add(root)
        truth = [rule(*p) for p in VERIFY]
        log["verified"] = [value(root,p,meter) for p in VERIFY] == truth
        if not log["verified"]:
            continue
        log["effects"] = {}
        for part in dict.fromkeys(list(nodes(root))[1:]):
            effects = set()
            for delta in (-1,1):
                edited = intervene(root,part,delta)
                for p,y in zip(VERIFY,truth):
                    result = value(edited,p,meter)
                    if result is not None and result != y:
                        effects.add(p)
            log["effects"][part.pretty()] = len(effects)
            support[part] += 1
            coverage[part] += len(effects)
    credited = sorted((x for x in support if coverage[x]),
                      key=lambda x:(-support[x],-coverage[x],x.pretty()))[:8]
    k = len(credited)
    unused = [x for x in traces if x not in support and x not in roots]
    banks = dict(verified=credited, dependency=sorted(support,key=lambda x:(-support[x],x.pretty()))[:8],
                 sampled=Random(seed).sample(unused,k))
    cost = dict(ns=clock()-start, verification_and_credit=meter.spent(), sources=logs)
    return banks, cost


def tasks():
    features = lambda s,a: (s*s,a*a,s*a,s+a,s-a,a-s,s**3,a**3,s*s*a,s*a*a)
    contexts = lambda x,s,a: (x+3,2*x,s-x,x-a,x*s,x*x)
    def fingerprint(fn):
        return tuple(fn(*p) for p in GRID)
    seen = {fingerprint(fn) for fn in RULES.values()} | {fingerprint(lambda s,a:s),fingerprint(lambda s,a:a)}
    for i,j in product(range(10),range(6)):
        def fn(s,a,i=i,j=j):
            return contexts(features(s,a)[i],s,a)[j]
        key = fingerprint(fn)
        if key not in seen and len(set(key))>1:
            seen.add(key)
            yield f"{i}.{j}",fn


def stream(parts):
    yield from LEAVES
    yield from parts
    for leaf, op, part in product(LEAVES, NUMBER, parts):
        yield E(op,(part,leaf))
        if op in ("SUB","DIV"):
            yield E(op,(leaf,part))
    yield from breadth()


def search(bank, points, labels, limit, budget):
    start = clock()
    if isinstance(bank,tuple):
        # Exploratory control: sample all variable-only binary forms uniformly
        # without letting the breadth ordering determine which are available.
        k, order = bank
        pool = [E(op,(x,y)) for op in NUMBER for i,x in enumerate((S,A))
                for j,y in enumerate((S,A)) if op in ("SUB","DIV") or i<=j]
        if order is None:
            bank = [x for x in pool if x.op not in ("SUB","DIV") or x.args[0]!=x.args[1]][:k]
        else:
            bank = Random(order).sample(pool,k)
    if isinstance(bank,int):
        bank = list(islice((e for e in breadth() if all(x in (S,A) for x in e.args)),bank))
    w = Work(limit,budget)
    answer = None
    try:
        for expr in islice(stream(bank),limit):
            w.charge()
            if all(value(expr,p,w)==y for p,y in zip(points,labels)):
                answer = expr
                break
    except Exhausted:
        pass
    return answer, dict(ns=clock()-start, candidates=w.evaluated, work=w.spent(),
                        program=answer.pretty() if answer else None)


def run(seed):
    suite = list(tasks())
    banks, cost = learn(seed)
    result = dict(seed=seed, acquisition=cost,
                  banks={k:[x.pretty() for x in v] for k,v in banks.items()}, trials=[])
    banks.update(generic=len(banks["verified"]), breadth=[], cold=[])
    banks["pruned"] = (banks["generic"],None)
    banks["generic_cold"] = banks["generic"]
    banks.update({f"random{i}":(banks["generic"],i) for i in range(10)})
    points = Random(seed+100).sample(list(product(range(-14,-6),range(-6,7))),8)
    for label,fn in suite:
        labels = [fn(*p) for p in points]
        for limit in (64,256):
            budget = limit*3000//64
            def test(parts, extra=False):
                expr,log = search(parts,points,labels,limit+3200//len(suite)*extra,
                                  budget+1600000//len(suite)*extra)
                log["correct"] = expr is not None and all(
                    value(expr,p,Work(100,10000))==fn(*p) for p in HELD)
                return expr,log
            arms = {}
            for name,bank in banks.items():
                expr,arms[name] = test(bank,name.endswith("cold"))
                if name=="verified" and expr is not None:
                    used = set(nodes(expr)).intersection(bank)
                    arms[name]["used"] = sorted(x.pretty() for x in used)
                    if used:
                        arms["removed"] = test([x for x in bank if x not in used])[1]
            result["trials"].append(dict(task=label,limit=limit,arms=arms))
    return result


if __name__=="__main__":
    print(json.dumps([run(seed) for seed in (61,62,63)],indent=2))
