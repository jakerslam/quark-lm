"""Sensitivity control. Never split a requested proof into manually chosen subgoals."""
from blind import E, Step, r, now, sub, train, cases, solve, json, random


def forward(p,g,bank):
    targets=set()
    def visit(t):
        targets.add(t)
        for c in t.args:
            if isinstance(c,E):
                visit(c)
    visit(g.args[1])
    steps=[Step("PREMISE",p)]
    hits=[]
    def emit(rule,a,b,refs=()):
        steps.append(Step(rule,sub(a,b),refs))
        return len(steps)-1
    def rewrite(t):
        for k,(key,(code,trace)) in enumerate(bank.items()):
            env={}
            if not r._rel_pattern_matches(key.args[0],t,env):
                continue
            if not set(trace.variables())<=env.keys():
                continue
            dest=key.args[1].substitute(env)
            if dest not in targets:
                continue
            frag=[Step(rule,c,refs) for (rule,refs),c in zip(code,trace.substitute(env).args)]
            if not r.verify_proof(p,sub(t,dest),frag)[0]:
                continue
            off=len(steps)
            for s in frag:
                steps.append(Step(s.rule,s.conclusion,tuple(i+off for i in s.refs)))
            hits.append(k)
            return dest,len(steps)-1
        if t.op in ('COMP','CONV'):
            args=[rewrite(x) for x in t.args]
            dest=E(t.op,tuple(x for x,_ in args))
            if t!=dest:
                refs=tuple(j if j is not None else emit('REFL',x,x) for x,j in args)
                return dest,emit(t.op+'_MONO',t,dest,refs)
        return t,None
    rhs,idx=rewrite(p.args[1])
    if idx is None:
        return r.derive_implication_proof(p,g,max_steps=160),hits
    mid=sub(p.args[0],rhs)
    emit('TRANS',*mid.args,(0,idx))
    if mid==g:
        return steps,hits
    tail=r.derive_implication_proof(mid,g,max_steps=160)
    if not tail:
        return None,hits
    return r.compose_implication_proof(p,mid,g,steps,tail),hits


if __name__=='__main__':
    for seed in range(8701,8706):
        training=cases(seed,True)
        banks={}
        for s in ('concept','macro'):
            banks[s],cost,count=train(s,training)
            print(json.dumps(dict(seed=seed,system=s,training=cost,solved=count)))
        methods=['concept','macro','removed','conventional']
        rng=random.Random(seed)
        for i,(p,g,bad,shape) in enumerate(cases(seed,False)):
            rng.shuffle(methods)
            for arm in methods:
                start=now()
                if arm=='removed':
                    pf=r.derive_implication_proof(p,g,max_steps=160)
                    hits=[]
                elif arm=='conventional':
                    pf,hits=solve('macro',p,g,{})
                else:
                    pf,hits=forward(p,g,banks[arm])
                ok=bool(pf and r.verify_proof(p,g,pf)[0])
                ms=(now()-start)/1e6
                assert not pf or ok
                assert not (ok and bad)
                print(json.dumps(dict(seed=seed,i=i,arm=arm,ms=ms,verified=ok,bad=bad,
                                      hits=hits,shape=shape)),flush=True)
