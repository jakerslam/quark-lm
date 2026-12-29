from transfer import *


def probe(label,l,goal,gs,acquired=(),sizes=(4,)):
    raw=l.serialize()
    for size in sizes:
        for budget in (712,64):
            j=clone(raw,gs)
            offered=goal in novel(j,size)
            before=len(j.dep_ledger.proof_certs)
            a=invest(j,gs,budget,8211,size)
            added=j.dep_ledger.proof_certs[before:]
            print(json.dumps(dict(label=label,size=size,budget=budget,offered=offered,
                latent=goal.pretty(),acquired=len(set(acquired)),prior=before,
                acquired_links=sum(c['premise_id'] in acquired for c in added),result=a)),flush=True)


def main():
    l,d,gs,tids=b._setup_acquired_15(b._all_3node_graphs())
    probe('original',l,d,gs,tids)
    l,d,gs=setup('+++',8211)
    probe('deeper',l,d,gs,sizes=(4,5))
    l,d,gs=setup('++',8211)
    masks=r._graph_signatures([t.template for t in l.graph.lib.tokens.values()],gs,'R',{})
    seen=set(masks.values())
    tids=[]
    for x,y in it.combinations(masks.values(),2):
        m=x&y
        if m in seen or m.bit_count()<5:
            continue
        seen.add(m)
        pos=[g for i,g in enumerate(gs) if (m>>i)&1]
        neg=[g for i,g in enumerate(gs) if not (m>>i)&1]
        ans=l.resolve(dict(synthesize_conjunction=True,max_arity=2,promote=True,
                           pos_graphs=pos,neg_graphs=neg))
        tid=ans['promoted_token_id']
        assert tid and r._graph_signatures([l.graph.lib.tokens[tid].template],gs,'R',{})[l.graph.lib.tokens[tid].template]==m
        tids.append(tid)
        if len(tids)==4:
            break
    assert d not in [t.template for t in l.graph.lib.tokens.values()]
    probe('promotions',l,d,gs,tids)


if __name__=='__main__':
    main()
