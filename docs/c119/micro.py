"""Same interval algorithm, changing only arithmetic resolution."""

import random, time, json, statistics
from bench import load, generate
from intervals import Arithmetic, Composed, specialize, first_event
from controls import earliest

clock = time.process_time_ns


class FloorQuotient:
    def __init__(self, n, d):
        self.n = n
        self.d = d

    def __floor__(self):
        return self.n // self.d

    def __ceil__(self):
        return -((-self.n) // self.d)


class Integer:
    def subtract(self, a, b):
        return a - b

    def ratio(self, a, b):
        return FloorQuotient(a, b)


def main():
    lib = load()
    rows = [
        generate(seed, f)
        for seed in range(119200, 119264)
        for f in ("transport", "scheduling", "access")
    ]
    corpus = [
        (p, p["initial"], t, optional)
        for p in rows
        for t in (0, 1, 3, 5)
        for optional in (True, False)
    ]
    expected = [earliest(*q) for q in corpus]

    def compiled():
        start = clock()
        dependency = lib.export(["math.difference", "math.ratio"])
        after = clock()
        executable = specialize(type(lib)(dependency))
        return executable, [after - start, clock() - after]

    spec, compile_cost = compiled()
    arms = {
        "direct": Arithmetic(),
        "composed": Composed(lib),
        "specialized": spec,
        "integer": Integer(),
        "conventional": None,
    }
    results = {}
    order = list(arms)
    random.Random(119).shuffle(order)
    for name in order:
        nums = []
        for _ in range(5):
            start = clock()
            actual = [
                first_event(*q, arms[name]) if name != "conventional" else earliest(*q)
                for q in corpus
            ]
            nums.append(clock() - start)
            assert actual == expected
        results[name] = nums
    print(
        json.dumps(
            dict(
                probes=len(corpus),
                specialization_ns=compile_cost,
                timings_ns=results,
                interpreted_dispatches=arms["composed"].calls,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
