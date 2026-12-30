import json
from collections import Counter

rows=list(map(json.loads,open('results.jsonl')))
train=[x for x in rows if 'training' in x]
assert len(rows)==1810 and len(train)==10
for x in train:
    print(x['seed'],x['system'],x['solved'],len(x['rules']),round(x['training'],2))
for cap in (2,20):
    used={}
    for arm in ('native','concept','concept-deleted','macro','macro-deleted'):
        rr=[x for x in rows if x.get('cap')==cap and x['arm']==arm]
        assert len(rr)==180 and sum(x['bad'] for x in rr)==30
        assert all(not x['verified'] or not x['bad'] for x in rr)
        good=[x for x in rr if x['on_time'] and x['verified']]
        used[arm]={(x['seed'],x['i']) for x in good}
        hits=Counter(len(x['hits']) for x in good)
        build=sum(x['training'] for x in train if arm.startswith(x['system']))
        print(cap,arm,len(good),hits,'build',round(build,2),'test charged',round(sum(min(x['ms'],cap) for x in rr),2),
              'actual total',round(build+sum(x['ms'] for x in rr),2),'late',sum(not x['on_time'] for x in rr))
    for arm in ('concept','macro'):
        a,b=used[arm],used[arm+'-deleted']
        print('gain/loss',arm,len(a-b),len(b-a))

data=list(map(json.loads,open('forward.jsonl')))
assert len(data)==730
for cap in (2,20):
    accepted={}
    for arm in ('concept','macro','removed','conventional'):
        rows=[x for x in data if x.get('arm')==arm]
        assert len(rows)==180
        good=[x for x in rows if x['ms']<=cap and x['verified']]
        accepted[arm]={(x['seed'],x['i']) for x in good}
        tr=sum(x['training'] for x in data if x.get('system')==arm)
        print('forward',cap,arm,len(good),Counter(len(x['hits']) for x in good),
              'paid',round(tr+sum(min(cap,x['ms']) for x in rows),2),
              'actual',round(tr+sum(x['ms'] for x in rows),2))
    for k in ('concept','macro'):
        print('gained/lost',k,len(accepted[k]-accepted['removed']),len(accepted['removed']-accepted[k]))

data=list(map(json.loads,open('bounded.jsonl')))
assert len(data)==1450
for cap in (2,20):
    accepted={}
    for arm in ('concept','macro','removed','conventional'):
        rows=[x for x in data if x.get('arm')==arm and x['cap']==cap]
        assert len(rows)==180 and sum(x['bad'] for x in rows)==30
        good=[x for x in rows if x['success']]
        assert all(not x['bad'] and x['ms']<=cap for x in good)
        accepted[arm]={(x['seed'],x['i']) for x in good}
        tr=sum(x['training'] for x in data if x.get('system')==arm)
        print('bounded',cap,arm,len(good),Counter(len(x['hits']) for x in good),
              'seeds',sorted(Counter(x['seed'] for x in good).items()),
              'timeouts',sum(x['timeout'] for x in rows),'training',round(tr,2),
              'actual',round(tr+sum(x['ms'] for x in rows),2))
    for k in ('concept','macro'):
        print('gained/lost',k,len(accepted[k]-accepted['removed']),len(accepted['removed']-accepted[k]))
for name in ['bounded','shift']:
    d=list(map(json.loads,open(name+'.jsonl')))
    assert len(d)==1450
    for k in ['concept','macro','removed','conventional']:
        a=[x for x in d if x.get('arm')==k and x['cap']==20]
        assert len(a)==180 and not any(x['bad'] and x['success'] for x in a)
        print(name,k,[(n,sum(x['success'] for x in a if len(x['shape'])==3*n-2))
               for n in (4,6,8)], 'total',sum(x['success'] for x in a),
              'negative timeouts',sum(x['bad'] and x['timeout'] for x in a))
