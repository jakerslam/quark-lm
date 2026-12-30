import gzip,json
from statistics import median
from run import stream
D={}
for s,k,b,a,rows in map(json.loads,gzip.open('raw.gz')):
    assert len(rows)==160
    for row,(_,_,_,_,_,paths) in zip(rows,stream(s,k)):
        prices={i:sum((1,l,r,1)) for i,l,r in paths}
        assert prices[row[-1]]==row[5] and min(prices.values())==row[6]
        assert b or row[5]==row[6]
        assert not b or row[4]<=b
    D[s,k,b,a]=rows
print('runs',len(D))
for k in (16,128):
 for rival in ('neutral','mtf'):
    crossing=[]
    for s in json.load(open('seeds.json')):
        delta=0
        last=0
        for j,(x,y) in enumerate(zip(D[s,k,0,'context'],D[s,k,0,rival]),1):
            delta+=x[7]-y[7]+1000*(x[4]-y[4])
            if delta>=0:last=j
        crossing.append(last+1 if last<160 else None)
    print(k,rival,crossing)
for a in ('neutral','context','global','mtf'):
    R=[D[s,128,0,a] for s in json.load(open('seeds.json'))]
    print(a,'late reversal',median(sum(x[4] for x in z[88:96])/8 for z in R),'bytes',median(z[-1][8] for z in R))
