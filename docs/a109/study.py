"""Exploratory finite reachability, recursive relation construction and selection."""

import gzip
import json, random, time, statistics
from collections import defaultdict, Counter

clock = time.process_time_ns


def compose(left, right):
    out = []
    for row in left:
        dest = 0
        while row:
            bit = row & -row
            dest |= right[bit.bit_length() - 1]
            row -= bit
        out.append(dest)
    return tuple(out)


def forward(base, x, n):
    row = 1 << x
    for _ in range(n):
        result = 0
        while row:
            bit = row & -row
            result |= base[bit.bit_length() - 1]
            row -= bit
        row = result
    return row


def reference(graph, x, n):
    active = {x}
    for _ in range(n):
        active = {y for z in active for y in graph[z]}
    return sum(1 << y for y in active)


def trial(seed, size, noise):
    rng = random.Random(seed)
    n = 48
    graph = [rng.sample(range(n), 3) for _ in range(n)]
    base = tuple(sum(1 << y for y in r) for r in graph)
    # Same requested consequence and valid relations on other fixture revisions.
    start = clock()
    records = [
        (rng.randrange(1, 1 + 64), 2 ** rng.randrange(1, 5), i) for i in range(size)
    ]
    index = defaultdict(list)
    for revision, depth, i in records:
        index[revision, depth].append(i)
    elapsed = clock() - start
    all_answers = {
        (d, x): reference(graph, x, d) for d in (2, 4, 8, 16) for x in range(n)
    }
    rows = []
    retained = base
    powered = base
    for depth in (2, 4, 8, 16):
        xs = rng.sample(range(n), n)
        training, held = xs[:8], xs[8:]
        start = clock()
        observations = [forward(base, x, depth) for x in training]
        # Discover by testing compositions against observations in a fixed grammar.
        candidates = [(base, retained), (retained, base), (retained, retained)]
        found = None
        attempts = 0
        for a, b in candidates:
            attempts += 1
            proposal = compose(a, b)
            if all(proposal[x] == r for x, r in zip(training, observations)):
                # Known typed lengths also have to match this requested relation.
                if depth == 2 or (a is retained and b is retained):
                    found = proposal
                    break
        assert found is not None
        # Construction is sound by composition. Check every row independently.
        assert found == tuple(all_answers[depth, x] for x in range(n))
        acq = clock() - start
        retained = found
        timer = clock()
        powered = compose(powered, powered)
        power_setup = clock() - timer
        # Candidate reuse is safe only with exact scope and an applicability test.
        # Same-scope decoys have disjoint source partitions or offer other outputs.
        pool = [(i % 8, 0) for i in range(noise)] + [(-1, 1)]
        rng.shuffle(pool)
        scoping = clock()
        by_source = defaultdict(list)
        for bucket, good in pool:
            by_source[bucket].append(good)
        scoped = {k: tuple(g for b, g in pool if b in (k, -1)) for k in range(8)}
        maintenance = clock() - scoping
        order = ["indexed", "conductivity", "primitive", "memo", "powers"] + (
            ["scan"] if size == 100 else []
        )
        rng.shuffle(order)
        for mode in order:
            visits = 0
            prefix = []
            t0 = clock()
            memo = {}
            feedback = {}
            for x in held * 8:
                if mode == "powers":
                    out = powered[x]
                elif mode == "primitive":
                    out = forward(base, x, depth)
                elif mode == "memo":
                    if x not in memo:
                        memo[x] = forward(base, x, depth)
                    out = memo[x]
                else:
                    # Feedback from verified outcomes only. Prefer the last
                    # successful record within the same full activation key.
                    source = x % 8
                    if mode == "scan":
                        visits += len(records)
                        assert not any(r == 0 and h == depth for r, h, i in records)
                    else:
                        visits += 1
                        assert not index.get((0, depth))
                    if mode == "conductivity" and source in feedback:
                        visits += 1
                    else:
                        candidates = pool if mode == "scan" else scoped[source]
                        for candidate in candidates:
                            visits += 1
                            if candidate:
                                feedback[source] = True
                                break
                    out = retained[x]
                assert out == all_answers[depth, x]
                prefix.append(clock() - t0)
            rows.append(
                [depth, mode, visits, prefix, acq, maintenance, attempts, power_setup]
            )
    return [seed, size, noise, elapsed, rows]


if __name__ == "__main__":
    with gzip.open("results.jsonl.gz", "wt") as out:
        for s in range(10900, 10908):
            for size in (100, 10000, 100000):
                for collisions in (0, 64, 1024):
                    print(json.dumps(trial(s, size, collisions)), file=out)
