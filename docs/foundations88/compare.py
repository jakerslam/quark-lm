"""Check every generated datum except hardware-dependent timings."""

import json
import sys
from pathlib import Path

TIMES = {
    "collect",
    "build",
    "restore",
    "execute",
    "total",
    "ns",
    "cpu",
    "setup",
    "evidence",
}


def stable(x):
    if isinstance(x, dict):
        return {k: stable(v) for k, v in x.items() if k not in TIMES}
    if isinstance(x, list):
        return list(map(stable, x))
    return x


for filename in ("raw.jsonl", "audit.jsonl", "questions.jsonl", "frontier.jsonl"):
    a, b = [
        list(map(json.loads, (Path(folder) / filename).read_text().splitlines()))
        for folder in sys.argv[1:]
    ]
    assert len(a) == len(b)
    for i, (x, y) in enumerate(zip(a, b)):
        assert stable(x) == stable(y), (filename, i)
    print(filename, len(a), "matching records")
