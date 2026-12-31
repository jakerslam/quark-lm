"""Foundations 109 — Unified Relational Cognition (`Map` + Single Resumable `Thread`),
Lifted Regression, C105/C107/C108 Adapter, and Conventional AC-3 CSP Comparator.

Zero edits to `docs/f105/planner.py`, `docs/c107/engine.py`, or `docs/c108/`.
"""
from __future__ import annotations

import pickle
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "synthetic", DOCS / "f105", DOCS / "f107", DOCS / "c107", DOCS / "c108", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from decompose import _build_route_plan, bipartite_components, solve_with_decomposition  # type: ignore[import-not-found]
from engine import Dynamic, Rule  # type: ignore[import-not-found]
from factored import (
    Constraint,
    Preimage,
    assign_to_trace,
    init_cost_map,
    propagate,
    world_to_preimage,
)
from model import AggregatingBinder  # type: ignore[import-not-found]
from planner import Action, Problem, Search  # type: ignore[import-not-found]
from regression import Investigation  # type: ignore[import-not-found]
from worlds import ExtWorld


# ---------------------------------------------------------------------------
# Foundations 109: Map (evolving compositional configuration) + Single Thread
# ---------------------------------------------------------------------------

@dataclass
class RelationalMap:
    """Ordinary compositional configuration updated by forward & backward steps alike."""
    domains: dict[str, frozenset[int]]
    constraints: tuple[Constraint, ...]
    init_map: dict[str, int]
    cost_cap: int
    alts: tuple[tuple[str, int], ...]
    provenance: str
    resolved_known: dict[str, int]
    partial_cost: int = 0


