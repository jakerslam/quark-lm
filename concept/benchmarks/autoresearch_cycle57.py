"""Frozen cross-source recombination. No target AST reaches acquisition or search."""

import json
import platform
from collections import Counter
from itertools import product, chain
from random import Random
from time import perf_counter_ns as now

from concept.benchmarks.autoresearch_cycle56 import (
    Store,
    BOOL,
    foundation,
    solve,
    scramble,
    includes,
    interleaved_candidate_stream,
)
from concept.tokens.constructive_reasoner import Exhausted
from concept.benchmarks.cycle57_relevance import (
    S,
    A,
    E,
    PROBES,
    env,
    signatures,
    hits,
    rebuild,
    Work,
    run_expression,
)

ARMS = ("fresh", "extra", "whole", "hier", "select", "contract", "generic")


def workload(seed, domain):
    rng = Random(seed)
    logic = domain == "logic"
    leaves = BOOL if logic else [S, A]
    ops = ("AND", "OR") if logic else ("ADD", "SUB", "MUL")
    grid = (
        [dict(zip("uvwxy", p)) for p in product((True, False), repeat=5)]
        if logic
        else [env(p) for p in product(range(-3, 4), repeat=2)]
    )
    if logic:
        points = grid.copy()
        rng.shuffle(points)
    else:
        pool = [p for p in product(range(-12, 13), repeat=2) if p not in PROBES]
        points = list(map(env, PROBES + rng.sample(pool, 29)))

    def key(x):
        return tuple(run_expression(x, e, None, domain) for e in grid)

    def task(x):
        pairs = [(e, run_expression(x, e, None, domain)) for e in points]
        return pairs[:14], pairs[14:21], pairs[21:]

    avoid = {key(x) for x in leaves}
    source = []
    roots = []
    for _ in range(500):
        a, b, v = rng.choices(leaves, k=3)
        part = E(rng.choice(ops), (a, b))
        expr = E(rng.choice(ops), (part, v) if rng.randrange(2) else (v, part))
        sig = key(expr)
        if sig in avoid or len(set(sig)) < 2 or sig == key(part):
            continue
        avoid.add(sig)
        roots.append((expr, part))
        source.append(task(expr))
        if len(source) == 16:
            break
    tests = []
    for _ in range(1000):
        left, right = rng.sample(roots, 2)
        a, b = left[1], right[len(tests) % 2]
        expr = E(rng.choice(ops), (a, b))
        sig = key(expr)
        if sig in avoid or len(set(sig)) < 2 or sig in (key(a), key(b)):
            continue
        avoid.add(sig)
        tests.append(task(expr))
        if len(tests) == 12:
            break
    assert len(source) == 16 and len(tests) == 12
    return source, tests


def acquire(source, domain, arm, rng):
    start = now()
    store = Store()
    log = Counter()
    found = []
    if arm not in ("fresh", "extra", "time"):
        for i, (demos, valid, _) in enumerate(source):
            stats = Counter()
            x = solve(Store(), "fresh", domain, demos, stats, rng)
            log["source_work"] += stats["work"]
            log["source_evals"] += stats["evals"]
            check = Work(1, 100000)
            if x and all(
                run_expression(x, e, None, domain, on_op=check.operation) == y
                for e, y in valid
            ):
                found.append(x.pretty())
                t = now()
                if arm != "whole":
                    store.extract_verified_intermediates(
                        x, domain=domain, episode_id=str(i)
                    )
                store.add_structure(
                    x, domain=domain, is_intermediate=False, episode_id=str(i)
                )
                log["consolidate_ns"] += now() - t
            log["source_verify"] += check.spent()
        t = now()
        raw = json.dumps(store.to_dict())
        log["serialize_ns"] = now() - t
        log["bytes"] = len(raw.encode())
        t = now()
        store = Store.from_dict(json.loads(raw))
        log["restore_ns"] = now() - t
    items = [r.expr for r in store.records.values()]
    if arm == "generic":
        items = [scramble(x, rng, domain) for x in items]
    return items, dict(log, solutions=found, acquire_ns=now() - start)


def prepare(items, points, domain, arm):
    t = now()
    w = Work(1, 100000)
    index = {}
    anchors = []
    if arm in ("select", "contract"):
        index = signatures(items, points, domain, w)
        anchors = [(x, k) for k, xs in index.items() for x in xs]
    return index, anchors, dict(build_ns=now() - t, build_ops=w.spent())


