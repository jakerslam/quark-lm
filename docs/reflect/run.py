"""Crossed restrictions. Independent Cycle 85 control."""
import random
import json
from time import process_time
from itertools import product

from concept.tokens import relations as r
from concept.benchmarks.autoresearch_cycle81 import _path
E=r.E
R=_path('+')
C=_path('-')
def op(name,a,b):
    return E(name,(a,b))
def sub(a,b):
    return op('SUBSET',a,b)
def comp(a,b):
    return op('COMP',a,b)
def inter(a,b):
    return op('INTER',a,b)
def clock():
    return process_time()*1000

def make(n,length,seed):
    rng=random.Random(seed)
    pairs=list(product(map(''.join,product('+-',repeat=length)),repeat=2))
    rng.shuffle(pairs)
    for i,(u,v) in enumerate(pairs[:n]):
        x=comp(inter(R,_path(u)),inter(R,_path(v)))
        ds=[_path(''.join(rng.choices('+-',k=length+1))) for _ in range(1+i%3)]
        ds.insert(i%(len(ds)+1),x)
        a=ds.pop()
        for d in reversed(ds):
            a=inter(d,a)
        yield sub(R,a)

def projections(term):
    yield term
    if term.op=='INTER':
        for child in term.args:
            yield from projections(child)

def proposals(p):
    for t in projections(p.args[1]):
        if t.op=='COMP':
            for a,b in product(*(projections(x) for x in t.args)):
                yield sub(p.args[0],comp(a,b))

def choose(ps):
    from collections import Counter
    votes=Counter(g for p in ps for g in set(proposals(p)))
    return min(votes,key=lambda g:(-votes[g],r._rel_ast_size(g),g.pretty()))

def macro(p,g):
    # Construct a proof of a monotone projection, no knowledge of the goal constants.
    steps=[r.ProofStep('PREMISE',p)]
    def emit(rule,a,b,*refs):
        steps.append(r.ProofStep(rule,sub(a,b),refs))
        return len(steps)-1
    def rec(a,b):
        if a==b:
            return emit('REFL',a,b)
        if a.op=='INTER':
            for child,rule in zip(a.args,('INTER_LE_L','INTER_LE_R')):
                j=rec(child,b)
                if j is not None:
                    return emit('TRANS',a,b,emit(rule,a,child),j)
        if a.op==b.op=='COMP':
            x=rec(a.args[0],b.args[0])
            if x is not None:
                y=rec(a.args[1],b.args[1])
                if y is not None:
                    return emit('COMP_MONO',a,b,x,y)
    idx=rec(p.args[1],g.args[1])
    if idx is not None:
        emit('TRANS',p.args[0],g.args[1],0,idx)
        return steps

def fit(train,arm):
    goal=choose(train)
    obs=[]
    for i,p in enumerate(train):
        res=r.discover_strategy_guided(p,goal,guidance_mode='native',
            episode_id=str(i),collect_observations=True)
        obs.extend(res['observations'])
    if arm=='reflect':
        return r.induce_verification_patterns(obs),len(obs)
    # Ordinary lookup classifier on the same depth-three categorical features.
    from collections import defaultdict
    counts=defaultdict(list)
    def feat(e):
        return r._truncate_rel_expr(r._normalize_single_rel_var(e),3)
    for _,p,g,ok in obs:
        counts[feat(p),feat(g)].append(ok)
    return [k for k,v in counts.items() if len(v)>=2 and all(v)],len(obs)

def graphs(seed):
    rng=random.Random(seed)
    n=9
    for _ in range(512):
        density=rng.uniform(.08,.92)
        yield tuple(sum((rng.random()<density)<<i for i in range(n)) for _ in range(n))

def compile_index(ps):
    # Integer slots for a shared DAG. Lazy memoization per graph.
    slots={}
    code=[]
    def slot(t):
        if t not in slots:
            children=tuple(slot(x) for x in t.args if isinstance(x,E))
            slots[t]=len(code)
            code.append((t.op,children))
        return slots[t]
    ids=[slot(p.args[1]) for p in ps]
    def query(rows):
        cache=[None]*len(code)
        def get(i):
            if cache[i] is not None:
                return cache[i]
            op,args=code[i]
            if op=='REL':
                z=rows
            elif op=='CONV':
                z=tuple(sum(((v>>j)&1)<<k for k,v in enumerate(get(args[0]))) for j in range(len(rows)))
            elif op=='INTER':
                z=tuple(a&b for a,b in zip(get(args[0]),get(args[1])))
            else:
                assert op=='COMP'
                right=get(args[1])
                def union(m):
                    v=0
                    while m:
                        low=m&-m
                        v|=right[low.bit_length()-1]
                        m-=low
                    return v
                z=tuple(map(union,get(args[0])))
            cache[i]=z
            return z
        def test(i):
            return all(a&b==a for a,b in zip(rows,get(i)))
        return test,ids
    return query

def run(ps,train,qs,arm):
    t=clock()
    pats=[]
    obs=attempts=0
    if arm in ('reflect','table'):
        pats,obs=fit(train,arm)
    fit_ms=clock()-t
    g=choose(ps) if arm!='dag' else None
    assert not g or g==sub(R,comp(R,R))
    covered=set()
    certs=[]
    for i,p in enumerate(ps):
        if not g:
            break
        if arm=='macro':
            pf=macro(p,g)
            attempts+=1
        else:
            res=r.discover_strategy_guided(p,g,verification_patterns=pats,
                guidance_mode='native' if arm=='native' else 'soft_protected')
            pf=res['steps']
            attempts+=res['proof_attempts']
        if pf:
            assert r.verify_proof(p,g,pf)[0]
            covered.add(i)
            certs.append(pf)
    query=compile_index(ps+([g] if g else []))
    uncovered=[i for i in range(len(ps)) if i not in covered]
    build=clock()-t
    results=[]
    rejects=0
    checkpoints={}
    for j,rows in enumerate(qs,1):
        test,ids=query(rows)
        fail=g is not None and not test(ids[-1])
        rejects+=fail
        results.append(tuple(i for i in (uncovered if fail else range(len(ps))) if test(ids[i])))
        if j in (16,128,512):
            checkpoints[j]=clock()-t
    return results,dict(arm=arm,fit=fit_ms,obs=obs,patterns=len(pats),attempts=attempts,
        coverage=len(covered),build=build,rejects=rejects,elapsed=checkpoints)

def main():
    for seed in range(851,856):
        train=list(make(8,2,seed))
        ps=[p for n in (3,4,5) for p in make(8,n,seed+n)]
        assert len(set(train+ps))==32
        qs=list(graphs(seed))
        assert len(set(qs))==512
        methods=['dag','native','reflect','table','macro','empty']
        random.Random(seed).shuffle(methods)
        baseline=None
        for arm in methods:
            out,data=run(ps,train,qs,arm)
            if baseline is None:
                baseline=out
            assert baseline==out
            print(json.dumps(dict(seed=seed,matches=sum(map(len,out)),**data)),flush=True)
        for rows,truth in zip(qs,baseline):
            edges={(i,j) for i,v in enumerate(rows) for j in range(9) if v>>j&1}
            assert truth==tuple(i for i,p in enumerate(ps) if r.eval_rel_expr(p,{'R':edges},set(range(9))))

if __name__=='__main__':
    main()
