"""Unit tests for Cycle 84: Multi-Op Strategy Construction, Recursive Macros & Persistence."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle77 import _make_learner
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens.relations import (
    DependencyLedger,
    E,
    canon_rel_expr,
    discover_strategy_seq,
    goal_conditioned_reassoc_direction,
    verify_proof,
)


def test_goal_conditioned_reassoc_handles_both_orientations():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    assert goal_conditioned_reassoc_direction(E("SUBSET", (r, E("COMP", (t, rc))))) == "reassoc_left"
    assert goal_conditioned_reassoc_direction(E("SUBSET", (r, E("COMP", (rc, t))))) == "identity"


def test_condition_c_and_d_recursive_strategy_construction():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    target = canon_rel_expr(E("COMP", (_path("+++"), rc)))
    d1 = canon_rel_expr(E("COMP", (rc, E("COMP", (r, r)))))
    d2 = canon_rel_expr(E("COMP", (rc, E("COMP", (rc, r)))))
    m1 = canon_rel_expr(E("SUBSET", (r, E("INTER", (d1, target)))))
    res1 = discover_strategy_seq(m1, goal, max_depth=2, max_steps=200, max_prover_calls=40)
    assert res1["found"] is True
    assert discover_strategy_seq(m1, goal, max_depth=1, max_steps=200, max_prover_calls=20)["found"] is False
    assert verify_proof(m1, goal, res1["steps"])[0] is True

    # Recursive composition (depth-3 atomically): fails without S1, succeeds with S1!
    m3 = canon_rel_expr(E("SUBSET", (r, E("INTER", (d1, E("INTER", (d2, target)))))))
    no_s1 = discover_strategy_seq(m3, goal, max_depth=2, max_steps=200, max_prover_calls=40)
    with_s1 = discover_strategy_seq(m3, goal, acquired_macros=(tuple(res1["ops"]),), max_depth=2, max_steps=200, max_prover_calls=40)
    assert no_s1["found"] is False
    assert with_s1["found"] is True
    assert verify_proof(m3, goal, with_s1["steps"])[0] is True


def test_strategy_records_sanitization_drops_invalid_ops():
    dl = DependencyLedger.from_dict({
        "strategy_records": [
            {"sig": "M1", "ops": ["inter_proj_l", "reassoc_left"], "succ": 2, "att": 2},
            {"sig": "BAD", "ops": ["evil_unverified_op"], "succ": 9, "att": 9},
            {"sig": 123, "ops": ["identity"]},
            "junk",
        ]
    })
    assert len(dl.strategy_records) == 1
    assert dl.strategy_records[0]["ops"] == ["inter_proj_l", "reassoc_left"]
