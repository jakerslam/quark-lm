"""Replay both worktrees in alternating order. Write raw timings only on parity."""
import json
import os
import platform
import statistics
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
script = root / "concept/benchmarks/polish78.py"


def compare(baseline):
    runs = []
    digests = None
    for i in range(4):
        for cwd in ((root, baseline) if i % 2 else (baseline, root)):
            run = json.loads(subprocess.check_output(
                [sys.executable, str(script)], cwd=cwd,
                env=dict(os.environ, PYTHONPATH=".", PYTHONHASHSEED="0")))
            pairs = run.pop("pairs")
            if digests is None:
                digests = pairs
            if len(pairs) != 279 or pairs != digests:
                raise ValueError(f"Replay mismatch in {cwd}, round {i + 1}")
            runs.append(run)
    for revision in dict.fromkeys(r["revision"] for r in runs):
        rows = [r for r in runs if r["revision"] == revision]
        totals = [sum(map(sum, r["ms"].values())) for r in rows]
        print(revision, statistics.median(totals), "ms", file=sys.stderr)
    return dict(platform=platform.platform(), python=platform.python_version(),
                shared_digests=digests, runs=runs)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=1))
