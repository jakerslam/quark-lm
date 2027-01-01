from check import reference
from trial import load,HERE,RECIPES,FAMILIES
import json,time
m=load()
for row in map(json.loads,(HERE/'raw.jsonl').open()):
    if row['arm']!='supplied':continue
    family=row['family']
    types=FAMILIES[family][0]
    steps=[]
    def build(expr):
        if isinstance(expr,int):return str(expr)
        key,*children=expr
        args=[build(c) for c in children]
        out='r'+str(len(steps))
        steps.append({'out':out,'concept':key,'in':args})
        return out
    goal=build(RECIPES[family])
    q=[dict(steps=steps,facts={str(i):[t,x] for i,(t,x) in enumerate(zip(types,a))},goals=[goal]) for a,y in row['test']]
    start=time.process_time_ns()
    result=[m.solve(p,trace=False)['values'][goal] for p in q]
    elapsed=time.process_time_ns()-start
    start=time.process_time_ns()
    ordinary=[reference(family,a) for a,y in row['test']]
    direct=time.process_time_ns()-start
    assert result==ordinary
    print(family,len(q),elapsed,direct,len(json.dumps(steps)))
