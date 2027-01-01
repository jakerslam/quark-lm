"""Alternate current and prior model in cold processes for the fixed corpus."""

import json, random, statistics, subprocess, sys
from pathlib import Path
from collections import defaultdict

if __name__ == "__main__":
    previous = str(Path(sys.argv[1]).resolve())
    runs = defaultdict(list)
    r = random.Random(117)
    with open("paired.jsonl", "w") as out:
        for i in range(5):
            for arm, flags in r.sample(
                [("before", ["--runtime", previous]), ("after", [])], 2
            ):
                row = json.loads(
                    subprocess.check_output([sys.executable, "legacy.py", *flags])
                )
                runs[arm].append(row)
                print(json.dumps([i, arm, row]), file=out)
    for arm, rows in sorted(runs.items()):
        print(
            arm,
            {
                k: statistics.median(x[k] for x in rows)
                for k in (
                    "cases",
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
        print("load ns", statistics.median(t for x in rows for t in x["load_ns"]))
