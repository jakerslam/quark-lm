from loop import *
import json, sys, hashlib, gzip

arms = "loop once fixed scan blind noise planner refine memo cold reverse repeat random weighted hidden contradict".split()
cases = dict(
    main={},
    small=dict(n=100000),
    dense8=dict(n=100000, w=128),
    dense=dict(n=100000, w=128, b=128),
    wide=dict(w=64),
    branch=dict(b=4),
    deep=dict(d=12),
    guard=dict(h=8),
    change=dict(m=16),
    rapid=dict(m=4),
    copies=dict(r=8),
    flat=dict(kind="flat", d=1),
    impossible=dict(kind="impossible"),
    random=dict(kind="random"),
    chain=dict(kind="chain", d=4),
)


def trial(seed):
    for name, kw in cases.items():
        data = world(seed, **kw)
        group = (
            arms
            if name in ("main", "change", "flat")
            else ["loop", "refine", "planner", "weighted", "cold", "blind"]
        )
        if name == "chain":
            group = ["loop", "delete1", "delete2", "delete3", "delete5", "cold"]
        group = group.copy()
        random.Random(seed).shuffle(group)
        for a in group:
            mode, drop = ("delete", int(a[-1])) if a.startswith("delete") else (a, -1)
            c, l = run(data, mode, seed, drop)
            yield [seed, name, a, c, l]


if __name__ == "__main__":
    dev = sys.argv[1] != "locked"
    with gzip.open(sys.argv[1] + ".gz", "xt") as f:
        for j in range(2 if dev else 32):
            seed = (
                j
                if dev
                else int(
                    hashlib.sha256(f"96-final-v2-{j}".encode()).hexdigest()[:8], 16
                )
            )
            for row in trial(seed):
                print(json.dumps(row), file=f)
