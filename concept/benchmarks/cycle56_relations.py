"""Bounded relational comparison. Candidate domains are explicit, never universal."""

from fractions import Fraction as F
from itertools import product
import json
from time import perf_counter_ns as clock

from concept.tokens.constructive_reasoner import apply, inverse
from concept.tokens.abstraction import infer
from concept.tokens.anti_unify import ExprNode as E, ParamVar


def bindings(op, rows, side, domain, native=False):
    if not rows:
        return "insufficient", []
    possible = []
    for anchor, target in rows:
        local = set()
        for x in domain:
            try:
                predicted = apply(op, anchor, x) if side == 0 else apply(op, x, anchor)
                if predicted == target:
                    local.add(x)
            except ZeroDivisionError:
                continue
        possible.append(local)
    result = set.intersection(*possible)
    if native:
        kind = "logic" if op in ("AND", "OR") else "number"
        for a, y in rows:
            candidates = inverse(op, (y,), (a,), side, kind)
            if candidates:
                result.intersection_update(x[0] for x in candidates)
    return (
        "multiple" if len(result) > 1 else "unique" if result else "inconsistent"
    ), sorted(result)


def run():
    nums = list(map(F, range(-3, 4)))
    cases = []
    for op in ("ADD", "SUB", "MUL", "DIV", "AND", "OR"):
        values = [False, True] if op in ("AND", "OR") else nums
        for a, b, side in product(values, values, (0, 1)):
            cases.append((op, [(a, b)], side, values))
    cases.extend([("ADD", [], 0, nums), ("ADD", [(F(1), F(2)), (F(1), F(3))], 0, nums)])
    reference = None
    out = {}
    for native in (False, True):
        start = clock()
        data = [bindings(*case, native=native) for case in cases]
        out[str(native)] = dict(
            ns=clock() - start,
            counts={
                k: sum(s == k for s, _ in data)
                for k in ("multiple", "unique", "inconsistent", "insufficient")
            },
        )
        if native:
            assert reference == data
        else:
            reference = data
    expr = E("ADD", (E("VAR", ("x",)), ParamVar("y", "number")))
    status, fit = infer(expr, ("x",), ("y",), [({"x": F(2)}, F(5))], None)
    assert status == "unique" and fit["y"] == 3
    out["parameter"] = str(fit["y"])
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
