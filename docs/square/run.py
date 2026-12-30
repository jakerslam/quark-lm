"""Run from repository root with PYTHONPATH=."""
import random,json,gzip,time,tracemalloc
from pathlib import Path
from concept.ontology.registry import ConceptRegistry
from concept.ontology.schema import ConceptEntry, Rule, SemanticClass, TruthStatus

here=Path(__file__).parent
cpu=time.process_time_ns
sizes=[10,100,1000,10000,100000]
depths=[1,2,4,8,16]


def make(seed,d,n):
    r=random.Random(seed)
    g=ConceptRegistry()
    p=sorted(x.uid for x in g.primitives.all_primitives())
    assert len(p)==54
    r.shuffle(p)
    root,ctx=p[:2]
    path=p[2:2+d]
    off=p[18:36]
    blocked=p[36:]
    g.add_concept(ConceptEntry('q','q','1',SemanticClass.ENTITY,primitive_ids={root},
                               negative_primitive_ids={blocked[0]}))
    plan=[]
    rules=[]
    def put(req,out,status=TruthStatus.TRUE):
        u=r.getrandbits(96)
        rules.append(Rule(str(u),'',tuple(req),consequence_primitive=out,status=status))
        return str(u)
    for i,x in enumerate(path):
        req=[path[i-1] if i else root,ctx if i==0 else r.choice([root,ctx]+path[:i-1])]
        plan.append(put(req,x))
    for i in range(n-d):
        a=r.choice(blocked)
        b=r.choice(off)
        x=r.choice(path)
        if i%1000==0:
            put([root],off[0])
        elif i%1000<len(off):
            k=i%1000
            put([off[k-1]],off[k])
        elif i%5==0:
            put([a,b],r.choice(off))
        elif i%5==1:
            put([root,a],x)
        elif i%5==2:
            put([x,a],b)
        elif i%5==3:
            put([blocked[0],b],x,TruthStatus.PROBABILISTIC)
        else:
            put([a,r.choice(blocked),x],path[-1])
    r.shuffle(rules)
    for rule in rules:
        g.add_rule(rule)
    assert len(g.rules)==n
    ids=plan.copy()
    r.shuffle(ids)
    return g,ctx,path[-1],ids,plan


def reference(lib,active):
    # Propositional worklist, no Genesis calls or oracle information.
    index={}
    for rule in lib.values():
        if rule.status==TruthStatus.TRUE:
            for p in rule.required_primitives:
                index.setdefault(p,[]).append(rule)
    todo=list(active)
    while todo:
        for rule in index.get(todo.pop(),()):
            out=rule.consequence_primitive
            if out not in active and set(rule.required_primitives)<=active:
                active.add(out)
                todo.append(out)
    return active


def solve(g,ctx,goal,ids,plan,mode):
    lib=g.rules
    g._derivation_cache.clear()
    start=cpu()
    wall=time.perf_counter_ns()
    chosen=lib
    if mode in ('oracle','one_oracle','indexed'):
        chosen={u:lib[u] for u in ids}
    planned=mode in ('plan','direct')
    if planned:
        ordered=[lib[u] for u in plan]
    extra=set(ctx)
    known=g.concepts['q'].primitive_ids | extra
    tick=cpu()
    rounds=[]
    exams=0
    if planned:
        for rule in ordered:
            exams+=1
            if mode=='direct':
                if not set(rule.required_primitives)<=known:
                    break
            else:
                g.rules={rule.uid:rule}
                g._derivation_cache.clear()
                facts=g.derive_for_concept('q',extra)
                if not facts or not facts[0].exact:
                    break
            known.add(rule.consequence_primitive)
            extra.add(rule.consequence_primitive)
            rounds.append([(rule.uid,rule.consequence_primitive)])
    else:
        g.rules=chosen
        while True:
            exams+=len(chosen)
            step=[(f.rule_id,f.conclusion) for f in g.derive_for_concept('q',extra)
                  if f.exact and f.conclusion not in known]
            rounds.append(step)
            extra.update(v for u,v in step)
            known.update(extra)
            if mode.startswith('one') or not step or goal in known:
                break
    end=cpu()
    elapsed=time.perf_counter_ns()-wall
    g.rules=lib
    return dict(cpu=end-start,wall=elapsed,view=tick-start,evaluate=end-tick,
                exams=exams,activated=len(plan) if planned else len(chosen),
                hit=goal in known,rounds=rounds)


def verify(g,context,goal,row,expected):
    known=g.concepts['q'].primitive_ids | context
    for step in row['rounds']:
        for u,v in step:
            rule=g.rules[u]
            assert rule.status==TruthStatus.TRUE and rule.consequence_primitive==v
            assert set(rule.required_primitives)<=known
        known.update(v for _,v in step)
    assert (goal in known)==row['hit']
    return row['hit']==expected


if __name__=='__main__':
    seeds=json.loads((here/'seeds.json').read_text())
    with gzip.open(here/'primary.gz','wt') as f:
        for seed in seeds:
            for d in depths:
                for size in sizes:
                    n=max(size,d)
                    start=cpu()
                    g,c,goal,ids,plan=make(seed,d,n)
                    setup=cpu()-start
                    for present in [True,False]:
                        ctx={c} if present else set()
                        start=cpu()
                        expected=goal in reference(g.rules,g.concepts['q'].primitive_ids|ctx)
                        ref=cpu()-start
                        assert expected==present
                        modes=['one_all','one_oracle','all','oracle','plan','direct']
                        random.Random(seed+n+d+present).shuffle(modes)
                        for mode in modes:
                            row=solve(g,ctx,goal,ids,plan,mode)
                            row.update(seed=seed,d=d,n=n,present=present,mode=mode,
                                       setup=setup,ref=ref,correct=verify(g,ctx,goal,row,expected))
                            if seed==seeds[0] and present and d==16:
                                tracemalloc.start()
                                solve(g,ctx,goal,ids,plan,mode)
                                row['peak']=tracemalloc.get_traced_memory()[1]
                                tracemalloc.stop()
                            print(json.dumps(row),file=f)
            print(seed,flush=True)
