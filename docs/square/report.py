from run import *
from statistics import median as med
rows=list(map(json.loads,gzip.open(here/'primary.gz')))
assert len(rows)==1500
for mode in ('one_all','one_oracle','all','oracle','plan','direct'):
    r=[x for x in rows if x['mode']==mode]
    print(mode,'positive',sum(x['correct'] and x['present'] for x in r),'missing',sum(x['correct'] and not x['present'] for x in r))
    for d in depths:
        groups=[[x for x in r if x['d']==d and x['present'] and x['n']==max(d,n)] for n in sizes]
        print(d,*[round(med(t['cpu'] for t in group)/1000,2) for group in groups],
              'growth',*[round(b['cpu']/a['cpu'],1) for a,b in zip(groups[0],groups[-1])])
    print('large depth16 peak',groups[-1][0]['peak'],'ns',*[med(t[k] for t in groups[-1]) for k in ['view','evaluate','wall','ref','setup','exams']])
