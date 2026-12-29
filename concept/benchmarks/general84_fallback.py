"""Exploratory counterexample and bounded native retry. No new procedure interpreter."""

import json
from time import process_time as cpu
from concept.benchmarks.general84_compact import a, compress


def run():
    start = cpu()
    demos = a.load()
    sig = a.rel.proof_strategy_signature
    known = {sig(*trace[0][:2]) for _, _, trace in demos}
    rules, _, _ = compress(demos, a.fit(demos, range(1, 9)))
    stop = [r for r in rules if r[2] == a.END]
    fit = cpu() - start
    r = a.d.R
    short = a.rel.canon_rel_expr(
        a.E("SUBSET", (r, a.E("INTER", (a.d._path("+-"), a.E("ID", ())))))
    )
    assert sig(short, a.d.G) in known
    rows = []
    for seed, n, k, p, g in list(a.testcases(8801)) + [
        (0, 0, "counterexample", short, a.d.G)
    ]:
        runs = {}
        for mode in ("native", "guarded"):
            t = cpu()
            guided = mode == "guarded" and sig(p, g) in known
            first = a.solve(p, g, "end" if guided else "native", stop, ())
            left = 40 - first["pops"]
            retry = None
            if guided and left > 0 and not first["ok"]:
                retry = a.rel.discover_strategy_seq(
                    p, g, max_depth=20, max_steps=64, max_prover_calls=left
                )
                if retry["found"]:
                    assert a.rel.verify_proof(p, g, retry["steps"])[0]
            ok = first["ok"] or bool(retry and retry["found"])
            pops = first["pops"] + (retry["prover_calls"] if retry else 0)
            assert pops <= 40
            runs[mode] = dict(
                ok=ok,
                guided=guided,
                first=first["ok"],
                pops=pops,
                attempts=first["attempts"] + (retry["prover_calls"] if retry else 0),
                ms=(cpu() - t) * 1000,
            )
        rows.append(dict(seed=seed, n=n, kind=k, runs=runs))
    (a.OUT / "fallback.json").write_text(json.dumps(dict(fit_s=fit, rows=rows)))


if __name__ == "__main__":
    run()
