"""Secondary subtraction, utility and procedure tests. Never used to tune primary trials."""

from collections import Counter, defaultdict
from random import Random
from time import perf_counter_ns as now
import json
from itertools import product

from concept.benchmarks.autoresearch_cycle57 import (
    Store,
    acquire,
    prepare,
    search,
    solve,
    workload,
    run_expression,
    Work,
    env,
    PROBES,
)
from concept.benchmarks import autoresearch_cycle56 as old
from concept.benchmarks.cycle56_procedures import attempt
from concept.benchmarks.post53_generator_control import generate
from concept.tokens.abstraction import scoped, structure, generalize, match, infer
from concept.tokens.hierarchical import structural_shape_key
from concept.tokens.recursive_library import encode


def subtract(seed, domain, mode):
    source, tests = workload(seed, domain)
    start = now()
    items, log = acquire(source, domain, "whole", Random(seed))
    if mode == "expand":
        store = Store()
        for i, x in enumerate(items):
            store.extract_verified_intermediates(x, domain=domain, episode_id=str(i))
            store.add_structure(
                x, domain=domain, episode_id=str(i), is_intermediate=False
            )
        items = [r.expr for r in sorted(store.records.values(), key=lambda r: r.key)]
    idx, anchors, cost = prepare(
        items, [e for e, _ in source[0][0][:3]], domain, "contract"
    )
    rows = [search(items, idx, anchors, t, domain, "contract")[0] for t in tests]
    return dict(
        seed=seed,
        domain=domain,
        mode=mode,
        ns=now() - start,
        acquisition=log,
        index=cost,
        correct=sum(q["correct"] for q in rows),
        queries=rows,
    )


def families():
    t = now()
    inputs = ("s", "a")
    groups = defaultdict(list)
    sources = []
    pts = PROBES + [(4, 8), (-2, 6)]
    for i, k in product(range(2), (1, 2, 3)):
        x, _, cost = generate(
            "ordinary", pts, (400, 100000), [p[i] ** 2 + k for p in pts]
        )
        verified = x and all(
            run_expression(x, env(p), None) == p[i] ** 2 + k
            for p in [(0, 7), (8, -5), (-6, 0)]
        )
        sources.append(dict(cost, verified=bool(verified)))
        if verified:
            groups[structure(scoped(x), inputs)].append(scoped(x))
    built = now()
    templates = []
    for group in groups.values():
        if len(group) < 2:
            continue
        template = generalize(group, inputs)
        params = tuple(v for v in template.variables() if v not in inputs)
        if params and all(match(template, x, set(params), {}) for x in group):
            templates.append((template, params))
    finished = now()
    cases = []
    for i, k in product(range(2), (-7, 11, 31)):
        rows = [(env(p), p[i] ** 2 + k) for p in [(8, 3), (4, 7), (2, 5)]]
        answers = []
        clock = now()
        w = Work(100, 100000)
        for template, params in templates:
            status, fit = infer(
                template, inputs, params, rows, None, on_step=w.symbolic
            )
            if status == "unique":
                ok = all(
                    run_expression(template, {**env(p), **fit}, None, on_op=w.operation)
                    == p[i] ** 2 + k
                    for p in product(range(-4, 5), repeat=2)
                )
                answers.append(
                    dict(
                        template=template.pretty(),
                        fit={n: str(y) for n, y in fit.items()},
                        ok=ok,
                    )
                )
        cases.append(
            dict(role=i, offset=k, answers=answers, ns=now() - clock, ops=w.spent())
        )
    return dict(
        sources=sources,
        acquire_ns=built - t,
        consolidate_ns=finished - built,
        templates=[encode(x) for x, _ in templates],
        cases=cases,
    )


