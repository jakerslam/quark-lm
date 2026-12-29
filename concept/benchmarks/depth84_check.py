"""Replay all saved linear and doubling proofs, including late answers."""

import json
from concept.benchmarks.depth84_double import d, build


def read(name):
    return json.loads((d.OUT / (name + ".json")).read_text())


def check():
    count = 0
    for name in ("runs", "double", "latest", "repeat"):
        for row in read(name):
            for key in ("train", "transfer", "last", "drop"):
                if key not in row:
                    continue
                r = row[key]
                assert r["ok"] == (r["verified"] and r["cpu"] <= 250)
                if not r["verified"]:
                    continue
                transfer = key == "transfer"
                p = (
                    d.task(row["seed"], row["level"], transfer)
                    if name == "runs"
                    else build(
                        row["seed"], row["n"], transfer, row.get("mirror", False)
                    )
                )
                assert d.effective(p, r["ops"]) == r["trace"]
                pf, _ = d.rel.derive_with_strategy_seq(
                    p, d.G, tuple(r["ops"]), max_steps=64
                )
                assert pf and d.rel.verify_proof(p, d.G, pf)[0]
                count += 1
    print("Reverified proofs", count)
    for name in ["cross", "cross_macro"]:
        rows = read(name)
        print(name, sum(q["ok"] for r in rows for q in r["queries"]))


if __name__ == "__main__":
    check()
