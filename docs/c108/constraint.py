"""Exact conventional decomposition for independent assembly placement."""

from itertools import product


def solve(w):
    choices = []
    for name in sorted({part.assembly for part in w.components}):
        group = [part for part in w.components if part.assembly == name]
        permitted = [
            [x for x in part.positions if abs(x) < w.clearance] for part in group
        ]
        best = None
        for xs in product(*permitted):
            for pivot in w.pivots:
                if sum(p.force * x for p, x in zip(group, xs)) != pivot * sum(
                    p.force for p in group
                ):
                    continue
                path = ([f"pivot/{name}/{pivot}"] if pivot else []) + [
                    f"place/{p.identity}/{x}"
                    for p, x in zip(group, xs)
                    if x != p.positions[0]
                ]
                if best is None or len(path) < len(best):
                    best = path
        choices.append(best)
    plans = []
    if all(x is not None for x in choices):
        plans.append([a for xs in choices for a in xs] + ["pass"])
    if w.bypass:
        plans.append(["prepare", "bypass"])
    if not plans:
        return "impossible", None, []
    witness = min(plans, key=len)
    return (
        ("solved", len(witness), witness)
        if len(witness) <= w.limit
        else ("impossible", None, [])
    )