def source_bank(seed, idx):
    tasks = list(old.workload(seed, idx))
    store = Store()
    roots = []
    for gen, (domain, demos, valid, audit) in enumerate(tasks[:2], 1):
        x = solve(store, "hier", domain, demos, Counter(), Random(0))
        if not x or not all(run_expression(x, e, None) == y for e, y in valid):
            break
        store.extract_verified_intermediates(x, episode_id=str(gen))
        store.add_structure(x, episode_id=str(gen), is_intermediate=False)
        roots.append(x)
    return roots, [r.expr for r in store.records.values()], tasks


def procedures():
    t = now()
    records = {}
    freq = Counter()
    recent = {}
    for idx in range(30):
        if idx % 5 == 0:
            continue
        roots, _, _ = source_bank(70, idx)
        for x in roots:
            proc = old.mine(x, "number")
            if proc:
                key = proc[0].transform_expr.pretty()
                records.setdefault(key, x)
                freq[key] += 1
                recent[key] = idx
    built = now()
    # Leave the entire evaluation seed range out of utility estimation.
    wins = Counter()
    marginal = Counter()
    for idx in range(30):
        if idx % 5 == 0:
            continue
        _, parts, tasks = source_bank(69, idx)
        _, baseline = attempt("generic", None, parts, tasks[2])
        for k, x in records.items():
            _, log = attempt("derived", x, parts, tasks[2])
            wins[k] += int(log["correct"])
            marginal[k] += (baseline["work"] if log["correct"] else 0) - log["work"]
    calibrated = now()
    results = []
    for seed, idx in product(range(71, 76), range(30)):
        if idx % 5 == 0:
            continue
        start = now()
        _, parts, tasks = source_bank(seed, idx)
        task = tasks[2]
        row = dict(seed=seed, idx=idx, source_ns=now() - start, arms={})
        choices = list(records)
        for mode in (
            "native",
            "generic",
            "random",
            "structural",
            "frequency",
            "recent",
            "wins",
            "marginal",
            "required",
            "ablate",
        ):
            start = now()
            spent = 0
            selected = None
            if mode in ("native", "generic"):
                y, log = attempt(mode, None, parts, task)
            else:
                if mode in ("required", "ablate"):
                    w = Work(96, 4500)
                    possible = []
                    for key in choices:
                        # Cheap prefix filter only. Retain the entire collision set.
                        proposals = old.constrained(
                            [records[key]],
                            parts,
                            task[1][:3],
                            "number",
                            w,
                            Counter(),
                            set(),
                        )
                        if next(proposals, None) is not None:
                            possible.append(key)
                    spent = w.spent()
                    selected = next(
                        iter(possible[1:] if mode == "ablate" else possible), None
                    )
                elif mode == "random":
                    selected = Random(1000 * seed + idx).choice(choices)
                elif mode == "structural":
                    selected = min(
                        choices, key=lambda k: len(structural_shape_key(records[k]))
                    )
                else:
                    scores = dict(
                        frequency=freq, recent=recent, wins=wins, marginal=marginal
                    )[mode]
                    selected = max(choices, key=scores.get)
                if selected:
                    y, log = attempt(
                        "derived", records[selected], parts, task, 4500 - spent
                    )
                else:
                    y, log = None, dict(correct=False, work=0, verification=0)
            log.update(selected=selected, filter_ops=spent, total_ns=now() - start)
            if y and old.mine(y, "number"):
                _, reuse = attempt("derived", y, parts + [y], tasks[3])
                log["transfer"] = bool(log["correct"] and reuse["correct"])
                log["reuse"] = reuse
            row["arms"][mode] = log
        results.append(row)
    return dict(
        build_ns=built - t,
        calibrate_ns=calibrated - built,
        bank={k: x.pretty() for k, x in records.items()},
        wins=wins,
        marginal=marginal,
        results=results,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                families=families(),
                procedures=procedures(),
                subtraction=[
                    subtract(s, d, m)
                    for s, d, m in product(
                        range(81, 86), ("number", "logic"), ("whole", "expand")
                    )
                ],
            ),
            separators=(",", ":"),
        )
    )
