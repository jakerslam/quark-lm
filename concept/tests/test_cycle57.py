"""Invariants of the research-only Cycle 57 experiments."""

from collections import Counter
from fractions import Fraction as F
import pytest

from concept.benchmarks.cycle57_audit import trace
from concept.benchmarks.cycle57_relevance import (
    env,
    E,
    S,
    A,
    Work,
    signatures,
    hits,
    PROBES,
    resolve,
)
from concept.benchmarks.cycle57_scaling import trial as stress
from concept.benchmarks.autoresearch_cycle57 import trial
from concept.benchmarks.cycle57_followup import families


def test_rank_and_pool_are_distinct():
    assert trace(10, True, "actual")["rank"] == 11
    assert trace(10, True, "rank")["correct"]
    assert trace(100, True, "actual")["rank"] is None
    assert not trace(100, True, "rank")["correct"]
    assert not trace(100, True, "pool")["correct"]
    assert trace(100, True, "both")["correct"]


def test_collision_is_not_identity_or_verification():
    points = list(map(env, PROBES))
    wrong = E("ADD", (S, E("CONST", (0,))))
    w = Work(96, 4500)
    postings = signatures([S, wrong], points, "number", w)
    assert list(postings.values()) == [[S, wrong]]
    stats = Counter()
    demos = [(e, e["s"]) for e in points]
    pairs = list(hits(postings, demos, [], "number", 0, w, stats))
    resolve(pairs, demos, [(env((4, 3)), F(7))], "number", w, stats)
    assert len(pairs) == 2 and not stats["correct"]


def test_undefined_and_zero():
    points = list(map(env, [(1, 0), (2, 3)]))
    w = Work(96, 4500)
    undefined = E("DIV", (S, A))
    postings = signatures([undefined, S, A], points, "number", w)
    assert all(undefined not in xs for xs in postings.values())
    ambiguous = list(
        hits(
            postings,
            [(e, F(0)) for e in points],
            [(A, (F(0), F(3)))],
            "number",
            1,
            w,
            Counter(),
        )
    )
    assert not any(p and p[0][0] == "MUL" for _, p in ambiguous)


def test_disjoint_inputs_require_rebuild():
    rows = stress(80, 10)["queries"]
    results = {(x["kind"], x["mode"]): x for x in rows}
    assert results["one", "one"]["correct"]
    assert not results["shift", "one"]["correct"]
    assert results["shift", "scan"]["correct"]
    assert results["shift", "scan"]["scanned"] == 11


@pytest.mark.parametrize("domain", ["number", "logic"])
def test_frozen_caps_and_source_isolation(domain):
    arms = trial(80, domain)["arms"]
    assert arms["whole"]["solutions"] == arms["contract"]["solutions"]
    for name, r in arms.items():
        for x in r["queries"]:
            assert x.get("found", 0) >= 16 or x["answer"]
            assert x["evals"] <= 96 * dict(extra=2, time=100).get(name, 1)
            assert x["work"] <= 4500 * dict(extra=2, time=100).get(name, 1)
            if x["correct"]:
                assert x["answer"] not in r["solutions"]


def test_binding_and_role_preservation():
    result = families()
    assert len(result["templates"]) == 2
    for case in result["cases"]:
        assert len(case["answers"]) == 1 and case["answers"][0]["ok"]


def test_exact_family_postings_restore_the_member():
    from concept.benchmarks.cycle57_analysis import family_lookup

    result = family_lookup(5)
    assert len(result["logs"]) == 20
    assert all(row["ok"] for row in result["logs"])
