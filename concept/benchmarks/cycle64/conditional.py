"""Observation-only routing among verified complete paths and primitive schedules."""
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import islice
import json
from random import Random
from time import perf_counter_ns as now

from . import relevance as q

ARMS = ('roles','global','local','schema')


def features(train):
    n = len(train[0][1])
    density = [sum(map(len,env.values()))/(n*len(nodes)**2) for nodes,env,label in train if label]
    return n,sum(density)/len(density)


class Policy:
    def __init__(self):
        self.index = defaultdict(list)
        self.global_order = {}
        self.gates = {}

    def fit(self):
        costs = Counter()
        evidence = defaultdict(set)
        for seed in range(65001,65009):
            for i,(_,parts) in enumerate(q.tasks.make(seed)):
                start = now()
                row = q.trial(None,parts,'primitive')
                if row['accepted']:
                    n,x = features(parts[0])
                    w = q.variants(row['word'])[0]
                    self.index[n].append((x,row['op'],w))
                    evidence[row['op'],w].add((seed,i))
                costs['fit_ns'] += now()-start
                costs['fit_ops'] += row['ops']
        start = now()
        for n,rows in self.index.items():
            rows.sort()
            keys = sorted(evidence,key=lambda k:(-len(evidence[k]),len(k[1]),k))
            self.global_order[n] = [(op,v) for op,w in keys if len(evidence[op,w])>=2
                                    and max(map(abs,w))==n for v in q.variants(w)][:10]
        raw = json.dumps([self.index,self.global_order])
        costs['bytes'] = len(raw.encode())
        costs['fit_ns'] += now()-start
        return costs

    def __call__(self,train,arm,log):
        n,x = features(train)
        key = (n,int(10*x))
        if arm=='gate':
            arm = self.gates.get(key,'roles')
        log['choice'] = arm
        log['bin'] = key
        if arm=='roles':
            yield from q.stream(n,[],True)
            return
        if arm=='global':
            priority = self.global_order[n]
        else:
            rows = self.index[n]
            i = bisect_left(rows,(x,))
            near = sorted(rows[max(0,i-5):i+5],key=lambda t:abs(x-t[0]))[:5]
            if arm=='schema':
                # Give the majority predicate two slots for each one of the other.
                first = Counter(op for _,op,_ in near).most_common(1)[0][0]
                main = (t for t in q.stream(n,[],True) if t[0]==first)
                alt = (t for t in q.stream(n,[],True) if t[0]!=first)
                for _ in range(43):
                    yield next(main)
                    yield next(alt)
                    yield next(main)
                return
            priority = [(op,v) for _,op,w in near for v in q.variants(w)]
        used = set()
        for op,w in priority:
            if (op,w) not in used:
                used.add((op,w))
                yield op,w,()
        for op,w,helpers in q.stream(n,[],True):
            if (op,q.canonical(w)) not in used:
                yield op,w,helpers

    def calibrate(self,policies,costs):
        credit = defaultdict(Counter)
        for seed in range(65201,65209):
            for parts in [q.tasks.make(seed),q.novel(seed,policies)[0]]:
                for _,data in parts:
                    start = now()
                    for arm in ARMS:
                        a = q.trial(None,data,arm,planner=self)
                        credit[features_bin(data[0])][arm] += int(a['accepted'])-a['ops']/2048
                        costs['calibration_ops'] += a['ops']
                    costs['calibration_ns'] += now()-start
        self.gates = {k:max(ARMS,key=lambda a:c[a]) for k,c in credit.items()}
        return {str(k):dict(v) for k,v in credit.items()}


def features_bin(train):
    n,x = features(train)
    return n,int(10*x)


def run():
    # Only the data generator uses first-test shapes, to exclude overlap.
    with open('docs/relevance64/trials.jsonl') as f:
        old = json.loads(next(f))['policies']
    exclude = {a:{2:[(o,tuple(w),ids) for o,w,ids in p['2']]} for a,p in old.items()}
    policy = Policy()
    costs = policy.fit()
    credit = policy.calibrate(exclude,costs)
    print(json.dumps(dict(index=policy.index,credit=credit,costs=costs,
                          gates={str(k):v for k,v in policy.gates.items()})),flush=True)
    for kind in ('fresh','novel'):
        for seed in range(65301,65321):
            data = q.tasks.make(seed) if kind=='fresh' else q.novel(seed,exclude)[0]
            rows = []
            for i,(k,parts) in enumerate(data):
                order = list(ARMS)+['gate','primitive','learned']
                Random(seed+i).shuffle(order)
                arms = {}
                for a in order:
                    if a=='primitive':
                        row = q.trial(None,parts,a)
                    elif a=='learned':
                        prior = {int(n):[(o,tuple(w),ids) for o,w,ids in p]
                                 for n,p in old['primitive'].items()}
                        row = q.trial(None,parts,a,prior)
                    else:
                        row = q.trial(None,parts,a,planner=policy)
                    arms[a] = row
                assert k!='conflict' or not any(t['accepted'] for t in arms.values())
                rows.append(dict(task=k,arms=arms))
            print(json.dumps(dict(kind=kind,seed=seed,rows=rows,setup=0)),flush=True)


if __name__=='__main__':
    run()
