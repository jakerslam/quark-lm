"""Post-freeze equivalence audit. Learners have no access to these functions."""

import json
from collections import deque
from pathlib import Path
from time import process_time_ns as now

from models import ABC, basis, dot, predict


def reference(name):
    # Each coordinate transform must be linear, including homogeneous constants.
    if name == "pairs":

        def update(v, a):
            unit, seen, count = v
            return [unit, seen + unit * (a == 0), count + seen * (a == 1)]

        return [1, 0, 0], update
    if name == "calc":

        def update(v, a):
            unit, x = v
            return [unit, (x + unit, 2 * x, -x)[a]]

        return [1, 0], update

    def local(s, a):
        if name == "robot":
            return (s + (0, 1, -1)[a]) % 4, (1, 0, -1, 0)[s] if a == 0 else 0
        if name == "jobs":
            d = max(0, a + 1 - s)
            return d, d
        if name == "store":
            nxt = (min(3, s + 1), max(0, s - 1), 0)[a]
            return nxt, nxt - s
        # Hypothesis under test: short evidence learned a buffer of capacity three.
        assert name == "queue"
        return (min(3, s + 1), max(0, s - 1), s)[a], int(a == 1 and s > 0)

    def update(v, a):
        out = [0, 0, 0, 0, v[-1]]
        for i, t in enumerate(v[:-1]):
            j, inc = local(i, a)
            out[j] += t
            out[-1] += inc * t
        return out

    return [1, 0, 0, 0, 0], update


def realization(m):
    t = m["table"]
    if m["kind"] == "linear":

        def update(v, a):
            j = 1 + len(v) * a
            return [dot(v, c) for c in t[j : j + len(v)]]

        return m["start"], update, lambda v: dot(v, t[0])

    def update(v, a):
        out = [0] * len(t) + [m["gain"][a] * v[-1]]
        for i, w in enumerate(v[:-1]):
            j, d = t[i][a]
            out[j] += w
            out[-1] += d * w
        return out

    return [1] + [0] * (len(t) - 1) + [m["start"]], update, lambda v: v[-1]


def audit(row):
    a, step1, read = realization(row["model"])
    b, step2 = reference(row["name"])
    q = deque([(a, b, "")])
    seen = []
    while q:
        a, b, w = q.popleft()
        if read(a) != b[-1]:
            return {"equal": False, "counterexample": w}
        if len(basis(seen + [a + b])) == len(seen):
            continue
        seen.append(a + b)
        for x in ABC:
            q.append((step1(a, int(x)), step2(b, int(row["code"][x])), w + x))
    return {"equal": True, "dimension": len(seen)}


if __name__ == "__main__":
    for row in map(json.loads, Path("raw.jsonl").read_text().splitlines()):
        if not row.get("model"):
            continue
        t = now()
        result = audit(row)
        cpu = now() - t
        if row["name"] == "queue":
            w = "00001111".translate(
                str.maketrans({v: k for k, v in row["code"].items()})
            )
            result.update(
                reference="capacity_three",
                unbounded_witness=w,
                prediction=predict(row["model"], w),
                truth=4,
            )
        print(
            json.dumps(
                dict(
                    seed=row["seed"], name=row["name"], arm=row["arm"], ns=cpu, **result
                )
            )
        )
