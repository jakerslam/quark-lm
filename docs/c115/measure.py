"""Measure unchanged Cycle 114 input corpus through a selectable runtime."""

import argparse, gc, json, statistics, sys, time, tracemalloc
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runtime", type=Path, default=DOCS / "synthetic" / "cumulative")
    p.add_argument("--compact", action="store_true")
    a = p.parse_args()
    sys.path.insert(0, str(a.runtime.resolve()))
    from model import load

    records = [
        (row[2], row[4])
        for line in (DOCS / "c114" / "cases.jsonl").read_text().splitlines()
        if (row := json.loads(line))[1]
    ]
    records.extend(
        (row[1], row[2])
        for line in (DOCS / "c114" / "hoist.jsonl").read_text().splitlines()
        if (row := json.loads(line))
    )
    cpu = time.process_time_ns
    wall = time.perf_counter_ns
    startup = []
    for _ in range(20):
        t = cpu()
        m = load()
        startup.append(cpu() - t)
    gc.collect()
    tracemalloc.start()
    base = load()
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    options = {"trace": False} if a.compact else {}

    def run():
        return [m.solve(task, **options) for task, _ in records]

    trial = []
    for _ in range(15):
        tc, tw = cpu(), wall()
        got = run()
        trial.append([cpu() - tc, wall() - tw])
        for got_row, (_, expected) in zip(got, records):
            if a.compact:
                expected = {**expected, "trace": []}
            assert json.loads(json.dumps(got_row)) == expected
    gc.collect()
    tracemalloc.start()
    outcome = run()
    request, request_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(
        json.dumps(
            dict(
                records=len(base.records),
                cases=len(records),
                compact=a.compact,
                load_cpu_ns=startup,
                model_retained=retained,
                model_peak=peak,
                request_retained=request,
                request_peak=request_peak,
                trial_ns=trial,
                cpu_median_ns=statistics.median(t[0] for t in trial),
                wall_median_ns=statistics.median(t[1] for t in trial),
                knowledge_bytes=sum(
                    p.stat().st_size for p in (a.runtime / "packs").glob("*.json")
                ),
                runtime_bytes=sum(
                    (a.runtime / p).stat().st_size
                    for p in ["model.py", "kernel.py", "resource_route.py"]
                    if (a.runtime / p).exists()
                ),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
