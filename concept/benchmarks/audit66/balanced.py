"""Target-consistent batches with an exact 6/6 label balance."""
import json
from random import Random
from statistics import median
from time import perf_counter_ns
from .economics import batch, oracle, evaluate, c


def balanced(n,seed):
    rng = Random(seed)
    words, _, _ = batch(n,"random",seed)
    samples = {False:[], True:[]}
    for _ in range(10000):
        p = rng.uniform(.4,1.8)/n
        env = {j:c._draw(rng,n,p)[1] for j in (1,2)}
        label = oracle(words[-1],env)
        if len(samples[label]) < 6:
            samples[label].append((env,label))
        if min(map(len,samples.values())) == 6:
            break
    pairs = samples[True]+samples[False]
    assert len(pairs) == 12
    rng.shuffle(pairs)
    gs,labels = zip(*pairs)
    return words,gs,labels


def run():
    for n in (5,20,60):
        cases = [balanced(n,66800+n*10+j) for j in range(5)]
        truth = [[w for w in words if all(oracle(w,g)==y for g,y in zip(gs,ys))]
                 for words,gs,ys in cases]
        arms = ["primitive","first","any"]
        times = {a:[] for a in arms}
        for j in range(6):
            for arm in arms[j%3:]+arms[:j%3]:
                start = perf_counter_ns()
                out = [evaluate(*case,arm)[0] for case in cases]
                times[arm].append((perf_counter_ns()-start)/1e6)
                assert out == truth
        print(json.dumps(dict(n=n,case="balanced",times=times,survivors=sum(map(len,truth)),
                              median={a:median(t) for a,t in times.items()})),flush=True)


if __name__ == "__main__":
    run()
