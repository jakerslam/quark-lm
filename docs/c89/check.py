import gzip,json,statistics as st
from run import tasks,truth
from learner import candidates
from time import process_time_ns as cpu
from collections import Counter
import pickle
counts=Counter()
for line in gzip.open('raw.jsonl.gz'):
    r=json.loads(line)
    jobs,laws=tasks(r['seed'])
    assert r['ns']<5e9
    for job,law,row in zip(jobs,laws,r['rows']):
        assert len(row['evidence'])<=8
        live=candidates(len(law)==3)
        for x,y in row['evidence']:
            x=tuple(map(tuple,x)) if len(law)==3 else tuple(x)
            assert x in job[1] and json.loads(json.dumps(truth(law,x)))==y
            live=[m for m in live if truth(m,x)==truth(law,x)]
        assert list(map(list,live))==row['remaining']
        assert row['model']==(list(live[0]) if len(live)==1 else None)
        if row['model']:
            assert json.loads(json.dumps([truth(live[0],x) for x in job[-1]]))==row['pred']
        counts[row['status']]+=1
print(counts)
for n in (10,100,1000,10000):
    table={('count',(i,)):i for i in range(n)}
    def bench(fn):
        samples=[]
        for _ in range(21):
            start=cpu()
            for i in range(100):
                fn(i%n)
            samples.append((cpu()-start)/100)
        return st.median(samples)
    print(n,len(pickle.dumps(table)),bench(lambda i: table['count',(i,)]),bench(lambda i: table.copy()))
