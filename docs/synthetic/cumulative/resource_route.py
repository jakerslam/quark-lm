"""Exact label-setting with nonnegative additive costs and optional observations."""

from collections import defaultdict
from bisect import bisect_left, bisect_right
from heapq import heappop, heappush
from itertools import count


def validate_edges(edges):
    if not isinstance(edges, (tuple, list)):
        raise ValueError("resource graph must be a sequence of edges")
    seen = set()
    for row in edges:
        if not isinstance(row, (list, tuple)) or len(row) != 6:
            raise ValueError(
                "expected [id, source, target, seconds, joules, clearance]"
            )
        key, a, b, t, e, w = row
        if any(type(x) is not str for x in (key, a, b)) or key in seen:
            raise ValueError("unique string edge and endpoint identities required")
        if any(x is not None and (type(x) is not int or x < 0) for x in (t, e, w)):
            raise ValueError(
                "costs and aperture must be nonnegative integers or unknown"
            )
        seen.add(key)
    return edges


def search(graph, source, target, budget, deadline):
    """Return a quickest feasible label; energy breaks ties."""
    serial = count()
    queue = [(0, 0, next(serial), source, ())]
    frontier = defaultdict(list)
    frontier[source].append((0, 0))
    while queue:
        elapsed, used, _, node, path = heappop(queue)
        labels = frontier[node]
        slot = bisect_left(labels, (used, elapsed))
        if slot == len(labels) or labels[slot] != (used, elapsed):
            continue
        if node == target:
            return elapsed, used, path
        for edge, dest, dt, de in graph.get(node, ()):
            new_time, new_used = elapsed + dt, used + de
            if new_time > deadline or new_used > budget:
                continue
            labels = frontier[dest]
            # Energy increases and time strictly decreases along this frontier.
            # One predecessor suffices to test dominance. Dominated successors
            # form a contiguous slice, located by the opposite time ordering.
            pos = bisect_left(labels, (new_used, -1))
            if pos and labels[pos - 1][1] <= new_time:
                continue
            if (
                pos < len(labels)
                and labels[pos][0] == new_used
                and labels[pos][1] <= new_time
            ):
                continue
            stop = bisect_right(labels, -new_time, lo=pos, key=lambda label: -label[1])
            labels[pos:stop] = [(new_used, new_time)]
            heappush(queue, (new_time, new_used, next(serial), dest, (*path, edge)))
    return None


def constrained_route(edges, source, target, budget, deadline, width):
    validate_edges(edges)
    if type(budget) is not int or type(deadline) is not int or budget < 0 or width < 0:
        raise ValueError(
            "integer budget and deadline, nonnegative budget and width required"
        )
    if deadline < 0:
        return ("infeasible",)
    known = defaultdict(list)
    uncertain = []
    for key, a, b, t, e, w in edges:
        if w is not None and w < width:
            continue
        if t is None or e is None or (w is None and width > 0):
            uncertain.append(
                (a, (key, b, t if t is not None else 0, e if e is not None else 0))
            )
        else:
            known[a].append((key, b, t, e))
    witness = search(known, source, target, budget, deadline)
    if not uncertain:
        return ("infeasible",) if witness is None else ("optimal", *witness)
    for a, edge in uncertain:
        known[a].append(edge)
    optimistic = search(known, source, target, budget, deadline)
    if optimistic is None:
        return ("infeasible",)
    if witness is None:
        return ("unknown",)
    return ("optimal" if witness[:2] == optimistic[:2] else "feasible", *witness)
