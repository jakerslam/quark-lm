"""Post hoc upper bound on productive composition in the observed predicate pool."""
from itertools import permutations
import json
from time import process_time as cpu

from .compounding72 import ROOT, base, r, corpus


def run(size=5):
    graphs,sets,_ = corpus()
    samples = [s for s in sets if s!="nested"]
    props = {}
    for name in samples:
        for i,(pos,neg,held) in enumerate(sets[name]):
            p,_,_ = base.synthesize_property_generic(pos,neg,max_size=7)
            assert all(r.eval_rel_expr(p,{"R":e},n)==y for n,e,y in held)
            props[f"{name}.{i}"] = r.canon_rel_expr(p)
    def mask(p):
        return {i for i,(n,e) in enumerate(graphs) if r.eval_rel_expr(p,{"R":e},n)}
    masks = {p:mask(p) for p in props.values()}
    goals = [g for g in r._enumerate_candidate_goals(max_size=size) if 0<len(mask(g))<len(graphs)]
    for g in goals:
        masks[g] = mask(g)
    attempted = {}
    def prove(p,q):
        if (p,q) not in attempted:
            pf = r.derive_implication_proof(p,q)
            attempted[p,q] = pf if pf and r.verify_proof(p,q,pf)[0] else None
        return attempted[p,q]
    start = cpu()
    # Every strictly more restrictive predecessor, regardless of curriculum order.
    potential = [(a,b) for a,b in permutations(props,2) if masks[props[a]]<masks[props[b]]]
    edges = [(a,b) for a,b in potential if prove(props[a],props[b])]
    paths = []
    for g in goals:
        def extend(chain,pf):
            mid = props[chain[-1]]
            for x,y in edges:
                if y!=chain[-1] or props[x]==g:
                    continue
                p = props[x]
                new = r.compose_implication_proof(p,mid,g,prove(p,mid),pf)
                if new:
                    seq = chain+[x]
                    paths.append(dict(goal=g.pretty(), sequence=seq,
                                      direct=bool(prove(p,g)),steps=len(new)))
                    extend(seq,new)
        for name,p in props.items():
            if p!=g and masks[p]<masks[g] and prove(p,g):
                extend([name],prove(p,g))
    return dict(seconds=cpu()-start,goals=len(goals),attempted=len(attempted),
                potential=potential,verified=edges,paths=paths)


if __name__=="__main__":
    import sys
    size = int(sys.argv[1]) if len(sys.argv)>1 else 5
    (ROOT/("bridges.json" if size==5 else f"bridges{size}.json")).write_text(json.dumps(run(size),indent=2))