class RelationalThread:
    """Single resumable directional thread executing one shared loop on a `RelationalMap`."""

    def __init__(self, w: ExtWorld, *, equiv_mode: str = "signed_moment") -> None:
        self.w = w
        pre = world_to_preimage(w, equiv_mode=equiv_mode)
        init_m = init_cost_map(w)
        # Decompose into independent sub-maps cleanly via bipartite incidence
        comps = bipartite_components(pre.domains, pre.constraints)
        self.comp_maps: list[RelationalMap] = [
            RelationalMap(
                domains={v: pre.domains[v] for v in cv},
                constraints=ccs,
                init_map={v: init_m[v] for v in cv if v in init_m},
                cost_cap=w.limit - 1,
                alts=w.routes,
                provenance=w.dep_hash(),
                resolved_known={},
            )
            for cv, ccs in comps
        ]
        self.comp_idx = 0
        self.comp_solutions: list[tuple[int, dict[str, int]]] = []
        self.stack: list[tuple[dict[str, frozenset[int]], tuple[Constraint, ...], int]] = []
        self.best_comp_cost: int | None = None
        self.best_comp_assign: dict[str, int] | None = None
        self.remaining_budget = w.limit - 1
        self.best_route: tuple[int, list[str]] | None = None
        for rname, rcost in w.routes:
            if rcost <= w.limit and (self.best_route is None or rcost < self.best_route[0]):
                self.best_route = (rcost, _build_route_plan(rname, rcost))
        if self.best_route is not None:
            self.remaining_budget = min(self.remaining_budget, self.best_route[0] - 2)
        self.work: Counter[str] = Counter()
        self.direction_log: Counter[str] = Counter()
        self.pre = pre
        self.finished = False
        self.status = "running"
        self.result_cost: int | None = None
        self.result_trace: list[str] = []

    def _init_current_comp(self) -> bool:
        if self.comp_idx >= len(self.comp_maps):
            return False
        if self.remaining_budget < 0:
            self.status = "route_only" if self.best_route is not None else "impossible"
            self.finished = True
            return False
        cm = self.comp_maps[self.comp_idx]
        self.stack = [(dict(cm.domains), cm.constraints, 0)]
        self.best_comp_cost = None
        self.best_comp_assign = None
        return True

    def advance(self, steps: int = 20000) -> tuple[str, int | None, list[str]]:
        if self.finished:
            return self.status, self.result_cost, self.result_trace
        if not self.stack and not self._init_current_comp():
            return self._finalize()

        while steps > 0 and not self.finished:
            steps -= 1
            self.work["thread_steps"] += 1
            if not self.stack:
                if self.best_comp_assign is None or self.best_comp_cost is None:
                    self.status = "route_only" if self.best_route is not None else "impossible"
                    self.finished = True
                    return self._finalize()
                self.comp_solutions.append((self.best_comp_cost, self.best_comp_assign))
                self.remaining_budget -= self.best_comp_cost
                self.comp_idx += 1
                if not self._init_current_comp():
                    return self._finalize()
                continue

            dom, active, _ = self.stack.pop()
            cm = self.comp_maps[self.comp_idx]

            # Step 1: Forward known-fact check & backward/sideways relational propagation (same op!)
            pdom, nact, nar = propagate(dom, active, stats=self.work)
            self.direction_log["propagate_bidirectional"] += 1
            if pdom is None:
                self.direction_log["contradiction_pruned"] += 1
                continue

            # Step 2: Intersect with remaining cost budget (forward initial state ∩ backward goal bound!)
            ncost = sum(1 for v in cm.init_map if len(pdom[v]) == 1 and next(iter(pdom[v])) != cm.init_map[v])
            eff_cap = self.remaining_budget if self.best_comp_cost is None else min(self.remaining_budget, self.best_comp_cost - 1)
            if ncost > eff_cap:
                self.direction_log["budget_pruned"] += 1
                continue

            # Step 3: Check completion vs branch narrowest unresolved variable (intermediate sub-clause!)
            free = [v for v, d in pdom.items() if len(d) > 1]
            if not free:
                assign = {v: next(iter(d)) for v, d in pdom.items()}
                self.work["materialized_bindings"] += 1
                self.direction_log["verify_complete"] += 1
                from factored import _eval_constraint_ground
                if all(_eval_constraint_ground(c, assign) for c in cm.constraints):
                    if ncost <= eff_cap:
                        self.best_comp_cost = ncost
                        self.best_comp_assign = assign
                continue

            # Step 4: Branch narrowest unresolved variable (push alternatives onto resumable stack!)
            var = min(free, key=lambda v: (len(pdom[v]), v))
            vals = sorted(
                pdom[var],
                key=lambda x: (0 if (var in cm.init_map and x == cm.init_map[var]) else 1, x),
                reverse=True,  # LIFO stack pops init value FIRST!
            )
            self.direction_log["suspend_branch"] += 1
            for val in vals:
                ndom = dict(pdom)
                ndom[var] = frozenset({val})
                self.stack.append((ndom, nact, ncost))

        if not self.finished:
            return "budget", None, []
        return self._finalize()

    def _finalize(self) -> tuple[str, int | None, list[str]]:
        self.finished = True
        candidates: list[tuple[int, list[str]]] = []
        if self.comp_idx >= len(self.comp_maps) and len(self.comp_solutions) == len(self.comp_maps):
            merged: dict[str, int] = {}
            tot = 1
            for sc, sa in self.comp_solutions:
                tot += sc
                merged.update(sa)
            if tot <= self.w.limit:
                candidates.append((tot, assign_to_trace(self.w, merged)))
        if self.best_route is not None:
            candidates.append(self.best_route)
        if not candidates:
            self.status, self.result_cost, self.result_trace = "impossible", None, []
        else:
            best = min(candidates, key=lambda t: (t[0], t[1]))
            self.status, self.result_cost, self.result_trace = "solved", best[0], best[1]
        return self.status, self.result_cost, self.result_trace


# ---------------------------------------------------------------------------
# Conventional Lifted Goal Regression (no eager concrete `pass` grounding!)
# ---------------------------------------------------------------------------

def solve_lifted_regression(w: ExtWorld, *, stats: Counter[str] | None = None) -> tuple[str, int | None, list[str], Preimage]:
    """Conventional lifted goal regression (no decomposition, no eager `pass` grounding).

    Zero `pickle.dumps` inside timed region; returns `pre` so caller sizes outside timer!
    """
    st = stats if stats is not None else Counter()
    st["lifted_goal_expansions"] += 1
    pre = world_to_preimage(w)
    status, cost, trace, _ = solve_with_decomposition(w, mode="no_decomposition", use_prop=True, pre_built=pre, stats=st)
    return status, cost, trace, pre


