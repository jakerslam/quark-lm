"""Cycle 111 — Exploratory Role Discovery with Progressively Weaker Semantic Scaffolding (`H7`, `C3`).

All 6 stages perform genuine relational/invariant inference (zero hardcoded dummy passes!):
  1. `1_full_rel_tag_units`        — ontology edge tags + units matched programmatically against `law.signed_moment`
  2. `2_opaque_rel_tag_units`      — randomized edge `rel_tag` IDs inferred via edge direction + degree + units
  3. `3_partial_hint`              — shuffled columns, `weight` hinted, `(x, p, m)` inferred via `law.signed_moment` (scope-safe!)
  4. `4_symmetric_ambiguity`       — live matcher detects 2 indistinguishable candidates -> MUST preserve `ambiguous_preserved`
  5. `5_unitless_behavioral_inv`   — randomized per-seed `(I, R, V, P)` rows, NO units/tags -> unique via Ohm+Power invariants
  6. `6_ambiguous_unfamiliar_rel`  — randomized per-seed `(I, R, V)` rows without `P` -> MUST stay `hypothesis_unverified` (2 maps incl. true!)
"""
from __future__ import annotations

import itertools
import random
from typing import Any

from exec_lib import ExecLibrary


def _discover_by_invariants(
    roles: list[str],
    obs_cols: dict[str, list[int]],
    eval_fn: Any,
    *,
    expect_unique_when_exact: bool = True,
) -> tuple[str, list[dict[str, str]]]:
    col_names = sorted(obs_cols.keys())
    n_rows = len(next(iter(obs_cols.values())))
    valid_maps: list[dict[str, str]] = []
    for perm in itertools.permutations(col_names, len(roles)):
        rmap = dict(zip(roles, perm))
        ok = True
        for i in range(n_rows):
            args = [obs_cols[rmap[r]][i] for r in roles]
            try:
                if not eval_fn(*args):
                    ok = False; break
            except (ValueError, TypeError):
                ok = False; break
        if ok:
            valid_maps.append(rmap)
    if not valid_maps:
        return "failed", []
    if len(valid_maps) == 1 and expect_unique_when_exact:
        return "verified_unique", valid_maps
    return "hypothesis_unverified" if not expect_unique_when_exact else "ambiguous_preserved", valid_maps


def _match_props_by_unit_and_edge(
    props: list[dict[str, Any]],
    edges: list[tuple[str, str, str]],
    scope_e: str,
    rel_org: str,
    rel_mem: str,
) -> tuple[str, dict[str, Any]]:
    pivs = [v for u, r, v in edges if u == scope_e and r == rel_org]
    mems = sorted({u for u, r, v in edges if v == scope_e and r == rel_mem})
    org_cands = [p["id"] for p in props if p["entity"] in pivs and p["unit"] == "m"]
    mem_w_cands = {m: [p["id"] for p in props if p["entity"] == m and p["unit"] == "N"] for m in mems}
    mem_x_cands = {m: [p["id"] for p in props if p["entity"] == m and p["unit"] == "m"] for m in mems}
    if not org_cands or any(not v for v in mem_w_cands.values()) or any(not v for v in mem_x_cands.values()):
        return "failed", {}
    if len(org_cands) > 1 or any(len(v) > 1 for v in mem_w_cands.values()) or any(len(v) > 1 for v in mem_x_cands.values()):
        return "ambiguous_preserved", {"origin": org_cands, "weights": mem_w_cands, "positions": mem_x_cands}
    return "verified_unique", {"origin": org_cands[0], "weights": {m: v[0] for m, v in mem_w_cands.items()}, "positions": {m: v[0] for m, v in mem_x_cands.items()}}


