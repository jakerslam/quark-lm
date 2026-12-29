"""Synthetic interference and retrieval-only diagnostics."""

from collections import Counter
from itertools import islice, product
import json
import resource
import sys
from random import Random
from time import perf_counter_ns as now
from concept.benchmarks.cycle57_relevance import (
    S,
    A,
    PROBES,
    E,
    env,
    signatures,
    hits,
    resolve,
    Work,
    run_expression,
)
from concept.tokens.recursive_library import encode, decode
from concept.tokens.hierarchical import (
    HierarchicalStructureStore as Store,
    ContextualRelevanceStore,
    GoalConditionedActivator,
    structural_shape_key,
    context_key,
    infer_observable_context,
)


def library(seed, n, original=False):
    rng = Random(seed)
    v = A if original or seed % 2 else S
    other = S if v == A else A
    sq = E("MUL", (v, v))
    cube = E("MUL", (sq, v))
    items = []

    def k(i):
        return E("CONST", (i,))

    for i in range(n):
        t = k(i + 5)
        if original:
            x = E("MUL", (sq, t))
        elif i == 0:
            # Identical on the three probes but different elsewhere.
            diff = [E("SUB", (S, k(p[0]))) for p in PROBES]
            x = E("ADD", (cube, E("MUL", (diff[0], E("MUL", tuple(diff[1:]))))))
        else:
            kind = i % 6
            if kind == 0:
                x = E("DIV", (sq, E("SUB", (other, k(i % 11 - 5)))))
                x = E("ADD", (x, t))
            elif kind == 1:
                x = E("MUL", (sq, t))
            elif kind == 2:
                x = E("MUL", (E("ADD", (v, t)), v))
            elif kind == 3:
                x = E("SUB", (t, other))
            elif kind == 4:
                x = E("MUL", (E("MUL", (v, other)), t))
            else:
                x = E("ADD", (cube, E("MUL", (E("SUB", (S, k(2))), t))))
        items.append(x)
    items.append(cube)
    rng.shuffle(items)
    return items, cube, other


def examples(v, kind):
    def y(s, a):
        u, b = (a, s) if v == A else (s, a)
        return {
            "direct": u**3,
            "one": b * u**3,
            "two": u + b * u**3,
            "shift": b * u**3,
        }[kind]

    coords = PROBES + [(7, 3), (1, -4), (-2, 5), (4, 6)]
    if kind == "shift":
        coords = [(s + 8, a + 6) for s, a in coords]
    return [
        [(env(p), y(*p)) for p in pts]
        for pts in (coords, product((-7, 0, 3, 8), (-6, -1, 2, 7)))
    ]


