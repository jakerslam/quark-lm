"""Cycle 109 — Independent Raw-Physics Oracle, Witness Replay & Completion Classifier.

ZERO imports from `factored.py`, `decompose.py`, or `unified.py`.
Used solely for ground-truth checking and independent verification!
"""
from __future__ import annotations

from collections import deque
from dataclasses import replace
from itertools import product
from typing import Any

from worlds import ExtWorld


def _is_balanced(w: ExtWorld, pos: dict[str, int], piv: dict[str, int]) -> bool:
    for a in w.assemblies():
        members = [c for c in w.components if a in c.assemblies]
        assert all(c.force is not None for c in members), "unknown force in concrete balance check"
        if sum((c.force or 0) * (pos[c.identity] - piv[a]) for c in members) != 0:
            return False
    if w.pivot_rel == "all_distinct":
        vals = list(piv.values())
        if len(set(vals)) != len(vals):
            return False
    elif w.pivot_rel == "all_equal":
        if len(set(piv.values())) > 1:
            return False
    return True


def _is_clear(w: ExtWorld, pos: dict[str, int]) -> bool:
    return all(abs(pos[c.identity]) < w.clearance for c in w.components)


def verify_witness(w: ExtWorld, trace: list[str], *, equilibrium: bool = True, clearance: bool = True) -> int:
    """Replay a plan trace directly against raw physical laws; returns length or raises AssertionError."""
    pos = {c.identity: c.positions[0] for c in w.components}
    c_map = {c.identity: c for c in w.components}
    piv = w.init_pivot_map()
    asems = set(w.assemblies())
    route_costs = dict(w.routes)
    prepared: set[str] = set()
    done = False
    for step in trace:
        assert not done, f"Action after completion: {step}"
        if step.startswith("place/"):
            _, cid, xs = step.split("/")
            x = int(xs)
            assert cid in c_map and x in c_map[cid].positions, f"Invalid place: {step}"
            pos[cid] = x
        elif step.startswith("pivot/"):
            _, aid, ps = step.split("/")
            pv = int(ps)
            assert aid in asems and pv in w.pivots, f"Invalid pivot: {step}"
            piv[aid] = pv
        elif step.startswith("prepare/"):
            _, rname = step.split("/")
            assert rname in route_costs, f"Invalid prepare: {step}"
            prepared.add(rname)
        elif step.startswith("exec_route/"):
            _, rname = step.split("/")
            assert rname in route_costs, f"Invalid exec_route: {step}"
            if route_costs[rname] > 1:
                assert rname in prepared, f"exec_route before prepare: {step}"
            done = True
        elif step.startswith("wait/"):
            _, rname, ks = step.split("/")
            k = int(ks)
            assert rname in route_costs and rname in prepared and 1 <= k < route_costs[rname] - 1
        elif step == "pass":
            if equilibrium:
                assert _is_balanced(w, pos, piv), f"Unbalanced witness: pos={pos}, piv={piv}"
            if clearance:
                assert _is_clear(w, pos), f"Clearance violated: pos={pos}, c={w.clearance}"
            done = True
        else:
            raise AssertionError(f"Unknown action: {step}")
    assert done, "Trace did not achieve goal!"
    # Enforce declared route cost if a non-mechanical route was taken
    for rname, rcost in route_costs.items():
        if f"exec_route/{rname}" in trace:
            assert len(trace) >= rcost, f"Route {rname} executed under cost {len(trace)} < {rcost}"
    assert len(trace) <= w.limit, f"Trace len {len(trace)} > limit {w.limit}"
    return len(trace)


def enumerate_exact(w: ExtWorld) -> tuple[str, int | None]:
    """Independent raw-fact BFS for small worlds (matches C108 oracle semantics)."""
    comps = w.components
    asems = w.assemblies()
    init_p = w.init_pivot_map()
    start = (
        tuple(c.positions[0] for c in comps),
        tuple(init_p[a] for a in asems),
        frozenset(),
        False,
    )
    route_costs = dict(w.routes)

    def step_actions(s: tuple[Any, ...]):
        xs, ps, prep, done = s
        if done:
            return
        for i, c in enumerate(comps):
            for x in c.positions:
                if x != xs[i]:
                    yield (xs[:i] + (x,) + xs[i + 1 :], ps, prep, False)
        for j, a in enumerate(asems):
            for pv in w.pivots:
                if pv != ps[j]:
                    yield (xs, ps[:j] + (pv,) + ps[j + 1 :], prep, False)
        # Mechanical pass
        pos = {c.identity: xs[i] for i, c in enumerate(comps)}
        piv = {a: ps[j] for j, a in enumerate(asems)}
        if _is_balanced(w, pos, piv) and _is_clear(w, pos):
            yield (xs, ps, prep, True)

    best_opt: int | None = None
    # Non-mechanical routes have fixed declared unit lengths
    for _, rcost in route_costs.items():
        if rcost <= w.limit and (best_opt is None or rcost < best_opt):
            best_opt = rcost

    q = deque([(start, 0)])
    seen = {start}
    while q:
        s, t = q.popleft()
        if best_opt is not None and t >= best_opt:
            continue
        if t >= w.limit:
            continue
        for nxt in step_actions(s):
            if nxt[-1]:
                nt = t + 1
                if nt <= w.limit and (best_opt is None or nt < best_opt):
                    best_opt = nt
            elif nxt not in seen:
                seen.add(nxt)
                q.append((nxt, t + 1))
    return ("solved", best_opt) if best_opt is not None else ("impossible", None)


