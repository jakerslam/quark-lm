"""Read the frozen evaluation without regenerating timing samples."""
from collections import Counter,defaultdict
import gzip,json,statistics
rows=list(map(json.loads,gzip.open("heldout.gz")))
assert len(rows)==4*16*9
groups=defaultdict(list)
for family,seed,arm,row in rows:groups[family,arm].append(row)
for key, records in sorted(groups.items()):
    assert len(records)==16
    outcomes=Counter(r[0][0] for r in records)
    validity=sum(not r[2] for r in records)
    mismatch=sum(r[0][:2]!=r[1] for r in records)
    mean=lambda f:round(statistics.mean(map(f,records)),3)
    print(*key,dict(outcomes),"invalid",validity,"mismatch",mismatch,
          "CPU ms",mean(lambda r:sum(r[5][:3])/1e6),"expansions",mean(lambda r:r[3].get("expanded",0)),
          "attempts",mean(lambda r:r[3].get("attempts",0)),"reuse",sum(r[3].get("cache_hits",0) for r in records),
          "snapshot",mean(lambda r:r[6]),"depth",max(len(r[0][2]) for r in records))
print("first held-out alternate witness",next(r[3][0][2] for r in rows if r[0]=="alternate" and r[2]=="regression" and r[3][0][0]=="solved"))
