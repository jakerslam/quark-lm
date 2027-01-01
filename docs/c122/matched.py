"""Paired historical CPU, footprint and memory measurements in fresh interpreters."""

import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
from time import process_time_ns
import tracemalloc

HERE = Path(__file__).resolve().parent


def worker(runtime):
    sys.path[:0] = [str(runtime), str(HERE.parent / "c119"), str(HERE.parent / "c121")]
    from formulation import catalog, formulate
    from legacy import corpus
    from fixtures import FAMILIES, fixture
    from model import Model, load

    def setup():
        model = load()
        return model, catalog(model)

    def measure(fn):
        start = process_time_ns()
        answer = fn()
        return answer, process_time_ns() - start

    old_recipes = list(corpus())
    seeds = json.loads((HERE.parent / "c121" / "seeds.json").read_text())
    requests = [fixture(seed, family) for seed in seeds for family in FAMILIES]
    assert (len(old_recipes), len(requests)) == (344, 192)
    (model, registry), init = measure(setup)
    raw = json.dumps(model.export(), separators=(",", ":"))
    _, restore = measure(lambda: Model(json.loads(raw)))

    def historical():
        return [model.solve(task) for task, _ in old_recipes]

    def formulation():
        return [formulate(model, request, registry) for request, _ in requests]

    history, history_time = measure(historical)
    plans, form_time = measure(formulation)
    outputs, execute_time = measure(lambda: [model.solve(p["recipe"]) for p in plans])
    def verify():
        for got, (_, expected) in zip(history, old_recipes):
            got = json.loads(json.dumps(got))
            assert all(got[k] == v for k, v in expected.items())
        for got, (_, expected) in zip(outputs, requests):
            assert list(got["values"].values()) == [expected]
    _, verification_time = measure(verify)
    tracemalloc.start()
    resident_objects = setup()
    retained, load_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    tracemalloc.start()
    retained_results = historical(), formulation()
    _, query_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert resident_objects and retained_results
    sizes = lambda paths: sum(p.stat().st_size for p in paths)
    print(json.dumps(dict(
        definitions=len(model.records), packs=sizes(runtime.glob("packs/*.json")),
        source=sizes(runtime.glob("*.py")), roles=(runtime / "roles.json").stat().st_size,
        portable=len(raw), retained=retained, load_peak=load_peak, query_peak=query_peak,
        init_ns=init, restore_ns=restore, historical_ns=history_time,
        formulation_ns=form_time, execution_ns=execute_time, verify_ns=verification_time,
    )))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--repeats", type=int, default=8)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker.resolve())
    else:
        assert args.baseline
        paths = {"c121": args.baseline, "c122": HERE.parent / "synthetic" / "cumulative"}
        results = {key: [] for key in paths}
        for index in range(args.repeats):
            for key in (list(paths) if index % 2 == 0 else reversed(paths)):
                data = subprocess.check_output([sys.executable, __file__, "--worker", str(paths[key])])
                results[key].append(json.loads(data))
        (HERE / "matched.json").write_text(json.dumps(results, indent=2) + "\n")
        for key, samples in results.items():
            print(key, json.dumps({metric: statistics.median(row[metric] for row in samples)
                                  for metric in samples[0]}))
