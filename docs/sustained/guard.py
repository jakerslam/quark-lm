"""Optional diagnostic on in-memory copies only, separate from production timings."""
import inspect
import json
import os
import subprocess
import sys
from unittest.mock import patch

from run import r, base, b, ms, training, schedule, label, SEED


def variant():
    # Insert only the necessary-condition check, after mask construction.
    text = inspect.getsource(r._synthesize_conjunction_guided)
    marker = '    total_cands = 0'
    assert text.count(marker)==1
    check = '''
    if pos_prefilter:
        common = (1 << len(neg_graphs)) - 1
        for atom in filtered_atoms:
            common &= atom_bits[atom] >> n_pos
            if not common:
                break
        if common:
            filtered_atoms = []
'''
    namespace = vars(r).copy()
    exec(compile(text.replace(marker, check+marker), '<mask-check>', 'exec'), namespace)
    return namespace['_synthesize_conjunction_guided']


def test():
    original = r._synthesize_conjunction_guided
    check = variant()
    state = base().serialize()
    rows = []
    train = training()
    for i,(kind,target) in enumerate(schedule(SEED)):
        req = dict(synthesize_conjunction=True, promote=True, pos_graphs=[], neg_graphs=[])
        for ns,es in train:
            req['pos_graphs' if label(target, es) else 'neg_graphs'].append((ns,es))
        results = {}
        for name in (['stock','check'] if i%2 else ['check','stock']):
            with patch.object(r, '_synthesize_conjunction_guided', original if name=='stock' else check):
                learner = b.ConsolidatingLearner.restore(state)
                tic = ms()
                res = learner.resolve(req)
                elapsed = ms()-tic
                results[name] = (res, learner.serialize(), elapsed)
        a, state, ta = results['stock']
        c, changed, tc = results['check']
        assert state == changed
        for key in ('status','conjunction','promoted_token_id','promotion_status','combined_expr'):
            assert a[key] == c[key]
        rows.append(dict(kind=kind, before=a['candidate_exams'], after=c['candidate_exams'],
                         stock_ms=ta, check_ms=tc))
    return rows


if __name__=='__main__':
    if len(sys.argv)>1:
        print(json.dumps(test()))
    else:
        print(json.dumps({s:json.loads(subprocess.check_output(
            [sys.executable,__file__,'one'], env=dict(os.environ,STREAM=str(s))))
            for s in (770,771)}, indent=1))
