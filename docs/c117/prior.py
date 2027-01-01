"""Verify old guarded-plan response parity, including the untimed witness."""

import json
from run import DOCS, load

if __name__ == "__main__":
    lib = load()
    rows = list(
        map(json.loads, (DOCS / "c116" / "results.jsonl").read_text().splitlines())
    )
    assert len(rows) == 193
    for _, request, expected, _, _ in rows:
        r = lib.solve(request, trace=False)
        assert r["values"]["solution"] == expected and r["trace"] == []
        if len(expected) > 1:
            assert all(type(x) is str for x in expected[2])
    print(
        "193 exact legacy guarded-plan results, including string-only timed-independent action IDs"
    )
