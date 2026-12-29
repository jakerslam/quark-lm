"""Independent recheck of the reported scaling fixture with different labels."""
from concept.benchmarks import autoresearch_cycle77 as bench
from run import label, ms, r
import json


def probe():
    graphs = bench._all_3node_graphs()
    rows = []
    for n in (15,20,24,28,32,64):
        l = bench._make_learner(n-9)
        distinct = len({sum(1 << i for i,(ns,es) in enumerate(graphs)
                            if r.eval_rel_expr(t.template, {'R': es}, ns))
                        for t in l.graph.lib.tokens.values()})
        for name in ('union','hard','diagonal'):
            def fit(es):
                if name=='diagonal':
                    return all(x==y for x,y in es) and len(es)%2==0
                return label((name,),es)
            pos = [g for g in graphs if fit(g[1])][:64]
            neg = [g for g in graphs if not fit(g[1])][:64]
            for enabled in [False,True]:
                start = ms()
                a = l.resolve(dict(pos_graphs=pos,neg_graphs=neg,synthesize_conjunction=True,
                                   promote=False,pos_prefilter=enabled))
                elapsed = ms()-start
                assert a['status']=='unresolved'
                rows.append(dict(n=n,unique_three_node=distinct,name=name,positive=len(pos),
                                 filter=enabled,exams=a['candidate_exams'],
                                 removed=a['atoms_eliminated_by_pos'],ms=elapsed))
    return rows


if __name__=='__main__':
    print(json.dumps(probe(),indent=1))
