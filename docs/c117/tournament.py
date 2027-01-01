"""Charge construction, search and independent witness replay in all arms."""

from heapq import heappop, heappush
from itertools import count, product
from statistics import median
from random import Random
import json, time, tracemalloc
from run import load, request
from exact import exact, apply, satisfied, replay
from worlds import act
from kernel import path as shortest_path


def conventional(p, stats, waiting=True):
    # Conventional Dijkstra with free waiting and all actions scanned, independent of the binder.
    initial = tuple(sorted(p["initial"].items()))
    serial = count()
    retained = {initial: 0}
    q = [(0, next(serial), initial, ())]
    stats.update(expanded=0, generated=0, frontier=1)
    while q:
        t, _, encoded, path = heappop(q)
        if retained[encoded] != t:
            continue
        state = dict(encoded)
        if satisfied(state, p["goal"]):
            return ("optimal", t, path, encoded)
        stats["expanded"] += 1
        for a in p["actions"]:
            start = max(t, a.get("earliest", 0)) if waiting else t
            candidate = apply(p, state, a, start, False)
            if candidate is None:
                continue
            nxt, end = candidate
            stats["generated"] += 1
            key = tuple(sorted(nxt.items()))
            if end >= retained.get(key, p["deadline"] + 1):
                continue
            retained[key] = end
            heappush(q, (end, next(serial), key, (*path, (a["id"], start, end))))
        stats["frontier"] = max(stats["frontier"], len(q))
    return ("infeasible",)


def eager(p, stats):
    keys = sorted(p["bounds"])

    def node(t, v):
        return str((t, *v))

    states = list(
        product(*(range(lo, hi + 1) for lo, hi in (p["bounds"][k] for k in keys)))
    )
    edges = []
    witness = {}
    for t in range(p["deadline"] + 1):
        for vector in states:
            state = dict(zip(keys, vector))
            src = node(t, vector)
            if satisfied(state, p["goal"]):
                label = f"goal/{len(witness)}"
                witness[label] = (None, tuple(zip(keys, vector)))
                edges.extend(((src, label, 0), (label, "goal", 0)))
            if t < p["deadline"]:
                edges.append((src, node(t + 1, vector), 1))
            for a in p["actions"]:
                dest = apply(p, state, a, t, False)
                if dest is None:
                    continue
                final, end = dest
                dst = node(end, [final[k] for k in keys])
                if src == dst:
                    continue
                label = f"step/{len(witness)}"
                witness[label] = ((a["id"], t, end), None)
                edges.extend(((src, label, end - t), (label, dst, 0)))
    stats.update(
        vertices=len(states) * (p["deadline"] + 1) + len(witness) + 1, arcs=len(edges)
    )
    result = shortest_path(edges, node(0, [p["initial"][k] for k in keys]), "goal")
    if result is None:
        return ("infeasible",)
    t, names = result
    pairs = [witness[n] for n in names if n in witness]
    return ("optimal", t, tuple(x for x, _ in pairs if x is not None), pairs[-1][1])


def corridor(n, spacing):
    # Ordered progress requires windowed legs. Detours are valid alternatives.
    steps = []
    for i in range(n):
        at = [["loc", "eq", i]]
        for delay in (0, 2):
            steps.append(
                act(
                    f"leg/{i}/{delay}",
                    1 + delay,
                    at,
                    [["loc", "add", 1]],
                    earliest=(i + 1) * spacing - delay,
                    latest_finish=(i + 1) * spacing + 4,
                )
            )
        if i > 0:
            steps.append(act(f"return/{i}", 1, at, [["loc", "add", -1]]))
    return dict(
        bounds={"loc": [0, n]},
        initial={"loc": 0},
        goal=[["loc", "eq", n]],
        actions=steps,
        deadline=(n + 1) * spacing + 5,
    )


def main():
    lib = load()
    from run import plan
    from worlds import fixed

    p = next(p for name, p, _ in fixed() if name == "competing arrivals")
    assert exact(p, wait=False)[0] == 11
    assert conventional(p, {}, waiting=False) == ("infeasible",)
    with open("scaling.jsonl", "w") as out:
        for n, gap in ((4, 4), (8, 12), (12, 24)):
            p = corridor(n, gap)
            baseline = exact(p)

            def run(mode):
                stats = {}
                if mode == "model":
                    ans = lib.solve(request(p), trace=False)["values"]["solution"]
                elif mode == "conventional":
                    ans = conventional(p, stats)
                elif mode == "eager":
                    ans = eager(p, stats)
                else:
                    t, path, state = exact(p, counters=stats)
                    ans = ("optimal", t, path, list(state.items()))
                assert ans[:2] in (("optimal", baseline[0]), ["optimal", baseline[0]])
                replay(p, ans)
                return ans, stats

            for mode in Random(n).sample(
                ["model", "conventional", "eager", "exact"], 4
            ):
                samples = []
                for _ in range(3):
                    t, w = time.process_time_ns(), time.perf_counter_ns()
                    ans, stats = run(mode)
                    samples.append(
                        (time.process_time_ns() - t, time.perf_counter_ns() - w)
                    )
                tracemalloc.start()
                other, _ = run(mode)
                kept, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                assert other == ans
                if mode == "model":
                    measured = []
                    assert plan(p, 10000, measured)[1] == baseline[0]
                    stats = measured[0]
                print(
                    json.dumps(
                        [n, gap, mode, stats, samples, kept, peak, len(json.dumps(ans))]
                    ),
                    file=out,
                )
                print(
                    n,
                    gap,
                    mode,
                    stats,
                    round(median(x[0] for x in samples) / 1e6, 3),
                    round(peak / 1024, 1),
                )


if __name__ == "__main__":
    main()
