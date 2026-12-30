"""Cycle 98 — Minimal Topology-First Computational Substrate (Level 0–2).

Pure Python, zero external dependencies, zero production imports.
Fixed 8-primitive basis over 4-bit registers {0..15}.
All 8 primitives are total bijections on {0..15} (exact inverses derived automatically!).
"""
from __future__ import annotations

import hashlib
import random
from collections import defaultdict
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Fixed 8-primitive basis (total deterministic bijections on 0..15)
# ---------------------------------------------------------------------------

def _rotl1(x: int) -> int: return ((x << 1) | (x >> 3)) & 0xF
def _swap2(x: int) -> int: return ((x & 0x3) << 2) | ((x >> 2) & 0x3)
def _xor5(x: int) -> int: return x ^ 0x5
def _xorA(x: int) -> int: return x ^ 0xA
def _add3(x: int) -> int: return (x + 3) & 0xF
def _add7(x: int) -> int: return (x + 7) & 0xF
def _invb(x: int) -> int: return x ^ 0xF
def _sqmx(x: int) -> int: return (x * 5 + 1) & 0xF  # gcd(5,16)=1 -> bijective!

PRIMS: tuple[Callable[[int], int], ...] = (_rotl1, _swap2, _xor5, _xorA, _add3, _add7, _invb, _sqmx)
PRIM_NAMES: tuple[str, ...] = ("rotl1", "swap2", "xor5", "xorA", "add3", "add7", "invb", "sqmx")
N_PRIMS = len(PRIMS)

# Automatically derived finite inverse tables directly from primitive evaluation (zero hand-coded inverses!)
PRIM_INV_TABLES: tuple[tuple[int, ...], ...] = tuple(
    tuple(next(x for x in range(16) if fn(x) == y) for y in range(16))
    for fn in PRIMS
)
PRIM_FWD_TABLES: tuple[tuple[int, ...], ...] = tuple(
    tuple(fn(x) for x in range(16)) for fn in PRIMS
)


def det_seed(base_seed: int, tag: str) -> int:
    h = hashlib.sha256(f"{base_seed}:{tag}".encode()).digest()
    return int.from_bytes(h[:8], "big") % (2**31 - 1)


def build_confirmatory_seeds(n: int = 32) -> list[int]:
    return [
        int.from_bytes(hashlib.sha256(f"quark-c98-confirmatory-v2:{i}".encode()).digest()[:8], "big") % (2**31 - 1)
        for i in range(n)
    ]


DEV_SEEDS = [2001, 2002, 2003, 2004]


# ---------------------------------------------------------------------------
# Fast exact program evaluation & behavior vector (16-tuple on 0..15)
# ---------------------------------------------------------------------------

def eval_seq(seq: tuple[int, ...]) -> tuple[int, ...]:
    """Compute exact 16-input behavior vector `(seq(0), ..., seq(15))`."""
    state = list(range(16))
    for op in seq:
        tbl = PRIM_FWD_TABLES[op]
        state = [tbl[x] for x in state]
    return tuple(state)


def expand_program(seq: tuple[int | str, ...], composites: dict[str, tuple[int, ...]]) -> tuple[int, ...]:
    """Transparently expand acquired composite IDs into raw primitive sequence."""
    out: list[int] = []
    for item in seq:
        if isinstance(item, int):
            out.append(item)
        else:
            out.extend(composites[item])
    return tuple(out)


def verify_behavior(
    candidate_seq: tuple[int, ...],
    target_beh: tuple[int, ...],
    cache: dict[tuple[int, ...], tuple[int, ...]] | None = None,
) -> tuple[bool, int]:
    """Terminal-only full-domain verifier (zero intermediate signal!).

    Returns (exact_match, raw_vec_steps). Callers MUST track `proposals` separately
    at equalized 1.0 unit per call to separate selection from execution!
    """
    if cache is not None and candidate_seq in cache:
        beh = cache[candidate_seq]
        steps = 1  # single compiled lookup
    else:
        beh = eval_seq(candidate_seq)
        steps = len(candidate_seq)
        if cache is not None:
            cache[candidate_seq] = beh
    return (beh == target_beh), steps


# ---------------------------------------------------------------------------
# Maslov–Sneppen Degree-Preserving Randomization (Null Topology Control)
# ---------------------------------------------------------------------------

