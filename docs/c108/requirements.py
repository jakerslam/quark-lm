"""Portable exact preimage pattern and small capability probes."""

import json
from dataclasses import replace
from itertools import product
from pathlib import Path
from model import Component, World, compile, library, AggregatingBinder, make
from engine import Action, Problem, Dynamic
from oracle import evaluate
from regression import Investigation, regress
from reference import solve, replay


def transfer():
    lib = library()
    rules, domains, p = compile(make(2, 3, True, True))
    b = AggregatingBinder(rules, domains, lib, "projected")
    bridge = next(a for a in b.materialize() if a.name == "bypass")
    source, needed = bridge.requires[0]
    target, value = bridge.writes[0]
    local = regress(((target, value),), bridge)
    assert local == ((source, needed),)
    artifact = dict(
        id="requirements.unit_setter.v1",
        format=1,
        origin="derived from mechanical bypass transition",
        scope="single effect, single Boolean precondition on distinct slot and exact one-literal goal; unit untimed",
        dependencies=["constant-write", "conjunctive-equality", "unit-cost"],
        roles=["requires", "writes"],
        result="requires",
        evidence=[list(local[0])],
    )
    path = Path("requirement.json")
    path.write_text(json.dumps(artifact, indent=2) + "\n")
    restored = json.loads(path.read_text())
    assert restored == artifact

    def instantiate(a, goal):
        if (
            (a.duration, a.earliest, a.latest) != (1, 0, None)
            or len(a.requires) != 1
            or len(a.writes) != 1
            or goal != a.writes
        ):
            return None
        ((s, u),) = a.requires
        ((d, v),) = a.writes
        if s == d or u not in (0, 1) or v not in (0, 1):
            return None
        return getattr(a, restored["result"])

    verified = 0
    for source, target in product(range(3), repeat=2):
        if source == target:
            continue
        for u, v in product((0, 1), repeat=2):
            a = Action("activate", ((source, u),), ((target, v),))
            sub = instantiate(a, a.writes)
            assert sub == regress(a.writes, a)
            for state in product((0, 1), repeat=3):
                assert all(state[i] == n for i, n in sub) == (state[source] == u)
                verified += 1
    for case in range(16):
        # Scheduling model. Prepare a distinct resource before completing a job.
        s, d = sorted({0, 1, 2} - {case % 3})
        ready = (case // 3) % 2
        done = (case // 6) % 2
        job = Action("finish", ((s, ready),), ((d, done),))
        plan = Action("prepare", (), ((s, ready),))
        initial = [0] * 3
        initial[s] = 1 - ready
        initial[d] = 1 - done
        p = Problem(tuple(initial), job.writes, 3, (job, plan))
        pattern = instantiate(job, p.goal)
        with_import = Investigation(
            p, reuse={(p.goal, job.requires, job.writes): pattern}
        )
        result = with_import.advance(100)
        assert result[:2] == solve(p) == ("solved", 2)
        assert replay(p, result[2]) == 2
        no_import = Investigation(p)
        assert no_import.advance(100) == result and no_import.work["cache_hits"] == 0
        assert with_import.work["cache_hits"] == 1
    print(
        "transfer",
        verified,
        "Boolean states and 16 renamed scheduling objectives verified, exact plan parity",
    )


def probes():
    lib = library()
    w = World(
        (
            Component("a", "main", None, (-2,)),
            Component("b", "main", 1, (0,)),
            Component("c", "main", 1, (0, 1, 2)),
        ),
        (-1, 0, 1),
        3,
        3,
        False,
    )
    rules, domains, p = compile(w)
    binder = AggregatingBinder(rules, domains, lib, "join")
    actual = Dynamic(p, binder).run(1000)
    completions = [
        evaluate(
            replace(
                w, components=(replace(w.components[0], force=f), *w.components[1:])
            )
        )
        for f in range(1, 5)
    ]
    assert actual[0] == "unknown"
    unknown_slot = len(p.initial) - 1
    names = [c.identity for c in w.components if c.force is None]
    assert all(
        p.initial[unknown_slot] is None and unknown_slot in rule.reads
        for rule in rules
        if rule.name == "pass"
    )
    print(
        "missing observation",
        names,
        "field force",
        actual,
        "complete-world oracle",
        completions,
    )
    # Interference: setting one hard goal destroys the other.
    a = Action("A", (), ((0, 1), (1, 0)))
    b = Action("B", (), ((0, 0), (1, 1)))
    p = Problem((0, 0), ((0, 1), (1, 1)), 5, (a, b))
    assert Investigation(p).advance(100)[:2] == solve(p) == ("impossible", None)
    for fact in p.goal:
        sub = replace(p, goal=(fact,))
        assert Investigation(sub).advance(100)[0] == "solved"
    conflicting = replace(p, goal=((0, 0), (0, 1)))
    assert Investigation(conflicting).advance(100)[0] == "contradiction"
    print("individually possible joint impossible; contradiction preserved")


if __name__ == "__main__":
    transfer()
    probes()
