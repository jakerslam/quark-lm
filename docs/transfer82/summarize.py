import json


def rows(name):
    with open(name+'.jsonl') as f:
        return list(map(json.loads,f))


tr=rows('transfer')
assert len(tr)==12
for x in tr:
    assert all(sorted(a['links'])==sorted(x['arms']['full']['links']) for a in x['arms'].values())
for k in tr[0]['arms']:
    aa=[x['arms'][k] for x in tr]
    print(k,'wins',sum(a['discovered'][0]['expr']==a['latent'] for a in aa),
          'retained',sum(a['view_retained'] for a in aa),
          {key:round(sum(a[key] for a in aa),2) for key in
           ['size','new_certs','direct','attempts','hits','cpu','prover_ms']})
ec=rows('economy')
assert len(ec)==4
for k in ec[0]['arms']:
    aa=[x['arms'][k] for x in ec]
    print(k,*(round(sum(a[key] for a in aa),2) for key in ('invest_ms','restart_ms','total')),
          *(sum(sum(a[key]) for a in aa) for key in ('atoms','excluded','checks')),
          'fail/pass',*(round(sum(sum(a['times'][i::2]) for a in aa),2) for i in (0,1)))
for x in rows('stress'):
    a=x['result']
    print(x['label'],x['size'],x['budget'],x['offered'],x['acquired'],x['acquired_links'],
          a['candidates_total'],a['new_certs'],round(a['cpu'],2),a['view_retained'],
          [g['expr'] for g in a['discovered']])
for name in ('shortlist','suffix'):
    for x in rows(name):
        if 'target_only' in x or 'regroup' in x:
            print(x)
            continue
        a=x['result']
        print(name,x['label'],x.get('budget','project'),a['candidates_total'],
              a['new_certs'],round(a['cpu'],2),[g['expr'] for g in a['discovered']])
