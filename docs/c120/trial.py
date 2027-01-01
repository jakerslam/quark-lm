import sys,json,itertools,time,random
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'synthetic/cumulative'))
from model import load,HOST
from fixtures import FAMILIES,RECIPES,sample

def compile_body(expr, functions):
    tag,*items=expr
    if tag=='arg':return lambda a:a[items[0]]
    if tag=='literal':return lambda a:items[0]
    key,*children=items
    f=HOST[key][1] if tag=='host' else functions[key]
    parts=[compile_body(x,functions) for x in children]
    return lambda args:f(*(p(args) for p in parts)) if tag=="host" else f(tuple(p(args) for p in parts))

def synth(records,invoke,types,output,evidence,limit=12000):
    levels=[defaultdict(list)]
    seen=defaultdict(set)
    for i,t in enumerate(types):
        v=tuple(args[i] for args,y in evidence)
        levels[0][t].append((i,v))
        seen[t].add(v)
    target=tuple(y for args,y in evidence)
    attempts=0
    def allocation(total,k):
        if k==0:
            if total==0: yield ()
            return
        for i in range(total+1):
            for rest in allocation(total-i,k-1): yield (i,*rest)
    for size in range(1,7):
        levels.append(defaultdict(list))
        for key,r in records.items():
            arity=len(r['inputs'])
            for costs in allocation(size-1,arity):
                slots=[levels[c][t] for c,t in zip(costs,r['inputs'])]
                for pair in itertools.product(*slots):
                    attempts+=1
                    try:
                        values=tuple(invoke(key,*args) for args in zip(*(v for _,v in pair)))
                    except (ValueError,ZeroDivisionError):
                        values=None
                    if values is not None and r['output']==output and values==target:
                        return (key,*(e for e,v in pair)),attempts
                    if values is not None and values not in seen[r['output']]:
                        seen[r['output']].add(values)
                        levels[size][r['output']].append(((key,*(e for e,v in pair)),values))
                    if attempts>=limit:return None,attempts
    return None,attempts

def execute(tree,args,invoke):
    if isinstance(tree,int):return args[tree]
    return invoke(tree[0],*(execute(t,args,invoke) for t in tree[1:]))

def main():
    model=load()
    records={k:r for k,r in model.records.items()
             if k.split('.')[0] in ('math','logic','mechanics','electrical','spatial','temporal')}
    functions={}
    tick=time.process_time_ns()
    for k,r in records.items():
        functions[k]=compile_body(r['body'],functions)
    setup=time.process_time_ns()-tick
    seed=json.loads((HERE/'seed.json').read_text())
    with (HERE/'raw.jsonl').open('w') as out:
        for name,(types,output,remove) in FAMILIES.items():
            train=list(sample(name,20,6))
            test=list(sample(name,seed,96))
            for arm in ('supplied','full','ablate','direct-typed','primitive','specialized'):
                def direct(k,*a):return functions[k](a)
                invoke=direct if arm in ('direct-typed','primitive','specialized') else model.call
                vocabulary=records
                if arm=='ablate':vocabulary={k:v for k,v in records.items() if k!=remove}
                if arm=='primitive':vocabulary={k:v for k,v in records.items() if k.startswith(('math.','logic.'))}
                start=time.process_time_ns()
                expr,n=(RECIPES[name],0) if arm in ('supplied','specialized') else synth(vocabulary,invoke,types,output,train)
                acquisition=time.process_time_ns()-start
                start=time.process_time_ns()
                predictions=[execute(expr,a,invoke) if expr is not None else None for a,y in test]
                verification=time.process_time_ns()-start
                print(json.dumps(dict(family=name,arm=arm,expression=expr,attempts=n,acquisition_ns=acquisition,
                     representation_bytes=len(json.dumps(expr)),correct=sum(x is y for x,(_,y) in zip(predictions,test)),
                     verification_ns=verification,setup_ns=setup if invoke==direct else 0,
                     train=train,test=test,predictions=predictions)),file=out)

if __name__=='__main__':main()
