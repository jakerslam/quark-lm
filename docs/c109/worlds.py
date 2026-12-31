"""Cycle 109 — Extended Compositional Mechanics & Cross-Domain Synthetic Worlds.

Supports:
- Independent assemblies (`A_independent_2`, `A_independent_3_holdout`)
- Shared movable component spanning multiple assemblies (`B_shared_component`)
- Shared pivot resource constraint `p_A != p_B` (`B_shared_resource`)
- Fully coupled configuration where independent solving fails (`C_fully_coupled`)
- Alternative reasoning pathways (`D_alternatives`: mechanical OR bypass OR alt_route)
- Unknown forces & zero-arm annihilation fixtures (`E_unknown`)
- Revisions (`F_revisions`) and scaling grids (`G_scaling`)
- Non-mechanics transfer models (`scheduling`, `spatial_packing`, `resource_allocation`, `arithmetic`)
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, replace
from typing import Any


@dataclass(frozen=True)
class ExtComponent:
    identity: str
    assemblies: tuple[str, ...]  # supports shared components across >=2 assemblies!
    force: int | None            # None = unobserved external input in `force_bounds`
    positions: tuple[int, ...]   # positions[0] is the initial coordinate
    force_bounds: tuple[int, int] = (1, 4)


@dataclass(frozen=True)
class ExtWorld:
    name: str
    components: tuple[ExtComponent, ...]
    pivots: tuple[int, ...]
    clearance: int               # requires abs(x) < clearance for every component
    limit: int                   # action-count deadline (unit cost per move/pivot/prepare/bypass)
    routes: tuple[tuple[str, int], ...] = ()  # optional non-mechanical routes: ((route_name, cost), ...)
    pivot_rel: str | None = None  # None | "all_distinct" | "all_equal"
    law_variant: str = "signed_moment"  # "signed_moment" | "expanded_torque" | "strict_clearance"
    initial_pivots: tuple[tuple[str, int], ...] = ()  # defaults to 0 per assembly

    def assemblies(self) -> tuple[str, ...]:
        return tuple(sorted({a for c in self.components for a in c.assemblies}))

    def init_pivot_map(self) -> dict[str, int]:
        m = {a: 0 for a in self.assemblies()}
        for a, p in self.initial_pivots:
            if a in m:
                m[a] = p
        return m

    def dep_hash(self) -> str:
        payload = json.dumps({
            "c": [(c.identity, c.assemblies, c.force, c.positions, c.force_bounds) for c in self.components],
            "p": self.pivots, "cl": self.clearance, "l": self.limit,
            "r": self.routes, "pr": self.pivot_rel, "law": self.law_variant, "ip": self.initial_pivots,
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


TRACKS = ((-2, -1, 0), (1, 2), (-2, 0, 2), (-1, 0, 1))


def make_stratum(stratum: str, seed: int) -> ExtWorld:
    rng = random.Random(seed)
    if stratum == "A_independent_2":
        parts = tuple(
            ExtComponent(f"item{i}", ("aux" if i % 2 else "main",), rng.randrange(1, 5), TRACKS[i % 4])
            for i in range(4)
        )
        return ExtWorld("A_independent_2", parts, (-1, 0, 1), rng.randrange(2, 4), rng.randrange(3, 7))
    if stratum == "A_independent_3_holdout":
        # Held-out topology: 3 independent assemblies, 6 movable parts!
        names = ("alpha", "beta", "gamma")
        parts = tuple(
            ExtComponent(f"item{i}", (names[i // 2],), rng.randrange(1, 5), TRACKS[i % 4])
            for i in range(6)
        )
        return ExtWorld("A_independent_3_holdout", parts, (-1, 0, 1), rng.randrange(2, 4), rng.randrange(4, 8))
    if stratum == "B_shared_component":
        # `shared0` belongs to BOTH `main` and `aux` equilibrium equations!
        shared = ExtComponent("shared0", ("main", "aux"), rng.randrange(1, 4), (-2, -1, 0, 1, 2))
        c1 = ExtComponent("m1", ("main",), rng.randrange(1, 5), TRACKS[rng.randrange(4)])
        c2 = ExtComponent("a1", ("aux",), rng.randrange(1, 5), TRACKS[rng.randrange(4)])
        c3 = ExtComponent("m2", ("main",), rng.randrange(1, 5), (-1, 0, 1))
        return ExtWorld("B_shared_component", (shared, c1, c2, c3), (-1, 0, 1), rng.randrange(2, 4), rng.randrange(3, 7))
    if stratum == "B_shared_resource":
        # Two assemblies sharing a pivot-exclusion resource constraint (`p_main != p_aux`)!
        parts = tuple(
            ExtComponent(f"item{i}", ("aux" if i % 2 else "main",), rng.randrange(1, 5), TRACKS[i % 4])
            for i in range(4)
        )
        return ExtWorld("B_shared_resource", parts, (-1, 0, 1), rng.randrange(2, 4), rng.randrange(3, 7), pivot_rel="all_distinct")
    if stratum == "C_fully_coupled":
        # Shared component AND coupled equal pivots (`p_main == p_aux`) + tight deadline!
        shared = ExtComponent("bridge", ("main", "aux"), rng.randrange(1, 5), (-2, -1, 0, 1, 2))
        m1 = ExtComponent("m1", ("main",), rng.randrange(1, 5), (1, 2))
        m2 = ExtComponent("m2", ("main",), rng.randrange(1, 5), (-2, -1))
        a1 = ExtComponent("a1", ("aux",), rng.randrange(1, 5), (-2, 0, 2))
        a2 = ExtComponent("a2", ("aux",), rng.randrange(1, 5), (1, 2))
        return ExtWorld(
            "C_fully_coupled", (shared, m1, m2, a1, a2), (-1, 0, 1),
            rng.randrange(2, 4), rng.randrange(3, 7), pivot_rel="all_equal",
        )
    if stratum == "D_alternatives":
        # Coupled assemblies PLUS alternative non-mechanical pathways with varying costs!
        shared = ExtComponent("bridge", ("main", "aux"), rng.randrange(1, 4), (-2, -1, 0, 1))
        m1 = ExtComponent("m1", ("main",), rng.randrange(1, 5), TRACKS[rng.randrange(4)])
        a1 = ExtComponent("a1", ("aux",), rng.randrange(1, 5), TRACKS[rng.randrange(4)])
        b_cost = rng.choice((2, 3, 4))
        alt_cost = rng.choice((3, 4, 5))
        return ExtWorld(
            "D_alternatives", (shared, m1, a1), (-1, 0, 1),
            rng.randrange(2, 4), rng.randrange(3, 6),
            routes=(("bypass", b_cost), ("detour", alt_cost)),
        )
    raise ValueError(f"Unknown stratum: {stratum}")


def make_scaling_world(seed: int, n_parts: int, n_assemblies: int, dom_size: int, coupled_mode: str) -> ExtWorld:
    """Scaling benchmark grid (`independent`, `chain`, or `dense` coupling)."""
    rng = random.Random(seed)
    half = dom_size // 2
    full_dom = tuple(range(-half, -half + dom_size))
    asems = [f"a{k}" for k in range(n_assemblies)]
    parts: list[ExtComponent] = []
    for i in range(n_parts):
        primary = asems[i % n_assemblies]
        if coupled_mode == "independent":
            mem = (primary,)
        elif coupled_mode == "chain":
            # Couple adjacent assemblies `a_k` and `a_{k+1}` via one bridge part every boundary
            if i >= n_assemblies and i % n_assemblies != 0:
                mem = (primary, asems[(i - 1) % n_assemblies])
            else:
                mem = (primary,)
        else:  # dense
            # Every component joins up to 3 assemblies (dense constraint hypergraph!)
            extra = [asems[(i + s) % n_assemblies] for s in range(1, min(3, n_assemblies))]
            mem = tuple(dict.fromkeys([primary, *extra]))
        # Choose a subset track of size `dom_size` (shifted start for non-trivial moves)
        pos = tuple(rng.sample(full_dom, len(full_dom)))
        parts.append(ExtComponent(f"x{i}", mem, rng.randrange(1, 5), pos))
    pivs = (-1, 0, 1) if dom_size >= 3 else (0,)
    cl = max(2, half + 1)
    return ExtWorld(f"scale_{coupled_mode}_{n_parts}_{n_assemblies}_{dom_size}", tuple(parts), pivs, cl, n_parts + n_assemblies)


def make_unknown_fixtures() -> dict[str, ExtWorld]:
    """Finite completion-set epistemic fixtures (Stratum E)."""
    return {
        "zero_arm_robust": ExtWorld(
            "zero_arm_robust",
            (
                ExtComponent("u0", ("main",), None, (0, 1), force_bounds=(1, 4)),
                ExtComponent("b", ("main",), 2, (1,), force_bounds=(2, 2)),
                ExtComponent("c", ("main",), 2, (-1,), force_bounds=(2, 2)),
            ),
            (0,), 3, 2,
        ),
        "nonzero_arm_no_common_plan": ExtWorld(
            "nonzero_arm_no_common_plan",
            (
                ExtComponent("a", ("main",), None, (-2,), force_bounds=(1, 4)),
                ExtComponent("b", ("main",), 1, (0,), force_bounds=(1, 1)),
                ExtComponent("c", ("main",), 1, (0, 1, 2), force_bounds=(1, 1)),
            ),
            (-1, 0, 1), 3, 3,
        ),
        "impossible_all_completions": ExtWorld(
            "impossible_all_completions",
            (
                ExtComponent("u0", ("main",), None, (2,), force_bounds=(1, 4)),
                ExtComponent("b", ("main",), 1, (2,), force_bounds=(1, 1)),
            ),
            (0,), 3, 2,
        ),
        "contingent_mixed": ExtWorld(
            "contingent_mixed",
            (
                ExtComponent("u0", ("main",), None, (-2,), force_bounds=(1, 4)),
                ExtComponent("b", ("main",), 2, (1, 2), force_bounds=(2, 2)),
            ),
            (0,), 3, 2,
        ),
        "robust_via_bypass": ExtWorld(
            "robust_via_bypass",
            (
                ExtComponent("u0", ("main",), None, (-2,), force_bounds=(1, 4)),
                ExtComponent("b", ("main",), 2, (1,), force_bounds=(2, 2)),
            ),
            (0,), 3, 2, routes=(("bypass", 2),),
        ),
    }


def revise_world(w: ExtWorld, kind: str, seed: int) -> ExtWorld:
    """Apply a concrete structural revision to test invalidation safety (Stratum F)."""
    rng = random.Random(seed)
    comps = list(w.components)
    if kind == "force":
        idx = rng.randrange(len(comps))
        new_f = ((comps[idx].force or 1) % 4) + 1
        comps[idx] = replace(comps[idx], force=new_f)
        return replace(w, components=tuple(comps))
    if kind == "position":
        idx = rng.randrange(len(comps))
        p0 = comps[idx].positions[0]
        alt = [x for x in comps[idx].positions[1:]]
        if alt:
            comps[idx] = replace(comps[idx], positions=(alt[0], p0, *alt[1:]))
        return replace(w, components=tuple(comps))
    if kind == "track_drop":
        idx = rng.randrange(len(comps))
        if len(comps[idx].positions) > 1:
            comps[idx] = replace(comps[idx], positions=comps[idx].positions[:-1])
        return replace(w, components=tuple(comps))
    if kind == "clearance":
        return replace(w, clearance=2 if w.clearance >= 3 else 3)
    if kind == "membership":
        # Toggle sharing of component 0 across assemblies
        asems = w.assemblies()
        if len(asems) >= 2:
            if len(comps[0].assemblies) == 1:
                comps[0] = replace(comps[0], assemblies=asems[:2])
            else:
                comps[0] = replace(comps[0], assemblies=(comps[0].assemblies[0],))
        return replace(w, components=tuple(comps))
    if kind == "law":
        return replace(w, law_variant="expanded_torque" if w.law_variant == "signed_moment" else "signed_moment")
    raise ValueError(f"Unknown revision kind: {kind}")


def build_confirmatory_seeds(n: int = 24) -> list[int]:
    return [
        int.from_bytes(hashlib.sha256(f"quark-c109-confirmatory-v2:{i}".encode()).digest()[:8], "big") % (2**31 - 1)
        for i in range(n)
    ]


PILOT_SEEDS = list(range(8))
