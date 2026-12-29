"""Offline necessary condition for conjunction acquisition. No production changes."""
import json
import os
import subprocess
import sys
from run import r, training, base, SEED, schedule, label


def check():
    atoms = [t.template for t in base().graph.lib.tokens.values()]
    rows = training()
    masks = [sum(int(r.eval_rel_expr(a, {'R': es}, ns)) << j for j, (ns, es) in enumerate(rows))
             for a in atoms]
    out = []
    for kind, target in schedule(SEED):
        pos = sum(int(label(target, es)) << j for j, (_, es) in enumerate(rows))
        universe = (1 << len(rows))-1
        common = universe
        count = 0
        for m in masks:
            if m & pos == pos:
                count += 1
                common &= m
        bad = common & ~pos
        assert bool(bad) == (kind in ('miss','hard'))
        out.append(dict(kind=kind, target=target, positives=pos.bit_count(), survivors=count,
                        witnesses=bad.bit_count(), first=(bad & -bad).bit_length()-1 if bad else None))
    return out


if __name__ == "__main__":
    if len(sys.argv)>1:
        print(json.dumps(check()))
    else:
        print(json.dumps({s:json.loads(subprocess.check_output(
            [sys.executable, __file__, 'one'], env=dict(os.environ, STREAM=str(s))))
            for s in (760,761,770,771)}, indent=1))
