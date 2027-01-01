"""Validate 940 archived outputs against the untouched cumulative model."""

import json
from bench import DOCS, load

if __name__ == "__main__":
    model = load()
    total = 0
    for cycle, filename in (
        ("c116", "results.jsonl"),
        ("c117", "results.jsonl"),
        ("c118", "results.jsonl"),
    ):
        count = 0
        for line in (DOCS / cycle / filename).read_text().splitlines():
            row = json.loads(line)
            p, expected = row[1:3] if cycle == "c116" else row[2:4]
            for trace in (True, False):
                assert model.solve(p, trace=trace)["values"]["solution"] == expected
            count += 1
        print(cycle, count)
        total += count
    assert total == 596
    from legacy import corpus

    rows = list(corpus())
    assert len(rows) == 344
    for p, expected in rows:
        actual = json.loads(json.dumps(model.solve(p)))
        assert all(actual[k] == v for k, v in expected.items())
    print("344 earlier expectations + 596 guarded = 940 total")
