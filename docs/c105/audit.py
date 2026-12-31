"""Replay archived evidence and inspect the target independence of the grounder."""
from collections import Counter,defaultdict
from dataclasses import replace
from run import *
from analyze import load

def main():
    seeds=json.loads((HERE/'seeds.json').read_text())
    counts=Counter()
    fingerprints=defaultdict(set)
    for row in load():
        kind=row['kind']
        if kind not in ('main','interaction'):
            continue
        seed=row['seed']
        result=row['result']
        if kind=='main':
            family=row['family']
            assert seed in seeds[family]
            case=generate(family,seed)
            flags={}
            if family=='equations':
                p=compile_case(case,library_for(family))
                other=compile_case((case[0]+1,case[1],case[2]),library_for(family))
                assert p.actions==other.actions and p.goal!=other.goal
            fingerprints[family].add(json.dumps(pack_case(case),sort_keys=True))
        else:
            assert seed in seeds['interaction']
            case=interaction(seed)
            family='resource'
            arm=row['arm']
            flags={'rotate':False} if arm=='no-turn' else {'refill':False} if arm=='no-refill' else {}
            if arm=='shorter-window':
                case=replace(case,horizon=case.horizon-1)
        actual=(result['status'],result['finish'])
        assert actual==oracle(case,**flags)
        p=compile_case(case,library_for(family),**flags)
        if result['status']=='solved':
            assert replay(p,result['plan'])==result['finish']
            counts['witnesses']+=1
        counts[kind]+=1
    assert counts['main']==32*6*len(ARMS)
    assert counts['interaction']==16*4
    print(dict(counts))
    print('distinct specifications',{f:len(v) for f,v in sorted(fingerprints.items())})
    print('equation action tables invariant when only the objective changes')

if __name__=='__main__':
    main()