def index_trial(items, points):
    w = Work(1, 100000000)
    start = now()
    cut = max(0, len(items) - max(1, len(items) // 10))
    table = signatures(islice(items, cut), points, "number", w)
    built = now()
    tail = signatures(islice(items, cut, None), points, "number", w)
    for key, xs in tail.items():
        table[key].extend(xs)
    end = now()
    size = sys.getsizeof(table) + sum(
        sys.getsizeof(k) + sys.getsizeof(v) + sum(map(sys.getsizeof, k))
        for k, v in table.items()
    )
    return table, dict(
        build_ns=built - start,
        append_ns=end - built,
        entries=len(table),
        build_ops=w.spent(),
        approx_index_bytes=size,
    )


def query(mode, items, cube, demos, held, table, store, history, seed):
    t = now()
    w = Work(96, 10000000)
    log = Counter()
    anchors = [(a, tuple(e[a.args[0]] for e, _ in demos[:3])) for a in (S, A)]
    pairs = None
    if mode in ("direct", "one", "two", "scan"):
        if mode == "scan":
            table = signatures(items, [e for e, _ in demos[:3]], "number", w)
            log["scanned"] = len(items)
        elif [e for e, _ in demos[:3]] != list(map(env, PROBES)):
            table = {}
        depth = {"direct": 0, "one": 1, "two": 2, "scan": 1}[mode]
        pairs = list(hits(table, demos[:3], anchors, "number", depth, w, log))
        parts = list(dict.fromkeys(x for x, _ in pairs))
    elif mode in ("indexed_exact", "fixed", "contextual", "contextual_relational"):
        result = GoalConditionedActivator(store, history).activate(
            demos, ("s", "a"), mode=mode
        )
        parts = result.selected
        log["scanned"] = result.candidates_scanned
    else:
        if mode == "random":
            parts = Random(seed + 301).sample(items, min(8, len(items)))
        elif mode == "recent":
            parts = items[-8:][::-1]
        elif mode == "historical":
            parts = sorted(
                items, key=lambda x: -history.global_stats.get(x.pretty(), [0])[0]
            )[:8]
            log["scanned"] = len(items)
        elif mode == "frequency":
            parts = sorted(
                items, key=lambda x: -store.records[x.pretty()].support_count
            )[:8]
            log["scanned"] = len(items)
        elif mode == "simple":
            parts = sorted(items, key=lambda x: store.records[x.pretty()].node_count)[
                :8
            ]
            log["scanned"] = len(items)
        elif mode == "canonical":
            unique = {}
            for x in items:
                unique.setdefault(structural_shape_key(x), x)
                log["scanned"] += 1
                if len(unique) == 8:
                    break
            parts = list(unique.values())
        elif mode == "role":
            parts = []
            for rec in store.records.values():
                log["scanned"] += 1
                if rec.domain == "number" and rec.vars <= set(demos[0][0]):
                    parts.append(rec.expr)
                if len(parts) == 8:
                    break
        else:
            parts = sorted(items[:32], key=lambda x: x.pretty())[:8]
            log["scanned"] = min(32, len(items))
    lookup = now() - t
    if pairs is None:
        pairs = [(x, ()) for x in parts] + [
            (x, ((op, v, side),))
            for v in (S, A)
            for op in ("ADD", "SUB", "MUL", "DIV")
            for side in ((0, 1) if op in ("SUB", "DIV") else (1,))
            for x in parts
        ]
    resolve(islice(pairs, 96), demos, held, "number", w, log)
    elapsed = now() - t
    # The target identifier is used only after execution for scoring.
    rank = parts.index(cube) + 1 if cube in parts else None
    return dict(
        log,
        mode=mode,
        rank=rank,
        activated=len(parts),
        precision=int(bool(rank)) / max(1, len(parts)),
        lookup_ns=lookup,
        ns=elapsed,
    )


def trial(seed, n, original=False):
    t = now()
    items, cube, other = library(seed, n, original)
    generated = now()
    raw = json.dumps([encode(x) for x in items], separators=(",", ":"))
    saved = now()
    items = [decode(x) for x in json.loads(raw)]
    loaded = now()
    points = list(map(env, PROBES))
    table, cost = index_trial(items, points)
    cost.update(
        generate_ns=generated - t,
        serialize_ns=saved - generated,
        restore_ns=loaded - saved,
        bytes=len(raw.encode()),
        cold_ns=now() - t,
    )
    store = history = None
    if n <= 10000:
        start = now()
        store = Store()
        history = ContextualRelevanceStore()
        for i, x in enumerate(items):
            store.add_structure(x, episode_id=str(i))
        cost["store_ns"] = now() - start
        start = now()
        for i, x in enumerate(items[:8]):
            # Earlier direct tasks, not labels for any current target.
            values = [(e, run_expression(x, e, None)) for e in points]
            if all(isinstance(y, int) or hasattr(y, "numerator") for _, y in values):
                key = context_key(infer_observable_context(values, ("s", "a")))
                history.record_outcome(
                    key,
                    x.pretty(),
                    contributed=True,
                    episode_id=str(i),
                    shape_key=structural_shape_key(x),
                )
                store.add_structure(x, episode_id=f"past{i}")
        cost["history_ns"] = now() - start
    logs = []
    for kind in ("direct", "one", "two", "shift"):
        demos, held = examples(cube.args[1], kind)
        modes = ["direct", "one", "two"]
        if n <= 10000 and kind in ("one", "shift"):
            modes += [
                "scan",
                "bounded",
                "indexed_exact",
                "fixed",
                "contextual",
                "contextual_relational",
                "role",
                "canonical",
                "historical",
                "random",
                "recent",
                "frequency",
                "simple",
            ]
        for mode in modes:
            rows = [
                query(mode, items, cube, demos, held, table, store, history, seed)
                for _ in range(3 if mode in ("direct", "one", "two") else 1)
            ]
            log = rows[0]
            log["repeat_ns"] = [r["ns"] for r in rows]
            logs.append(dict(log, kind=kind))
    return dict(
        seed=seed,
        n=n,
        original=original,
        cost=cost,
        peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        queries=logs,
    )


if __name__ == "__main__":
    for seed in range(81, 86):
        for n in (0, 10, 100, 1000, 10000):
            print(json.dumps(trial(seed, n)), flush=True)
    for n in (0, 10, 100, 1000):
        print(json.dumps(trial(81, n, True)), flush=True)
    print(json.dumps(trial(81, 100000)), flush=True)
