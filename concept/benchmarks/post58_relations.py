"""Experimental closed-world relation algebra using Concept's serializable ExprNode."""
import json
from itertools import product
from random import Random
from collections import defaultdict
from concept.tokens.anti_unify import ExprNode as E
from concept.benchmarks import autoresearch_cycle58 as pilot

R = E('VAR',('R',))


def apply(x, env):
    return _evaluate(x, env, {})


def _evaluate(x, env, memo):
    if x not in memo:
        memo[x] = _compute(x, env, memo)
    return memo[x]


def _compute(x, env, memo):
    if x.op=='VAR':
        return env[x.args[0]]
    a,*rest = [_evaluate(y,env,memo) for y in x.args]
    if x.op=='REV':
        return frozenset((j,i) for i,j in a)
    if x.op=='DOMAIN':
        return frozenset((i,) for i,j in a)
    b, = rest
    if x.op=='JOIN':
        right = defaultdict(list)
        for h,k in b:
            right[h].append(k)
        return frozenset((i,k) for i,j in a for k in right.get(j,()))
    if x.op=='SUBSET':
        return a <= b
    raise ValueError(x.op)


def restore(x):
    return E.from_dict(json.loads(json.dumps(x.to_dict())))


def bind(x,term):
    if x==R:
        return term
    return E(x.op,tuple(bind(a,term) for a in x.args))


def worlds(seed,n,m):
    rng = Random(seed)
    order, symmetric, target, null = [],[],[],[]
    nodes = list(range(2*m))
    for _ in range(n):
        rng.shuffle(nodes)
        # Random strict partial orders by two-coordinate dominance
        rank = rng.sample(nodes,len(nodes))
        order.append(frozenset((i,j) for i in nodes for j in nodes if i<j and rank[i]<rank[j]))
        edges = {(i,j) for i in nodes for j in nodes if rng.random()<.13}
        symmetric.append(frozenset(edges | {(j,i) for i,j in edges}))
        cols = rng.sample(nodes,len(nodes))
        degree = m//2+1
        target.append(frozenset((i,j) for k,i in enumerate(nodes)
                     for j in rng.sample(cols[(k//m)*m:(k//m+1)*m],degree)))
        null.append(frozenset((i,j) for i in nodes for j in rng.sample(nodes,degree)))
    return order,symmetric,target,null


def mine(graphs,controls,budget,library=(),unfiltered=False):
    """All straight-line REV/JOIN programs, then SUBSET or a learned predicate.
    Reject nondiscriminating tests. Return every surviving property.
    """
    seen, passed = set(),[]
    # Share subexpressions only within one search over immutable graphs.
    memos = defaultdict(dict)
    def holds(x,g):
        return _evaluate(x,{'R':g},memos[g])
    def visit(terms,left):
        tests = [E('SUBSET',(x,y)) for x,y in product(terms,repeat=2) if x!=y]
        tests.extend(bind(p,x) for p in library for x in terms)
        for x in tests:
            if x in seen:
                continue
            seen.add(x)
            if unfiltered:
                passed.append((0,x))
            elif all(holds(x,g) for g in graphs):
                rejects = sum(not holds(x,g) for g in controls)
                if rejects>=len(controls)//2:
                    passed.append((rejects,x))
        if left>1:
            for x in ([E('REV',(a,)) for a in terms]+
                      [E('JOIN',pair) for pair in product(terms,repeat=2)]):
                if x not in terms:
                    visit(terms+(x,),left-1)
    visit((R,),budget)

    return len(seen),[restore(x) for _,x in sorted(passed,key=lambda t:(-t[0],t[1].pretty()))]


def trial(seed):
    a,s,b,null = worlds(seed,16,5)
    _,_,test,negative = worlds(seed+1000,40,7)
    source_null = worlds(seed+2000,16,5)[3]
    _,library = mine(a,source_null,2)
    _,all_rules = mine([],[],2,unfiltered=True)
    _,unrelated = mine(s,source_null,2)
    arms = {}
    for name,budget,lib in [('removed',3,[]),('transfer',3,library),
                            ('unrelated',3,unrelated),('all',3,all_rules),('expanded',4,[])]:
        count,passed = mine(b,null,budget,lib)
        arms[name] = dict(tests=count,properties=[dict(rule=p.pretty(),
            accepted=sum(apply(p,{'R':g}) for g in test),
            rejected=sum(not apply(p,{'R':g}) for g in negative)) for p in passed])
    return dict(seed=seed,source=[x.pretty() for x in library],
                unrelated=[x.pretty() for x in unrelated],arms=arms)


def run():
    rec = pilot.RelationPropertyRecord('opaque')
    rec.learn_from_facts({('a','b'),('b','c')},{('a','c'),('b','a')})
    queries = [rec.query_pair({('x','y'),('y','z')},set(),*p) for p in [('x','z'),('y','x')]]
    concept = E('DOMAIN',(R,))
    graph = frozenset([(1,2),(2,3)])
    assert apply(restore(concept),{'R':graph})=={(1,),(2,)}
    return dict(counterexamples=queries, diversity=pilot.run_domain_general_diversity_audit(),
                trials=[trial(seed) for seed in range(101,106)])


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
