"""Post-lock only. Forward abstract interpretation over pairs, no syntax bits."""

from trial import *


def components(maps):
    D = len(maps[0])
    assert all(sorted(p) == list(range(D)) for p in maps)
    labels = {}
    for pair in it.permutations(range(D), 2):
        if pair in labels:
            continue
        todo = [pair]
        labels[pair] = pair
        while todo:
            x, y = todo.pop()
            for f in maps:
                v = f[x], f[y]
                if v not in labels:
                    labels[v] = pair
                    todo.append(v)
                else:
                    assert labels[v] == pair
    return labels


def trial(seed, kind):
    r = random.Random(seed)
    d = 32
    if kind == "original":
        m = fixture(seed)[0]
        d = 16
    else:
        shuffle = r.sample(range(d), d)
        m = []
        for i in range(10):
            if kind == "random" or (kind == "break" and i == 9):
                p = r.sample(range(d), d)
            else:
                p = [0] * d
                for j, k in enumerate(r.sample(range(d // 2), d // 2)):
                    flip = r.randrange(2)
                    for b in [0, 1]:
                        p[shuffle[2 * j + b]] = shuffle[2 * k + (b ^ flip)]
            m.append(bytes(p))
    t = clock()
    labels = components(m)
    counts = Counter(labels.values())
    x, y = min(labels, key=lambda pair: counts[labels[pair]])
    prep = clock() - t
    hits = pos = 0
    t = clock()
    for j in range(64):
        if j % 2:
            f = r.sample(range(d), d)
        else:
            word = r.choices(range(10), k=25)
            f = [execute(word, m, i) for i in range(d)]
        reject = labels[f[x], f[y]] != labels[x, y]
        if j % 2:
            hits += reject
        else:
            assert not reject
            pos += 1
    return len(counts), counts[labels[x, y]], hits, pos, prep, len(pickle.dumps(labels))


if __name__ == "__main__":
    import statistics as st

    for kind in ("original", "paired", "break", "random"):
        print(
            kind,
            *map(
                st.mean, zip(*(trial(s, kind) for s in json.load(open("seeds.json"))))
            ),
        )