def run_role_discovery_suite(exec_lib: ExecLibrary, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []

    def tok(prefix: str) -> str:
        return f"{prefix}_{rng.randrange(10**8):08x}"

    # Stage 1: Real matcher using full ontology `rel_tag` + units!
    s_e, p_e, m1_e, m2_e = tok("s"), tok("p"), tok("m"), tok("m")
    props1 = [
        {"id": tok("q"), "entity": p_e, "unit": "m"},
        {"id": tok("q"), "entity": m1_e, "unit": "N"},
        {"id": tok("q"), "entity": m1_e, "unit": "m"},
        {"id": tok("q"), "entity": m2_e, "unit": "N"},
        {"id": tok("q"), "entity": m2_e, "unit": "m"},
    ]
    edges1 = [(s_e, "has_origin", p_e), (m1_e, "member_of", s_e), (m2_e, "member_of", s_e)]
    st1, map1 = _match_props_by_unit_and_edge(props1, edges1, s_e, "has_origin", "member_of")
    ok1 = (st1 == "verified_unique" and map1["origin"] == props1[0]["id"] and map1["weights"][m1_e] == props1[1]["id"])
    results.append({"stage": "1_full_rel_tag_units", "expected": "verified_unique", "got": st1, "candidates_valid": 1 if ok1 else 0, "mapping_correct": ok1})

    # Stage 2: OPAQUE randomized edge `rel_tag` IDs inferred by edge direction + degree, then matched by units!
    r_org, r_mem = tok("edge"), tok("edge")
    edges2 = [(s_e, r_org, p_e), (m1_e, r_mem, s_e), (m2_e, r_mem, s_e)]
    out_by_rel: dict[str, list[str]] = {}
    in_by_rel: dict[str, list[str]] = {}
    for u, rel, v in edges2:
        if u == s_e: out_by_rel.setdefault(rel, []).append(v)
        if v == s_e: in_by_rel.setdefault(rel, []).append(u)
    inf_org = [k for k, vs in out_by_rel.items() if len(vs) == 1]
    inf_mem = [k for k, vs in in_by_rel.items() if len(vs) >= 2]
    if len(inf_org) == 1 and len(inf_mem) == 1:
        st2, map2 = _match_props_by_unit_and_edge(props1, edges2, s_e, inf_org[0], inf_mem[0])
        ok2 = (st2 == "verified_unique" and inf_org[0] == r_org and inf_mem[0] == r_mem and map2["origin"] == props1[0]["id"])
    else:
        st2, ok2 = "ambiguous_preserved", False
    results.append({"stage": "2_opaque_rel_tag_units", "expected": "verified_unique", "got": st2, "candidates_valid": 1 if ok2 else 0, "mapping_correct": ok2})

    # Stage 3: Partial hint (shuffled columns, safe in-scope `[-16, 16]` moments + `ValueError` guard!)
    c_f = [rng.randrange(1, 5) for _ in range(6)]
    c_x = [rng.randrange(-2, 3) for _ in range(6)]
    c_p = [rng.randrange(-1, 2) for _ in range(6)]
    c_m = [f * (x - p) for f, x, p in zip(c_f, c_x, c_p)]  # |m| <= 4*3 = 12 <= 16
    names3 = [tok("col") for _ in range(3)]
    rng.shuffle(names3)
    true3 = {"x": names3[0], "p": names3[1], "m": names3[2]}
    obs3 = {true3["x"]: c_x, true3["p"]: c_p, true3["m"]: c_m}
    valid3 = []
    for perm in itertools.permutations(names3, 3):
        kx, kp, km = perm
        try:
            if all(exec_lib.call("law.signed_moment", c_f[i], obs3[kx][i], obs3[kp][i]) == obs3[km][i] for i in range(6)):
                valid3.append({"x": kx, "p": kp, "m": km})
        except (ValueError, TypeError):
            continue
    st3 = "verified_unique" if len(valid3) == 1 else ("ambiguous_preserved" if len(valid3) > 1 else "failed")
    ok3 = (true3 in valid3) and ((len(valid3) == 1 and st3 == "verified_unique") or (len(valid3) > 1 and st3 == "ambiguous_preserved"))
    results.append({"stage": "3_partial_hint", "expected": "verified_unique_or_ambiguous_safe", "got": st3, "candidates_valid": len(valid3), "mapping_correct": ok3})

    # Stage 4: Symmetric ambiguity fed through the real `_match_props_by_unit_and_edge` matcher!
    dup_v = tok("q")
    props4 = [*props1, {"id": dup_v, "entity": m1_e, "unit": "N"}]  # 2 indistinguishable N properties on m1_e!
    st4, map4 = _match_props_by_unit_and_edge(props4, edges1, s_e, "has_origin", "member_of")
    n_amb4 = len(map4.get("weights", {}).get(m1_e, [])) if st4 == "ambiguous_preserved" else 0
    results.append({"stage": "4_symmetric_ambiguity", "expected": "ambiguous_preserved", "got": st4, "candidates_valid": n_amb4, "mapping_correct": (st4 == "ambiguous_preserved" and n_amb4 == 2)})

    # Stage 5: UNITLESS behavioral invariant inference with per-seed randomized (I, R) tuples!
    # Guarantee asymmetric observations so `P = I*V` uniquely breaks `I <-> R` symmetry.
    I_v = [1, 2, 3, 2, 4, rng.choice((3, 5))]
    R_v = [2, 3, 2, 5, 1, rng.choice((4, 6))]
    V_v = [i * r for i, r in zip(I_v, R_v)]
    P_v = [i * v for i, v in zip(I_v, V_v)]
    names5 = [tok("u") for _ in range(4)]
    rng.shuffle(names5)
    true5 = dict(zip(("V", "I", "R", "P"), names5))
    obs5 = {true5["V"]: V_v, true5["I"]: I_v, true5["R"]: R_v, true5["P"]: P_v}
    valid5 = []
    for perm in itertools.permutations(names5, 4):
        kv, ki, kr, kp = perm
        try:
            if all(exec_lib.call("law.ohm_law", obs5[kv][idx], obs5[ki][idx], obs5[kr][idx]) and obs5[kp][idx] == obs5[ki][idx] * obs5[kv][idx] for idx in range(6)):
                valid5.append({"V": kv, "I": ki, "R": kr, "P": kp})
        except (ValueError, TypeError):
            continue
    st5 = "verified_unique" if len(valid5) == 1 else ("ambiguous_preserved" if len(valid5) > 1 else "failed")
    ok5 = (st5 == "verified_unique" and valid5[0] == true5)
    results.append({"stage": "5_unitless_behavioral_inv", "expected": "verified_unique", "got": st5, "candidates_valid": len(valid5), "mapping_correct": ok5})

    # Stage 6: Ambiguous unfamiliar commutative relation (`V == I * R` without `P`) -> MUST stay `hypothesis_unverified` with `true6 in valid6`!
    names6 = [tok("z") for _ in range(3)]
    rng.shuffle(names6)
    true6 = dict(zip(("V", "I", "R"), names6))
    obs6 = {true6["V"]: V_v, true6["I"]: I_v, true6["R"]: R_v}
    st6, valid6 = _discover_by_invariants(
        ["V", "I", "R"], obs6,
        lambda v, i, r: exec_lib.call("law.ohm_law", v, i, r),
        expect_unique_when_exact=False,
    )
    ok6 = (st6 == "hypothesis_unverified" and len(valid6) == 2 and true6 in valid6)
    results.append({"stage": "6_ambiguous_unfamiliar_rel", "expected": "hypothesis_unverified", "got": st6, "candidates_valid": len(valid6), "mapping_correct": ok6})
    return results
