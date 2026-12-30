from lab import *

arms = "pressure parts similar reset index sparse context uniform soft stochastic beam cse frequency library randomspan goal flush drop raw irrelevant decoy".split()
cases = {
    "base": {},
    "novel": dict(kind="novel"),
    "n512": dict(n=512),
    "short": dict(horizon=12),
    "change": dict(kind="shift"),
    "noise": dict(kind="random", horizon=48),
    "copies": dict(kind="copies"),
    "deep": dict(length=16),
    "cap": {},
    "large": dict(n=100000, length=16, horizon=8),
}


def batch(seed):
    for name, kw in cases.items():
        bank, stream, fields = world(seed, **kw)
        group = (
            arms.copy()
            if name == "base"
            else ["pressure", "parts", "library", "index"]
            if name == "novel"
            else ["pressure", "index", "library", "sparse"]
        )
        random.Random(seed).shuffle(group)
        for arm in group:
            limit = {"large": 128, "cap": 10}.get(name)
            yield seed, name, arm, *solve(bank, stream, arm, seed, limit)


if __name__ == "__main__":
    with gzip.open(sys.argv[1] + ".gz", "xt") as f:
        for s in (
            [7, 11] if sys.argv[1].startswith("dev") else json.load(open("seeds.json"))
        ):
            for row in batch(s):
                print(json.dumps(row), file=f)
