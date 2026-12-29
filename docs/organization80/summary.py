"""Validate the controls and print medians from saved trials."""
import json
from pathlib import Path
from statistics import median


def load(name):
    return json.loads(Path(name+'.json').read_text())


def lines(name):
    return [json.loads(x) for x in Path(name+'.jsonl').read_text().splitlines()]


def scaling():
    assert [x['n'] for x in lines('scaling')]==[100,1000,10000]
    for a,b in zip(lines('scaling'),lines('unscreened'),strict=True):
        assert a['n']==b['n']
        print(a['n'],a['families'],round(a['proof_cold']),round(a['struct_cold']))
        for name,v in a['queries'].items():
            control=b['queries'][name]
            assert v['answer']==control['answer']
            assert v['exhaustive']==control['evaluated']
            p,s=v['arms']['proof'],v['arms']['structural']
            assert {**p,'ms':None}=={**s,'ms':None}
            print(name,*[round(median(x['ms']),2) for x in (p,s,control)],
                  p['atoms_evaluated_on_pos'],p['prereqs_evaluated'],p['atoms_excluded_by_prereq'])


def other():
    for k,s in load('incremental').items():
        rows=s['rows']
        print(k,len(rows),[round(median(r[m] for r in rows),3)
                            for m in ['delta_ms','warm_ms','rebuild_query_ms']],
              round(sum(r['rebuild_query_ms'] for r in rows)/
                    sum(r['delta_ms']+r['warm_ms'] for r in rows),2))
    print(load('proofs')['propagation'])
    p=load('panels')
    assert len(p['acquired'])==15 and all(x['exact'] and x['errors']==0 for x in p['acquired'])
    assert p['directly_verified']==p['secondary']
    print(len(p['secondary']),p['discovery_ms'],p['calls'])
    for k in ('False','True'):
        a=[v['arms'] for name,v in p['runs'].items() if name.startswith(k)]
        assert len(a)==8
        for arm in a[0]:
            print(k,arm,round(median(median(x[arm]['ms']) for x in a),3),
                  *[median(x[arm][field] for x in a) for field in
                    ['atoms_excluded_by_prereq','prereqs_evaluated','atoms_evaluated_on_pos']])
        print('proof faster than endpoints',sum(median(x['proof']['ms'])<median(x['endpoints']['ms']) for x in a))


if __name__=='__main__':
    other()
    scaling()
