"""Does a learned handoff survive harmless renaming or censor legitimate alternatives?"""

import json
from time import process_time as cpu
from concept.benchmarks.general84_compact import a, compress


def query(p, g, mode, rules):
    t = cpu()
    original = p, g
    if mode == "rename":
        names = set()

        def collect(x):
            if isinstance(x, a.E):
                if x.op == "REL":
                    names.add(x.args[0])
                for sub in x.args:
                    collect(sub)

        collect(p)
        collect(g)
        if len(names) == 1:
            name = names.pop()
            p, g = [a.rel.subst_rel(x, name, a.d.R) for x in (p, g)]
    if a.rel.verify_proof(p, g, [a.rel.ProofStep("PREMISE", p)])[0]:
        result = dict(ok=True, ops=[], attempts=0)
    else:
        result = a.solve(p, g, "native" if mode == "native" else "end", rules, ())
    if result["ok"] and mode == "rename":
        proof, _ = a.derive(*original, tuple(result["ops"]), max_steps=64)
        assert proof and a.rel.verify_proof(*original, proof)[0]
    result["cpu_ms"] = (cpu() - t) * 1000
    return result


def run():
    demos = a.load()
    rules, _, _ = compress(demos, a.fit(demos, range(1, 9)))
    stop = [r for r in rules if r[2] == a.END]
    out = []
    for seed, n, k, p, g in a.testcases(8701):
        cases = [(k, p, g)]
        if k == "left":
            z = a.E("REL", (f"V{seed}",))
            cases.extend(
                [
                    ("renamed", a.rel.subst_rel(p, "R", z), a.rel.subst_rel(g, "R", z)),
                    (
                        "other_goal",
                        p,
                        a.E(
                            "SUBSET",
                            (a.d.R, a.E("COMP", (a.d._path("-"), a.E("TOP", ())))),
                        ),
                    ),
                    ("empty", a.E("SUBSET", (a.d.R, a.E("EMPTY", ()))), g),
                ]
            )
        for kind, state, goal in cases:
            out.append(
                dict(
                    seed=seed,
                    n=n,
                    kind=kind,
                    runs={
                        m: query(state, goal, m, stop)
                        for m in ("native", "raw", "rename")
                    },
                )
            )
    (a.OUT / "scope.json").write_text(json.dumps(out))


if __name__ == "__main__":
    run()
