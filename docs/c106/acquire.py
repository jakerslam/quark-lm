"""Positive control for verified conventional macro learning on small transformations."""

import itertools, json, random, time

clock = time.process_time_ns
N = 11
CAP = 30_000
OPS = [
    tuple((x + 1) % N for x in range(N)),
    tuple((2 * x) % N for x in range(N)),
    tuple(1 if x == 0 else 0 if x == 1 else x for x in range(N)),
]


def invoke(word, x, ops):
    for i in word:
        x = ops[i][x]
    return x


def discover(target, ops, max_depth, memo):
    count = 0
    for length in range(1, max_depth + 1):
        for word in itertools.product(range(len(ops)), repeat=length):
            if count == CAP:
                return None, count
            count += 1
            if memo is None:
                actual = tuple(invoke(word, x, ops) for x in range(N))
            else:
                if word in memo:
                    if memo[word] == target:
                        return word, count
                    continue
                prefix = word[:-1]
                base = memo.get(prefix, tuple(range(N)))
                actual = tuple(ops[word[-1]][v] for v in base)
                memo[word] = actual
            if actual == target:
                return word, count
    return None, count


def run(seed, mode):
    rng = random.Random(seed)
    ops = OPS.copy()
    memo = {} if mode == "memo" else None
    target = tuple(range(N))
    for generation in range(1, 5):
        picks = (
            (rng.randrange(3), rng.randrange(3))
            if generation == 1
            else (rng.randrange(3),)
        )
        next_table = tuple(invoke(picks, v, OPS) for v in target)
        target = next_table
        start = clock()
        word, attempts = discover(target, ops, generation + 1, memo)
        discovery = clock() - start
        assert word is not None
        start = clock()
        behavior = tuple(invoke(word, x, ops) for x in range(N))
        assert behavior == target
        if mode in ("macro", "composition"):
            ops.append(behavior)
        admission = clock() - start
        # Replay under opaque relabelings. Observed tables are transported, not relearned.
        transfer = []
        for _ in range(24):
            ids = rng.sample(range(N), N)
            inv = {v: k for k, v in enumerate(ids)}
            arguments = ids.copy()
            rng.shuffle(arguments)
            start = clock()
            answers = [
                ids[behavior[inv[x]]]
                if mode in ("macro", "composition")
                else ids[invoke(word, inv[x], OPS)]
                for x in arguments
            ]
            transfer.append(clock() - start)
            assert answers == [ids[target[inv[x]]] for x in arguments]
        yield [
            seed,
            mode,
            generation,
            list(word),
            attempts,
            discovery,
            admission,
            transfer,
            len(ops),
        ]


if __name__ == "__main__":
    with open("acquire.jsonl", "w") as f:
        for seed in range(106100, 106110):
            for mode in ("primitive", "memo", "macro", "composition"):
                for row in run(seed, mode):
                    print(json.dumps(row), file=f)
