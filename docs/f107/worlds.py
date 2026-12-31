"""Declarative finite track fixtures. Slots are selected ID, room, turn, released, sensor."""

import random
from dataclasses import dataclass, replace
from mechanics import model
from relations import Row


@dataclass(frozen=True)
class World:
    objects: tuple
    weights: tuple
    tracks: tuple
    end: int
    deadline: int
    interlock: bool
    inspection: object = True


def fixture(seed, family):
    r = random.Random(seed)
    items = tuple(
        (
            r.randint(1, 4),
            r.randint(2, 6),
            r.randint(2, 6),
            r.randint(1, 3),
            r.randrange(2),
        )
        for _ in range(4)
    )
    weights = tuple((r.randint(1, 8), r.randint(1, 5)) for _ in range(6))
    # Positive control is physically feasible at the interlock, not necessarily on the route.
    if seed % 3 == 0:
        weights = weights + ((items[0][2], 2),)
    edges = [(0, 1), (1, 3), (0, 2), (2, 3), (2, 1)]
    if family == "reconnect":
        edges = [(0, 2), (2, 1), (1, 2), (1, 4), (2, 3), (3, 4), (0, 3)]
    tracks = tuple(
        (
            u,
            v,
            r.randint(2, 7),
            r.randint(2, 7),
            r.randint(2, 8),
            r.randint(1, 3),
            r.randint(0, 3),
            r.randint(5, 13),
        )
        for u, v in edges
    )
    if seed % 4 == 0:
        tracks = tuple(
            (u, v, 8, 8, 8, dt, opened, 13)
            for u, v, w, h, force, dt, opened, closed in tracks
        )
    return World(
        items,
        weights,
        tracks,
        4 if family == "reconnect" else 3,
        r.randint(6, 15),
        family != "route",
        None if family == "unknown" else True,
    )


def configuration(world, family, noise=0, collision=0):
    w = world
    rows = []
    for i, (width, height, load, friction, tag) in enumerate(w.objects):
        rows.append(
            Row(
                "orient",
                f"choose/{i}",
                (("objects.admissible", (tag, 1, load, 6)),),
                ((0, -1),),
                ((0, i),),
            )
        )
        for j, (effort, arm) in enumerate(w.weights):
            rows.append(
                Row(
                    "balance",
                    f"balance/{i}/{j}",
                    (("mechanics.equilibrium", (effort, arm, load, 2)),),
                    ((0, i), (1, 0), (3, 0), (4, 1)),
                    ((3, 1),),
                    2,
                )
            )
    for rotation in (0, 1):
        rows.append(
            Row(
                "orient", f"turn/{rotation}", (), ((2, rotation),), ((2, 1 - rotation),)
            )
        )
    if family != "balance":
        for j, (u, v, width, height, force, dt, opened, closed) in enumerate(w.tracks):
            for i, (a, b, load, friction, tag) in enumerate(w.objects):
                for rotation in (0, 1):
                    pre = ((0, i), (1, u), (2, rotation))
                    if w.interlock and v == w.end:
                        pre += ((3, 1),)
                    guards = (
                        ("spatial.rectangle", (a, b, rotation, width, height)),
                        ("mechanics.traction", (load, friction, force)),
                        ("temporal.window", (opened, dt, closed)),
                    )
                    rows.append(
                        Row(
                            "slide",
                            f"move/{j}/{i}/{rotation}",
                            guards,
                            pre,
                            ((1, v),),
                            dt,
                            opened,
                            closed,
                        )
                    )
    rows.extend(Row("metadata", f"unused/{i}", (), (), ()) for i in range(noise))
    rows.extend(
        Row(
            "balance",
            f"decoy/{i}",
            (("mechanics.equilibrium", (1, 1, 8, 8)),),
            ((3, 0),),
            ((3, 1),),
        )
        for i in range(collision)
    )
    return (
        rows,
        (-1, 0, 0, 0, None if w.inspection is None else int(w.inspection)),
        ((3, 1),) if family == "balance" else ((1, w.end),),
        w.deadline,
    )
