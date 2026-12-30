import json
from statistics import median, mean
data=list(map(json.loads,open('questions.jsonl')))
assert len(data)==120
for arm in ['table','compiled','long','fixed','random']:
    rows=[x for x in data if x["arm"]==arm]
    trials=[t for x in rows for t in x["tests"]]
    assert len(trials)==(1600 if arm=="random" else 80)
    print(arm, 'classes',set(r['classes'] for r in rows),'cases',len(trials),
          'unique after 0..4', [sum(t['sizes'][min(i,len(t['sizes'])-1)]==1 for t in trials)
          for i in range(5)],'mean questions',mean(len(t['questions']) for t in trials),
          'median setup/execution/total ms',
          *(round(median(x)/1e6,3) for x in ([r['setup'] for r in rows],
              [r['total']-r['evidence']-r['setup'] for r in rows],[r['total'] for r in rows])))