def maslov_sneppen_rewire(adj: dict[int, list[int]], rng: random.Random, swaps_mult: int = 10) -> dict[int, list[int]]:
    """Produce a degree-exact randomized copy of undirected `adj` (zero structural correlation!)."""
    edge_set: set[tuple[int, int]] = set()
    for u, nbrs in adj.items():
        for v in nbrs:
            if u < v:
                edge_set.add((u, v))
    edges = list(edge_set)
    n_edges = len(edges)
    if n_edges < 2:
        return {u: list(v) for u, v in adj.items()}

    for _ in range(swaps_mult * n_edges):
        i = rng.randrange(n_edges)
        j = rng.randrange(n_edges)
        if i == j:
            continue
        u, v = edges[i]
        x, y = edges[j]
        if len({u, v, x, y}) < 4:
            continue
        if rng.random() < 0.5:
            e1 = (u, y) if u < y else (y, u)
            e2 = (x, v) if x < v else (v, x)
        else:
            e1 = (u, x) if u < x else (x, u)
            e2 = (v, y) if v < y else (y, v)
        if e1 in edge_set or e2 in edge_set:
            continue
        edge_set.remove((u, v))
        edge_set.remove((x, y))
        edge_set.add(e1)
        edge_set.add(e2)
        edges[i] = e1
        edges[j] = e2

    out: dict[int, list[int]] = {u: [] for u in adj}
    for u, v in edge_set:
        out.setdefault(u, []).append(v)
        out.setdefault(v, []).append(u)
    for u in out:
        rng.shuffle(out[u])
    return out


# ---------------------------------------------------------------------------
# Topology Builders (Strictly Matched Edge Budget E = M * target_deg // 2)
# ---------------------------------------------------------------------------

def build_catalog(seed: int, m_programs: int = 512, depth: int = 4) -> tuple[list[tuple[int, ...]], list[tuple[int, ...]]]:
    """Build `m_programs` distinct depth-`depth` programs with DISTINCT 16-input behaviors."""
    rng = random.Random(det_seed(seed, f"catalog:{m_programs}:{depth}"))
    progs: list[tuple[int, ...]] = []
    behs: list[tuple[int, ...]] = []
    seen_beh: set[tuple[int, ...]] = set()
    # Seed distinct families so sibling subexpr motifs occur naturally across the catalog!
    tries = 0
    while len(progs) < m_programs and tries < m_programs * 40:
        tries += 1
        seq = tuple(rng.randrange(N_PRIMS) for _ in range(depth))
        b = eval_seq(seq)
        if b in seen_beh:
            continue
        seen_beh.add(b)
        progs.append(seq)
        behs.append(b)
    assert len(progs) == m_programs, f"Only built {len(progs)}/{m_programs}"
    return progs, behs


def _cap_undirected_edges(scored_pairs: list[tuple[float, int, int]], m: int, target_edges: int, rng: random.Random) -> dict[int, list[int]]:
    """Build undirected adjacency keeping at most `target_edges` highest-scoring edges (balanced degree cap)."""
    rng.shuffle(scored_pairs)  # deterministic tie-break
    scored_pairs.sort(key=lambda t: -t[0])
    adj: dict[int, list[int]] = {i: [] for i in range(m)}
    added = 0
    seen: set[tuple[int, int]] = set()
    deg_cap = max(2, int((2 * target_edges) / max(1, m)) + 4)
    # Pass 1: respect soft degree cap so hubs don't starve other nodes
    leftover = []
    for sc, u, v in scored_pairs:
        if added >= target_edges:
            break
        key = (u, v) if u < v else (v, u)
        if u == v or key in seen:
            continue
        if len(adj[u]) < deg_cap and len(adj[v]) < deg_cap:
            adj[u].append(v)
            adj[v].append(u)
            seen.add(key)
            added += 1
        else:
            leftover.append((sc, u, v))
    # Pass 2: fill remaining edge budget cleanly
    for _, u, v in leftover:
        if added >= target_edges:
            break
        key = (u, v) if u < v else (v, u)
        if u == v or key in seen:
            continue
        adj[u].append(v)
        adj[v].append(u)
        seen.add(key)
        added += 1
    return adj


