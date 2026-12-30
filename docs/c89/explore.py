"""Post-reveal controls, no changes to frozen source."""
import itertools, json, inspect, statistics as st
import learner
from run import tasks,truth

# Conventional early stopping on any informative question in fixed order.
source=inspect.getsource(learner.session).replace('if replay and policy[x]:','if True:')
exec(source,vars(learner))
costs=[]
for seed in json.load(open('seeds.json')):
    jobs,laws=tasks(seed)
    rows,ns=learner.session('greedy',jobs)
    scores=['skip' if not row['model'] else 'ok' if row['pred']==[truth(law,x) for x in job[-1]] else 'error'
            for row,law,job in zip(rows,laws,jobs)]
    q=sum(len(row['evidence']) for row in rows)
    costs.append([seed,ns,q,ns/1e6+q,scores])
print(json.dumps(costs))
print('median',st.median(x[3] for x in costs),'coverage',sum(x[4][:-1].count('ok') for x in costs))
words=[w for n in range(6) for w in itertools.product(range(3),repeat=n)]
for law in [('last',),('3',),('count',),('F',),('L',),('count','3')]:
    for d in (2,3,4,5):
        histories=[w for w in words if len(w)<=d]
        def signature(h,n):
            return tuple(truth(law,h+w)-truth(law,h) for w in words if len(w)<=n)
        for length in (1,3):
            representatives={}
            errors=0
            for h in histories:
                ref=representatives.setdefault(signature(h,length),h)
                errors+=signature(h,5)!=signature(ref,5)
            print(law,d,length,len(histories),len(representatives),errors)
