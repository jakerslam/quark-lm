"""Validate paired raw results, independently of the Concept runtime."""
from pathlib import Path
import json

ROOT = Path(__file__).parent


def load(name):
    return json.loads((ROOT / (name+'.json')).read_text())


def stats(rows, arm):
    a = [row[arm] for row in rows]
    return dict(n=len(a), correct=sum(x['errors']==0 for x in a),
                wrong=sum(bool(x['errors']) for x in a), unresolved=sum(x['errors'] is None for x in a),
                errors=sum(x['errors'] or 0 for x in a), discoveries=sum(x['discovery']>0 for x in a),
                zero_call_discoveries=sum(x['discovery']>0 and not x['calls'] for x in a),
                zero_call_ms=round(sum(x['discovery'] for x in a if not x['calls']),2),
                **{k:round(sum(x[k] for x in a),2) for k in
                   ['cpu','resolve','discovery','save','restore','calls','skips','pruned','exams']})


def group(seeds):
    data = {}
    probes = {}
    for seed in seeds:
        old = load('old'+str(seed))
        new = load('stream'+str(seed))
        assert len(old) == len(new) == (36 if seed>=770 else 32)
        for i,(a,b) in enumerate(zip(old,new)):
            assert a['kind']==b['kind'] and a['target']==b['target']
            for row in (a,b):
                assert row['full']['expr']==row['default']['expr']
                assert row['full']['errors']==row['default']['errors']
            assert b['unfiltered']['expr']==b['full']['expr']==b['no_prune']['expr']
            assert b['no_prune']['exams']==b['full']['exams']+b['full']['pruned']
            assert b['no_prune']['proofs']==b['full']['proofs']
        probes[seed] = dict(changes=[i+1 for i,(a,b) in enumerate(zip(old,new))
                                     if a['full']['expr']!=b['full']['expr']],
                            old_tokens=old[-1]['full']['tokens'], tokens=new[-1]['full']['tokens'],
                            proofs=new[-1]['full']['proofs'], learned_savings=sum(r['full']['learned_savings'] for r in new),
                            compounds=sum(r['kind']=='new' and any('INTER(' in x for x in r['full']['clauses']) for r in new),
                            proofs_by_step=[len(r['full']['created']) for r in new],
                            wrong=[i+1 for i,r in enumerate(new) if r['full']['errors']],
                            **{f'{tag}_{k}': [r['full']['exams'] for r in s if r['kind']==k]
                               for tag,s in [('before',old),('after',new)] for k in ['miss','hard']})
        for name,rows in [('old',old),('new',new)]:
            data.setdefault(name,[]).extend(rows)
    out = {}
    for name,rows in data.items():
        for arm in (['default','full'] if name=='old' else ['default','full','static','no_prune','unfiltered']):
            out[name+'_'+arm] = {k:stats([r for r in rows if k=='all' or r['kind']==k],arm)
                                 for k in ['all','new','repeat','miss','hard','base']}
    return dict(summary=out,probes=probes)


def check_cost(name):
    trials = load(name)
    out = {}
    for k in ['all','new','hard','miss']:
        rows = [a for trial in trials.values() for a in trial if k=='all' or a['kind']==k]
        out[k] = {key:round(sum(r[key] for r in rows),2)
                  for key in ('before','after','stock_ms','check_ms')}
    return out


if __name__=='__main__':
    print(json.dumps(dict(replay=group([760,761]), fresh=group([770,771]),
                          late=check_cost("guard"), early=check_cost("early")),indent=1))
