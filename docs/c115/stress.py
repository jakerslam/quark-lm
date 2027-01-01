"""Conventional exact resource-state comparison on tradeoff-heavy DAGs."""

from heapq import heappop, heappush
from collections import defaultdict
import time, json
from routing import load, replay


def dijkstra(edges, n, budget, cap):
    adj = defaultdict(list)
    for name, u, v, t, e, _ in edges:
        adj[u].append((name, v, t, e))
    q = [(0, 0, "0", ())]
    best = {("0", 0): 0}
    while q:
        t, e, u, path = heappop(q)
        if t != best[u, e]:
            continue
        if u == str(n):
            return t, e, path
        for name, v, dt, de in adj[u]:
            y, z = t + dt, e + de
            if z <= budget and y <= cap and y < best.get((v, z), float("inf")):
                best[v, z] = y
                heappush(q, (y, z, v, (*path, name)))


def main():
    lib = load()
    for layers in (4, 6, 8, 10):
        edges = []
        for i in range(layers):
            coeff = 1 << i
            edges.extend(
                [
                    [f"{i}:time", str(i), str(i + 1), coeff, 0, 0],
                    [f"{i}:power", str(i), str(i + 1), 0, coeff, 0],
                ]
            )
        cap = budget = (1 << layers) // 2
        mark = time.process_time_ns()
        a = lib.call(
            "algorithms.resource_route", edges, "0", str(layers), budget, cap, 0
        )
        end = time.process_time_ns()
        b = dijkstra(edges, layers, budget, cap)
        done = time.process_time_ns()
        assert tuple(a[1:3]) == b[:2]
        replay(("optimal", *b), edges, "0", str(layers), budget, cap, 0)
        print(
            layers,
            tuple(a[1:3]),
            "Pareto ms",
            (end - mark) / 1e6,
            "expanded-state bare ms",
            (done - end) / 1e6,
        )


if __name__ == "__main__":
    main()
