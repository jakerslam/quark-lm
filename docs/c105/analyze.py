"""Outcome counts and paired bootstrap of CPU cost at matched coverage."""
from collections import Counter,defaultdict
from statistics import median,mean
import gzip,json,random
from run import HERE

def load():
    with gzip.open(HERE/'raw.jsonl.gz','rt') as stream:
        return list(map(json.loads,stream))

def cpu(row):
    r=row['result']
    return sum(row[k] for k in ('load_ns','ground_ns')) + sum(r[k] for k in
                ('setup_ns','search_ns','verify_ns','serialize_ns','restore_ns'))

def main():
    rows=load()
    groups=defaultdict(list)
    panels=defaultdict(dict)
    for row in rows:
        if row['kind']=='main':
            groups[row['family'],row['arm']].append(row)
            panels[row['family'],row['seed']][row['arm']]=row
    for (family,arm),g in sorted(groups.items()):
        result=[x['result'] for x in g]
        print(family,arm,dict(Counter(x['status'] for x in result)),
              'mean expanded',round(mean(x['expanded'] for x in result),2),
              'mean inspected',round(mean(x['inspected'] for x in result),2),
              'median CPU ms',round(median(cpu(x) for x in g)/1e6,4),
              'median planner CPU ms',round(median(sum(x[k] for k in ('setup_ns','search_ns','verify_ns')) for x in result)/1e6,4),
              'median model bytes',median(x['model_bytes'] for x in result))
    for baseline in ('indexed-astar','unpruned-indexed','flat-astar'):
        pairs=[]
        for item in panels.values():
            a,b=item['shared-indexed'],item[baseline]
            if (a['result']['status'],a['result']['finish'])==(b['result']['status'],b['result']['finish']):
                pairs.append((a['family'],1-cpu(a)/cpu(b)))
        strata=defaultdict(list)
        for family,value in pairs:
            strata[family].append(value)
        rng=random.Random(105)
        sims=sorted(median(v for values in strata.values() for v in rng.choices(values,k=len(values)))
                    for _ in range(5000))
        print('paired CPU savings vs',baseline,len(pairs),round(median(v for _,v in pairs),5),
              round(sims[125],5),round(sims[4874],5))
    for label in ('full','no-turn','no-refill','shorter-window'):
        print('interaction',label,dict(Counter(r['result']['status'] for r in rows
                    if r['kind']=='interaction' and r['arm']==label)))
    print('revision',dict(Counter(r['result']['status'] for r in rows if r['kind']=='revision')))
    print('revealed clearance',dict(Counter((r['before'],r['result']['status']) for r in rows if r['kind']=='observation')))
    print('peak diagnostics',{r['arm']:r['bytes'] for r in rows if r['kind']=='diagnostic-peak'})
    print('all records',len(rows))
if __name__=='__main__':main()
