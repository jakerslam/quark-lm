"""Exploratory fairness check. Exploit all available extensions of short representatives."""

from acquire import (
    LONG,
    SHORT,
    Counter,
    Random,
    ask,
    generate,
    jobs,
    json,
    now,
    robot,
    suite,
    verify_contexts,
    words,
)


def reps(y, shrink):
    if not shrink:
        return SHORT
    access = {}
    for u in SHORT:
        access.setdefault(tuple(y[u + w] - y[u] for w in SHORT), u)
    return list(access.values())


def fit(y, z, shrink):
    p, q = reps(y, shrink), reps(z, shrink)
    limit = 7 - max(map(len, p + q))

    def rows(y, p):
        return {tuple(y[u + w] - y[u] for w in words_for_all) for u in p}

    words_for_all = words(limit)
    a, b = rows(y, p), rows(z, q)
    return sorted({tuple(x + y for x, y in zip(u, v)) for u in a for v in b}), limit


def diagnostic():
    for seed in range(8801, 8806):
        c1 = generate(seed, 0)[0]
        c2 = generate(seed, 1)[0]
        t1, t2 = str.maketrans(c1), str.maketrans(c2)
        train = words(7)
        start = now()
        y = {w: robot(w.translate(t1)) for w in train}
        z = {w: jobs(w.translate(t2)) for w in train}
        evidence = now() - start
        classes = verify_contexts(c1, c2)
        contexts = [(u, v) for u in ("", "1", "11", "2") for v in ("", "0", "1", "2")]
        Random(seed + 22).shuffle(contexts)
        for shrink in (False, True):
            start = now()
            rows, limit = fit(y, z, shrink)
            policy = suite(rows)
            setup = now() - start
            assert {r[: len(SHORT)] for r in rows} == classes and len(rows) == len(
                classes
            )
            tests = []
            for i, (u, v) in enumerate(contexts):

                def reply(w, u=u, v=v, t1=t1, t2=t2):
                    return (
                        robot(u + w.translate(t1))
                        - robot(u)
                        + jobs(v + w.translate(t2))
                        - jobs(v)
                    )

                start = now()
                seq, sizes, ids = ask(rows, reply, policy)
                cost = now() - start
                assert tuple(reply(w) for w in SHORT) in ids
                tests.append(
                    {
                        "i": i,
                        "questions": [LONG[j] for j in seq],
                        "sizes": sizes,
                        "cpu": cost,
                    }
                )
            total = evidence + setup + sum(t["cpu"] for t in tests)
            # Lower bound. Every non-singleton response must be probed again.
            singles = max(
                sum(c == 1 for c in Counter(col).values()) for col in zip(*rows)
            )
            print(
                json.dumps(
                    {
                        "seed": seed,
                        "limit": limit,
                        "shrink": shrink,
                        "setup": setup,
                        "evidence": evidence,
                        "total": total,
                        "lower_bound": 2 - singles / len(rows),
                        "tests": tests,
                    }
                )
            )


if __name__ == "__main__":
    diagnostic()