def verify_exact_algebraic(w: ExtWorld) -> tuple[str, int | None]:
    """Independent exact optimum verifier via direct assignment minimum edit cost (for larger N=6..8)."""
    comps = w.components
    asems = w.assemblies()
    init_p = w.init_pivot_map()
    best: int | None = None
    for _, rcost in w.routes:
        if rcost <= w.limit and (best is None or rcost < best):
            best = rcost
    # Direct permitted position check (safe fast independent check for small domains)
    perm_pos = [[x for x in c.positions if abs(x) < w.clearance] for c in comps]
    if all(perm_pos):
        for pv_tup in product(w.pivots, repeat=len(asems)):
            if w.pivot_rel == "all_distinct" and len(set(pv_tup)) != len(pv_tup):
                continue
            if w.pivot_rel == "all_equal" and len(set(pv_tup)) > 1:
                continue
            piv = {a: pv_tup[j] for j, a in enumerate(asems)}
            p_cost = sum(1 for j, a in enumerate(asems) if pv_tup[j] != init_p[a])
            if best is not None and p_cost + 1 >= best:
                continue
            for xs in product(*perm_pos):
                pos = {c.identity: xs[i] for i, c in enumerate(comps)}
                if _is_balanced(w, pos, piv):
                    cost = p_cost + sum(1 for i, c in enumerate(comps) if xs[i] != c.positions[0]) + 1
                    if cost <= w.limit and (best is None or cost < best):
                        best = cost
    return ("solved", best) if best is not None else ("impossible", None)


def classify_completions(w: ExtWorld) -> dict[str, Any]:
    """Exact finite completion-set quantifier for unknown force variables."""
    unk = [(i, c) for i, c in enumerate(w.components) if c.force is None]
    if not unk:
        st, opt = enumerate_exact(w)
        return {"class": "known_solved" if st == "solved" else "known_impossible", "status": st, "opt": opt}
    ranges = [range(c.force_bounds[0], c.force_bounds[1] + 1) for _, c in unk]
    comp_results: list[tuple[tuple[int, ...], str, int | None]] = []
    # Collect all candidate plans valid for the first completion, then test across ALL completions
    c0_worlds: list[ExtWorld] = []
    for fvals in product(*ranges):
        cl = list(w.components)
        for (idx, comp), fv in zip(unk, fvals):
            cl[idx] = replace(comp, force=fv)
        cw = replace(w, components=tuple(cl))
        c0_worlds.append(cw)
        st, opt = verify_exact_algebraic(cw)
        comp_results.append((fvals, st, opt))

    solved_flags = [st == "solved" for _, st, _ in comp_results]
    if not any(solved_flags):
        return {"class": "impossible_all_completions", "completions": comp_results}
    if not all(solved_flags):
        return {"class": "contingent_mixed", "completions": comp_results}

    # Check if there exists ONE concrete mechanical configuration valid across EVERY completion within `limit`
    asems = w.assemblies()
    init_p = w.init_pivot_map()
    perm_pos = [[x for x in c.positions if abs(x) < w.clearance] for c in w.components]
    common_plan: tuple[int, list[str], bool] | None = None
    if all(perm_pos):
        for pv_tup in product(w.pivots, repeat=len(asems)):
            piv = {a: pv_tup[j] for j, a in enumerate(asems)}
            p_cost = sum(1 for j, a in enumerate(asems) if pv_tup[j] != init_p[a])
            for xs in product(*perm_pos):
                pos = {c.identity: xs[i] for i, c in enumerate(w.components)}
                cost = p_cost + sum(1 for i, c in enumerate(w.components) if xs[i] != w.components[i].positions[0]) + 1
                if cost > w.limit:
                    continue
                if all(_is_balanced(cw, pos, piv) for cw in c0_worlds):
                    zero_arm = all(all(pos[c.identity] == piv[a] for a in c.assemblies) for _, c in unk)
                    plan = (
                        [f"pivot/{a}/{piv[a]}" for a in asems if piv[a] != init_p[a]]
                        + [f"place/{c.identity}/{pos[c.identity]}" for c in w.components if pos[c.identity] != c.positions[0]]
                        + ["pass"]
                    )
                    if common_plan is None or cost < common_plan[0]:
                        common_plan = (cost, plan, zero_arm)
    # Check non-mechanical routes valid across ALL completions first (robust without zero-arm cancellation!)
    for rname, rcost in w.routes:
        if rcost <= w.limit:
            waits = [f"wait/{rname}/{k}" for k in range(1, rcost - 1)]
            plan = [f"exec_route/{rname}"] if rcost == 1 else [f"prepare/{rname}", *waits, f"exec_route/{rname}"]
            if common_plan is None or rcost < common_plan[0]:
                common_plan = (rcost, plan, False)
    if common_plan is not None:
        return {
            "class": "zero_arm_irrelevant" if common_plan[2] else "robust_valid",
            "opt": common_plan[0],
            "witness": common_plan[1],
            "completions": comp_results,
        }
    return {"class": "conditional_only", "completions": comp_results}
