from engine import *
import gzip, json, tracemalloc


def suite(seed):
    for d in (3, 4, 5, 6, 7):
        raw, tasks = fixture(seed, d=d)
        arms = ["bulk", "warm", "flat", "join", "cold", "delete", "fixed"]
        if d <= 5:
            arms += ["active", "enum", "sham", "unrelated"]
        random.Random(seed + d).shuffle(arms)
        for a in arms:
            yield [seed, d, a, run(raw, tasks, d, a)]


if __name__ == "__main__":
    name = sys.argv[1]
    seeds = [5] if name.startswith("dev") else json.load(open("seeds.json"))
    with gzip.open(name + ".gz", "xt") as out:
        for s in seeds:
            for row in suite(s):
                print(json.dumps(row), file=out, flush=True)
