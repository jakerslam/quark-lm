import gzip,json,hashlib
from trial import cases,arms
from collections import Counter
seen=set()
refs={}
changes=Counter()
for seed,n,a,c,l in map(json.loads,gzip.open("locked.gz")):
 assert (seed,n,a) not in seen
 seen.add((seed,n,a))
 if n=="main" and a in ("loop","refine","scan"):
  assert refs.setdefault(seed,l)==l
 if n=="change" and a=="loop":
  for success,t in l:
   if success and any(not ok for k,i,ok in t):changes["rescued"]+=1
 if n=="main" and a=="loop":
  for success,t in l:
   if success and len(set(i for k,i,ok in t if ok))>1:changes["redirect"]+=1
   changes["valid"]+=success
for j in range(32):
 seed=int(hashlib.sha256(f"96-final-v2-{j}".encode()).hexdigest()[:8],16)
 for n in cases:
  expected=arms if n in ("main","flat","change") else ("loop refine planner weighted cold blind" if n!="chain" else "loop delete1 delete2 delete3 delete5 cold").split()
  assert {a for s,k,a in seen if (s,k)==(seed,n)}==set(expected)
print(len(seen),changes)
