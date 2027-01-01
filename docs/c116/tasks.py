"""Raw supplied action relationships for charging, scheduling and access."""

import random


def action(name, duration, guards, effects, enabled=True):
    return dict(
        id=name, duration=duration, guards=guards, effects=effects, enabled=enabled
    )


def charging(seed):
    r = random.Random(seed)
    capacity = r.randint(4, 8)
    p = dict(
        bounds={"node": [0, 4], "energy": [0, capacity]},
        initial={"node": 0, "energy": r.randint(1, 4)},
        deadline=r.randint(3, 13),
        goal=[["node", "eq", 4]],
        actions=[],
    )
    for i in range(12):
        a, b = r.sample(range(5), 2)
        e = r.randint(1, capacity)
        p["actions"].append(
            action(
                f"move/{i}",
                r.randint(0, 4),
                [["node", "eq", a], ["energy", "ge", e]],
                [["node", "set", b], ["energy", "add", -e]],
            )
        )
    for at in (1, 2, 3):
        for count in (1, 3):
            p["actions"].append(
                action(
                    f"charge/{at}/{count}",
                    1 + count // 2,
                    [["node", "eq", at]],
                    [["energy", "add", count]],
                    None if seed % 4 == 0 and at == 2 else True,
                )
            )
    return p


def scheduling(seed):
    r = random.Random(seed)
    p = dict(
        bounds={"a": [0, 1], "b": [0, 1], "c": [0, 1], "supply": [0, 5]},
        initial={"a": 0, "b": 0, "c": 0, "supply": r.randint(0, 4)},
        deadline=r.randint(3, 12),
        goal=[["a", "eq", 1], ["b", "eq", 1], ["c", "eq", 1]],
        actions=[],
    )
    for job in "abc":
        for mode in (0, 1):
            p["actions"].append(
                action(
                    f"do/{job}/{mode}",
                    r.randint(1, 4),
                    [[job, "eq", 0]] + ([["a", "eq", 1]] if job == "c" else []),
                    [[job, "set", 1], ["supply", "add", -(r.randint(1, 3) + mode)]],
                )
            )
    p["actions"].append(
        action(
            "replenish", 2, [], [["supply", "add", 2]], None if seed % 5 == 0 else True
        )
    )
    return p


def access(seed):
    return dict(
        bounds={"node": [0, 2], "key": [0, 1], "gate": [0, 1]},
        initial={"node": 0, "key": 0, "gate": 0},
        deadline=seed % 6,
        goal=[["node", "eq", 2]],
        actions=[
            action("pickup", 1, [["node", "eq", 0]], [["key", "set", 1]]),
            action("to gate", 1, [["node", "eq", 0]], [["node", "set", 1]]),
            action("return", 1, [["node", "eq", 1]], [["node", "set", 0]]),
            action(
                "unlock",
                1,
                [["node", "eq", 1], ["key", "eq", 1]],
                [["key", "set", 0], ["gate", "set", 1]],
                None if seed % 4 == 0 else True,
            ),
            action(
                "enter", 1, [["node", "eq", 1], ["gate", "eq", 1]], [["node", "set", 2]]
            ),
        ],
    )


def loop_fixture():
    # Capacity rejects +2 at charge 4. Spend one joule on a returning loop first.
    return dict(
        bounds={"node": [0, 2], "energy": [0, 5]},
        initial={"node": 0, "energy": 4},
        deadline=4,
        goal=[["node", "eq", 2]],
        actions=[
            action(
                "out",
                1,
                [["node", "eq", 0]],
                [["node", "set", 1], ["energy", "add", -1]],
            ),
            action("back", 0, [["node", "eq", 1]], [["node", "set", 0]]),
            action("charge", 1, [["node", "eq", 0]], [["energy", "add", 2]]),
            action(
                "exit",
                1,
                [["node", "eq", 0], ["energy", "ge", 5]],
                [["node", "set", 2], ["energy", "add", -5]],
            ),
            action("noop", 0, [], []),
        ],
    )
