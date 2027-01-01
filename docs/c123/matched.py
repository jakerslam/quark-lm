"""Alternate fresh C122 and C123 processes on the archived workloads."""

import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import process_time_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "c122"


def worker(runtime):
    sys.path[:0] = [str(runtime), str(PREVIOUS)]
    from formulation import catalog, execute, formulate
    from model import load
    # Loading the selected modules first keeps the fixture's default runtime
    # path from replacing the model in this fresh process.
    from tournament import fixtures, value

    model = load()
    registry = catalog(model)
    corpus = list(fixtures())
    assert len(corpus) == 288
    start = process_time_ns()
    plans = [formulate(model, request, registry) for request, _ in corpus]
    ready = process_time_ns()
    results = [execute(model, plan) for plan in plans]
    end = process_time_ns()
    for result, (request, expected) in zip(results, corpus):
        assert value(result, request["objective"]) == expected
    checked = process_time_ns()
    tracemalloc.start()
    retained_plans = [formulate(model, request, registry) for request, _ in corpus]
    retained_results = [execute(model, plan) for plan in retained_plans]
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert len(retained_results) == 288
    print(json.dumps(dict(c122_formulation_ns=ready-start, c122_execution_ns=end-ready,
                          c122_verification_ns=checked-end, c122_query_retained=retained,
                          c122_query_peak=peak)))


def compare(baseline, repeats):
    versions = [("c122", baseline), ("c123", HERE.parent / "synthetic" / "cumulative")]
    samples = {label: [] for label, _ in versions}
    for trial in range(repeats):
        for label, directory in versions if trial % 2 else reversed(versions):
            command = [sys.executable, str(PREVIOUS / "matched.py"), "--worker", str(directory)]
            legacy = json.loads(subprocess.check_output(command))
            c122 = json.loads(subprocess.check_output(
                [sys.executable, __file__, "--worker", str(directory)]))
            samples[label].append(legacy | c122)
    (HERE / "matched.json").write_text(json.dumps(samples, indent=2) + "\n")
    for label, rows in samples.items():
        print(label, json.dumps({key: median(row[key] for row in rows) for key in rows[0]}))


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--baseline", type=Path)
    args.add_argument("--worker", type=Path)
    args.add_argument("--repeats", type=int, default=8)
    options = args.parse_args()
    if options.worker:
        worker(options.worker.resolve())
    else:
        compare(options.baseline.resolve(), options.repeats)