# ---------------------------------------------------------------------------
# Adapter to UNCHANGED C105/C107/C108 Engines (`indexed_forward`, `demand_forward`, `grounded_regression`)
# ---------------------------------------------------------------------------

def compile_ext_to_c108(w: ExtWorld) -> tuple[tuple[Rule, ...], tuple[tuple[Any, ...], ...], Problem]:
    """Compile any `ExtWorld` cleanly into unchanged C107/C108 `Rule` & `Problem` interface."""
    asems = w.assemblies()
    init_p = w.init_pivot_map()
    ids = {c.identity: i for i, c in enumerate(w.components)}
    piv_slots = {a: len(ids) + i for i, a in enumerate(asems)}
    finished = len(ids) + len(piv_slots)
    route_slots = {rname: finished + 1 + i for i, (rname, _) in enumerate(w.routes)}
    n_slots = finished + 1 + len(route_slots)

    domains_l: list[tuple[Any, ...]] = [c.positions for c in w.components] + [w.pivots] * len(piv_slots) + [(0, 1)]
    initial_l: list[Any] = [c.positions[0] for c in w.components] + [init_p[a] for a in asems] + [0]
    for rname, rcost in w.routes:
        domains_l.append(tuple(range(max(1, rcost))))
        initial_l.append(0)
    assert len(domains_l) == n_slots

    def eq(slot: int, val: int) -> tuple[Any, ...]:
        return ("eq", ("slot", slot), val)

    rules: list[Rule] = []
    for c in w.components:
        for x in c.positions:
            rules.append(Rule(f"place/{c.identity}/{x}", (finished,), (eq(finished, 0),), ((ids[c.identity], x),)))
    for a, sl in piv_slots.items():
        for pv in w.pivots:
            rules.append(Rule(f"pivot/{a}/{pv}", (finished,), (eq(finished, 0),), ((sl, pv),)))
    for rname, rcost in w.routes:
        rsl = route_slots[rname]
        if rcost == 1:
            rules.append(Rule(f"exec_route/{rname}", (finished,), (eq(finished, 0),), ((finished, 1),)))
        else:
            rules.append(Rule(f"prepare/{rname}", (finished, rsl), (eq(finished, 0), eq(rsl, 0)), ((rsl, 1),)))
            for k in range(1, rcost - 1):
                rules.append(Rule(f"wait/{rname}/{k}", (finished, rsl), (eq(finished, 0), eq(rsl, k)), ((rsl, k + 1),)))
            rules.append(Rule(f"exec_route/{rname}", (finished, rsl), (eq(finished, 0), eq(rsl, rcost - 1)), ((finished, 1),)))

    checks: list[tuple[Any, ...]] = [eq(finished, 0)]
    for a, psl in piv_slots.items():
        terms = [
            ("mechanics.signed_moment", c.force, ("slot", ids[c.identity]), ("slot", psl))
            for c in w.components
            if a in c.assemblies
        ]
        term: Any = 0
        for t in terms:
            term = ("add", term, t)
        checks.append(("eq", term, 0))
    for c in w.components:
        checks.append(("le", ("slot", ids[c.identity]), w.clearance - 1))
        checks.append(("le", 1 - w.clearance, ("slot", ids[c.identity])))
    if w.pivot_rel == "all_distinct" and len(asems) >= 2:
        for i in range(len(asems)):
            for j in range(i + 1, len(asems)):
                s1, s2 = piv_slots[asems[i]], piv_slots[asems[j]]
                # Encode s1 != s2 via existing total scalar ops: `(s1 - s2)*(s1 - s2) >= 1`
                diff = ("sub_s", ("slot", s1), ("slot", s2))
                checks.append(("le", 1, ("mul_s", diff, diff)))
    elif w.pivot_rel == "all_equal" and len(asems) >= 2:
        for i in range(len(asems) - 1):
            checks.append(("eq", ("slot", piv_slots[asems[i]]), ("slot", piv_slots[asems[i + 1]])))
    rules.append(Rule("pass", tuple(range(finished + 1)), tuple(checks), ((finished, 1),)))
    return tuple(rules), tuple(domains_l), Problem(tuple(initial_l), ((finished, 1),), w.limit, ())


