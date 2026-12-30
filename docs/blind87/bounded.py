"""Confirm forward transfer with per-request CPU interrupts and a strict score cutoff."""
import signal
import sys
from blind import E, sub
from blind import train, cases, solve, now, json, random, r
from forward import forward


class Timeout(Exception):
    pass


def expired(*args):
    raise Timeout()


def trial(arm,p,g,banks,cap):
    start=now()
    ok=False
    hits=[]
    timed=False
    try:
        signal.setitimer(signal.ITIMER_PROF,cap/1000)
        if arm=='conventional':
            pf,hits=solve('macro',p,g,{})
        elif arm=='removed':
            pf=r.derive_implication_proof(p,g,max_steps=160)
        else:
            pf,hits=forward(p,g,banks[arm])
        if pf:
            assert r.verify_proof(p,g,pf)[0]
            ok=True
    except Timeout:
        timed=True
    finally:
        try:
            signal.setitimer(signal.ITIMER_PROF,0)
        except Timeout:
            timed=True
    ms=(now()-start)/1e6
    return dict(ms=ms,success=ok and not timed and ms<=cap,timeout=timed or ms>cap,hits=hits)


signal.signal(signal.SIGPROF,expired)
for seed in range(8701,8706):
    banks={}
    training=cases(seed,True)
    for system in ('concept','macro'):
        banks[system],cost,count=train(system,training)
        print(json.dumps(dict(seed=seed,system=system,training=cost,solved=count)))
    methods=['concept','macro','removed','conventional']
    rng=random.Random(seed)
    for i,(p,g,bad,shape) in enumerate(cases(seed,False)):
        if '--shift' in sys.argv:
            # Unseen monotone operator enclosing both independent halves.
            def wrap(x):
                return sub(x.args[0],E('COMP',tuple(E('CONV',(t,)) for t in x.args[1].args)))
            p,g=wrap(p),wrap(g)
        for cap in (2,20):
            rng.shuffle(methods)
            for arm in methods:
                result=trial(arm,p,g,banks,cap)
                assert not (bad and result['success'])
                print(json.dumps(dict(seed=seed,i=i,cap=cap,arm=arm,bad=bad,shape=shape,
                                      **result)),flush=True)
