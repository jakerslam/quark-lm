"""Diagnostic only. Regroup each path then reuse a prover-generated proof."""
from transfer import *


def prove(p,goal,seed_proof):
    steps=[r.ProofStep('PREMISE',p)]
    term=p.args[1]
    while term.args[1].op=='COMP':
        left,right=term.args
        u,v=right.args
        nxt=comp(comp(left,u),v)
        i=len(steps)
        steps.append(r.ProofStep('COMP_ASSOC_R2L',E('SUBSET',(term,nxt))))
        steps.append(r.ProofStep('TRANS',E('SUBSET',(R,nxt)),(i-1,i)))
        term=nxt
    if seed_proof is None:
        tail=r.derive_implication_proof(steps[-1].conclusion,goal)
        if not tail:
            return None
    else:
        tail=replay(seed_proof,steps[-1].conclusion,goal)
    assert tail
    offset=len(steps)-1
    steps.extend(r.ProofStep(s.rule,s.conclusion,tuple(i+offset for i in s.refs)) for s in tail[1:])
    assert r.verify_proof(p,goal,steps)[0]
    return steps


def run(l,goal,seed):
    start=ms()
    fresh=[prove(t.template,goal,None) for t in l.graph.lib.tokens.values()]
    print(json.dumps(dict(label=str(seed),regroup=sum(map(bool,fresh)),fresh=True,cpu=ms()-start)))
    start=ms()
    seed_proof=r.derive_implication_proof(atom(comp(E('REL',('X',)),C)),goal)
    proofs=[prove(t.template,goal,seed_proof) for t in l.graph.lib.tokens.values()]
    print(json.dumps(dict(label=str(seed),regroup=len(proofs),steps=list(map(len,proofs)),cpu=ms()-start)))