class ExtAggBinder(AggregatingBinder):
    """Extends C108 `AggregatingBinder` with generic `sub_s`/`mul_s` for `s1 != s2` guard."""

    def evaluate(self, e: Any, state: Any) -> Any:
        if isinstance(e, tuple) and e[0] in ("sub_s", "mul_s"):
            x = self.evaluate(e[1], state)
            y = self.evaluate(e[2], state)
            self.count["aggregate_calls"] += 1
            if x is None or y is None:
                return None
            return x - y if e[0] == "sub_s" else x * y
        return super().evaluate(e, state)


# ---------------------------------------------------------------------------
# Strong Domain-Specialized Conventional Comparator (`conv_csp_ac3`)
# ---------------------------------------------------------------------------

def solve_conv_csp_ac3(w: ExtWorld) -> tuple[str, int | None, list[str]]:
    """Fast domain-specific exact algebraic + component solver (separate baseline!)."""
    best_route: tuple[int, list[str]] | None = None
    for rname, rcost in w.routes:
        if rcost <= w.limit and (best_route is None or rcost < best_route[0]):
            best_route = (rcost, _build_route_plan(rname, rcost))

    asems = w.assemblies()
    init_p = w.init_pivot_map()
    # Union-find independent assembly components
    parent = {a: a for a in asems}
    def find(a: str) -> str:
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    for c in w.components:
        for a in c.assemblies[1:]:
            union(c.assemblies[0], a)
    if w.pivot_rel in ("all_distinct", "all_equal"):
        for a in asems[1:]:
            union(asems[0], a)

    groups: dict[str, list[str]] = defaultdict(list)
    for a in asems:
        groups[find(a)].append(a)

    mech_moves: list[str] = []
    mech_cost = 0
    mech_ok = True
    for _, grp_asems in sorted(groups.items()):
        gset = set(grp_asems)
        gparts = [c for c in w.components if gset & set(c.assemblies)]
        perm = [[x for x in c.positions if abs(x) < w.clearance] for c in gparts]
        if any(not p for p in perm):
            mech_ok = False
            break
        best_g: tuple[int, list[str]] | None = None
        for pvals in product(w.pivots, repeat=len(grp_asems)):
            if w.pivot_rel == "all_distinct" and len(set(pvals)) != len(pvals):
                continue
            if w.pivot_rel == "all_equal" and len(set(pvals)) > 1:
                continue
            pmap = dict(zip(grp_asems, pvals))
            pc = sum(1 for a in grp_asems if pmap[a] != init_p[a])
            if best_g is not None and pc >= best_g[0]:
                continue
            # Precompute assembly term lists
            eqs = [(pmap[a], [(c.force or 0, i) for i, c in enumerate(gparts) if a in c.assemblies]) for a in grp_asems]
            for xs in product(*perm):
                ok = True
                for pv, terms in eqs:
                    if sum(f * xs[i] for f, i in terms) != pv * sum(f for f, _ in terms):
                        ok = False
                        break
                if ok:
                    mc = pc + sum(1 for i, c in enumerate(gparts) if xs[i] != c.positions[0])
                    if best_g is None or mc < best_g[0]:
                        path = [f"pivot/{a}/{pmap[a]}" for a in grp_asems if pmap[a] != init_p[a]] + [
                            f"place/{c.identity}/{xs[i]}" for i, c in enumerate(gparts) if xs[i] != c.positions[0]
                        ]
                        best_g = (mc, path)
        if best_g is None:
            mech_ok = False
            break
        mech_cost += best_g[0]
        mech_moves.extend(best_g[1])

    candidates: list[tuple[int, list[str]]] = []
    if mech_ok and mech_cost + 1 <= w.limit:
        candidates.append((mech_cost + 1, [*mech_moves, "pass"]))
    if best_route is not None:
        candidates.append(best_route)
    if not candidates:
        return "impossible", None, []
    b = min(candidates, key=lambda t: (t[0], t[1]))
    return "solved", b[0], b[1]
