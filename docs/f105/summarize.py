from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean,median
import gzip,json
HERE=Path(__file__).parent
with gzip.open(HERE/'records.jsonl.gz','rt') as stream:
    rows=list(map(json.loads,stream))
groups=defaultdict(list)
for row in rows:
    if row['kind']=='primary':
        groups[row['family'],row['arm']].append(dict(row['result'],grounding_ns=row['grounding_ns']))
for (family,arm),cases in sorted(groups.items()):
    print(family,arm,dict(Counter(r['status'] for r in cases)),
          f"mean expansions {mean(r['expansions'] for r in cases):.1f}",
          f"mean inspections {mean(r['inspections'] for r in cases):.1f}",
          f"mean CPU {mean(r['setup_ns']+r['search_ns']+r['replay_ns'] for r in cases)/1e6:.3f} ms",
          f"median frontier {median(r['frontier_peak'] for r in cases)}",
          f"median model bytes {median(r['model_bytes'] for r in cases):.0f}",
          f"mean CPU with grounding and serialization {mean(r['grounding_ns']+r['setup_ns']+r['search_ns']+r['replay_ns']+r['serialization_ns'] for r in cases)/1e6:.3f} ms")
for family in ('delivery','combined'):
    for arm in ('no-turn','more-time','withdraw','restore'):
        cases=[r for r in rows if r['kind']=='ablation' and r['family']==family and r['arm']==arm]
        print(family,arm,len(cases),dict(Counter((r['original'],r['result']['status']) for r in cases)))
resumed=[r for r in rows if r['kind']=='resume']
print('resume',dict(Counter((r['first'],r['resumed'],r['restart']) for r in resumed)))
print('safety',dict(Counter((r['case'],r['result']['status']) for r in rows if r['kind']=='safety')))
data=list(map(json.loads,(HERE/'representation.jsonl').read_text().splitlines()))
print('identity medians')
for field in ('setup_ns','query_ns','edit_ns','bytes'):
    print(field,[median(x) for x in zip(*(r[field] for r in data[:-1]))])
print('abstraction',data[-1])
