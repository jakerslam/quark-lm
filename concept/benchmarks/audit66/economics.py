"""Paired timings with equal decisions and shared primitive optimizations."""
from itertools import product
import json
from random import Random
from statistics import median
from time import perf_counter_ns
from .. import autoresearch_cycle66 as c


def batch(n, case, seed):
    rng = Random(seed)
    words = []
    for length in (4, 5, 6):
        pool = [w for w in product((-2, -1, 1, 2), repeat=length)
                if w < tuple(-x for x in reversed(w)) and len(set(map(abs, w))) == 2]
        words.extend(rng.sample(pool, 8))
    graphs = []
    for i in range(12):
        env = {j: c._draw(rng, n, (1/n if case == "sparse" else .25))[1] for j in (1, 2)}
        if case == "planted" and i % 2 == 0:
            xs, ys = [[x for x in range(n) if rng.random() < .5] for _ in range(2)]
            env[1] = set(product(xs, ys)) if i % 4 == 0 else set()
        graphs.append(env)
    labels = [False] * 12
    if case == "mixed":
        target = words[-1]
        labels = [oracle(target, g) for g in graphs]
    return words, graphs, labels


def oracle(word, env):
    cur = None
    for step in word:
        e = env[abs(step)] if step > 0 else c._conv(env[-step])
        cur = e if cur is None else c._join(cur, e)
    return c._join(cur, cur) <= cur


def evaluate(words, graphs, labels, mode):
    # Same prefix reuse, inverse cache, empty short circuit and row-subset test.
    memo = [{(k,): v for k, v in g.items()} for g in graphs]
    certificates = {}
    joins = skips = 0
    def rows(edges):
        by = {}
        for x, y in edges:
            by.setdefault(x, set()).add(y)
        return by

    def path(w, cache):
        nonlocal joins
        if w not in cache:
            if len(w) == 1:
                cache[w] = c._conv(cache[-w[0],])
            else:
                left = path(w[:-1], cache)
                if left:
                    joins += 1
                    cache[w] = c._join(left, path(w[-1:], cache))
                else:
                    cache[w] = left
        return cache[w]

    answers = []
    for w in words:
        for i, (cache, label) in enumerate(zip(memo, labels)):
            blocked = False
            if mode != "primitive" and not label:
                for step in (w[:1] if mode == "first" else w):
                    key = (i, abs(step))
                    if key not in certificates:
                        edges = graphs[i][abs(step)]
                        certificates[key] = (not edges or
                            len({x for x, _ in edges}) * len({y for _, y in edges}) == len(edges))
                    if certificates[key]:
                        blocked = True
                        break
            if blocked:
                skips += 1
                break
            edges = path(w, cache)
            by = rows(edges)
            if all(by[y] <= by[x] for x, y in edges if y in by) != label:
                break
        else:
            answers.append(w)
    return answers, joins, skips


def run():
    arms = ["primitive", "first", "any"]
    for n, case in product((5, 20, 60), ("planted", "sparse", "random", "mixed")):
        samples = [batch(n, case, 66700 + n*10 + j) for j in range(5)]
        expected = [[w for w in words if all(oracle(w, g) == y for g, y in zip(gs, labels))]
                    for words, gs, labels in samples]
        times = {a: [] for a in arms}
        for rep in range(6):
            for arm in arms[rep%3:] + arms[:rep%3]:
                start = perf_counter_ns()
                output = [evaluate(*sample, arm) for sample in samples]
                times[arm].append((perf_counter_ns()-start)/1e6)
                assert [item[0] for item in output] == expected
        print(json.dumps(dict(n=n, case=case, times=times, survivors=sum(map(len, expected)),
                              median={a: median(v) for a, v in times.items()})), flush=True)


if __name__ == "__main__":
    run()
