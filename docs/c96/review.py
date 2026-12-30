from trial import *


def check(rows):
    for seed, name, a, c, logs in rows:
        lib, eps, kind = world(seed, **cases[name])
        assert len(logs) == 96 and c["bytes"] < 8388608
        for (x, steps), (solved, trace) in zip(eps, logs):
            assert len(trace) <= len(steps) + 4
            j = 0
            for k, i, ok in trace:
                key, goal = steps[j]
                assert k == key[0] and lib[i][0] != None and ok == (lib[i][0] == goal)
                if kind == "mixed":
                    assert k == x & 15
                if ok:
                    x = (x + x + x + 3 + 3 * goal) % 65521
                    j += 1
            assert solved == (j == len(steps))
            if kind == "impossible":
                assert not solved
        assert c["solved"] == sum(v for v, t in logs)
        assert c["attempts"] == sum(len(t) for v, t in logs)
        assert c["units"] == sum(lib[i][1] for v, t in logs for k, i, o in t)


if __name__ == "__main__":
    check(map(json.loads, gzip.open(sys.argv[1] + ".gz")))
