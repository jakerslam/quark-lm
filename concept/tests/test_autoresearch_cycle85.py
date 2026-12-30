"""Unit tests for Cycle 85: Reflective Verification Patterns, Soft Guidance & Protected Fallback."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens.relations import (
    E,
    canon_rel_expr,
    discover_strategy_guided,
    induce_verification_patterns,
    subst_rel,
    verify_proof,
)


def test_reflective_induction_and_soft_protected_guidance():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    d1 = canon_rel_expr(E("COMP", (rc, E("COMP", (r, r)))))
    tgt1 = canon_rel_expr(E("COMP", (_path("++-"), rc)))
    tgt2 = canon_rel_expr(E("COMP", (_path("+++"), rc)))

    obs = []
    for i, tgt in enumerate((tgt1, tgt2)):
        prem = E("SUBSET", (r, E("INTER", (d1, tgt))))
        res = discover_strategy_guided(
            prem, goal, guidance_mode="native", max_states=20, max_steps=64,
            collect_observations=True, episode_id=f"ep{i}",
        )
        assert res["found"] is True
        obs.extend(res["observations"])

    patterns = induce_verification_patterns(obs, max_depth=3, min_episodes=2)
    assert len(patterns) >= 1

    # Variable renaming transfers cleanly!
    p_ren = subst_rel(E("SUBSET", (r, E("INTER", (d1, tgt1)))), "R", E("REL", ("S",)))
    g_ren = subst_rel(goal, "R", E("REL", ("S",)))
    ans = discover_strategy_guided(
        p_ren, g_ren, guidance_mode="soft_protected", verification_patterns=patterns,
        max_states=20, reserved_native=5, max_steps=64,
    )
    assert ans["found"] is True
    assert verify_proof(p_ren, g_ren, ans["steps"])[0] is True


def test_soft_protected_fallback_recovers_direct_and_unmatched():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    bogus = [(E("SUBSET", (E("REL", ("__R",)), E("ID", ()))), E("SUBSET", (E("REL", ("__R",)), E("EMPTY", ()))))]

    # Direct proof succeeds in 1 attempt even with bogus pattern!
    ans_dir = discover_strategy_guided(
        goal, goal, guidance_mode="soft_protected", verification_patterns=bogus,
        max_states=20, reserved_native=5, max_steps=64,
    )
    assert ans_dir["found"] is True and ans_dir["proof_attempts"] == 1

    # Unmatched premise still gets recovered via reserved fallback!
    prem = E("SUBSET", (r, E("COMP", (_path("+-"), rc))))
    ans_fb = discover_strategy_guided(
        prem, goal, guidance_mode="soft_protected", verification_patterns=bogus,
        max_states=20, reserved_native=5, max_steps=64,
    )
    assert ans_fb["found"] is True
    assert verify_proof(prem, goal, ans_fb["steps"])[0] is True
