"""Time-dependent problems as data. No domain dispatch in the model."""

from random import Random


def act(name, duration, guards, effects, **fields):
    return dict(id=name, duration=duration, guards=guards, effects=effects, **fields)


def vehicle(opening, closing, arrival=4):
    return dict(
        bounds={"position": [0, 2], "charge": [0, 4]},
        initial={"position": 0, "charge": 2},
        goal=[["position", "eq", 2]],
        deadline=20,
        actions=[
            act(
                "to station",
                arrival,
                [["position", "eq", 0]],
                [["position", "set", 1], ["charge", "add", -2]],
            ),
            act(
                "charge",
                2,
                [["position", "eq", 1], ["charge", "eq", 0]],
                [["charge", "set", 4]],
                earliest=opening,
                latest_finish=closing,
            ),
            act(
                "depart",
                1,
                [["position", "eq", 1], ["charge", "ge", 4]],
                [["position", "set", 2], ["charge", "add", -4]],
            ),
        ],
    )


def fixed():
    yield "closing", vehicle(0, 5), ("infeasible", None)
    yield "waiting", vehicle(8, 13), ("optimal", 11)
    yield "at-open", vehicle(4, 9), ("optimal", 7)
    yield "at-close", vehicle(0, 6), ("optimal", 7)
    yield "past-close", vehicle(0, 3), ("infeasible", None)
    p = vehicle(8, 13)
    p["actions"].append(
        act(
            "later arrival",
            8,
            [["position", "eq", 0]],
            [["position", "set", 1], ["charge", "set", 0]],
        )
    )
    yield "competing arrivals", p, ("optimal", 11)
    p = vehicle(4, 4)
    p["actions"][1]["duration"] = 0
    p["actions"][1]["latest_start"] = 4
    p["actions"].append(act("zero noop", 0, [], []))
    yield "zero at boundary", p, ("optimal", 5)
    p = vehicle(8, 13)
    p["actions"][1]["latest_start"] = 7
    yield "empty window", p, ("infeasible", None)
    p = vehicle(8, 13)
    p["actions"][1]["latest_start"] = 8
    yield "start boundary", p, ("optimal", 11)
    p = vehicle(8, 13)
    p["actions"][1]["enabled"] = None
    yield "optional station", p, ("unknown", None)
    p = vehicle(8, 13)
    p["actions"].append(
        act(
            "optional shortcut",
            1,
            [["position", "eq", 0]],
            [["position", "set", 2]],
            enabled=None,
        )
    )
    yield "optional improvement", p, ("feasible", 11)


def make(seed, family):
    r = Random(seed)
    if family == "charging":
        p = vehicle(r.randint(1, 12), r.randint(4, 19), r.randint(1, 9))
        p["deadline"] = r.randint(8, 20)
        p["actions"][1].update(
            enabled=r.choice([True, True, None]), latest_start=r.randint(6, 15)
        )
        p["actions"].append(
            act(
                "second charger",
                r.randint(0, 5),
                [["position", "eq", 1], ["charge", "eq", 0]],
                [["charge", "set", 4]],
                earliest=r.randint(2, 13),
                latest_finish=r.randint(6, 18),
                enabled=r.choice([True, False, None]),
            )
        )
    elif family == "scheduling":
        p = dict(
            bounds={"a": [0, 1], "b": [0, 1], "resource": [0, 4]},
            initial={"a": 0, "b": 0, "resource": r.randrange(4)},
            deadline=r.randint(5, 18),
            goal=[["b", "eq", 1]],
            actions=[
                act(
                    "first",
                    r.randint(0, 4),
                    [["a", "eq", 0], ["resource", "ge", 2]],
                    [["a", "set", 1], ["resource", "add", -2]],
                    earliest=r.randint(0, 8),
                    latest_finish=r.randint(6, 15),
                ),
                act(
                    "second",
                    r.randint(0, 4),
                    [["b", "eq", 0], ["a", "eq", 1], ["resource", "ge", 2]],
                    [["b", "set", 1], ["resource", "add", -2]],
                    earliest=r.randint(1, 10),
                    latest_start=r.randint(5, 16),
                ),
                act(
                    "restock",
                    r.randint(1, 4),
                    [],
                    [["resource", "add", 3]],
                    earliest=r.randint(0, 8),
                    latest_start=r.randint(5, 14),
                ),
            ],
        )
    else:
        p = dict(
            bounds={"room": [0, 2], "key": [0, 1], "gate": [0, 1]},
            initial={"room": 0, "key": 0, "gate": 0},
            deadline=r.randint(6, 20),
            goal=[["room", "eq", 2]],
            actions=[
                act(
                    "key",
                    r.randint(0, 3),
                    [["room", "eq", 0]],
                    [["key", "set", 1]],
                    earliest=r.randint(0, 6),
                ),
                act(
                    "approach",
                    r.randint(0, 4),
                    [["room", "eq", 0]],
                    [["room", "set", 1]],
                ),
                act(
                    "unlock",
                    r.randint(0, 3),
                    [["room", "eq", 1], ["key", "eq", 1]],
                    [["gate", "set", 1], ["key", "set", 0]],
                    earliest=r.randint(0, 9),
                ),
                act(
                    "cross",
                    r.randint(0, 4),
                    [["room", "eq", 1], ["gate", "eq", 1]],
                    [["room", "set", 2]],
                    earliest=r.randint(3, 12),
                    latest_finish=r.randint(7, 18),
                    enabled=r.choice([True, True, True, None]),
                ),
            ],
        )
    return p
