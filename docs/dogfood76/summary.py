"""Run after both streams complete."""
import json
from pathlib import Path
from run import r, base

root = Path(__file__).parent
streams = [json.loads((root / f'stream{s}.json').read_text()) for s in (760, 761)]
initial = base().graph.lib.tokens
pool = set(r._enumerate_candidate_goals())
print('eligible', len(pool), [k for k, t in initial.items() if r.canon_rel_expr(t.template) in pool])
for stream in streams:
    print(len(stream), stream[-1]['full']['tokens'], stream[-1]['full']['proofs'])
    for i, row in enumerate(stream):
        assert row['default']['proofs'] == 0
        assert row['full']['errors'] == (None if row['kind']=='miss' else 0)
        if row["static"]["errors"] != row["full"]["errors"]:
            print("static difference", i+1, row["target"], row["static"]["errors"])
        assert row['full']['expr'] == row['default']['expr'] == row['no_prune']['expr']
        assert row['full']['learned_savings'] == 0
        assert all(k in initial for k, _ in row['full']['created'])
    new = [row['full'] for row in stream if row['kind']=='new']
    print('new using earlier compounds', sum(any('INTER(' in c for c in a['clauses']) for a in new))
    print('new different expressions static',sum(row['static']['expr'] != row['full']['expr'] for row in stream if row['kind']=='new'))
rows = sum(streams, [])
for group in ('all','new','base','repeat','miss'):
    chosen = [a for a in rows if group=='all' or a['kind']==group]
    for arm in ('full','no_prune','default','static'):
        print(group, arm, len(chosen), {k:round(sum(a[arm][k] for a in chosen),2)
              for k in ('cpu','restore','save','discovery','exams','pruned','calls')})
for i in range(4):
    block = [a for s in streams for a in s[i*8:i*8+8]]
    if not block:
        continue
    print('block',i+1,'full/default/static CPU per step',
          [round(sum(a[arm]['cpu'] for a in block)/len(block),2) for arm in ('full','default','static')],
          'discovery CPU',round(sum(a['full']['discovery'] for a in block)),
          'calls',sum(a['full']['calls'] for a in block),
          'new certs', sum(len(a['full']['created']) for a in block),
          'sizes',[(s[8*i+7]['full']['bytes'],s[8*i+7]['full']['tokens']) for s in streams if len(s)>=8*i+8])
print('fruitless',sum(a['full']['discovery']>0 and not a['full']['created'] for a in rows))
for s in streams:
    used = {(k,g) for a in s for ids,g in a['full']['used'] for k in ids}
    print('used',used)
for s in streams:
    assert len(s) == 32
    assert all(len(a['full']['created']) == 0 for a in s[3:])
    print('miss exams', [a['full']['exams'] for a in s if a['kind']=='miss'])
    assert all(a['full']['errors']==a['default']['errors']==a['no_prune']['errors'] for a in s)
    assert all(a['full']['calls'] == a['no_prune']['calls'] for a in s)
for trace in json.loads((root / 'repeat.json').read_text()):
    assert len(trace[-1]['calls']) == 12 and not any(t[-1] for t in trace[-1]['calls'])
    assert all(a['calls']==trace[-1]['calls'] and a['new']==0 for a in trace[3:])
for trace in json.loads((root / 'orientation.json').read_text()):
    print('orientation savings', [a['learned_savings'] for a in trace])
    assert [a['errors'] for a in trace] == [0,0,0,None]
original = json.loads((root / 'original.json').read_text())
assert original[2]['has_base_copy']
print('original pruning',original[1]['used'])
