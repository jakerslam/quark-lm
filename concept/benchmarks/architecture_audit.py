"""Cost of invalidating a dependency with varying fan-out and depth."""
import json
from statistics import median
from time import perf_counter_ns
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary, CognitiveToken
from concept.tokens.anti_unify import ExprNode


def reference(lib, dep):
    queue, seen, removed = [dep], {dep}, []
    while queue:
        key = queue.pop(0)
        direct = [tid for tid,t in lib.tokens.items() if key in t.dependencies]
        for tid in direct:
            lib.tokens.pop(tid)
            removed.append(tid)
            if tid not in seen:
                seen.add(tid)
                queue.append(tid)
    return removed


def run():
    rows = []
    for shape in ('miss','single','chain','fan'):
        for n in (100,1000,4000):
            tokens = {}
            for i in range(n):
                dep = 'root' if shape=='fan' or (i==0 and shape!='miss') else (
                    str(i-1) if shape=='chain' else 'other')
                tokens[str(i)] = CognitiveToken(str(i),ExprNode('CONST',(i,)),(),dependencies=(dep,))
            arms = dict(scan=reference,reverse=CognitiveTokenLibrary.invalidate_dependency)
            samples = {k:[] for k in arms}
            for rep in range(6):
                outputs = []
                for name in list(arms)[::(-1)**rep]:
                    lib = CognitiveTokenLibrary()
                    lib.tokens.update(tokens)
                    start = perf_counter_ns()
                    removed = arms[name](lib,'root')
                    samples[name].append(perf_counter_ns()-start)
                    outputs.append((removed,list(lib.tokens)))
                assert outputs[0]==outputs[1]
            rows.append(dict(shape=shape,n=n,removed=len(removed),
                             median_ns={k:median(v) for k,v in samples.items()}))
    return rows


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
