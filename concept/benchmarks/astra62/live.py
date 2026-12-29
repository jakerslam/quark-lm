"""Exploratory follow-up. No reload into the ongoing trajectory."""

import json
from time import perf_counter_ns as now
from .pressure import task
from .generations import SEEDS, Learner, solve, check, selected, attempt


def trajectory(s, arm):
    rows = []
    lr = Learner(incremental=True)
    for i, k in enumerate([1, 2, 4, 8, 16]):
        data = task(s, k)
        tr, val, test = data
        role = f"x{s}_{i}"
        row = dict(k=k, ops=0, terms=0)
        start = now()
        result = solve(lr, tr, role, arm, [], row, 100000)
        t = selected(lr, result)
        ok = bool(t and all(check(t, n, e) == y for n, e, y in tr + val))
        if ok and i == 0:
            # Same winner-only guard as in generations, without deserializing.
            from concept.tokens import relations as r

            lr = Learner(incremental=True)
            lr.resolve({})
            r._promote_rel_token(
                lr, t.template, t.param_names[0], sum(v for n, e, v in tr)
            )
        if ok:
            snapshot = lr.serialize()
            clone = Learner.restore(snapshot)
            ok = all(
                check(clone.graph.lib.tokens[t.immutable_id], n, e) == y
                for n, e, y in test
            )
        row.update(
            total=now() - start,
            correct=ok,
            status=result["status"],
            parent=result.get("token_id"),
            deps=list(t.dependencies) if t else [],
        )
        rows.append(row)
        if arm == "all":
            _, row["equal_power"] = attempt("", data, role, "power", limit=row["ops"])
        if t and not ok:
            break
    return dict(seed=s, arm=arm, rows=rows)


if __name__ == "__main__":
    print(
        json.dumps(
            [trajectory(s, a) for s in SEEDS for a in ["stock", "all"]], indent=1
        )
    )
