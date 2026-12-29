"""Exploratory second variant. Check each negative across survivors before moving on."""
from unittest.mock import patch
import inspect
import random
import subprocess
import sys
import json
import os
import guard
from run import r


def variant():
    text = inspect.getsource(r._synthesize_conjunction_guided)
    start = text.index('            b = full_pos_mask')
    end = text.index('    else:\n        all_obs', start)
    check = '''            atom_bits[a] = full_pos_mask
            filtered_atoms.append(a)
        for j, (ns, es) in enumerate(neg_graphs):
            covered_by_all = True
            bit = 1 << (n_pos + j)
            for a in filtered_atoms:
                if eval_rel_expr(a, {in_rel: es}, ns):
                    atom_bits[a] |= bit
                else:
                    covered_by_all = False
            if covered_by_all:
                filtered_atoms = []
                break
'''
    namespace = vars(r).copy()
    exec(compile(text[:start]+check+text[end:], '<early-mask-check>', 'exec'), namespace)
    return namespace['_synthesize_conjunction_guided']


def shuffle():
    obs = original()
    random.Random(1776).shuffle(obs)
    return obs


if __name__=='__main__':
    if len(sys.argv)>1:
        original = guard.training
        with patch.object(guard,'variant',variant), patch.object(guard,'training',shuffle):
            print(json.dumps(guard.test()))
    else:
        print(json.dumps({s:json.loads(subprocess.check_output(
            [sys.executable,__file__,'one'], env=dict(os.environ,STREAM=str(s))))
            for s in (770,771)}, indent=1))
