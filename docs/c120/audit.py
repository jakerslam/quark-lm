"""Reproducible historical sizes, exact rivals and dependency inventory."""
import collections,glob,json,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).parent
ROOT='docs/synthetic/cumulative'
from trial import load
from model import Model
def git(*args):return subprocess.check_output(['git',*args],text=True)
def inventory():
 m=load()
 counts=collections.Counter()
 for r in m.records.values():counts.update(r['dependencies'])
 rows=[]
 for k,r in sorted(m.records.items()):
    hosts=[]
    def walk(e):
        if not isinstance(e,list):return
        if e[0]=='host':hosts.append(e[1])
        for child in e[1:]:walk(child)
    walk(r['body'])
    rows.append(dict(r,host=hosts,dependency_consumers=counts[k]))
 (HERE/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
 restored=Model(json.loads(json.dumps(m.export())))
 assert restored.records==m.records
 for k in m.records:
    sub=Model(m.export([k]))
    assert k in sub.records
 print('full JSON and 35 dependency closures restored')
 for n in range(114,120):
    ref=f'origin/astra/cycle{n}'
    paths=git('ls-tree','-r','--name-only',ref,ROOT).splitlines()
    src=sum(len(git('show',f'{ref}:{p}').encode()) for p in paths if p.endswith('.py') and not p.endswith('build.py'))
    packs=[git('show',f'{ref}:{p}') for p in paths if '/packs/' in p and p.endswith('.json')]
    print(n,git('rev-parse','--short',ref).strip(),src,sum(len(x.encode()) for x in packs),sum(len(json.loads(x)) for x in packs))
if __name__=='__main__':inventory()
