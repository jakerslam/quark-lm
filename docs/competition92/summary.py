from statistics import median
import json
rows=[json.loads(x) for x in open('raw.jsonl')]
for key in dict.fromkeys((r['n'],r['k'],r['d']) for r in rows):
    group=[r for r in rows if (r['n'],r['k'],r['d'])==key]
    def latency(r,m):return median(t[0] for t in r['rows'][m][-1])/1000
    print(key,len(group),[round(median(latency(r,m) for r in group),1) for m in ('forward','reverse','oracle')],
          median(r['rows']['forward'][1] for r in group),sum(r['rows']['top8'][0]==r['opt'] for r in group),
          round(median(r['build'] for r in group)/1e6,2))
