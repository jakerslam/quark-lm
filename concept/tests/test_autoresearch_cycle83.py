"""Unit tests for Cycle 83: Proof-Producing Transforms, Template Replay & Blocker A/B Fixes."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens.relations import (
    E,
    canon_rel_expr,
    derive_implication_proof,
    derive_with_strategy,
    proof_strategy_signature,
    verify_proof,
)


def test_reassoc_left_unlocks_suffix_and_template_replay_verifies():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    prem = canon_rel_expr(E("SUBSET", (r, E("COMP", (_path("++-"), rc)))))

    # Native right-associated search fails within 200 steps
    pf_native, _ = derive_with_strategy(prem, goal, "identity", max_steps=200)
    assert pf_native is None

    # Left-reassociation unlocks the verified proof from the ORIGINAL premise!
    pf_left, used_r = derive_with_strategy(prem, goal, "reassoc_left", max_steps=200)
    assert pf_left is not None and not used_r
    assert verify_proof(prem, goal, pf_left)[0] is True

    # Variable-prefix template replay also succeeds and passes full verify_proof!
    x_prem = E("SUBSET", (r, E("COMP", (E("REL", ("__X",)), rc))))
    tpl = derive_implication_proof(x_prem, goal, max_steps=200)
    assert tpl is not None
    pf_tpl, used_t = derive_with_strategy(
        prem, goal, "reassoc_left", max_steps=200,
        template_steps=tpl, template_var="__X", template_slot="left",
    )
    assert pf_tpl is not None and used_t is True
    assert verify_proof(prem, goal, pf_tpl)[0] is True


def test_strategy_signature_distinguishes_prefix_and_suffix():
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    p = canon_rel_expr(E("SUBSET", (r, E("COMP", (_path("+-"), rc)))))
    g_suf = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    g_pre = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, t)))))
    assert proof_strategy_signature(p, g_suf) != proof_strategy_signature(p, g_pre)


def test_leaf_checks_trigger_auto_discovery():
    graphs = _all_3node_graphs()
    lr = _make_learner()
    r = E("REL", ("R",))
    for i, w in enumerate(("+-", "-+", "--")):
        _add_rel(lr, f"tok:l:{i}", canon_rel_expr(E("SUBSET", (r, _path(w)))))
    triggered = False
    for ns, es in graphs[1:25]:
        ans = lr.resolve({
            "mode": "select_applicable",
            "target_edges": es, "env": {"R": es}, "target_var": "R", "nodes": ns,
            "auto_discover_on_cost": True,
            "observed_graphs": graphs[:32],
            "discovery_cost_threshold": 30,
            "max_goals": 16, "max_proof_attempts": 8, "max_internal_prover_calls": 8,
        })
        if ans.get("auto_discovery_triggered"):
            triggered = True
            break
    assert triggered is True
