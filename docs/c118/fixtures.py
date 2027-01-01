"""Authors supply transition laws and bounds, without a solution sequence."""

from random import Random


def act(name, dt, guards, effects, **fields):
    return dict(id=name, duration=dt, guards=guards, effects=effects, **fields)


def merge(release=6, energy=4):
    return dict(
        bounds={"loc": [0, 2], "energy": [0, 8]},
        initial={"loc": 0, "energy": energy},
        deadline=10,
        goal=[["loc", "eq", 2]],
        idle={"energy": -1},
        actions=[
            act("early", 2, [["loc", "eq", 0]], [["loc", "set", 1]]),
            act("late", 5, [["loc", "eq", 0]], [["loc", "set", 1]]),
            act(
                "exit",
                1,
                [["loc", "eq", 1], ["energy", "ge", 3]],
                [["loc", "set", 2], ["energy", "add", -3]],
                earliest=release,
            ),
        ],
    )


def generate(seed, family):
    r = Random(seed)
    if family == "transport":
        p = merge(r.randint(3, 9), r.randint(2, 8))
        p["deadline"] = r.randint(6, 13)
        p["actions"][2]["latest_finish"] = r.randint(6, 13)
        p["actions"].append(
            act(
                "recharge",
                r.randint(0, 3),
                [["loc", "eq", 1]],
                [["energy", "add", 2]],
                earliest=r.randint(2, 9),
                latest_start=r.randint(5, 11),
                enabled=r.choice([True, None, False]),
            )
        )
        return p
    if family == "scheduling":
        return dict(
            bounds={"prepare": [0, 1], "done": [0, 1], "fuel": [0, 8]},
            initial={"prepare": 0, "done": 0, "fuel": r.randint(2, 8)},
            deadline=r.randint(6, 14),
            goal=[["done", "eq", 1]],
            idle={"fuel": -1},
            actions=[
                act(
                    "refill",
                    r.randint(1, 4),
                    [],
                    [["fuel", "set", 8]],
                    latest_start=r.randint(0, 6),
                ),
                act(
                    "prepare",
                    r.randint(0, 3),
                    [["prepare", "eq", 0], ["fuel", "ge", 1]],
                    [["prepare", "set", 1], ["fuel", "add", -1]],
                    earliest=r.randint(0, 7),
                ),
                act(
                    "run",
                    r.randint(0, 4),
                    [["prepare", "eq", 1], ["fuel", "ge", 3]],
                    [["done", "set", 1], ["fuel", "add", -3]],
                    earliest=r.randint(4, 11),
                    latest_finish=r.randint(7, 14),
                    enabled=r.choice([True, True, None]),
                ),
            ],
        )
    return dict(
        bounds={
            "position": [0, 1],
            "seal": [0, 1],
            "charge": [0, 8],
            "cooling": [0, 8],
        },
        initial={
            "position": 0,
            "seal": 0,
            "charge": r.randint(3, 8),
            "cooling": r.randint(3, 8),
        },
        deadline=r.randint(6, 12),
        goal=[["position", "eq", 1]],
        idle={"charge": -1, "cooling": -1},
        actions=[
            act(
                "authorize",
                r.randint(0, 4),
                [["seal", "eq", 0], ["charge", "ge", 1]],
                [["charge", "add", -1], ["seal", "set", 1]],
                earliest=r.randint(0, 5),
            ),
            act(
                "enter",
                r.randint(0, 3),
                [["seal", "eq", 1], ["charge", "ge", 2], ["cooling", "ge", 2]],
                [["position", "set", 1]],
                earliest=r.randint(2, 10),
                latest_finish=r.randint(7, 12),
                enabled=r.choice([True, True, None]),
            ),
        ],
    )
