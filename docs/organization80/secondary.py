"""Production acquisition, followed by discovery among live goals."""
from experiment import *
from experiment import _all_3node_graphs, _add_rel, _make_learner


def endpoints(l,scope):
    # Conventional domain/range preconditions for a path inclusion.
    # R <= A;...;B requires dom(R) <= dom(A), ran(R) <= ran(B).
    edges=structural(l,scope)
    for tok in l.graph.lib.tokens.values():
        a=canon(tok.template)
        for clause in list(edges.get(a,())) or [a]:
            term=clause.args[1]
            if term.op!='COMP':
                continue
            first,last=term.args
            while last.op=='COMP':
                last=last.args[1]
            if first==C:
                edges[clause].add(atom(E('COMP',(first,T))))
            if last==C:
                edges[clause].add(atom(E('COMP',(T,last))))
    return edges


def run(observer=None, edge_trial=None):
    l=_make_learner()
    d=atom(path('++'))
    q=atom(E('COMP',(C,T)))
    words='+- -+ -- ++- +-- -++ -+- --+ --- +-+- -++- -+-+ -+-- --+- ----'.split()
    literals=[atom(path(w)) for w in words]
    for i,x in enumerate(literals):
        if x not in [t.template for t in l.graph.lib.tokens.values()]:
            _add_rel(l,f'tok:path:{i}',x)
    train=_all_3node_graphs()+list(panel(803,5,300))
    audit=list(panel(881,6,512))
    acquired=[]
    if observer:
        observer.start(l)
    for w,x in zip(words,literals):
        target=pair(d,x)
        query=dict(
            pos_graphs=[g for g in train if holds(target,g)],
            neg_graphs=[g for g in train if not holds(target,g)],
            synthesize_conjunction=True,promote=True,max_arity=2)
        a=l.resolve(query)
        tid=a['promoted_token_id']
        if observer:
            observer.update(l,tid)
        t=l.graph.lib.tokens[tid].template
        errors=sum(holds(t,g)!=holds(target,g) for g in audit)
        acquired.append(dict(word=w,tid=tid,exact=t==target,errors=errors,status=a['promotion_status']))
    assert all(a['exact'] and a['status']=='promoted' for a in acquired)
    if observer:
        return acquired
    # All query positives meet the primary. A matched panel also meets the secondary.
    graphs=list(panel(809,5,2500))
    negatives=[g for g in graphs if not holds(d,g)][:12]
    queries={}
    for ok in (True,False):
        positives=[g for g in graphs if holds(d,g) and holds(q,g)==ok][:12]
        assert len(positives)==12
        queries[str(ok)]=dict(pos_graphs=positives,neg_graphs=negatives,synthesize_conjunction=True,
                              use_witness_cache=False,max_arity=2)
    _add_rel(l,'tok:prior',q)
    if edge_trial:
        edge_trial.start(l,queries["False"])
    start=ms()
    result=l.resolve(dict(mode='discover_prerequisites',counterexample_graphs=train,
                          match_live_atoms_only=True,max_goals=64,max_proof_attempts=128,
                          max_internal_prover_calls=128))
    discovery=ms()-start
    print('discovery',discovery,result['verified_certs'],file=sys.stderr)
    if edge_trial:
        edge_trial.finish(l,queries)
    l=type(l).restore(l.serialize())
    edges=r._extract_verified_implications(l,'')
    targets=[l.graph.lib.tokens[a['tid']].template for a in acquired]
    assert all(d in edges[t] for t in targets)
    def drop(l,scope):
        return {a:gs-{q} for a,gs in edges.items()}
    def primary(l,scope):
        return {a:{d} for a in targets}
    def only_q(l,scope):
        return {a:edges[a] & {d,q} for a in targets}
    views={}
    costs={}
    for name,source in [('proof',None),('without_q',drop),('syntax',structural),('primary',primary),('primary_q',only_q),('endpoints',endpoints)]:
        views[name],costs[name]=view(l,queries['True'],source)
    groups=views['proof']['','R'][1]['shared_prereqs']
    family=next((m for p,m in groups if p==q),set())
    proved=[w for w,t in zip(words,targets) if t in family]
    print('proved',proved,file=sys.stderr)
    assert all(holds(q,g) for t in family for g in audit if holds(t,g))
    if not edge_trial:
        # Replicate on disjoint panels, pairing the negatives across strata.
        negatives=[g for g in graphs if not holds(d,g)]
        for ok in (True, False):
            positives=[g for g in graphs if holds(d,g) and holds(q,g)==ok]
            for i in range(1,8):
                batch=slice(12*i,12*(i+1))
                assert len(positives[batch])==12
                queries[f'{ok}-{i}']=dict(queries[str(ok)],pos_graphs=positives[batch],
                                          neg_graphs=negatives[batch])
    runs=compare(l,queries,views,15 if edge_trial else 5)
    return dict(cold_ms=costs,acquired=acquired,discovery_ms=discovery,calls=result['internal_prover_calls'],
                verified=result['verified_certs'],secondary=proved,
                directly_verified=[w for w,t in zip(words,targets) if q in edges[t]],runs=runs)


if __name__=='__main__':
    print(json.dumps(run(),indent=1))
