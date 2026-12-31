"""Finite relation rows and local action templates. No search or plan selection."""

from dataclasses import dataclass
from collections import Counter
from planner import Action, Problem


@dataclass(frozen=True)
class Row:
    kind: str
    identity: str
    guards: tuple
    requires: tuple
    writes: tuple
    duration: int = 1
    earliest: int = 0
    latest: int | None = None


def ground(rows, initial, goal, deadline, lib, *, remove=None, memo=True, flat=False):
    actions = []
    count = Counter(available=len(rows))
    cache = {}
    for row in rows:
        count["inspected"] += 1
        if not flat and row.kind not in ("balance", "slide", "orient"):
            count["deferred_type"] += 1
            continue
        count["considered"] += 1
        if row.kind == remove:
            count["removed"] += 1
            continue
        for name, args in row.guards:
            if name == remove:
                continue
            key = name, args
            if memo and key in cache:
                count["reused"] += 1
                good = cache[key]
            else:
                count["calls"] += 1
                count[f"call:{name}"] += 1
                good = lib.call(name, *args)
                cache[key] = good
            if not good:
                count[f"reject:{name}"] += 1
                break
        else:
            count["activated"] += 1
            actions.append(
                Action(
                    row.identity,
                    row.requires,
                    row.writes,
                    row.duration,
                    row.earliest,
                    row.latest,
                )
            )
    return Problem(initial, goal, deadline, tuple(actions)), dict(count)
