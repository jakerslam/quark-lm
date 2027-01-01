import json
from collections import Counter
from fractions import Fraction
from trial import HERE,load,execute
m=load()
def reference(f,a):
    if f=='parallel-energy':
        v,r,s,t,j=a
        return v*v*t*(Fraction(1,r)+Fraction(1,s))<=j
    if f=='load-fit':
        moment,force,arm=a
        return moment<=force*arm
    x,y,z,q,start,end=a
    return x*y*z+q*start<=q*end

counts=Counter()
for row in map(json.loads,(HERE/'raw.jsonl').open()):
    overlap=set(tuple(a) for a,_ in row['train']) & set(tuple(a) for a,_ in row['test'])
    counts['overlap rows']+=bool(overlap)
    for (args,y),v in zip(row['test'],row['predictions']):
        assert reference(row['family'],args)==y
        if row['expression'] is not None:
            assert execute(row['expression'],args,m.call)==v
            counts['replayed']+=1
        counts['labels']+=1
missing=m.solve(dict(steps=[],facts={},goals=['reading']))
assert missing['status']=='unknown'
print(dict(counts))
