"""Learn and test sufficient conditions for eliminating path families."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product, islice
import json
from random import Random
from time import perf_counter_ns as now
from unittest.mock import patch

from . import relevance as q
from ..astra62.autonomy import draw, join


def features(edges):
    sources = {x for x, _ in edges}
    targets = {y for _, y in edges}
    return {
        "empty": not edges,
        "diagonal": all(x == y for x, y in edges),
        "functional": len(sources) == len(edges),
        "one_source": len(sources) <= 1,
        "one_target": len(targets) <= 1,
        "rectangle": len(sources) * len(targets) == len(edges),
        "symmetric": all((y, x) in edges for x, y in edges),
        "disjoint": sources.isdisjoint(targets),
    }


def transitions():
    pairs = list(product(range(2), repeat=2))
    graphs = [{p for i, p in enumerate(pairs) if mask >> i & 1} for mask in range(16)]
    yield from product(graphs, repeat=2)
    rng = Random(65500)
    for n in range(3, 7):
        for _ in range(250):
            yield tuple(draw(rng, n, rng.random())[1] for _ in range(2))


def learn():
    support, unstable = Counter(), Counter()
    rejects = {"COMP": Counter(), "CONV": Counter()}
    for a, b in transitions():
        left, right = features(join(b, a)), features(join(a, b))
        for key, holds in features(a).items():
            if holds:
                support[key] += 1
                if not (left[key] and right[key]):
                    unstable[key] += 1
                if not join(a, a) <= a:
                    rejects["COMP"][key] += 1
                if any((y, x) not in a for x, y in a):
                    rejects["CONV"][key] += 1
    rules = {op: max((k for k in support if not unstable[k] and not bad[k]),
                     key=support.get) for op, bad in rejects.items()}
    return dict(rules=rules, support=support, unstable=unstable, rejects=rejects)


@lru_cache(None)
def index(n):
    paths = list(islice(q.stream(n, [], n == 2), 512))
    masks = defaultdict(int)
    for i, (op, word, _) in enumerate(paths):
        for j in range(len(word)):
            for size in (1, 2):
                factor = q.canonical(word[j:j + size])
                masks[factor, op] |= 1 << i
    return paths, sorted({f for f, _ in masks}), masks


ARMS = ("primitive", "probe", "empty", "fixed", "learned")


class Screen:
    def __init__(self, rules):
        # Only deploy implications proven for arbitrary extensions (see report).
        if rules != {"COMP": "rectangle", "CONV": "empty"}:
            raise ValueError("unreviewed rules")
        self.rules = rules

    def __call__(self, train, names, caches, arm, hit):
        paths, factors, masks = index(len(names))
        blocked = 0
        if arm != "primitive":
            for f in factors:
                expr = q.term(f, names)
                for (nodes, env, label), cache in zip(train, caches):
                    if label:
                        continue
                    edges = q.r._eval_rel(expr, env, nodes, cache, None)
                    flags = features(edges)
                    for op, key in self.rules.items():
                        if flags["empty" if arm == "empty" else key]:
                            blocked |= masks[f, op]
                    if not edges:
                        break
        if arm == "probe":
            blocked = 0
        hit.update(built=0, skipped=0)
        for i, item in enumerate(paths):
            if arm == "fixed" and i == 128:
                break
            if blocked >> i & 1:
                hit["skipped"] += 1
                self.excluded.append(item)
                continue
            hit["built"] += 1
            yield item


def examples():
    with open("docs/relevance64/trials.jsonl") as f:
        old = json.loads(next(f))["policies"]
    seen = {q.variants(w)[0] for w in q.tasks.WORDS}
    seen.update(q.variants(tuple(w))[0] for p in old.values() for _, w, _ in p["2"])
    for seed in range(65501, 65507):
        rng = Random(seed + 90000)
        words = []
        while len(words) < 14:
            w = tuple(rng.choices((-2, -1, 1, 2), k=rng.randrange(3, 6)))
            if len(set(map(abs, w))) < 2 or w == q.flip(w) or q.variants(w)[0] in seen:
                continue
            words.append(w)
            seen.add(q.variants(w)[0])
        with patch.object(q.tasks, "WORDS", words):
            data = q.tasks.make(seed + 90000)
        for key, parts in data:
            word = None if key == "conflict" else words[key]
            yield seed, word, parts
            extra = []
            name = f"u{rng.getrandbits(44)}"
            for group in parts:
                memo = {}
                rows = []
                for nodes, env, label in group:
                    assert name not in env
                    noise = memo.setdefault(id(env), draw(rng, len(nodes), 0.2)[1])
                    rows.append((nodes, {**env, name: noise}, label))
                extra.append(rows)
            yield seed, word, extra


def verify(train, excluded):
    # Independent left-fold check, outside timing. No labels from validation or audit.
    names = sorted(train[0][1])
    def fails(word, op, env):
        path = None
        for j in word:
            edges = env[names[abs(j)-1]]
            if j < 0:
                edges = {(y, x) for x, y in edges}
            path = edges if path is None else join(path, edges)
        if op == "COMP":
            return join(path, path) <= path
        return all((y, x) in path for x, y in path)
    for op, word, _ in excluded:
        assert any(not label and fails(word, op, env) for _, env, label in train)


def run(extended=False):
    arms_to_run = ("primitive", "empty", "learned") if extended else ARMS
    start = now()
    learned = learn()
    screen = Screen(learned["rules"])
    learned["fit_ns"] = now() - start
    start = now()
    index(2)
    index(3)
    learned["index_ns"] = now() - start
    print(json.dumps(learned), flush=True)
    for i, (seed, word, parts) in enumerate(examples()):
        arms = {}
        checks = set()
        for rep in range(3):
            offset = (i + rep) % len(arms_to_run)
            for arm in arms_to_run[offset:] + arms_to_run[:offset]:
                screen.excluded = []
                start = now()
                train = sorted(parts[0], key=lambda x: (x[2], sum(map(len, x[1].values()))))
                result = q.trial(None, [train, *parts[1:]], arm, screen=screen,
                                 construction_limit=512 if extended else 128)
                ns = now() - start
                result.pop("ns")
                if not word:
                    assert not result["accepted"]
                if rep == 0:
                    checks.update(screen.excluded)
                    arms[arm] = dict(result=result, times=[])
                assert result == arms[arm]["result"]
                arms[arm]["times"].append(ns)
        verify(train, checks)
        print(json.dumps(dict(seed=seed, word=word, roles=len(train[0][1]),
                              checked=len(checks), arms=arms)), flush=True)


if __name__ == "__main__":
    import sys
    run(extended="--extended" in sys.argv)
