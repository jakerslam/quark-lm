"""Untimed causal check. Compare observed proof attempts and resulting certificates."""
from run import *

for seed in range(851,856):
    train=list(make(8,2,seed))
    ps=[p for n in (3,4,5) for p in make(8,n,seed+n)]
    g=choose(ps)
    rules=[fit(train,k)[0] for k in ('reflect','table')]
    traces=proofs=0
    for p in ps:
        a,b=[r.discover_strategy_guided(p,g,verification_patterns=patterns,
             guidance_mode='soft_protected',collect_observations=True) for patterns in rules]
        traces+=a['observations']==b['observations']
        proofs+=a['steps']==b['steps'] and a['found']
    print(json.dumps(dict(seed=seed,identical_patterns=rules[0]==rules[1],
                          identical_traces=traces,identical_proofs=proofs)))
