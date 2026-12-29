"""Build a readable timing table from the two raw paired runs."""
from pathlib import Path
import json


def table():
    data = Path("docs/audit66")
    rows = []
    for name in ("economics", "balanced"):
        with (data / (name + ".jsonl")).open() as f:
            rows.extend(map(json.loads, f))
    assert len(rows) == 15
    print("| Nodes | Workload | Survivors / 120 | Primitive ms | First ms | Any ms | Primitive / first |")
    print("|---:|---|---:|---:|---:|---:|---:|")
    for row in sorted(rows, key=lambda r:(r["n"], r["case"])):
        times = row["median"]
        a, b, c = (times[x] for x in ("primitive","first","any"))
        print(f"| {row['n']} | {row['case']} | {row['survivors']} | {a:.2f} | {b:.2f} | {c:.2f} | {a/b:.2f}× |")


if __name__ == "__main__":
    table()
