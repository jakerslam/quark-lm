"""Load only later architecture from a temporary git archive."""
from run import *
import sys,concept.architecture
concept.architecture.__path__.insert(0,sys.argv[1])
from concept.architecture.indexed_engine import IndexedRuleEngine,PersistentRule
from statistics import median

def trial(s,n):
    g,c,goal,ids,plan=make(s,16,n)
    start=cpu()
    eng=IndexedRuleEngine()
    for u,r in g.rules.items():
        if r.status==TruthStatus.TRUE:
            eng.add_rule(PersistentRule(u,'',frozenset(r.required_primitives),consequence=r.consequence_primitive))
    build=cpu()-start
    # A required primitive without an exact producer must be present initially.
    start=cpu()
    groups={}
    for u,r in eng.rules.items():
        key=next((p for p in sorted(r.pos_preconditions) if p not in eng.conseq_to_rules),None)
        groups.setdefault(key,[]).append(u)
    extra=cpu()-start
    out=[]
    for pos in [True,False]:
        ctx={c} if pos else set()
        known=ctx|g.concepts['q'].primitive_ids
        start=cpu()
        result=eng.query_indexed(known,goal)
        later=cpu()-start
        assert result.status==('true' if pos else 'unknown')
        start=cpu()
        candidates=[u for k in sorted(known)+[None] for u in groups.get(k,())]
        select=cpu()-start
        row=solve(g,ctx,goal,candidates,plan,'indexed')
        assert verify(g,ctx,goal,row,pos)
        out.append(dict(later=later,retrieved=result.counters.rules_retrieved,
                        evaluated=result.counters.rules_evaluated,
                        posting=select+row['cpu'],active=len(candidates),select=select))
    return dict(seed=s,n=n,build=build,extra=extra,out=out)

data=[]
for n in sizes:
    group=[trial(s,max(16,n)) for s in json.loads((here/'seeds.json').read_text())]
    data.extend(group)
    print(n,median(x['build'] for x in group),median(x['extra'] for x in group),
          {k:median(x['out'][0][k] for x in group) for k in group[0]['out'][0]},flush=True)
(here/'later.json').write_text(json.dumps(data))
