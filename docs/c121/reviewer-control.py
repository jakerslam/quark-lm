"""Retrospective Cycle 120 sensitivity checks. No Cycle 121 labels are used."""
from collections import Counter
import json
from pathlib import Path
from time import process_time_ns
from autopsy import load, synth, execute, FAMILIES, sample

def run():
    model = load()
    target = "reservoir-deadline"
    data = Path(__file__).resolve().parents[1] / "c120" / "raw.jsonl"
    archive = next(r for r in map(json.loads, data.read_text().splitlines())
                   if r["family"] == target and r["arm"] == "full")
    initial = list(sample(target, 20, 6))
    assert json.loads(json.dumps(initial)) == archive["train"]
    # Independently chosen after seeing the original shortcut.
    # Keep all except the deadline unchanged from the third training problem.
    x, y, z, flow, start, _ = initial[2][0]
    probe = (x, y, z, flow, start, start)
    assert min(probe) > 0
    extra = (probe, False)
    full = {k: r for k, r in model.records.items()
            if k.split(".")[0] in ("math", "logic", "mechanics", "electrical", "spatial", "temporal")}
    local = {k: r for k, r in full.items() if k in {
        "spatial.volume", "temporal.fill_duration", "temporal.finish", "temporal.by_deadline"
    }}
    for inventory in [full, local]:
        for examples in [initial, initial + [extra]]:
            start_ns = process_time_ns()
            tree, n = synth(inventory, model.call, *FAMILIES[target][:2], examples, limit=12000)
            elapsed = process_time_ns() - start_ns
            confusion = Counter()
            for args, label in archive["test"]:
                a, b, c, rate, s, t = args
                assert label is (a*b*c <= rate*(t-s))
                if tree:
                    prediction = execute(tree, args, model.call)
                    confusion[str((prediction, label))] += 1
            print(json.dumps(dict(inventory=len(inventory), labels=len(examples), attempts=n,
                                  tree=tree, search_cpu_ns=elapsed, predictions=dict(confusion))))

if __name__ == "__main__":
    run()