def search(items, index, anchors, task, domain, arm, allowance=0):
    start = now()
    demos, valid, audit = task
    factor = {"extra": 2, "time": 100}.get(arm, 1)
    w = Work(96 * factor, 4500 * factor)
    log = Counter()
    ops = ("AND", "OR") if domain == "logic" else ("ADD", "SUB", "MUL", "DIV")
    used = {}

    def acquired():
        selected = items[:8]
        if arm in ("select", "contract"):
            t = now()
            pairs = list(hits(index, demos[:3], anchors, domain, 1, w, log))
            selected = list(
                dict.fromkeys(
                    chain(
                        (x for x, p in pairs),
                        (a for x, p in pairs for op, a, i in p),
                        items[:8],
                    )
                )
            )[:8]
            log["retrieve_ns"] = now() - t
            if arm == "contract":
                for x, path in pairs:
                    candidate = rebuild(path, x)
                    used[candidate] = [x] + [a for _, a, _ in path]
                    yield candidate
        for x in selected:
            used[x] = [x]
            yield x
        for op, x, y in product(ops, selected, selected):
            candidate = E(op, (x, y))
            used[candidate] = [x, y]
            yield candidate

    def count(it):
        for x in it:
            log["generated"] += 1
            yield x

    it = interleaved_candidate_stream(
        count(acquired()),
        count(foundation(domain)),
        mode="reserved_foundational",
        reserved_foundational=16,
        max_total=w.limit,
    )
    answer = None
    parts = []
    try:
        for origin, x in it:
            if allowance and w.evaluated >= 96 and now() - start >= allowance:
                break
            w.charge()
            log[origin] += 1
            if all(
                run_expression(x, e, None, domain, on_op=w.operation) == y
                for e, y in demos
            ):
                answer = x
                parts = used[x] if origin == "acq" else []
                break
    except Exhausted:
        log["exhausted"] = 1
    t = now()
    check = Work(1, 100000)
    valid_fit = bool(
        answer
        and all(
            run_expression(answer, e, None, domain, on_op=check.operation) == y
            for e, y in valid
        )
    )
    ok = valid_fit and all(
        run_expression(answer, e, None, domain, on_op=check.operation) == y
        for e, y in audit
    )
    return dict(
        log,
        work=w.spent(),
        evals=w.evaluated,
        valid=valid_fit,
        correct=ok,
        verify_ns=now() - t,
        verify_ops=check.spent(),
        ns=now() - start,
        answer=answer.pretty() if answer else None,
        used=[x.pretty() for x in parts],
    ), parts


def trial(seed, domain, repeat=0):
    source, tests = workload(seed, domain)
    order = list(ARMS)
    Random(seed + repeat * 100).shuffle(order)
    results = {}
    points = [e for e, _ in source[0][0][:3]]
    for arm in order + ["time"]:
        t = now()
        items, log = acquire(source, domain, arm, Random(seed))
        index, anchors, cost = prepare(items, points, domain, arm)
        allowance = (
            results["contract"]["total_ns"] // len(tests) if arm == "time" else 0
        )
        queries = [
            search(items, index, anchors, task, domain, arm, allowance)
            for task in tests
        ]
        elapsed = now() - t
        results[arm] = dict(
            log,
            **cost,
            total_ns=elapsed,
            items=len(items),
            queries=[q for q, p in queries],
        )
        if arm == "contract" and repeat == 0:
            for (q, parts), task in zip(queries, tests):
                if not parts:
                    continue
                reduced = [x for x in items if not any(includes(x, y) for y in parts)]
                idx, anc, build = prepare(reduced, points, domain, arm)
                q["removed"] = dict(
                    search(reduced, idx, anc, task, domain, arm)[0], **build
                )
    return dict(seed=seed, domain=domain, arms=results)


def run():
    trials = []
    for seed, domain in product(range(81, 86), ("number", "logic")):
        first = trial(seed, domain)
        for i in (1, 2):
            replay = trial(seed, domain, i)
            for arm in ARMS:
                record = first["arms"][arm]
                other = replay["arms"][arm]
                assert [q["answer"] for q in record["queries"]] == [
                    q["answer"] for q in other["queries"]
                ]
                record.setdefault("repeat_ns", []).append(other["total_ns"])
        trials.append(first)
    return dict(
        platform=platform.platform(), python=platform.python_version(), trials=trials
    )


if __name__ == "__main__":
    print(json.dumps(run(), separators=(",", ":")))
