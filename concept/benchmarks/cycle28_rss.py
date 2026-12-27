"""Measure peak process RSS in independent cold search workers."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

from concept.benchmarks.cycle28_families import observations
from concept.benchmarks.cycle28_search import evaluate_mode, stress_library
from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.selective_synth import build_descriptor_index
from concept.tokens.abstraction import FamilyIndex


def worker(size, mode):
    start = time.perf_counter()
    path = Path(__file__).resolve().parents[2] / "docs" / "concept_cycle28_library.json"
    index = FamilyIndex.load(path)
    lib = stress_library(index, size)
    behavior = BehaviorIndex(lib) if mode in ("D_lazy", "E_hierarchical") else None
    old = build_descriptor_index(lib)[0] if mode == "C_cycle27" else {}
    if not size:
        index = FamilyIndex(lib)
    demos = observations(lambda x: x + 17, (2, 5, 8, 11))
    held = observations(lambda x: x + 17, (Fraction(1, 2), -3, 19))
    result = evaluate_mode(mode, lib, behavior, old, index, demos, held)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Darwin reports bytes and Linux reports KiB.
    if sys.platform != "darwin":
        rss *= 1024
    return {"correct": result["correct"], "peak_rss_bytes": rss,
            "cold_seconds": time.perf_counter() - start}


def run():
    rows = []
    for size in (100, 1000):
        for mode in ("A_foundational", "B_flat", "C_cycle27", "D_lazy", "E_hierarchical"):
            trials = []
            for _ in range(3):
                out = subprocess.run([sys.executable, "-m", "concept.benchmarks.cycle28_rss", "--worker",
                                      str(size), mode], check=True, capture_output=True, text=True)
                trials.append(json.loads(out.stdout))
            rows.append({"size": size, "mode": mode, "trials": trials,
                         "median_peak_rss_bytes": statistics.median(t["peak_rss_bytes"] for t in trials),
                         "median_cold_seconds": statistics.median(t["cold_seconds"] for t in trials)})
    return {"rows": rows, "method": "Independent processes, including interpreter, library loading, index construction and one offset query. Cold seconds exclude interpreter startup. Three trials per condition."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(int(args.worker[0]), args.worker[1])))
    else:
        print(json.dumps(run(), indent=2))