def build_named_topologies(
    progs: list[tuple[int, ...]],
    behs: list[tuple[int, ...]],
    target_deg: int,
    seed: int,
    timings_ms: dict[str, float] | None = None,
) -> dict[str, dict[int, list[int]]]:
    """Construct all 8 preregistered topologies with EXACT matched edge count E.

    If `timings_ms` is passed, records each topology's own standalone build CPU ms.
    """
    import time as _time

    m = len(progs)
    target_edges = (m * target_deg) // 2
    rng = random.Random(det_seed(seed, f"topologies:{m}:{target_deg}"))

    # 1. no_topology
    t0 = _time.process_time()
    no_topo: dict[int, list[int]] = {i: [] for i in range(m)}
    if timings_ms is not None:
        timings_ms["no_topology"] = (_time.process_time() - t0) * 1000.0

    # 2. random_edges (matched exact edge count)
    t0 = _time.process_time()
    rand_pairs: set[tuple[int, int]] = set()
    while len(rand_pairs) < target_edges:
        u = rng.randrange(m)
        v = rng.randrange(m)
        if u != v:
            rand_pairs.add((u, v) if u < v else (v, u))
    random_adj: dict[int, list[int]] = {i: [] for i in range(m)}
    for u, v in rand_pairs:
        random_adj[u].append(v)
        random_adj[v].append(u)
    if timings_ms is not None:
        timings_ms["random_edges"] = (_time.process_time() - t0) * 1000.0

    # Precompute primitive multisets, length-2/3 subexpressions, and postings (timed per arm below via helper)
    prim_sets = [set(p) for p in progs]
    sub2_sets = [{(p[k], p[k + 1]) for k in range(len(p) - 1)} for p in progs]
    sub3_sets = [{(p[k], p[k + 1], p[k + 2]) for k in range(len(p) - 2)} for p in progs]

    # 3. shared_primitive (wider sample cap so almost all nodes get edges)
    t0 = _time.process_time()
    by_prim: dict[int, list[int]] = defaultdict(list)
    for i in range(m):
        for op in prim_sets[i]:
            by_prim[op].append(i)
    sp_pairs: dict[tuple[int, int], float] = {}
    for _, members in by_prim.items():
        sample_m = members if len(members) <= 128 else rng.sample(members, 128)
        for a_i in range(len(sample_m)):
            u = sample_m[a_i]
            for b_i in range(a_i + 1, min(len(sample_m), a_i + 20)):
                v = sample_m[b_i]
                key = (u, v) if u < v else (v, u)
                if key not in sp_pairs:
                    sp_pairs[key] = float(len(prim_sets[u] & prim_sets[v]))
    shared_prim_adj = _cap_undirected_edges([(sc, u, v) for (u, v), sc in sp_pairs.items()], m, target_edges, rng)
    if timings_ms is not None:
        timings_ms["shared_primitive"] = (_time.process_time() - t0) * 1000.0

    # 4. shared_subexpr (length-3 and length-2 contiguous subexpressions!)
    t0 = _time.process_time()
    by_sub2: dict[tuple[int, int], list[int]] = defaultdict(list)
    by_sub3: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for i in range(m):
        for s2 in sub2_sets[i]:
            by_sub2[s2].append(i)
        for s3 in sub3_sets[i]:
            by_sub3[s3].append(i)
    ss_pairs: dict[tuple[int, int], float] = {}
    for _, members in by_sub3.items():
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, len(members)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                ss_pairs[key] = max(ss_pairs.get(key, 0.0), 3.0)
    for _, members in by_sub2.items():
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, len(members)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                ss_pairs[key] = max(ss_pairs.get(key, 0.0), float(len(sub2_sets[u] & sub2_sets[v])))
    if len(ss_pairs) < target_edges:
        for key, sc in sp_pairs.items():
            ss_pairs.setdefault(key, 0.1 * sc)
    shared_sub_adj = _cap_undirected_edges([(sc, u, v) for (u, v), sc in ss_pairs.items()], m, target_edges, rng)
    if timings_ms is not None:
        timings_ms["shared_subexpr"] = (_time.process_time() - t0) * 1000.0

    # 5. degree_matched_random (Maslov–Sneppen exact degree-preserving rewiring of shared_subexpr!)
    t0 = _time.process_time()
    deg_rand_adj = maslov_sneppen_rewire(shared_sub_adj, rng, swaps_mult=10)
    if timings_ms is not None:
        timings_ms["degree_matched_random"] = (_time.process_time() - t0) * 1000.0

    # 6. functional_equiv (behavior agreement across probe inputs 0..15)
    t0 = _time.process_time()
    by_beh0: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i in range(m):
        for x in (0, 5, 10, 15):
            by_beh0[(x, behs[i][x])].append(i)
    fe_pairs: dict[tuple[int, int], float] = {}
    for _, members in by_beh0.items():
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, min(len(members), a_i + 16)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                if key not in fe_pairs:
                    agree = sum(1 for x in range(16) if behs[u][x] == behs[v][x])
                    fe_pairs[key] = float(agree)
    if len(fe_pairs) < target_edges:
        for u, v in rand_pairs:
            fe_pairs.setdefault((u, v), 0.0)
    func_equiv_adj = _cap_undirected_edges([(sc, u, v) for (u, v), sc in fe_pairs.items()], m, target_edges, rng)
    if timings_ms is not None:
        timings_ms["functional_equiv"] = (_time.process_time() - t0) * 1000.0

    # 7. hierarchical_comp (bipartite parent -> length-2 fragment -> sibling parents, rarity-weighted!)
    t0 = _time.process_time()
    by_sub2_hc: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i in range(m):
        for s2 in sub2_sets[i]:
            by_sub2_hc[s2].append(i)
    hc_pairs: dict[tuple[int, int], float] = {}
    for _, members in by_sub2_hc.items():
        if len(members) < 2:
            continue
        rarity = 1.0 / (1.0 + len(members))
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, len(members)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                hc_pairs[key] = hc_pairs.get(key, 0.0) + rarity
    if len(hc_pairs) < target_edges:
        for key, sc in sp_pairs.items():
            hc_pairs.setdefault(key, 0.001 * sc)
    hier_adj = _cap_undirected_edges([(sc, u, v) for (u, v), sc in hc_pairs.items()], m, target_edges, rng)
    if timings_ms is not None:
        timings_ms["hierarchical_comp"] = (_time.process_time() - t0) * 1000.0

    # 8. verified_experience (starts EMPTY online — directed edges learned strictly from verified queries!)
    t0 = _time.process_time()
    ver_exp_adj: dict[int, list[int]] = {i: [] for i in range(m)}
    if timings_ms is not None:
        timings_ms["verified_experience"] = (_time.process_time() - t0) * 1000.0

    return {
        "no_topology": no_topo,
        "random_edges": random_adj,
        "degree_matched_random": deg_rand_adj,
        "shared_primitive": shared_prim_adj,
        "shared_subexpr": shared_sub_adj,
        "verified_experience": ver_exp_adj,
        "functional_equiv": func_equiv_adj,
        "hierarchical_comp": hier_adj,
    }


