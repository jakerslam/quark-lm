from transfer import *


def selection(l,graphs,mode):
    generated=[]
    old=r._enumerate_candidate_goals
    def watch(*args,**kw):
        if mode=='extended':
            kw['include_rel_lhs']=True
        pool=old(*args,**kw)
        generated.append(pool)
        return pool
    triggers=[]; leaves=ops=0
    with patch.object(r,'_enumerate_candidate_goals',watch):
        for i,(ns,es) in enumerate(graphs[1:65]):
            query=dict(mode='select_applicable',target_edges=es,env={'R':es},target_var='R',nodes=ns)
            if mode!='default':
                query.update(auto_discover_on_cost=True,observed_graphs=graphs)
            if mode in ('threshold','extended'):
                query.update(discovery_cost_threshold=0,max_goals=80,max_proof_attempts=80,max_internal_prover_calls=80)
            a=l.resolve(query)
            leaves+=a['leaf_checks']
            ops+=a['covered_eval_ops']+a['uncovered_eval_ops']
            if a.get('auto_discovery_triggered'):
                triggers.append(i+1)
    return triggers,generated,leaves,ops


def main():
    l,goal,graphs=setup('++',8211)
    raw=l.serialize()
    for mode in ['default','cost','threshold','extended','explicit','goals','benchmark']:
        j=clone(raw,graphs)
        start=ms()
        triggers=[]; leaves=ops=0
        pools=[]
        if mode in ('default','cost','threshold','extended'):
            triggers,pools,leaves,ops=selection(j,graphs,mode)
        elif mode=='benchmark':
            invest(j,graphs,712,8211)
        else:
            opts=dict(mode='discover_prerequisites',counterexample_graphs=graphs)
            if mode=='goals':
                opts['candidate_goals']=novel(j,4)
            j.resolve(opts)
        print(json.dumps(dict(mode=mode,cpu=ms()-start,triggers=triggers,generated=len(pools),
            ops=ops,leaves=leaves,offered=mode=='goals' or mode=='benchmark' or any(goal in pool for pool in pools),
            links=sum(r.decode(c['goal'])==goal for c in j.dep_ledger.proof_certs),
            tokens=len(j.graph.lib.tokens),promoted=any(t.template==goal for t in j.graph.lib.tokens.values()))),flush=True)


if __name__=='__main__':
    main()
