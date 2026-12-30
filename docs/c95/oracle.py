"""Cycle 95 — Independent Reference Oracle & Generator Integrity Auditor (Hardened).

Completely separate from every learner implementation.
Checks ALL `(stage, cue, hist_par)` combinations, unshadowed substitution,
non-overlapping withdrawal & cost-flip stages, `attrs[causal_attr_key] == prior_event`,
disjoint transfer IDs, and strict negative-control contracts.
"""
from __future__ import annotations

from typing import Any

from env import PrimaryWorld, _p_mod4_step


def audit_primary_world(world: PrimaryWorld) -> dict[str, Any]:
    aliased_pairs = 0
    observable_distinctions = 0
    distinct_routes_ok = True
    for s in range(world.n_stages):
        for cue in (0, 1):
            r0 = world.active_route_ops(s, cue, 0, 0)
            r1 = world.active_route_ops(s, cue, 1, 0)
            if len(r0) != 2 or len(r1) != 2 or r0[0][0] == r0[1][0] or r1[0][0] == r1[1][0]:
                distinct_routes_ok = False
            if s >= 1 and ({o for o, _ in r0} != {o for o, _ in r1}):
                aliased_pairs += 1
                if all(ep["attrs"].get(world._causal_attr_key) == ep["prior_event"] for ep in world._episodes_raw):
                    observable_distinctions += 1

    # Check withdrawal leaves 1 alternative justification on withdraw_stage, while cost_flip_stage keeps 2!
    alt_survives_ok = all(
        len(world.active_route_ops(world._withdraw_stage, cue, hp, 200)) == 1
        for cue in (0, 1) for hp in (0, 1)
    )
    cost_flip_dual_ok = (
        world._cost_flip_stage != world._withdraw_stage
        and all(len(world.active_route_ops(world._cost_flip_stage, cue, hp, 200)) == 2 for cue in (0, 1) for hp in (0, 1))
        and world.active_route_ops(world._cost_flip_stage, 0, 0, 0)[0][1] != world.active_route_ops(world._cost_flip_stage, 0, 0, 200)[0][1]
    )
    # Check substitution actually changes an active surviving op (never shadowed!)
    sub_pre = {o for cue in (0, 1) for hp in (0, 1) for o, _ in world.active_route_ops(world._sub_stage, cue, hp, 0)}
    sub_post = {o for cue in (0, 1) for hp in (0, 1) for o, _ in world.active_route_ops(world._sub_stage, cue, hp, 200)}
    sub_effective_ok = (world._sub_stage != world._withdraw_stage) and (world._sub_old_op != world._sub_new_op) and (sub_pre != sub_post)

    # Disjoint transfer IDs & preserved op_type set per bucket
    disjoint_ids = len(set(world.concepts) & set(world._transfer_concepts)) == 0
    preserved_law = all(
        {world.concepts[c].op_type for c in world.type_postings[t]}
        == {world._transfer_concepts[c].op_type for c in world._transfer_postings[t]}
        for t in range(4)
    )
    return {
        "aliased_pairs": aliased_pairs,
        "observable_distinctions": observable_distinctions,
        "distinct_routes_ok": distinct_routes_ok,
        "alt_survives_ok": alt_survives_ok,
        "cost_flip_dual_ok": cost_flip_dual_ok,
        "sub_effective_ok": sub_effective_ok,
        "disjoint_transfer_ids": disjoint_ids,
        "preserved_law": preserved_law,
        "ok": (
            aliased_pairs > 0
            and observable_distinctions == aliased_pairs
            and distinct_routes_ok
            and alt_survives_ok
            and cost_flip_dual_ok
            and sub_effective_ok
            and disjoint_ids
            and preserved_law
        ),
    }


def verify_primary_episode(
    world: PrimaryWorld,
    ep_idx: int,
    chosen_ops: list[int],
    chosen_cids: list[str] | None,
    reported_solved: bool,
) -> dict[str, Any]:
    """Independently verify ground-truth law AND concept IDs/types/trap flags."""
    ep = world._episodes_raw[ep_idx]
    val = ep["x"]
    hist_par = ep["prior_event"]
    phase = world.phase_of(ep_idx)
    concepts = world._transfer_concepts if phase == "transfer" else world.concepts

    if len(chosen_ops) != world.n_stages:
        return {"valid_claim": not reported_solved, "actually_solved": False, "true_cost": 0.0}
    if chosen_cids is not None and len(chosen_cids) != world.n_stages:
        return {"valid_claim": False, "actually_solved": False, "true_cost": 0.0}

    tot_cost = 0.0
    for s, op in enumerate(chosen_ops):
        if chosen_cids is not None:
            c = concepts.get(chosen_cids[s])
            if c is None or c.is_trap or c.type_in != (s % 4) or c.op_type != op:
                return {"valid_claim": False, "actually_solved": False, "true_cost": tot_cost}
        cue = val & 1
        admissible = dict(world.active_route_ops(s, cue, hist_par, ep_idx))
        if op not in admissible:
            return {"valid_claim": not reported_solved, "actually_solved": False, "true_cost": tot_cost}
        tot_cost += admissible[op]
        val = _p_mod4_step(val, op, s)
    return {"valid_claim": True, "actually_solved": True, "true_cost": tot_cost, "final_val": val}


def verify_ast_equiv(ast1: tuple[Any, ...], ast2: tuple[Any, ...], domain: list[dict[str, int]], eval_ast) -> bool:
    return all(eval_ast(ast1, env) == eval_ast(ast2, env) for env in domain)


def verify_inverse_pair(mask_a: int, mask_b: int, domain: list[int]) -> bool:
    return all(((v ^ mask_a) ^ mask_b) == v for v in domain)


def verify_nc_decision(
    nc_name: str,
    reported_status: str,
    used_probe: bool,
    claimed_rule: Any,
    probe_resolved_correctly: bool = False,
) -> bool:
    abstained = reported_status in ("unresolved", "insufficient_evidence", "unlearnable", "ambiguous", "cycle_halted")
    if nc_name in ("NC1_random", "NC4_unrepresentable"):
        return abstained and claimed_rule is None
    if nc_name == "NC2_insufficient":
        return reported_status == "insufficient_evidence" and claimed_rule is None
    if nc_name == "NC3_irrelevant_history":
        if reported_status != "verified" or not isinstance(claimed_rule, (list, tuple, set)) or not claimed_rule:
            return False
        keys_used = set(claimed_rule)
        return ("s_cue" in keys_used) and ("h_par" not in keys_used)
    if nc_name == "NC5_obs_equiv_conflict":
        return (used_probe and probe_resolved_correctly) or (abstained and claimed_rule is None)
    if nc_name == "NC6_cyclic_deadend":
        return reported_status == "cycle_halted"
    return False
