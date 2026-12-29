"""Validate raw artifact parity and print replay medians."""

import json
from statistics import median, mean
from concept.benchmarks.crossover78 import OUT, atoms, c, truth


def read(key):
    return json.loads((OUT / (key + ".json")).read_text())


def check():
    graphs = c._all_3node_graphs()
    names = ["r3", "w", "x"]
    for count in range(1, 4):
        for remove in names[:count]:
            assert any(
                not truth(atoms[remove], *g)
                and all(truth(atoms[n], *g) for n in names[:count] if n != remove)
                for g in graphs
            )
    totals = {}
    for run in read("high") + read("depth"):
        segments = run["segments"]
        records = [r for s in segments for r in s["records"]]
        depth = run["depth"]
        assert len(records) == (24 if depth else 128)
        assert sum(r[4] == 0 for r in records) == (24 if depth else 96)
        assert all(r[4] == 0 or (r[4] is None and "trans" in r[0]) for r in records)
        totals.setdefault((depth, run["arm"]), []).append(
            sum(s["total"] for s in segments)
        )
    assert len(totals) == 18
    for k, v in totals.items():
        assert len(v) == 3
        print(k, round(median(v), 2))
    for x in read("index") + read("follow"):
        assert not x["errors"] and len(x["rows"]) == 512
    for x in read("activation")["screen"]["rows"]:
        assert len(x["records"]) == 31 and all(r[2] for r in x["records"])
        print("mean leaves", mean(r[1] for r in x["records"]))
    packed = read("packed")
    assert len(packed) == 6
    print(
        "packed",
        median(a["total"] + b["total"] for a, b in zip(packed[::2], packed[1::2])),
    )


if __name__ == "__main__":
    check()
