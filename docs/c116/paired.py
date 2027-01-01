"""Alternate baseline and final runtime in separately started processes."""

import json, random, statistics, subprocess, sys
from pathlib import Path
from collections import defaultdict

if __name__ == "__main__":
    before = str(Path(sys.argv[1]).resolve())
    rng = random.Random(116)
    runs = defaultdict(list)
    with open("paired.jsonl", "w") as out:
        for i in range(5):
            for name, args in rng.sample(
                [("before", ["--runtime", before]), ("after", [])], 2
            ):
                r = json.loads(
                    subprocess.check_output([sys.executable, "legacy.py", *args])
                )
                runs[name].append(r)
                print(json.dumps([i, name, r]), file=out)
    for name, values in sorted(runs.items()):
        print(
            name,
            {
                k: statistics.median(r[k] for r in values)
                for k in (
                    "records",
                    "pack_bytes",
                    "runtime_bytes",
                    "cpu_ns",
                    "wall_ns",
                    "resident",
                    "model_peak",
                    "peak",
                )
            },
        )
        print("load ns", statistics.median(v for r in values for v in r["load_ns"]))
