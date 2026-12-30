"""Synchronous register feedback research extension. Integers only at I/O and reference."""

import json
from itertools import product
from math import factorial, gcd
from time import process_time_ns
from circuits import add, basic, both, call, equal, evaluate, neg, word
from concept.architecture.indexed_engine import IndexedRuleEngine, PersistentRule


def build(width):
    x, y, z, t = [word(k, width) for k in "xyzt"]
    zero = [False] * width

    def dec(v):
        return add(v, [True] * width)[0]

    def minus(a, b):
        return add(a, list(map(neg, b)), True)

    def choose(cond, a, b):
        return [call("mux", cond, i, j) for i, j in zip(a, b)]

    dx, ge = minus(x, y)
    dy, _ = minus(y, x)
    end = equal(x, zero)
    reload = equal(z, zero)
    return {
        "increment": (end, [dec(x), add(y, zero, True)[0]]),
        "multiply": (end, [dec(x), y, add(z, y)[0]]),
        "gcd": (equal(x, y), [choose(ge, dx, x), choose(ge, y, dy)]),
        "factorial": (
            end,
            [
                choose(reload, dec(x), x),
                choose(reload, t, y),
                choose(reload, dec(x), dec(z)),
                choose(reload, zero, add(t, y)[0]),
            ],
        ),
    }


def execute(lib, program, inputs, width, limit):
    halt, outputs = program
    keys = [k + str(i) for k in "xyzt"[: len(inputs)] for i in range(width)]
    bits = [bool(v >> i & 1) for v in inputs for i in range(width)]
    trace = []
    for _ in range(limit + 1):
        trace.append(bits)
        env = dict(zip(keys, bits))
        if evaluate(halt, env, lib):
            return [
                [
                    sum(int(b) << i for i, b in enumerate(row[j : j + width]))
                    for j in range(0, len(row), width)
                ]
                for row in trace
            ]
        bits = [evaluate(e, env, lib) for out in outputs for e in out]
    raise RuntimeError("fuel exhausted")


def reference(name, initial):
    rows = [initial]
    while True:
        x, y, *rest = rows[-1]
        if x == y if name == "gcd" else x == 0:
            return rows
        if name == "gcd":
            new = [x - y, y] if x > y else [x, y - x]
        elif name == "increment":
            new = [x - 1, y + 1]
        elif name == "multiply":
            new = [x - 1, y, rest[0] + y]
        else:
            z, t = rest
            new = [x, y, z - 1, t + y] if z else [x - 1, t, x - 1, 0]
        rows.append(new)


lib = basic()
ops = build(5)
cases = []
for a, b in product(range(6), repeat=2):
    cases.extend([("increment", [a, b], a + b), ("multiply", [a, b, 0], a * b)])
    if a and b:
        cases.append(("gcd", [a, b], gcd(a, b)))
cases.extend(("factorial", [n, 1, n, 0], factorial(n)) for n in range(5))
for name, start, answer in cases:
    begin = process_time_ns()
    trace = execute(lib, ops[name], start, 5, 64)
    cpu = process_time_ns() - begin
    begin = process_time_ns()
    expected = reference(name, start)
    ref = process_time_ns() - begin
    assert trace == expected and trace[-1][-1 if name == "multiply" else 1] == answer
    print(json.dumps(dict(program=name, trace=trace, cpu_ns=cpu, ref_ns=ref)))

engine = IndexedRuleEngine()
for i in range(16):
    engine.add_rule(
        PersistentRule(str(i), "", frozenset([str(i)]), consequence=str(i + 1))
    )
for seed in [{"0"}, {"9"}, set()]:
    result = engine.query_indexed(seed, "16")
    assert result.status == ("true" if seed else "unknown")
    print(
        json.dumps(
            dict(
                seed=sorted(seed),
                status=result.status,
                evaluated=result.counters.rules_evaluated,
            )
        )
    )
