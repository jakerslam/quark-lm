"""Compare two data directories after a complete replay, excluding measured durations."""

import sys, json
from pathlib import Path

other = Path(sys.argv[1])
fields = set(
    "source layout pack save decode nav life build retire identify rewrite verify setup learn query map selected select cpu allocate placement solve".split()
)


def normalized(x, name):
    if name in ("traces", "pilot-traces"):
        return x[:2] + [[z[:3] for z in x[2]]]
    if name in ("maps", "maps-shift"):
        return [x[0], [(z[0], z[3:]) for z in x[1]]]
    if name == "revision":
        return x[:4] + x[-1:]
    if name == "paths":
        return x
    return {
        k: v
        for k, v in x.items()
        if k not in fields or (k == "nav" and name in ("doors", "pilot"))
    }


for f in sorted(Path(".").glob("*.jsonl")):

    def parsed(file):
        return [
            normalized(json.loads(r), f.stem) for r in file.read_text().splitlines()
        ]

    left = parsed(f)
    right = parsed(other / f)
    assert left == right, f
    print(f, len(left), "matched")
