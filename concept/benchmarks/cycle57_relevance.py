"""Bounded exact postings for experiments only. A hit is a proposal, never proof."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import islice
from time import perf_counter_ns as now
from concept.benchmarks.autoresearch_cycle56 import E, Work, run_expression
from concept.tokens.constructive_reasoner import inverse

S, A = E("VAR", ("s",)), E("VAR", ("a",))
PROBES = [(2, 3), (-3, 4), (5, -2)]


def env(p):
    return dict(zip(("s", "a"), map(F, p)))


def signatures(items, points, domain, meter):
    postings = defaultdict(list)
    for x in items:
        vals = tuple(
            run_expression(x, e, None, domain, on_op=meter.operation) for e in points
        )
        if all(isinstance(y, F if domain == "number" else bool) for y in vals):
            postings[vals].append(x)
    return postings


def rebuild(path, x):
    for op, a, side in reversed(path):
        x = E(op, (a, x) if side == 0 else (x, a))
    return x


def hits(postings, demos, anchors, domain, depth, w, log, cap=8):
    """Bounded backwards breadth. Ambiguous inverses are proposals only."""
    goals = [(tuple(y for _, y in demos), ())]
    seen = set()
    emitted = set()
    ops = ("ADD", "SUB", "MUL", "DIV") if domain == "number" else ("AND", "OR")
    for level in range(depth + 1):
        nxt = []
        for goal, path in goals:
            if goal in seen:
                continue
            seen.add(goal)
            log["lookups"] += 1
            bucket = postings.get(goal, ())
            log["largest_bucket"] = max(log["largest_bucket"], len(bucket))
            for x in islice(bucket, cap):
                log["examined"] += 1
                if (x, path) in emitted:
                    continue
                emitted.add((x, path))
                yield x, path
                if len(emitted) >= cap:
                    return
        if level == depth:
            return
        for goal, path in goals:
            for anchor, vals in anchors:
                for op in ops:
                    for side in (0, 1) if op in ("SUB", "DIV") else (1,):
                        w.inverse(len(goal))
                        for req in inverse(op, goal, vals, side, domain):
                            if req not in seen:
                                nxt.append((req, path + ((op, anchor, side),)))
        goals = nxt


def resolve(pairs, demos, held, domain, w, log):
    answer = None
    for x, path in pairs:
        w.charge()
        expr = rebuild(path, x)
        if all(
            run_expression(expr, e, None, domain, on_op=w.operation) == y
            for e, y in demos
        ):
            answer = expr
            break
    check = Work(1, 100000)
    t = now()
    ok = bool(
        answer
        and all(
            run_expression(answer, e, None, domain, on_op=check.operation) == y
            for e, y in held
        )
    )
    dict.update(
        log,
        dict(
            correct=ok,
            verification_ns=now() - t,
            verify_ops=check.spent(),
            candidates=w.evaluated,
            ops=w.spent(),
            answer=answer.pretty() if answer else None,
        ),
    )
