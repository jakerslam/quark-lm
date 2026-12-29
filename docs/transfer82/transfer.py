"""Cycle 82 controlled transfer. Run from the repository root with PYTHONPATH=."""
import itertools as it
import json
import random
import sys
from statistics import median
from time import process_time
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle82 as b
from concept.tokens import relations as r
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner

E=r.E
R=E('REL',('R',))
C=E('CONV',(R,))
T=E('TOP',())
canon=r.canon_rel_expr


def atom(t):
    return canon(E('SUBSET',(R,t)))


def comp(x,y):
    return E('COMP',(x,y))


def inter(x,y):
    return E('INTER',(x,y))


def score_graphs(seed):
    return b._all_3node_graphs()+b._panel(seed,5,200)


def setup(kind,seed):
    # The latent common obligation is for scoring only.
    graphs=score_graphs(seed)
    left,right=b._path(kind[0]),b._path(kind[1:])
    latent=atom(comp(left,right))
    choices=[]
    for length in range(2,6):
        for word in it.product('+-',repeat=length):
            w=b._path(''.join(word))
            choices.extend([atom(comp(inter(left,w),right)),atom(comp(left,inter(right,w)))])
    random.Random(seed).shuffle(choices)
    masks=r._graph_signatures(choices+[latent],graphs,'R',{})
    seen={masks[latent]}
    learner=Learner(incremental=True)
    learner.resolve({})
    for a in choices:
        m=masks[a]
        if m.bit_count()<12 or m in seen:
            continue
        seen.add(m)
        b._add_rel(learner,f'fixture:{len(seen):02}',a)
        if len(seen)==13:
            break
    assert latent not in [t.template for t in learner.graph.lib.tokens.values()]
    learner.resolve(dict(pos_graphs=[graphs[0]],neg_graphs=[graphs[1]],synthesize_conjunction=True))
    return learner,latent,graphs


def novel(l,size):
    known={canon(t.template) for t in l.graph.lib.tokens.values()}
    return [a for a in r._enumerate_candidate_goals('R',size,include_rel_lhs=True) if a not in known]


def ms():
    return process_time()*1000


def cycle(l,graphs,size=4,**kw):
    start=ms()
    candidates=novel(l,size)
    result=b._autonomous_select_and_verify(l,candidates,graphs,promote_winner=True,**kw)
    result['cpu']=ms()-start
    return result



def warm(l,graphs):
    l.resolve(dict(pos_graphs=[graphs[0]],neg_graphs=[graphs[1]],synthesize_conjunction=True))


def clone(raw,graphs):
    l=Learner.restore(raw)
    warm(l,graphs)
    return l


def replay(proof,p,g):
    # Align subtrees by position. An attempted substitution is never trusted.
    remap={}
    def align(old,new):
        if old==new:
            return
        remap[old]=new
        if old.op==new.op:
            for a,z in zip(old.args,new.args):
                if isinstance(a,E) and isinstance(z,E):
                    align(a,z)
    def replace(t):
        if t in remap:
            return remap[t]
        return E(t.op,tuple(replace(x) if isinstance(x,E) else x for x in t.args))
    align(proof[0].conclusion,p)
    proposal=[r.ProofStep(s.rule,replace(s.conclusion),s.refs) for s in proof]
    return proposal if r.verify_proof(p,g,proposal)[0] else None


def invest(l,graphs,budget,seed,size=4,reuse=False):
    start=ms()
    panel=random.Random(seed+99).sample(graphs,budget) if budget<len(graphs) else graphs
    counts=dict(direct=0,attempts=0,hits=0,prover_ms=0)
    templates={}
    def derive(p,g,**kw):
        tick=ms()
        if reuse:
            for pf in templates.get(g,()):
                counts['attempts']+=1
                candidate=replay(pf,p,g)
                if candidate:
                    counts['hits']+=1
                    counts['prover_ms']+=ms()-tick
                    return candidate
        counts['direct']+=1
        pf=r.derive_implication_proof(p,g,**kw)
        counts['prover_ms']+=ms()-tick
        if reuse and pf:
            templates.setdefault(g,[]).append(pf)
        return pf
    with patch.object(b,'derive_implication_proof',derive):
        result=cycle(l,panel,size)
    result.update(counts)
    result['cpu']=ms()-start
    result['view_retained']=('','R') in l._rel_org_cache
    return result


def check(l,record,audit,latent):
    record['latent']=latent.pretty()
    record['size']=len(l.graph.lib.tokens)-len(record['promoted_org_tokens'])
    record['links']=[]
    for c in l.dep_ledger.proof_certs:
        a=l.graph.lib.tokens[c['premise_id']].template
        g=r.decode(c['goal'])
        if c['premise_id'].startswith('fixture:'):
            record['links'].append((c['premise_id'],g.pretty()))
        assert not any(holds(a,x) and not holds(g,x) for x in audit)
    restored=Learner.restore(l.serialize())
    assert len(restored.dep_ledger.proof_certs)==len(l.dep_ledger.proof_certs)
    assert all(restored.graph.lib.authorized(t) for t in record['promoted_org_tokens'])


def holds(a,x):
    return r.eval_rel_expr(a,{'R':x[1]},x[0])


def trials():
    for seed in [8211,8221,8231]:
        for kind in ('++','+-','-+','--'):
            l,latent,graphs=setup(kind,seed)
            raw=l.serialize()
            audit=b._panel(seed+100,6,128)
            row={}
            for name,budget,reuse in [('full',712,False),('small',64,False),('reuse',64,True)]:
                j=clone(raw,graphs)
                a=invest(j,graphs,budget,seed,reuse=reuse)
                check(j,a,audit,latent)
                row[name]=a
            print(json.dumps(dict(seed=seed,kind=kind,arms=row)),flush=True)


if __name__=='__main__':
    trials()
