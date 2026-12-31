"""Cycle 109 — Portable Mechanics v2 & Factored Requirement Packs.

Reuses `docs/c108/mechanics.json` and `docs/c107/pack.py` UNTOUCHED.
Exports validated portable JSON artifacts (`mechanics_pack.json`, `requirements_pack.json`)
checked through `docs/synthetic/library.py`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "synthetic", DOCS / "f105", DOCS / "f107", DOCS / "c107", DOCS / "c108"):
    s = str(p)
    if s not in sys.path:
        sys.path.insert(0, s)

from library import Library  # type: ignore[import-not-found]
from pack import load as load_c107  # type: ignore[import-not-found]

MECH_PACK_PATH = HERE / "mechanics_pack.json"
REQ_PACK_PATH = HERE / "requirements_pack.json"


def extra_definitions() -> list[dict[str, Any]]:
    """Scoped scalar/collection helpers extending C108 without changing prior packs."""
    return [
        {
            "id": "mechanics.signed_moment",
            "version": 1,
            "category": "mechanics",
            "provenance": "reused verbatim from docs/c108/mechanics.json",
            "status": "supplied_checked",
            "scope": "Vertical positive N (1..4) and signed position in dm (-2..2), pivot (-1..1)",
            "inputs": [[1, 4], [-2, 2], [-1, 1]],
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 1], ["arg", 2]]],
            "evidence": [[[3, -2, 1], -9], [[4, 2, -1], 12], [[1, 0, 0], 0]],
        },
        {
            "id": "mechanics.torque_expanded_term",
            "version": 1,
            "category": "mechanics",
            "provenance": "supplied algebraic identity F*x (paired with F*p for sum F*x = p*sum F)",
            "status": "supplied_checked",
            "scope": "Vertical positive N (1..8) and signed position in dm (-4..4)",
            "inputs": [[1, 8], [-4, 4]],
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["arg", 1]],
            "evidence": [[[3, -2], -6], [[4, 3], 12], [[1, 0], 0]],
        },
        {
            "id": "collection.pair_sum",
            "version": 1,
            "category": "collection",
            "provenance": "generic binary fold reusable across mechanics, scheduling, budgets",
            "status": "supplied_checked",
            "scope": "Two signed bounded integers (-64..64)",
            "inputs": [[-64, 64], [-64, 64]],
            "dependencies": [],
            "body": ["kernel", "add", ["arg", 0], ["arg", 1]],
            "evidence": [[[-9, 12], 3], [[0, 0], 0], [[-4, -5], -9]],
        },
        {
            "id": "math.sq_int",
            "version": 1,
            "category": "math",
            "provenance": "noninvertible quadratic kernel for Cycle 109 multi-preimage tests",
            "status": "supplied_checked",
            "scope": "Signed integer (-8..8)",
            "inputs": [[-8, 8]],
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["arg", 0]],
            "evidence": [[[-2], 4], [[2], 4], [[0], 0], [[-3], 9]],
        },
        {
            "id": "math.abs_int",
            "version": 1,
            "category": "math",
            "provenance": "noninvertible absolute-value kernel (clearance, distance, slack)",
            "status": "supplied_checked",
            "scope": "Signed integer (-8..8)",
            "inputs": [[-8, 8]],
            "dependencies": [],
            "body": ["if", ["kernel", "le", ["literal", 0], ["arg", 0]], ["arg", 0], ["kernel", "sub", ["literal", 0], ["arg", 0]]],
            "evidence": [[[-3], 3], [[3], 3], [[0], 0]],
        },
        {
            "id": "collection.within_bound",
            "version": 1,
            "category": "collection",
            "provenance": "generic inclusive bound check reusable across clearance, deadline, resource budgets",
            "status": "supplied_checked",
            "scope": "Value and symmetric positive bound (-64..64, 0..64)",
            "inputs": [[-64, 64], [0, 64]],
            "dependencies": ["math.abs_int"],
            "body": ["kernel", "le", ["call", "math.abs_int", ["arg", 0]], ["arg", 1]],
            "evidence": [[[-2, 2], True], [[3, 2], False], [[0, 0], True]],
        },
    ]


def requirement_artifacts() -> list[dict[str, Any]]:
    """Portable factored requirement, decomposition & equivalence artifacts (JSON, zero exec!)."""
    return [
        {
            "id": "requirements.linear_balance.v1",
            "version": 1,
            "kind": "factored_constraint_template",
            "origin": "derived from mechanics assembly equilibrium sum_i F_i*(x_i - p) = 0",
            "scope": "finite integer weights > 0, positions x_i, reference origin p; exact equality",
            "dependencies": ["mechanics.signed_moment", "collection.pair_sum"],
            "roles": ["weights", "positions", "origin"],
            "template": {"op": "eq_sum_weighted_diff", "rhs": 0},
            "exactness": "exact",
            "invalidating_conditions": ["weight<=0", "unbounded_domain", "non_linear_term"],
            "evidence": [{"weights": [2, 2], "positions": [-1, 1], "origin": 0, "sat": True}, {"weights": [2, 1], "positions": [-1, 1], "origin": 0, "sat": False}],
        },
        {
            "id": "requirements.symmetric_bound.v1",
            "version": 1,
            "kind": "factored_constraint_template",
            "origin": "derived from mechanics clearance |x| < c",
            "scope": "single integer variable, center c0, half-width r >= 0; exact domain restriction",
            "dependencies": ["math.abs_int", "collection.within_bound"],
            "roles": ["var", "center", "radius"],
            "template": {"op": "abs_le"},
            "exactness": "exact",
            "invalidating_conditions": ["r<0", "non_integer_domain"],
            "evidence": [{"var": -2, "center": 0, "radius": 2, "sat": True}, {"var": 3, "center": 0, "radius": 2, "sat": False}],
        },
        {
            "id": "requirements.additive_budget.v1",
            "version": 1,
            "kind": "factored_constraint_template",
            "origin": "derived from multi-assembly move-count deadline sum_i cost_i <= L",
            "scope": "non-negative additive per-item costs, integer cap L >= 0; exact when terms disjoint",
            "dependencies": ["collection.pair_sum"],
            "roles": ["costs", "budget"],
            "template": {"op": "le_sum"},
            "exactness": "exact",
            "invalidating_conditions": ["negative_cost", "non_additive_coupling"],
            "evidence": [{"costs": [1, 2], "budget": 3, "sat": True}, {"costs": [2, 2], "budget": 3, "sat": False}],
        },
        {
            "id": "requirements.independence_split.v1",
            "version": 1,
            "kind": "decomposition_rule",
            "origin": "bipartite free-variable / active-constraint incidence",
            "scope": "connected components with zero shared free variables; additive global budget summarized",
            "dependencies": ["requirements.additive_budget.v1"],
            "roles": ["free_vars", "constraints", "additive_budget"],
            "template": {"op": "connected_components"},
            "exactness": "exact",
            "invalidating_conditions": ["shared_free_variable", "non_additive_coupling"],
            "evidence": [{"shared": False, "valid_split": True}, {"shared": True, "valid_split": False}],
        },
        {
            "id": "requirements.moment_equiv_cert.v1",
            "version": 1,
            "kind": "equivalence_certificate",
            "origin": "supplied distributive identity sum F_i*(x_i - p) == sum F_i*x_i - p*sum F_i",
            "scope": "finite integer forces F_i, positions x_i, pivot p; verified across evidence tuples",
            "dependencies": ["mechanics.signed_moment", "mechanics.torque_expanded_term"],
            "roles": ["forces", "positions", "pivot"],
            "template": {"from": "eq_sum_moment", "to": "eq_sum_weighted"},
            "exactness": "exact",
            "invalidating_conditions": ["non_distributive_law", "unknown_force_sign_flip"],
            "evidence": [{"forces": [3, 2], "positions": [-1, 3], "pivot": 1, "lhs_diff": 0, "lhs_exp": 0}],
        },
    ]


def build_library() -> Library:
    """Load untouched C107/F107 library and import Cycle 109 portable definitions."""
    lib = load_c107()
    lib.import_records(extra_definitions())
    return lib


def write_packs() -> None:
    """Write and round-trip verify both JSON packs."""
    MECH_PACK_PATH.write_text(json.dumps(extra_definitions(), indent=2) + "\n")
    REQ_PACK_PATH.write_text(json.dumps(requirement_artifacts(), indent=2) + "\n")
    # Verify isolated clean round-trip import into a brand-new Library
    fresh = Library()
    fresh.import_records(json.loads(MECH_PACK_PATH.read_text()))
    exported = fresh.export([r["id"] for r in extra_definitions()])
    other = Library()
    other.import_records(exported)
    assert exported == other.export([r["id"] for r in extra_definitions()])
    # Verify requirement pack schema & evidence self-checks
    req_loaded = json.loads(REQ_PACK_PATH.read_text())
    assert len(req_loaded) == 5
    for art in req_loaded:
        for ev in art["evidence"]:
            if art["id"] == "requirements.linear_balance.v1":
                s = sum(f * (x - ev["origin"]) for f, x in zip(ev["weights"], ev["positions"]))
                assert (s == 0) == ev["sat"]
            elif art["id"] == "requirements.symmetric_bound.v1":
                assert (abs(ev["var"] - ev["center"]) <= ev["radius"]) == ev["sat"]
            elif art["id"] == "requirements.additive_budget.v1":
                assert (sum(ev["costs"]) <= ev["budget"]) == ev["sat"]
            elif art["id"] == "requirements.moment_equiv_cert.v1":
                fs, xs, pv = ev["forces"], ev["positions"], ev["pivot"]
                assert sum(f * (x - pv) for f, x in zip(fs, xs)) == sum(f * x for f, x in zip(fs, xs)) - pv * sum(fs)


if __name__ == "__main__":
    write_packs()
    print("Wrote and verified docs/c109/mechanics_pack.json and docs/c109/requirements_pack.json")
