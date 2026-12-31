"""Portable signed moment contribution and finite component relations."""

from pathlib import Path
import sys, json

sys.path.append(str(Path(__file__).resolve().parents[1] / "c107"))
from pack import load
from engine import Rule, Binder, Dynamic, Problem, Search
from dataclasses import dataclass
from random import Random
from itertools import product


@dataclass(frozen=True)
class Component:
    identity: str
    assembly: str
    force: int | None
    positions: tuple


@dataclass(frozen=True)
class World:
    components: tuple
    pivots: tuple
    clearance: int
    limit: int
    bypass: bool


def make(seed, arity, split=False, bypass=False):
    r = Random(seed)
    tracks = ((-2, -1, 0), (1, 2), (-2, 0, 2), (-1, 0, 1))
    parts = tuple(
        Component(
            f"item{i}",
            "aux" if split and i % 2 else "main",
            r.randrange(1, 5),
            tracks[i % 4] if arity > 2 else (-2, -1, 0, 1, 2),
        )
        for i in range(arity)
    )
    return World(parts, (-1, 0, 1), r.randrange(1, 4), r.randrange(2, 7), bypass)


def library():
    lib = load()
    definition = dict(
        id="mechanics.signed_moment",
        version=1,
        category="mechanics",
        provenance="supplied idealized mechanics",
        status="supplied_checked",
        scope="Vertical positive N and signed position in dm",
        inputs=[[1, 4], [-2, 2], [-1, 1]],
        dependencies=[],
        body=["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 1], ["arg", 2]]],
        evidence=[[[3, -2, 1], -9], [[4, 2, -1], 12], [[1, 0, 0], 0]],
    )
    lib.import_records([definition])
    return lib


def compile(w):
    if not w.components or len({p.identity for p in w.components}) != len(w.components):
        raise ValueError("component identities must be unique")
    if any(
        not p.positions
        or not set(p.positions) <= set(range(-2, 3))
        or (p.force is not None and (type(p.force) is not int or not 1 <= p.force <= 4))
        for p in w.components
    ):
        raise ValueError("outside component scope")
    if 0 not in w.pivots or not set(w.pivots) <= {-1, 0, 1}:
        raise ValueError("outside fulcrum scope")
    assemblies = sorted({p.assembly for p in w.components})
    # Dense indices exist only in the planner projection. IDs are stable in world data.
    ids = {p.identity: i for i, p in enumerate(w.components)}
    pivot = {a: len(ids) + i for i, a in enumerate(assemblies)}
    finished = len(ids) + len(pivot)
    flag = finished + 1
    domains = (
        tuple(p.positions for p in w.components)
        + (w.pivots,) * len(pivot)
        + ((0, 1), (0, 1))
    )
    initial = tuple(p.positions[0] for p in w.components) + (0,) * len(pivot) + (0, 0)
    measurements = {
        part.identity: len(initial) + i
        for i, part in enumerate(p for p in w.components if p.force is None)
    }
    initial += (None,) * len(measurements)
    domains += ((None,),) * len(measurements)
    rules = []

    def eq(slot, value):
        return ("eq", ("slot", slot), value)

    for p in w.components:
        for x in p.positions:
            rules.append(
                Rule(
                    f"place/{p.identity}/{x}",
                    (finished,),
                    (eq(finished, 0),),
                    ((ids[p.identity], x),),
                )
            )
    for a, slot in pivot.items():
        for x in w.pivots:
            rules.append(
                Rule(f"pivot/{a}/{x}", (finished,), (eq(finished, 0),), ((slot, x),))
            )
    if w.bypass:
        rules.extend(
            [
                Rule("prepare", (finished,), (eq(finished, 0),), ((flag, 1),)),
                Rule("bypass", (flag,), (eq(flag, 1),), ((finished, 1),)),
            ]
        )
    checks = [eq(finished, 0)]
    for a, slot in pivot.items():
        terms = [
            (
                "mechanics.signed_moment",
                (("slot", measurements[p.identity]) if p.force is None else p.force),
                ("slot", ids[p.identity]),
                ("slot", slot),
            )
            for p in w.components
            if p.assembly == a
        ]
        term = 0
        for t in terms:
            term = ("add", term, t)
        checks.append(("eq", term, 0))
    for p in w.components:
        checks.append(("le", ("slot", ids[p.identity]), w.clearance - 1))
        checks.append(("le", 1 - w.clearance, ("slot", ids[p.identity])))
    rules.append(
        Rule(
            "pass",
            tuple(range(finished + 1)) + tuple(measurements.values()),
            tuple(checks),
            ((finished, 1),),
        )
    )
    return tuple(rules), domains, Problem(initial, ((finished, 1),), w.limit, ())


class AggregatingBinder(Binder):
    """Two total scalar expression operators. The finite collection is folded in compile."""

    def evaluate(self, e, state):
        if isinstance(e, tuple) and e[0] in ("add", "le"):
            x = self.evaluate(e[1], state)
            y = self.evaluate(e[2], state)
            self.count["aggregate_calls"] += 1
            if x is None or y is None:
                return None
            return x + y if e[0] == "add" else x <= y
        return super().evaluate(e, state)
