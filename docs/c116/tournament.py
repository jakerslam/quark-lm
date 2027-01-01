"""Matched concrete comparison of state storage and historical graph lowering."""

import json, time, tracemalloc
from statistics import median
from run import load, request
from state_search import plan
from kernel import path
from verify import graph, replay
from tasks import action
from random import Random


def synthetic(locations, capacity):
    actions = []
    band = min(capacity, 7)
    for a in range(locations):
        if a + 1 < locations:
            actions.append(
                action(
                    f"hop/{a}",
                    1,
                    [["node", "eq", a]],
                    [["node", "add", 1], ["energy", "add", -band]],
                )
            )
        if a + 2 < locations:
            actions.append(
                action(
                    f"skip/{a}",
                    2,
                    [["node", "eq", a]],
                    [["node", "add", 2], ["energy", "add", -(band + 1)]],
                )
            )
        if a % 3 == 0:
            for n in (1, 4, 8):
                actions.append(
                    action(
                        f"charge/{a}/{n}",
                        1,
                        [["node", "eq", a]],
                        [["energy", "add", n]],
                    )
                )
    return dict(
        bounds={"node": [0, locations - 1], "energy": [0, capacity]},
        initial={"node": 0, "energy": capacity},
        actions=actions,
        goal=[["node", "eq", locations - 1]],
        deadline=locations * 4,
    )


def lowered(p):
    # Eager raw state compiler plus unchanged historical shortest-route host.
    initial, edges, goals = graph(p, False)
    network = []
    ids = {}

    def state_name(s):
        return "s/" + repr(s)

    for src, transitions in edges.items():
        for cost, dest, name in transitions:
            if src == dest:
                continue
            n = f"edge/{len(ids)}"
            ids[n] = name, dest
            network.append((state_name(src), n, cost))
            network.append((n, state_name(dest), 0))
    for s in goals:
        network.append((state_name(s), "goal", 0))
    r = path(network, state_name(initial), "goal")
    if r is None or r[0] > p["deadline"]:
        return ("infeasible",), len(network)
    t, witness = r
    chosen = [ids[x] for x in witness if x in ids]
    final = chosen[-1][1] if chosen else initial
    return (
        "optimal",
        t,
        tuple(n for n, _ in chosen),
        tuple(zip(sorted(p["bounds"]), final)),
    ), len(network)


def run(p, mode):
    stats = []
    if mode == "eager":
        result, arcs = lowered(p)
        stats = [dict(arcs=arcs)]
    else:
        result = plan(p, 100000, stats, histories=mode == "history")
    if len(result) > 1:
        replay(p, result)
    return result, stats


def main():
    full = load()
    with open("scaling.jsonl", "w") as log:
        for n, cap in ((12, 20), (24, 32), (48, 48)):
            p = synthetic(n, cap)
            reference, _ = run(p, "eager")
            assert reference[0] == "optimal"
            assert full.solve(request(p), trace=False)["values"]["solution"][
                :2
            ] == list(reference[:2])
            for mode in Random(n).sample(["eager", "parent", "history"], 3):
                samples = []
                for _ in range(5):
                    t, w = time.process_time_ns(), time.perf_counter_ns()
                    answer, stats = run(p, mode)
                    samples.append(
                        (time.process_time_ns() - t, time.perf_counter_ns() - w)
                    )
                    assert answer[:2] == reference[:2]
                tracemalloc.start()
                measured, _ = run(p, mode)
                retained, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                assert measured == answer
                size = len(json.dumps(answer))
                row = [n, cap, mode, answer, stats, samples, retained, peak, size]
                print(json.dumps(row), file=log)
                print(
                    n,
                    cap,
                    mode,
                    stats,
                    "CPU ms",
                    round(median(x[0] for x in samples) / 1e6, 3),
                    "peak KiB",
                    round(peak / 1024, 1),
                )


if __name__ == "__main__":
    main()
