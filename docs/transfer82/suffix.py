"""No intersections. Score a shared final step after arbitrary prefixes."""
from stress import probe
from shortlist import run
from transfer import *


for seed in (8211,8221,8231):
    gs=score_graphs(seed)
    l=Learner(incremental=True)
    l.resolve({})
    goal=atom(comp(T,C))
    choices=[atom(comp(b._path(''.join(w)),C)) for n in range(2,5) for w in it.product('+-',repeat=n)]
    random.Random(seed).shuffle(choices)
    masks=r._graph_signatures(choices+[goal],gs,'R',{})
    seen={masks[goal]}
    for x in choices:
        if masks[x] not in seen:
            seen.add(masks[x])
            b._add_rel(l,f'fixture:{len(seen):02}',x)
        if len(seen)==13:
            break
    assert len(seen)==13
    probe(str(seed),l,goal,gs)
    run(str(seed),l,gs)
    verified=0
    start=ms()
    for t in l.graph.lib.tokens.values():
        pf=r.derive_implication_proof(t.template,goal,max_steps=200)
        if pf and r.verify_proof(t.template,goal,pf)[0]:
            verified+=1
    print(json.dumps(dict(label=str(seed),target_only=verified,cpu=ms()-start,
                          offered=goal in novel(l,4))))
    import regroup
    regroup.run(l,goal,seed)
