"""Exploratory transfer after primary lock, common executable priors to both arms."""
from experiment import *
import itertools
def search(atoms,target,cap=600):
    proposals=0
    for length in (1,2,3):
        for items in itertools.product(atoms,repeat=length):
            program=sum(items,())
            proposals+=1
            if eval_seq(program)==target:return proposals,program
            if proposals>=cap:return proposals,None
    return proposals,None
rows=[]
for seed in json.loads((HERE/'seeds.json').read_text()):
    r=random.Random(seed)
    old=[tuple(r.randrange(8) for _ in range(3)) for _ in range(3)]
    recent=tuple(r.randrange(8) for _ in range(3))
    primitive=[(i,) for i in range(8)]
    targets=[old[0]+(r.randrange(8),),old[1]+old[2],(r.randrange(8),)+old[0],
             tuple(reversed(old[1])),tuple(r.randrange(8) for _ in range(4))]
    r.shuffle(targets)
    for target in targets:
        for arm,atoms in [('all',old+[recent]+primitive),('drop_old', [recent]+primitive),
                          ('recent',[recent]+primitive),('conventional',old+[recent]+primitive),
                          ('raw',primitive)]:
            t=clock()
            n,p=search(atoms,eval_seq(target))
            if p:assert eval_seq(p)==eval_seq(target)
            rows.append([seed,target,arm,n,p,clock()-t])
(HERE/'acquisition.json').write_text(json.dumps(rows))
print({a:dict(solved=sum(bool(x[4]) for x in rows if x[2]==a),
             median_proposals=__import__('statistics').median(x[3] for x in rows if x[2]==a))
       for a in ['all','drop_old','recent','conventional','raw']})
