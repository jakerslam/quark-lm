"""Ephemeral search priorities from ordinary validation. Never cache a truth value."""
from collections import Counter, defaultdict, deque
from itertools import islice
from time import perf_counter_ns as now
import json

from . import relevance as q

ARMS = ('roles','within','online')


class Replay:
    def __init__(self):
        self.history = defaultdict(lambda: deque(maxlen=32))
        self.base = {}
        self.window = {}

    def record(self, n, op=None, word=None):
        # None consumes a history slot too, so failed queries age out stale priorities.
        self.history[n].append((op,q.variants(word)[0]) if op else None)

    def order(self,n,arm):
        if n not in self.base:
            self.base[n] = list(islice(q.stream(n,[],True),128))
            self.window[n] = {(op,q.canonical(w)) for op,w,_ in self.base[n]}
        if arm=='roles':
            return []
        counts = Counter(reversed(self.history[n]))
        priority = []
        for key,support in counts.most_common():
            if support<2:
                break
            if key is None:
                continue
            op,w = key
            for v in q.variants(w):
                if arm=='online' or (op,v) in self.window[n]:
                    priority.append((op,v))
                    if len(priority)==10:
                        return priority
        return priority

    def __call__(self,train,arm,log):
        n = len(train[0][1])
        priority = self.order(n,arm)
        log['early'] = len(priority)
        used = set(priority)
        log['extra'] = len(used-self.window[n])
        for op,w in priority:
            yield op,w,()
        for op,w,ids in self.base[n]:
            if not used or (op,q.canonical(w)) not in used:
                yield op,w,ids


def measure(suites):
    records = []
    for rep in range(3):
        engines = {arm:Replay() for arm in ARMS}
        for i,(kind,seed,rows) in enumerate(suites):
            answers = []
            for j,(key,data) in enumerate(rows):
                arms = {}
                offset = (i+j+rep)%3
                for arm in ARMS[offset:]+ARMS[:offset]:
                    engine = engines[arm]
                    start = now()
                    result = q.trial(None,data,arm,planner=engine)
                    if arm!='roles':
                        n = len(data[0][0][1])
                        if result['accepted']:
                            engine.record(n,result['op'],result['word'])
                        else:
                            engine.record(n)
                    result['ns'] = now()-start
                    if key=='conflict':
                        assert not result['accepted']
                    arms[arm] = result
                answers.append(dict(task=key,arms=arms))
            if not rep:
                records.append(dict(kind=kind,seed=seed,rows=answers))
            else:
                for old,new in zip(records[i]['rows'],answers):
                    for a,t in new['arms'].items():
                        original = old['arms'][a]
                        elapsed = t.pop('ns')
                        assert all(original[k]==v for k,v in t.items())
                        original.setdefault('repeat',[]).append(elapsed)
    return records


if __name__=='__main__':
    with open('docs/relevance64/trials.jsonl') as f:
        old = json.loads(next(f))['policies']
    exclude = {a:{2:[(o,tuple(w),ids) for o,w,ids in values['2']]} for a,values in old.items()}
    seeds = range(65401,65421)
    fresh = [('fresh',s,q.tasks.make(s)) for s in seeds]
    novel = [('novel',s,q.novel(s,exclude)[0]) for s in seeds]
    mixed = [x for i in range(0,20,5) for data in (fresh,novel) for x in data[i:i+5]]
    for regime,series in [('fresh',fresh),('novel',novel),('mixed',mixed)]:
        print(json.dumps(dict(regime=regime,trials=measure(series))),flush=True)
