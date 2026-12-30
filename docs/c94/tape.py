"""Compile a complete binary TM table to Boolean roots, then execute with tape feedback."""

import json
import random
import sys
import tracemalloc
from itertools import product
from time import process_time_ns
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.recursive_library import run_expression


def neg(x):
    return E("NOT", (x,))


def both(a, b):
    return E("AND", (a, b))


def any_of(xs):
    if not xs:
        return False
    acc = xs[0]
    for x in xs[1:]:
        acc = neg(both(neg(acc), neg(x)))
    return acc


def compile_tm(table, states):
    # H is the sole halting control. State indicators are one-hot.
    if (
        len(set(states)) != len(states)
        or set(states) & {"H", "scan", "write", "right"}
        or set(table) != set(product(states, (0, 1)))
    ):
        raise ValueError("invalid state names or incomplete transition table")
    edges = {}
    scan = E("VAR", ("scan",))
    for q in states:
        for b in (0, 1):
            target, write, move = table[q, b]
            assert target in (*states, "H") and write in (0, 1) and move in (-1, 1)
            edges[q, b] = both(E("VAR", (q,)), scan if b else neg(scan))
    roots = {
        q: any_of([guard for e, guard in edges.items() if table[e][0] == q])
        for q in (*states, "H")
    }
    roots["write"] = any_of([guard for e, guard in edges.items() if table[e][1]])
    roots["right"] = any_of([guard for e, guard in edges.items() if table[e][2] == 1])
    return roots


def execute(roots, state, head, tape, limit):
    trace = []
    for step in range(limit + 1):
        trace.append((tuple(q for q in state if state[q]), head, tuple(sorted(tape))))
        if state["H"] or step == limit:
            return trace
        env = dict(state, scan=head in tape)
        out = {k: run_expression(v, env, None, "logic") for k, v in roots.items()}
        if out["write"]:
            tape.add(head)
        else:
            tape.discard(head)
        head += 1 if out["right"] else -1
        state = {q: out[q] for q in state}
    raise AssertionError


def reference(table, q, pos, ones, limit):
    cells = dict.fromkeys(ones, 1)
    result = []
    while True:
        result.append(((q,), pos, tuple(sorted(i for i, v in cells.items() if v))))
        if q == "H" or len(result) > limit:
            return result
        q, w, d = table[q, cells.get(pos, 0)]
        cells[pos] = w
        pos += d


def check(name, table, states, q, ones, limit):
    t = process_time_ns()
    roots = compile_tm(table, states)
    build = process_time_ns() - t
    initial = {s: s == q for s in (*states, "H")}
    t = process_time_ns()
    trace = execute(roots, initial, 0, set(ones), limit)
    cost = process_time_ns() - t
    t = process_time_ns()
    expected = reference(table, q, 0, ones, limit)
    refcost = process_time_ns() - t
    assert trace == expected
    return dict(
        program=name,
        start=q,
        input=sorted(ones),
        limit=limit,
        transitions=len(trace) - 1,
        halted=trace[-1][0] == ("H",),
        compile_ns=build,
        cpu_ns=cost,
        reference_ns=refcost,
        trace=trace,
        ast_chars=sum(len(repr(x)) for x in roots.values()),
    )


if __name__ == "__main__":
    rng = random.Random(9401)
    inc = {("A", 1): ("A", 0, 1), ("A", 0): ("H", 1, 1)}
    for n in range(32):
        row = check(
            "increment", inc, ["A"], "A", {i for i in range(5) if n >> i & 1}, 10
        )
        assert sum(1 << i for i in row["trace"][-1][2]) == n + 1
        print(json.dumps(row))
    for n in range(9):
        row = check(
            "unary_countdown",
            {("A", 1): ("A", 0, 1), ("A", 0): ("H", 0, -1)},
            ["A"],
            "A",
            range(n),
            12,
        )
        assert row["transitions"] == n + 1 and not row["trace"][-1][2]
        print(json.dumps(row))
    for i in range(48):
        states = ["A", "B", "C"]
        table = {
            e: (rng.choice(states + ["H"]), rng.randrange(2), rng.choice((-1, 1)))
            for e in product(states, (0, 1))
        }
        row = check(
            i,
            table,
            states,
            rng.choice(states + ["H"]),
            {j for j in range(-3, 4) if rng.randrange(2)},
            24,
        )
        row["table"] = [[q, b, *edge] for (q, b), edge in table.items()]
        print(json.dumps(row))
    loop = {("A", b): ("A", 1, 1) for b in (0, 1)}
    tracemalloc.start()
    row = check("unbounded_writer", loop, ["A"], "A", [], 64)
    row["instrumented_peak_bytes_with_trace_and_reference"] = (
        tracemalloc.get_traced_memory()[1]
    )
    assert not row["halted"] and len(row["trace"][-1][2]) == 64
    print(json.dumps(row))
