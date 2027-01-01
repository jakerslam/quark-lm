"""Replay the Cycle 115 primary corpus through a selectable runtime."""

import argparse, json, statistics, sys, time, tracemalloc
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]


def corpus():
    for line in (DOCS / "c114" / "cases.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row[1]:
            yield row[2], row[4]
    for line in (DOCS / "c114" / "hoist.jsonl").read_text().splitlines():
        _, p, r = json.loads(line)
        yield p, r
    for filename in ("route-results.jsonl", "scheduling.jsonl"):
        for line in (DOCS / "c115" / filename).read_text().splitlines():
            row = json.loads(line)
            answer = row[2]
            yield (
                row[1],
                answer if isinstance(answer, dict) else {"values": {"route": answer}},
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runtime", type=Path, default=DOCS / "synthetic" / "cumulative")
    a = p.parse_args()
    sys.path.insert(0, str(a.runtime.resolve()))
    from model import load

    samples = list(corpus())
    assert len(samples) == 344
    t = time.process_time_ns
    w = time.perf_counter_ns
    starts = []
    for _ in range(15):
        tick = t()
        lib = load()
        starts.append(t() - tick)

    def batch():
        return [lib.solve(task) for task, _ in samples]

    records = []
    for _ in range(10):
        tc, tw = t(), w()
        answers = batch()
        records.append((t() - tc, w() - tw))
        for answer, (_, expected) in zip(answers, samples):
            answer = json.loads(json.dumps(answer))
            assert all(answer[k] == v for k, v in expected.items())
    tracemalloc.start()
    model = load()
    resident, model_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    tracemalloc.start()
    answers = batch()
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(
        json.dumps(
            dict(
                records=len(model.records),
                cases=len(samples),
                pack_bytes=sum(
                    f.stat().st_size for f in (a.runtime / "packs").glob("*.json")
                ),
                runtime_bytes=sum(
                    f.stat().st_size
                    for f in a.runtime.glob("*.py")
                    if f.name != "build.py"
                ),
                load_ns=starts,
                trial_ns=records,
                cpu_ns=statistics.median(v[0] for v in records),
                wall_ns=statistics.median(v[1] for v in records),
                resident=resident,
                model_peak=model_peak,
                retained=retained,
                peak=peak,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
