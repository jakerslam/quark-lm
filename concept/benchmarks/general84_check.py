"""Check witnesses without supplying any to induction or search."""

import json
from concept.benchmarks.general84 import OUT, testcases, rel, derive, d


def check():
    data = json.loads((OUT / "results.json").read_text())
    assert len(data["rows"]) == 50
    for (seed, n, kind, p, g), row in zip(testcases(), data["rows"]):
        assert (seed, n, kind, p.pretty()) == (
            row["seed"],
            row["n"],
            row["kind"],
            row["p"],
        )
        if kind == "absent":

            def holds(e):
                return rel.eval_rel_expr(
                    e, {"R": {(0, 0), (0, 1)}}, {0, 1}, shared=False
                )

            assert holds(p) and not holds(g)
        elif kind == "direct":
            assert p == g
        else:
            seq = ["inter_proj_r"] * {"left": 0, "inside": n // 2, "right": n}[kind]
            if kind != "right":
                seq.append("inter_proj_l")
            pf, _ = derive(p, g, tuple(seq + ["reassoc_left"]), max_steps=64)
            assert pf and rel.verify_proof(p, g, pf)[0]
        for r in row["runs"].values():
            if r["ok"]:
                pf, _ = derive(p, g, tuple(r["ops"]), max_steps=64)
                assert pf and rel.verify_proof(p, g, pf)[0]
    print("All 50 instances checked")


if __name__ == "__main__":
    check()
