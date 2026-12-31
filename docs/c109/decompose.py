"""Cycle 109 — Dependency-Derived Structural Decomposition & Six Matched Controls.

Derives separable components strictly from active `(vars, constraints)` bipartite incidence
(never peeking at assembly IDs!). Transparently notes equivalence between `dep_derived`
and textbook CSP Union-Find connected components (`conv_csp_graph`).
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict, deque
from typing import Any

from factored import (
    Constraint,
    Preimage,
    _eval_constraint_ground,
    assign_to_trace,
    init_cost_map,
    propagate,
    solve_component_deferred,
    world_to_preimage,
)
from worlds import ExtWorld


def bipartite_components(
    domains: dict[str, frozenset[int]],
    constraints: tuple[Constraint, ...],
) -> list[tuple[list[str], tuple[Constraint, ...]]]:
    """Extract exact connected components from variable-constraint incidence graph."""
    all_vars = sorted(domains.keys())
    if not all_vars:
        return []
    var_to_cs: dict[str, list[int]] = defaultdict(list)
    for ci, c in enumerate(constraints):
        for v in c.vars:
            if v in domains:
                var_to_cs[v].append(ci)

    seen_v: set[str] = set()
    seen_c: set[int] = set()
    comps: list[tuple[list[str], tuple[Constraint, ...]]] = []
    for v0 in all_vars:
        if v0 in seen_v:
            continue
        q: deque[str] = deque([v0])
        seen_v.add(v0)
        cvars: list[str] = []
        cc_idx: list[int] = []
        while q:
            v = q.popleft()
            cvars.append(v)
            for ci in var_to_cs[v]:
                if ci in seen_c:
                    continue
                seen_c.add(ci)
                cc_idx.append(ci)
                for u in constraints[ci].vars:
                    if u in domains and u not in seen_v:
                        seen_v.add(u)
                        q.append(u)
        comps.append((sorted(cvars), tuple(constraints[i] for i in sorted(cc_idx))))
    return comps


def union_find_components(
    domains: dict[str, frozenset[int]],
    constraints: tuple[Constraint, ...],
) -> list[tuple[list[str], tuple[Constraint, ...]]]:
    """Conventional textbook CSP Union-Find connected-component decomposition."""
    parent = {v: v for v in domains}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for c in constraints:
        vs = [v for v in c.vars if v in domains]
        for v in vs[1:]:
            union(vs[0], v)

    grp_v: dict[str, list[str]] = defaultdict(list)
    for v in sorted(domains):
        grp_v[find(v)].append(v)
    grp_c: dict[str, list[Constraint]] = defaultdict(list)
    for c in constraints:
        vs = [v for v in c.vars if v in domains]
        if vs:
            grp_c[find(vs[0])].append(c)
    return [(grp_v[r], tuple(grp_c[r])) for r in sorted(grp_v)]


def oracle_partition(w: ExtWorld) -> list[set[str]]:
    """True physical component partition derived from world assembly membership & pivot_rel."""
    asems = w.assemblies()
    parent = {a: a for a in asems}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for c in w.components:
        for a in c.assemblies[1:]:
            union(c.assemblies[0], a)
    if w.pivot_rel in ("all_distinct", "all_equal") and len(asems) >= 2:
        for a in asems[1:]:
            union(asems[0], a)

    groups: dict[str, set[str]] = defaultdict(set)
    for a in asems:
        r = find(a)
        groups[r].add(f"p:{a}")
    for c in w.components:
        groups[find(c.assemblies[0])].add(f"x:{c.identity}")
    return [groups[r] for r in sorted(groups)]


def _build_route_plan(rname: str, rcost: int) -> list[str]:
    if rcost == 1:
        return [f"exec_route/{rname}"]
    waits = [f"wait/{rname}/{k}" for k in range(1, rcost - 1)]
    return [f"prepare/{rname}", *waits, f"exec_route/{rname}"]


def solve_with_decomposition(
    w: ExtWorld,
    mode: str = "dep_derived",
    *,
    equiv_mode: str = "signed_moment",
    use_prop: bool = True,
    seed: int = 0,
    pre_built: Preimage | None = None,
    stats: Counter[str] | None = None,
) -> tuple[str, int | None, list[str], dict[str, Any]]:
    """Solve `ExtWorld` under one of the 6 preregistered decomposition controls.

    Modes:
      `no_decomposition`, `oracle_supplied`, `dep_derived`,
      `random_group`, `false_independent`, `conv_csp_graph`.
    """
    st = stats if stats is not None else Counter()
    pre = pre_built if pre_built is not None else world_to_preimage(w, equiv_mode=equiv_mode)
    init_map = init_cost_map(w)
    mech_cap = w.limit - 1  # reserve 1 action for terminal `pass`

    # Check non-mechanical alternative routes (preserved alongside mechanical route!)
    best_route: tuple[int, list[str]] | None = None
    for rname, rcost in w.routes:
        if rcost <= w.limit and (best_route is None or rcost < best_route[0]):
            best_route = (rcost, _build_route_plan(rname, rcost))

    if mech_cap < 0:
        if best_route is not None:
            return "solved", best_route[0], best_route[1], {"n_components": 0, "partition": []}
        return "impossible", None, [], {"n_components": 0, "partition": []}

    # Partition variables & constraints according to `mode`
    if mode == "no_decomposition":
        comps = [(sorted(pre.domains.keys()), pre.constraints)]
    elif mode == "dep_derived":
        comps = bipartite_components(pre.domains, pre.constraints)
    elif mode == "conv_csp_graph":
        comps = union_find_components(pre.domains, pre.constraints)
    elif mode == "oracle_supplied":
        parts = oracle_partition(w)
        comps = []
        for pv in parts:
            cs = tuple(c for c in pre.constraints if c.vars & pv)
            comps.append((sorted(pv), cs))
    elif mode == "false_independent":
        # Explicitly unsound control: split by assembly ID ignoring shared components & pivot_rel!
        comps = []
        for a in w.assemblies():
            pv = {f"p:{a}"} | {f"x:{c.identity}" for c in w.components if a in c.assemblies}
            cs = tuple(c for c in pre.constraints if c.cid == f"bal:{a}" or (c.op == "abs_le" and c.vars <= pv))
            comps.append((sorted(pv), cs))
    elif mode == "random_group":
        rng = random.Random(seed)
        vlist = list(pre.domains.keys())
        rng.shuffle(vlist)
        mid = max(1, len(vlist) // 2)
        groups = [set(vlist[:mid]), set(vlist[mid:])] if len(vlist) > 1 else [set(vlist)]
        comps = [(sorted(g), tuple(c for c in pre.constraints if c.vars <= g)) for g in groups if g]
    else:
        raise ValueError(f"Unknown decomposition mode: {mode}")

    st["n_components"] = len(comps)
    merged_assign: dict[str, int] = {}
    mech_cost = 0
    mech_ok = True
    remaining = mech_cap
    if best_route is not None:
        # Don't waste effort if mechanical can't beat non-mechanical route
        remaining = min(remaining, best_route[0] - 2)
    if remaining < 0:
        mech_ok = False
    else:
        for cvars, ccs in comps:
            sub_dom = {v: pre.domains[v] for v in cvars}
            sub_init = {v: init_map[v] for v in cvars if v in init_map}
            status, scost, sassign = solve_component_deferred(
                sub_dom, ccs, sub_init, remaining, use_prop=use_prop, stats=st
            )
            if status == "budget":
                # Never silently downgrade budget exhaustion to a possibly suboptimal route!
                return "budget", None, [], {"n_components": len(comps), "partition": [sorted(cv) for cv, _ in comps]}
            if status != "solved" or sassign is None or scost is None:
                mech_ok = False
                break
            merged_assign.update(sassign)
            mech_cost += scost
            remaining -= scost

    info = {
        "n_components": len(comps),
        "partition": [cv for cv, _ in comps],
        "cartesian": pre.cartesian_size(),
        "dedup": pre.dedup_stats(),
    }
    candidates: list[tuple[int, list[str]]] = []
    if mech_ok:
        total_m = mech_cost + 1
        if total_m <= w.limit:
            candidates.append((total_m, assign_to_trace(w, merged_assign)))
    if best_route is not None:
        candidates.append(best_route)
    if not candidates:
        return "impossible", None, [], info
    best = min(candidates, key=lambda t: (t[0], t[1]))
    return "solved", best[0], best[1], info
