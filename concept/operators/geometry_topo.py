"""Exact deterministic geometric and topological operators."""

from collections import deque
import math


def sphere_volume(radius: float) -> float:
    return (4.0 / 3.0) * math.pi * (radius**3)


def box_volume(w: float, h: float, d: float) -> float:
    return w * h * d


def sphere_fits_in_box(radius: float, box_dims: tuple[float, float, float]) -> bool:
    diam = 2.0 * radius
    return all(diam <= dim for dim in box_dims)


def distance_3d(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt(sum((ai - bi) ** 2 for ai, bi in zip(a, b)))


def connected_components(nodes: list[str], edges: list[tuple[str, str]]) -> list[set[str]]:
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)
    visited: set[str] = set()
    comps: list[set[str]] = []
    for n in nodes:
        if n in visited:
            continue
        comp = set()
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.add(cur)
            for nb in adj.get(cur, ()):
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        comps.append(comp)
    return comps


def has_cycle_directed(nodes: list[str], edges: list[tuple[str, str]]) -> bool:
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
    state: dict[str, int] = {}  # 0=visiting, 1=done

    def dfs(u: str) -> bool:
        state[u] = 0
        for v in adj.get(u, ()):
            if state.get(v) == 0:
                return True
            if v not in state and dfs(v):
                return True
        state[u] = 1
        return False

    return any(n not in state and dfs(n) for n in nodes)
