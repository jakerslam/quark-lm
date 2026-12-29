"""Exploratory training-only compression of observed handoff and action templates."""

from concept.benchmarks import general84 as a
import json
from time import process_time as cpu


def compress(demos, rules):
    examples = list(dict.fromkeys(s for _, _, states in demos for s in states))
    forms = {h: [a.features(p, g, h) for p, g, _ in examples] for h in range(1, 9)}
    covers = [
        {i for i, x in enumerate(forms[h]) if a._matches_template(x, t) is not None}
        for h, t, _ in rules
    ]
    remaining = set(range(len(examples)))
    chosen = []
    while remaining:
        i = max(range(len(covers)), key=lambda j: len(covers[j] & remaining))
        if not covers[i] & remaining:
            break
        remaining -= covers[i]
        chosen.append(rules[i])
    return chosen, len(examples), len(remaining)


def run():
    t = cpu()
    demos = a.load()
    rules, count, missed = compress(demos, a.fit(demos, range(1, 9)))
    fit = cpu() - t
    print(count, missed, [(h, t.pretty(), op) for h, t, op in rules], flush=True)
    rows = []
    for seed, n, k, p, g in a.testcases(8601):
        cases = [(k, p, g)]
        if k == "left":
            var = a.E("REL", (f"Q{seed}",))
            cases.append(
                ("renamed", a.rel.subst_rel(p, "R", var), a.rel.subst_rel(g, "R", var))
            )
            cases.append(
                (
                    "other_goal",
                    p,
                    a.E(
                        "SUBSET", (a.d.R, a.E("COMP", (a.d._path("-"), a.E("TOP", ()))))
                    ),
                )
            )
        for kind, state, goal in cases:
            runs = {}
            for mode in ("joint", "end", "rewrite", "reverse"):
                t = cpu()
                if a.rel.verify_proof(state, goal, [a.rel.ProofStep("PREMISE", state)])[
                    0
                ]:
                    r = dict(ok=True, attempts=0, ops=[])
                else:
                    selected = (
                        rules if mode != "end" else [x for x in rules if x[2] == a.END]
                    )
                    r = a.solve(state, goal, mode, selected, ())
                r["cpu_ms"] = (cpu() - t) * 1000
                runs[mode] = r
            rows.append(dict(seed=seed, n=n, kind=kind, runs=runs))
    (a.OUT / "compact.json").write_text(
        json.dumps(
            dict(
                fit=fit,
                examples=count,
                missed=missed,
                rules=[(h, t.pretty(), op) for h, t, op in rules],
                rows=rows,
            )
        )
    )


if __name__ == "__main__":
    run()