def build_shared_subexpr_only(progs: list[tuple[int, ...]], target_deg: int, seed: int) -> dict[int, list[int]]:
    """Standalone builder for `shared_subexpr` so Suite 7 times ONLY its own build cost."""
    m = len(progs)
    target_edges = (m * target_deg) // 2
    rng = random.Random(det_seed(seed, f"ss_only:{m}:{target_deg}"))
    sub2_sets = [{(p[k], p[k + 1]) for k in range(len(p) - 1)} for p in progs]
    sub3_sets = [{(p[k], p[k + 1], p[k + 2]) for k in range(len(p) - 2)} for p in progs]
    by_prim: dict[int, list[int]] = defaultdict(list)
    by_sub2: dict[tuple[int, int], list[int]] = defaultdict(list)
    by_sub3: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for i, p in enumerate(progs):
        for op in set(p):
            by_prim[op].append(i)
        for s2 in sub2_sets[i]:
            by_sub2[s2].append(i)
        for s3 in sub3_sets[i]:
            by_sub3[s3].append(i)
    ss_pairs: dict[tuple[int, int], float] = {}
    for _, members in by_sub3.items():
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, len(members)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                ss_pairs[key] = max(ss_pairs.get(key, 0.0), 3.0)
    for _, members in by_sub2.items():
        for a_i in range(len(members)):
            u = members[a_i]
            for b_i in range(a_i + 1, len(members)):
                v = members[b_i]
                key = (u, v) if u < v else (v, u)
                ss_pairs[key] = max(ss_pairs.get(key, 0.0), float(len(sub2_sets[u] & sub2_sets[v])))
    if len(ss_pairs) < target_edges:
        prim_sets = [set(p) for p in progs]
        for _, members in by_prim.items():
            sm = members if len(members) <= 64 else rng.sample(members, 64)
            for a_i in range(len(sm)):
                u = sm[a_i]
                for b_i in range(a_i + 1, min(len(sm), a_i + 10)):
                    v = sm[b_i]
                    key = (u, v) if u < v else (v, u)
                    ss_pairs.setdefault(key, 0.1 * len(prim_sets[u] & prim_sets[v]))
    return _cap_undirected_edges([(sc, u, v) for (u, v), sc in ss_pairs.items()], m, target_edges, rng)


def check_obs_consistent(obs_pairs: list[tuple[int, int]]) -> bool:
    """Return False if identical inputs map to conflicting outputs (abstain condition)."""
    seen: dict[int, int] = {}
    for x, y in obs_pairs:
        if x in seen and seen[x] != y:
            return False
        seen[x] = y
    return True


def directed_edge_count(adj: dict[int, list[int]]) -> int:
    return sum(len(v) for v in adj.values())


def edge_count(adj: dict[int, list[int]]) -> int:
    return sum(len(v) for v in adj.values()) // 2


def degree_signature(adj: dict[int, list[int]]) -> list[int]:
    return sorted(len(v) for v in adj.values())
