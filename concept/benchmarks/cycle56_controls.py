"""Secondary controls, matched search allowance and utility probes."""

from random import Random
from collections import Counter, defaultdict
import json
from time import perf_counter_ns as now
from fractions import Fraction as F
from pathlib import Path

from concept.benchmarks.autoresearch_cycle56 import (
    E,
    Store,
    ARMS,
    workload,
    trajectory,
    foundation,
    solve,
    includes,
    Work,
    run_expression,
    interleaved_candidate_stream,
)


def matched_time(task, allowance):
    start = now()
    domain, demos, valid, audit = task
    w = Work(100000, 1000000)
    result = None
    # Grant the full factual episode duration to search alone, at least 96 slots.
    for _, expr in interleaved_candidate_stream(
        [], foundation(domain), max_total=w.limit
    ):
        if w.evaluated >= 96 and now() - start >= allowance:
            break
        w.charge()
        if all(
            run_expression(expr, e, None, domain, on_op=w.operation) == y
            for e, y in demos
        ):
            result = expr
            break
    search = now() - start
    correct = result is not None and all(
        run_expression(result, e, None, domain, on_op=w.operation) == y
        for e, y in valid + audit
    )
    return dict(
        correct=correct,
        evals=w.evaluated,
        work=w.spent(),
        ns=now() - start,
        search_ns=search,
    )


def replay(trials):
    totals = defaultdict(Counter)
    for trial in trials:
        seed, idx = trial["seed"], trial["index"]
        rerun = trajectory(seed, idx)
        for gen, task in enumerate(workload(seed, idx)):
            for arm in ARMS:
                row = rerun["arms"][arm][gen]
                original = trial["arms"][arm][gen]
                for key in (
                    "correct",
                    "expr",
                    "valid",
                    "work",
                    "proposals",
                    "evals",
                    "reused",
                ):
                    assert original.get(key) == row.get(key)
                totals[f"{seed}/{arm}"].update(
                    dict(ns=row["ns"], correct=row["correct"])
                )
            c = rerun["arms"]["constraint"][gen]
            totals[f"{seed}/matched"].update(matched_time(task, c["ns"]))
    return totals


def utility(trials):
    # Estimate conditional utility on two calibration seeds only.
    start = now()
    counts, benefit = Counter(), Counter()
    for trial in trials:
        if trial["seed"] > 72:
            continue
        rows = trial["arms"]["constraint"]
        for parent, child in zip(rows, rows[1:]):
            if "ablation" not in child:
                continue
            key = parent["expr"]
            counts[key] += 1
            benefit[key] += int(child["correct"]) - int(child["ablation"]["correct"])
    calibration = now() - start
    totals = {}
    for mode in ("utility", "frequency", "recent", "simple", "random"):
        start = now()
        tally = Counter()
        for trial in trials:
            seed, idx = trial["seed"], trial["index"]
            if seed < 73:
                continue
            store = Store()
            for gen, (domain, demos, valid, audit) in enumerate(workload(seed, idx), 1):
                rng = Random(seed * 1000 + idx + gen)

                def rank(r):
                    if mode == "utility":
                        return benefit[r.key] / (counts[r.key] + 1)
                    if mode == "recent":
                        return int(r.source_episodes[-1])
                    if mode == "frequency":
                        return r.support_count
                    if mode == "simple":
                        return -r.node_count
                    return rng.random()

                short = sorted(store.records.values(), key=rank, reverse=True)[:1]
                active = Store()
                for r in short:
                    active.add_structure(
                        r.expr,
                        domain=domain,
                        episode_id="1",
                        is_intermediate=r.is_intermediate,
                    )
                stat = Counter()
                x = solve(active, "constraint", domain, demos, stat, rng)
                ok = bool(
                    x and all(run_expression(x, e, None, domain) == y for e, y in valid)
                )
                if ok and gen < 4:
                    store.extract_verified_intermediates(
                        x, domain=domain, episode_id=str(gen)
                    )
                    store.add_structure(
                        x, domain=domain, episode_id=str(gen), is_intermediate=False
                    )
                tally["correct"] += int(
                    ok
                    and all(run_expression(x, e, None, domain) == y for e, y in audit)
                )
                tally["work"] += stat["work"]
                tally["unused"] += int(
                    bool(short) and not (ok and includes(x, short[0].expr))
                )
            tally["merges"] += store.dedup_merges
        totals[mode] = dict(tally, ns=now() - start)
    return dict(
        calibration_ns=calibration, observations=sum(counts.values()), results=totals
    )


def stress(hard=True):
    logs = []
    # Synthetic distractions are untrusted proposals, never production knowledge.
    for n in (0, 10, 100, 1000):
        for position in ("first", "last"):
            start = now()
            store = Store()
            s, a = E("VAR", ("s",)), E("VAR", ("a",))
            useful = E("MUL", (E("MUL", (a, a)), a))
            items = [
                E("MUL", (E("MUL", (a, a)), E("CONST", (i + 5,)))) for i in range(n)
            ]
            if not hard:
                useful = E("MUL", (a, a))
                items = [E("ADD", (s, E("CONST", (i + 5,)))) for i in range(n)]
            items.insert(0 if position == "first" else n, useful)
            for x in items:
                store.add_structure(x, episode_id="1")
            raw = json.dumps(store.to_dict())
            restored = Store.from_dict(json.loads(raw))
            build = now() - start
            demos = [
                (
                    {"s": F(i), "a": F(i * i - 3)},
                    F(i * (i * i - 3) ** (3 if hard else 2)),
                )
                for i in range(1, 11)
            ]
            for stage, bank in (("before", store), ("restored", restored)):
                stat = Counter()
                expr = solve(bank, "constraint", "number", demos, stat, Random(0))
                ok = expr and all(
                    run_expression(expr, {"s": F(i), "a": F(j)}, None)
                    == i * j ** (3 if hard else 2)
                    for i in (-2, 4, 7)
                    for j in (1, -5, 3)
                )
                logs.append(
                    dict(
                        stat,
                        stage=stage,
                        n=n,
                        placement=position,
                        bytes=len(raw.encode()),
                        build_ns=build,
                        correct=bool(ok),
                        ns=now() - start,
                    )
                )
    return logs


if __name__ == "__main__":
    data = json.loads(Path("docs/concept_autoresearch_cycle56.json").read_text())[
        "trials"
    ]
    print(
        json.dumps(
            dict(
                repeats=[replay(data) for _ in range(3)],
                utility=utility(data),
                stress=stress(),
                easy=stress(False),
            ),
            indent=1,
        )
    )
