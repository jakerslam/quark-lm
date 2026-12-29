"""Research harness for learning goal-to-intermediate arithmetic from verified traces."""
from itertools import product
from operator import add, sub, mul, truediv
import json

from concept.benchmarks.post54_requirements import (
    S, A, E, F, RULES, TRAIN, VERIFY, HELD, env, generate, eval_math_expr)

G, H = (E('VAR',(v,)) for v in ('g','h'))
OPS = dict(ADD=add, SUB=sub, MUL=mul, DIV=truediv)
CAL = list(product(range(-3,4),repeat=2))
TEST = list(product(range(-9,-3), range(-9,10))) + [(0,8),(0,-9),(8,0)]


def value(x, p, **kw):
    return eval_math_expr(x, dict(env(*p), **kw), None)


def cuts(x):
    # Mask one occurrence at a time, including repeated operands.
    if x.op not in OPS:
        return
    for i, child in enumerate(x.args):
        for path, ctx, original in [('',H,child), *cuts(child)]:
            args = list(x.args)
            args[i] = ctx
            yield str(i)+path, E(x.op,tuple(args)), original


def learn(rows, limit=2, prior=None):
    """Enumerate binary trees by size. Only numeric (s,a,g,h) rows enter search."""
    target = tuple(row[3] for row in rows)
    seen = set()
    levels = [[] for _ in range(limit+1)]
    count = 0
    for i,x in enumerate((S,A,G)):
        v = tuple(row[i] for row in rows)
        levels[0].append((x,v,x==G))
        seen.add((v,x==G))
    if prior:
        v = tuple(value(prior,(s,a),g=g) for s,a,g,_ in rows)
        if all(isinstance(t,F) for t in v):
            levels[1].append((prior,v,True))
            seen.add((v,True))
            count += 1
    for n in range(1,limit+1):
        for i in range(n):
            for (x,u,b),(y,v,c) in product(levels[i],levels[n-1-i]):
                for op,fn in OPS.items():
                    count += 1
                    if op=='DIV' and 0 in v:
                        continue
                    z = tuple(map(fn,u,v))
                    key = (z,b or c)
                    if key in seen:
                        continue
                    seen.add(key)
                    expr = E(op,(x,y))
                    if key[1] and z==target:
                        return expr,count
                    levels[n].append((expr,*key))
    return None,count


def assess(ctx, rule, points, holes):
    rows = []
    for p in points:
        goals = [value(ctx,p,h=F(h)) for h in holes]
        for h,g in zip(holes,goals):
            unique = goals.count(g)==1
            recovered = rule is not None and value(rule,p,g=g)==h
            rows.append((p,g,unique,recovered))
    return rows


def guard(rows, pairs=False):
    # Fit a single predicate from observed recovery failures, without error codes.
    options = [('always',lambda p,g:True),('never',lambda p,g:False)]
    for i,name in enumerate('sag'):
        for symbol,fn in [('!=',bool),('>',lambda x:x>0),('<',lambda x:x<0),('=',lambda x:x==0)]:
            options.append((name+symbol+'0',lambda p,g,i=i,f=fn:f((*p,g)[i])))
    if pairs:
        for i,j in ((0,1),(0,2),(1,2)):
            options.append(('sag'[i]+'!='+'sag'[j],lambda p,g,i=i,j=j:(*p,g)[i]!=(*p,g)[j]))
    return min(options,key=lambda t:sum(t[1](p,g)!=ok for p,g,_,ok in rows))


def trial(ctx, original, active, **kwargs):
    examples = []
    for p in TRAIN:
        for h in ([-4,7] if active else [value(original,p)]):
            examples.append((*map(F,p),value(ctx,p,h=F(h)),F(h)))
    rule,count = learn(examples,**kwargs)
    test = assess(ctx,rule,TEST,[-13,0,11])
    calibration = assess(ctx,rule,CAL,[-2,3])
    simple,baseline = guard(calibration,True)
    name,predict = guard(assess(ctx,rule,CAL,[-2,0,3]),True)
    return rule,dict(program=rule.pretty() if rule else None, proposals=count,
        valid=sum(u for _,_,u,_ in test), recovered=sum(u and ok for _,_,u,ok in test),
        simple=simple, simple_missed=sum(u and not baseline(p,g) for p,g,u,_ in test),
        guard=name, unsafe=sum(predict(p,g) and (not u or not ok) for p,g,u,ok in test),
        missed=sum(u and not predict(p,g) for p,g,u,_ in test))


def run():
    results = {}
    for name,fn in dict(RULES,nested=lambda s,a:s+a*(s-a)).items():
        root,_,_ = generate('ordinary',TRAIN,(400,100000),[fn(*p) for p in TRAIN])
        if not root or not all(value(root,p)==fn(*p) for p in VERIFY+HELD+CAL):
            results[name] = None
            continue
        rows = {}
        if name=='nested':
            nested = root,rows
        results[name] = dict(root=root.pretty(),cuts=rows)
        for path,ctx,original in cuts(root):
            rows[path] = {mode:trial(ctx,original,active)[1]
                          for mode,active in [('passive',False),('active',True)]}
            if name=='cubic' and original==E('MUL',(A,A)):
                prior = trial(ctx,original,False)[0]
            if name=='coupled' and original==E('MUL',(S,S)):
                unrelated = trial(ctx,original,False)[0]
            if name=='original' and original==E('MUL',(A,A)):
                control = trial(ctx,original,False)[0]
    assert prior and control
    root,rows = nested
    for path,ctx,original in cuts(root):
        if len(path)==3:
            for arm,opts in [('reuse',dict(prior=prior)),('control',dict(prior=control)),
                             ('unrelated',dict(prior=unrelated)),('larger',dict(limit=3))]:
                rows[path][arm] = trial(ctx,original,True,**opts)[1]
    return results


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
