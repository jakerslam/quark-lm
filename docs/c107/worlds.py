"""Supplied laws. Mutable slots are fulcrum, counterweight, cart room, obstacle, sensor."""

from engine import Rule
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class World:
    family: str
    weight: int
    effort: int
    arcs: tuple
    deadline: int
    sensor: object
    width: int
    height: int


def fixture(seed, family):
    r = random.Random(seed)
    arcs = ((0, 1, 3, 5), (1, 2, 4, 5), (0, 2, 2, 3))
    if family == "coupled":
        arcs = ((0, 1, 4, 5), (1, 3, 5, 5), (0, 2, 3, 4), (2, 1, 4, 5), (2, 3, 2, 5))
    return World(
        family,
        r.randint(1, 4),
        r.randint(1, 4),
        arcs,
        r.randint(3, 10),
        None if family == "unknown" else False if family == "closed" else True,
        r.randint(2, 5),
        r.randint(2, 5),
    )


def schema(w, freeze=False):
    rules = []

    def slot(i):
        return ("slot", i)

    def eq(i, value):
        return ("eq", slot(i), value)

    def add(name, reads, checks, writes):
        rules.append(Rule(name, reads, tuple(checks), tuple(writes)))

    if w.family != "clearance":
        for i in (2, 3):
            add(f"pivot/{i}", (2,), [eq(2, 0)], [(0, i)])
        for i in (4, 5, 6):
            add(f"weight/{i}", (2,), [eq(2, 0)], [(1, i)])
    if w.family in ("clearance", "coupled"):
        add("clear", (2, 3), [eq(2, 0), eq(3, 1)], [(3, 0)])
    for j, (u, v, width, height) in enumerate(w.arcs):
        checks = [eq(2, u), ("spatial.rectangle", w.width, w.height, 0, width, height)]
        reads = [2]
        if w.family != "clearance" and v == (3 if w.family == "coupled" else 2):
            # Opposing loads at coordinate zero and counterweight coordinate x.
            checks.extend(
                [
                    eq(4, 1),
                    (
                        "mechanics.balance_at",
                        w.weight,
                        2 if freeze else slot(0),
                        w.effort,
                        4 if freeze else slot(1),
                    ),
                ]
            )
            reads.extend([4] if freeze else [0, 1, 4])
        if w.family in ("clearance", "coupled") and u == 1:
            checks.append(eq(3, 0))
            reads.append(3)
        add(f"move/{j}", tuple(sorted(reads)), checks, [(2, v)])
    goal = 3 if w.family == "coupled" else 2
    initial = (2, 4, 0, 1, None if w.sensor is None else int(w.sensor))
    domains = (
        (2, 3),
        (4, 5, 6),
        tuple(range(goal + 1)),
        (0, 1),
        (None,) if w.sensor is None else (int(w.sensor),),
    )
    return tuple(rules), initial, domains, ((2, goal),)
