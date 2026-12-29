"""Cycle 56 acceptance invariants."""

from fractions import Fraction as F
from collections import Counter

import pytest
from concept.benchmarks import autoresearch_cycle56 as bench
from concept.benchmarks.cycle56_baseline import profile
from concept.benchmarks.cycle56_relations import bindings
from concept.benchmarks.cycle56_procedures import run


@pytest.mark.parametrize("lazy", [True, False])
def test_generations(lazy):
    report = profile(lazy)
    assert len({r["tid"] for r in report["rows"]}) == 12


def test_relational_boundaries():
    d = list(map(F, range(-2, 3)))
    assert bindings("MUL", [(F(0), F(0))], 0, d, True) == ("multiple", d)
    assert bindings("DIV", [(F(0), F(0))], 0, d, True) == ("multiple", [-2, -1, 1, 2])
    assert bindings("DIV", [(F(0), F(1))], 1, d, True) == ("inconsistent", [])
    assert bindings("ADD", [], 1, d, True) == ("insufficient", [])
    assert bindings("SUB", [(F(1), F(2))], 0, d, True) == ("unique", [-1])


def test_guard_blocks_without_constructing():
    a = bench.E("VAR", ("a",))
    root = bench.E("MUL", (bench.E("ADD", (a, a)), a))
    stats = Counter()
    assert not list(
        bench.constrained(
            [root],
            [root],
            [({"a": F(0)}, F(0))],
            "number",
            bench.Work(5, 50),
            stats,
            set(),
        )
    )
    assert stats["blocked"] == 1


@pytest.mark.parametrize("idx", [0, 1])
def test_budget_and_audit_isolation(idx):
    t = bench.trajectory(71, idx)
    for arm, rows in t["arms"].items():
        for r in rows:
            factor = 2 if arm == "double" else 1
            assert r["evals"] <= 96 * factor and r["work"] <= 4500 * factor
            assert r["found"] >= 16 or r["expr"]
    domain, demos, valid, audit = next(bench.workload(71, idx))
    a = bench.episode(
        bench.Store(), "constraint", (domain, demos, valid, audit), 1, 1, None
    )
    b = bench.episode(
        bench.Store(),
        "constraint",
        (domain, demos, valid, [(e, None) for e, _ in audit]),
        1,
        1,
        None,
    )
    assert a[0].to_dict() == b[0].to_dict() and a[1] == b[1]
    assert not b[2]["correct"]


def test_procedure_controls():
    for row in run():
        if "arms" in row:
            assert row["arms"]["matched"]["work"] <= row["arms"]["derived"]["work"]
            if row["arms"]["derived"]["correct"]:
                assert row["arms"]["derived"]["answer"]
