"""Retrospective checks. Never supply audit labels or oracle witnesses to a solver."""

from random import Random
from pathlib import Path
from statistics import median
from itertools import product
from time import perf_counter_ns as now
import json

from concept.benchmarks.autoresearch_cycle57 import (
    workload,
    acquire,
    E,
    run_expression,
    Work,
)


def oracle(seed, domain, arm):
    source, tasks = workload(seed, domain)
    t = now()
    items, acq = acquire(source, domain, arm, Random(seed))
    ops = ("AND", "OR") if domain == "logic" else ("ADD", "SUB", "MUL", "DIV")
    rows = [e for split in tasks[0] for e, _ in split]
    w = Work(100000, 10000000)
    bank = {}
    for x in items + [E(op, (a, b)) for op, a, b in product(ops, items, items)]:
        w.charge()
        vals = tuple(
            run_expression(x, e, None, domain, on_op=w.operation) for e in rows
        )
        if all(isinstance(y, (int, bool)) or hasattr(y, "numerator") for y in vals):
            bank.setdefault(vals, x)
    witnesses = []
    for task in tasks:
        vals = tuple(y for split in task for _, y in split)
        witnesses.append(bank[vals].pretty() if vals in bank else None)
    return dict(
        seed=seed,
        domain=domain,
        arm=arm,
        source_solutions=len(acq["solutions"]),
        examined=w.evaluated,
        work=w.spent(),
        ns=now() - t,
        witnesses=witnesses,
    )


def compare(trials, control):
    def score(arm, seed):
        rows = [x["arms"][arm] for x in trials if x["seed"] == seed]
        return (
            sum(median([r["total_ns"]] + r.get("repeat_ns", [])) for r in rows),
            sum(q["correct"] for r in rows for q in r["queries"]),
        )

    pairs = [(score("contract", s), score(control, s)) for s in range(81, 86)]

    def saving(sample):
        a, b = zip(*sample)
        return 1 - sum(x for x, y in a) * sum(y for x, y in b) / (
            sum(x for x, y in b) * sum(y for x, y in a)
        )

    rng = Random(57)
    bootstrap = sorted(saving(rng.choices(pairs, k=5)) for _ in range(5000))
    return dict(
        control=control,
        pairs=pairs,
        saving=saving(pairs),
        wins=sum(saving([pair]) > 0 for pair in pairs),
        interval=[bootstrap[125], bootstrap[4874]],
    )


def family_lookup(n):
    """Secondary shifted-coordinate probe on synthetic instances of induced templates."""
    from concept.tokens.abstraction import infer, match
    from concept.tokens.anti_unify import ParamVar
    from concept.tokens.recursive_library import decode
    from concept.benchmarks.cycle57_relevance import env

    learned = json.loads(Path("docs/concept_cycle57_followup.json").read_text())[
        "families"
    ]
    templates = [decode(x) for x in learned["templates"]]
    start = now()

    def bind(node, value):
        if isinstance(node, ParamVar):
            return node if node.name in ("s", "a") else value
        if isinstance(node, E):
            return E(node.op, tuple(bind(a, value) for a in node.args))
        return node

    items = [bind(t, v) for t, v in product(templates, range(1, n + 1))]
    Random(57).shuffle(items)
    made = now()
    tables = []
    for t in templates:
        params = tuple(v for v in t.variables() if v not in ("s", "a"))
        index = {}
        for item in items:
            values = {}
            if match(t, item, set(params), values):
                index[tuple(values[p] for p in params)] = item
        tables.append((t, params, index))
    built = now()
    logs = []
    for target in Random(55).sample(items, min(12, len(items))):
        pts = [env(p) for p in ((8, 3), (4, 7), (2, 5), (-11, 0), (3, 8), (6, -3))]
        truth = [(p, run_expression(target, p, None)) for p in pts]
        for mode in ("flat", "family"):
            w = Work(100000, 1000000)
            t0 = now()
            answer = None
            if mode == "flat":
                for x in items:
                    w.charge()
                    if all(
                        run_expression(x, e, None, on_op=w.operation) == y
                        for e, y in truth[:3]
                    ):
                        answer = x
                        break
            else:
                for template, params, index in tables:
                    w.charge()
                    status, fit = infer(
                        template,
                        ("s", "a"),
                        params,
                        truth[:3],
                        None,
                        on_step=w.symbolic,
                    )
                    if status == "unique":
                        answer = index.get(tuple(fit[p] for p in params))
                        if answer is not None:
                            break
            ok = answer is not None and all(
                run_expression(answer, e, None, on_op=w.operation) == y
                for e, y in truth
            )
            logs.append(
                dict(
                    mode=mode,
                    ns=now() - t0,
                    ok=ok,
                    examined=w.evaluated,
                    work=w.spent(),
                )
            )
    return dict(
        items=len(items), make_ns=made - start, index_ns=built - made, logs=logs
    )


def run():
    trials = json.loads(Path("docs/concept_autoresearch_cycle57.json").read_text())[
        "trials"
    ]
    return dict(
        families=[family_lookup(n) for n in (5, 50, 500)],
        oracle=[
            oracle(s, d, a)
            for s, d, a in product(
                range(81, 86), ("number", "logic"), ("whole", "hier")
            )
        ],
        paired=[compare(trials, k) for k in trials[0]["arms"] if k != "contract"],
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
