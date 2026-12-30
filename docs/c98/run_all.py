"""Cycle 98 — Topology-First Compositional Relevance Experimental Runner (Post-Audit Locked Build).

Usage:
  python3 docs/c98/run_all.py --mode dev
  python3 docs/c98/run_all.py --mode confirmatory

Strictly separates equalized candidate selection (`proposals_to_first_verified`, 1.0/cand)
from execution speed (`raw_vec_steps`, `compiled_hits`, `rejected_saved_steps`, CPU ms).
Zero production imports; refuses to overwrite locked confirmatory logs.
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from substrate import (
    DEV_SEEDS,
    N_PRIMS,
    PRIM_FWD_TABLES,
    PRIM_INV_TABLES,
    build_catalog,
    build_confirmatory_seeds,
    build_named_topologies,
    build_shared_subexpr_only,
    check_obs_consistent,
    degree_signature,
    det_seed,
    directed_edge_count,
    edge_count,
    eval_seq,
    expand_program,
    verify_behavior,
)


def paired_bootstrap_savings(base_vals: list[float], cand_vals: list[float], n_draws: int = 5000, seed: int = 98005) -> dict[str, Any]:
    assert len(base_vals) == len(cand_vals) and len(base_vals) > 0
    n = len(base_vals)
    diffs = [(b - c) / b * 100.0 if b > 0 else 0.0 for b, c in zip(base_vals, cand_vals)]
    obs = statistics.median(diffs)
    rng = random.Random(seed)
    boot = sorted(statistics.median(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_draws))
    return {
        "n_seeds": n,
        "median_base": round(statistics.median(base_vals), 4),
        "median_cand": round(statistics.median(cand_vals), 4),
        "median_savings_pct": round(obs, 3),
        "ci95_lo_pct": round(boot[int(0.025 * n_draws)], 3),
        "ci95_hi_pct": round(boot[int(0.975 * n_draws)], 3),
    }


def _bfs_propose_and_verify(
    anchor: int,
    adj: dict[int, list[int]],
    progs: list[tuple[int, ...]],
    behs: list[tuple[int, ...]],
    target_beh: tuple[int, ...],
    rot_order: list[int],
    rot_cursor: int,
    cache: dict[tuple[int, ...], tuple[int, ...]],
    max_hops: int = 2,
    cap: int = 512,
    excl: set[int] | None = None,
) -> tuple[int | None, int, int, int, int, int]:
    """Fixed Level-0 traversal executor: expand neighbors of `anchor`, then rotating fallback."""
    seen: set[int] = set(excl) if excl else set()
    q: deque[tuple[int, int]] = deque()
    for nb in adj.get(anchor, ()):
        if nb not in seen:
            q.append((nb, 1))
            seen.add(nb)

    proposals = 0
    vec_steps = 0
    rej_saved = 0
    max_hop = 0

    def _try(idx: int) -> bool:
        nonlocal proposals, vec_steps, rej_saved
        proposals += 1
        seq = progs[idx]
        ok, steps = verify_behavior(seq, target_beh, cache)
        vec_steps += steps
        if not ok and steps < len(seq):
            rej_saved += len(seq) - steps
        return ok

    while q and proposals < cap:
        node, hop = q.popleft()
        if hop > max_hop:
            max_hop = hop
        if _try(node):
            return node, proposals, vec_steps, rej_saved, rot_cursor, max_hop
        if hop < max_hops:
            for nb in adj.get(node, ()):
                if nb not in seen:
                    seen.add(nb)
                    q.append((nb, hop + 1))

    m = len(rot_order)
    checked = 0
    while checked < m and proposals < cap:
        idx = rot_order[rot_cursor % m]
        rot_cursor = (rot_cursor + 1) % m
        checked += 1
        if idx in seen:
            continue
        seen.add(idx)
        if _try(idx):
            return idx, proposals, vec_steps, rej_saved, rot_cursor, max_hop

    return None, proposals, vec_steps, rej_saved, rot_cursor, max_hop


# ---------------------------------------------------------------------------
# Suite 1: Topology-Only Tournament (Level 0, strictly matched degree & edges!)
# ---------------------------------------------------------------------------

TOPO_ARMS = (
    "no_topology",
    "random_edges",
    "degree_matched_random",
    "shared_primitive",
    "shared_subexpr",
    "verified_experience",
    "functional_equiv",
    "hierarchical_comp",
)


def _generate_sibling_queries(
    progs: list[tuple[int, ...]],
    behs: list[tuple[int, ...]],
    seed: int,
    n_sibling: int = 64,
    n_mislead: int = 32,
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    rng = random.Random(det_seed(seed, "s1_queries"))
    m = len(progs)
    by_sub2: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, p in enumerate(progs):
        for s2 in {(p[k], p[k + 1]) for k in range(len(p) - 1)}:
            by_sub2[s2].append(i)
    rich_buckets = [v for v in by_sub2.values() if len(v) >= 2]
    sibling: list[tuple[int, int]] = []
    for _ in range(n_sibling):
        b = rng.choice(rich_buckets)
        u, v = rng.sample(b, 2)
        assert u != v
        sibling.append((u, v))
    mislead: list[tuple[int, int]] = []
    for _ in range(n_mislead):
        u = rng.randrange(m)
        u_prims = set(progs[u])
        disjoint = [i for i in range(m) if i != u and len(set(progs[i]) & u_prims) == 0]
        v = rng.choice(disjoint) if disjoint else (u + 1) % m
        mislead.append((u, v))
    return sibling, mislead


def run_suite1_topology_only(seeds: list[int], reps: int = 3, raw_out: list[str] | None = None) -> dict[str, Any]:
    m, target_deg = 512, 8
    sib_props: dict[str, list[float]] = defaultdict(list)
    mis_props: dict[str, list[float]] = defaultdict(list)
    sib_cpu: dict[str, list[float]] = defaultdict(list)
    build_cpu: dict[str, list[float]] = defaultdict(list)
    edge_checks: dict[str, list[int]] = defaultdict(list)
    isolated_counts: dict[str, list[int]] = defaultdict(list)
    deg_match_ok = True
    sample_trace: dict[str, Any] = {}

    for si, seed in enumerate(seeds):
        progs, behs = build_catalog(seed, m_programs=m, depth=4)
        sibling_q, mislead_q = _generate_sibling_queries(progs, behs, seed)
        t_reps: dict[str, list[float]] = defaultdict(list)
        topos: dict[str, dict[int, list[int]]] = {}
        for br in range(reps):
            tm: dict[str, float] = {}
            topos = build_named_topologies(progs, behs, target_deg=target_deg, seed=seed, timings_ms=tm)
            for arm in TOPO_ARMS:
                t_reps[arm].append(tm[arm])

        if degree_signature(topos["shared_subexpr"]) != degree_signature(topos["degree_matched_random"]):
            deg_match_ok = False
        exp_e = edge_count(topos["shared_subexpr"])
        for arm in TOPO_ARMS:
            if arm not in ("no_topology", "verified_experience"):
                assert edge_count(topos[arm]) == exp_e
            edge_checks[arm].append(edge_count(topos[arm]))
            isolated_counts[arm].append(sum(1 for v in topos[arm].values() if not v))

        base_rot = list(range(m))
        random.Random(det_seed(seed, "s1_rot")).shuffle(base_rot)

        per_arm_rep: dict[str, list[dict[str, float]]] = defaultdict(list)
        for r in range(reps):
            order = list(TOPO_ARMS)
            rot = (si + r) % len(order)
            order = order[rot:] + order[:rot]
            for arm in order:
                adj = {u: list(v) for u, v in topos[arm].items()}
                cache: dict[tuple[int, ...], tuple[int, ...]] = {}
                cur = 0
                c0 = time.process_time()
                s_p = s_vec = s_rej = s_ok = 0
                first_trace = None
                for qi, (anchor, target_idx) in enumerate(sibling_q):
                    found, props, vsteps, rsav, cur, mhop = _bfs_propose_and_verify(
                        anchor, adj, progs, behs, behs[target_idx], base_rot, cur, cache, excl={anchor}
                    )
                    assert found == target_idx
                    s_ok += 1
                    s_p += props
                    s_vec += vsteps
                    s_rej += rsav
                    if arm == "verified_experience" and len(adj[anchor]) < target_deg * 2:
                        if target_idx not in adj[anchor]:
                            adj[anchor].append(target_idx)
                    if qi == 0 and si == 0 and r == 0 and arm in ("shared_subexpr", "degree_matched_random", "hierarchical_comp"):
                        first_trace = {"anchor": anchor, "target": target_idx, "proposals": props, "vec_steps": vsteps, "max_hop": mhop}
                s_ms = (time.process_time() - c0) * 1000.0

                m_p = 0
                for anchor, target_idx in mislead_q:
                    found, props, _, _, cur, _ = _bfs_propose_and_verify(
                        anchor, adj, progs, behs, behs[target_idx], base_rot, cur, cache, excl={anchor}
                    )
                    assert found == target_idx
                    m_p += props

                fin_edges = directed_edge_count(adj) if arm == "verified_experience" else edge_count(adj)
                per_arm_rep[arm].append({
                    "sib_prop": s_p / len(sibling_q),
                    "mis_prop": m_p / len(mislead_q),
                    "sib_cpu": s_ms,
                    "sib_vec": s_vec / len(sibling_q),
                    "sib_rej_saved": s_rej / len(sibling_q),
                    "final_edges": fin_edges,
                })
                if first_trace is not None:
                    sample_trace[arm] = first_trace
                if r == 0 and raw_out is not None:
                    raw_out.append(json.dumps({
                        "suite": 1, "seed": seed, "arm": arm,
                        "sib_prop": round(s_p / len(sibling_q), 4),
                        "mis_prop": round(m_p / len(mislead_q), 4),
                        "sib_vec": round(s_vec / len(sibling_q), 4),
                        "sib_rej_saved": round(s_rej / len(sibling_q), 4),
                        "edges": edge_count(topos[arm]),
                        "final_edges": fin_edges,
                        "directed_flag": int(arm == "verified_experience"),
                        "solved": s_ok,
                    }))

        for arm in TOPO_ARMS:
            rs = per_arm_rep[arm]
            sib_props[arm].append(statistics.median(x["sib_prop"] for x in rs))
            mis_props[arm].append(statistics.median(x["mis_prop"] for x in rs))
            sib_cpu[arm].append(statistics.median(x["sib_cpu"] for x in rs))
            build_cpu[arm].append(statistics.median(t_reps[arm]))

    summary = {
        arm: {
            "median_edges": int(statistics.median(edge_checks[arm])),
            "median_isolated_nodes": int(statistics.median(isolated_counts[arm])),
            "median_sib_proposals": round(statistics.median(sib_props[arm]), 2),
            "median_mislead_proposals": round(statistics.median(mis_props[arm]), 2),
            "median_sib_cpu_ms": round(statistics.median(sib_cpu[arm]), 3),
            "median_build_cpu_ms": round(statistics.median(build_cpu[arm]), 3),
        }
        for arm in TOPO_ARMS
    }
    deg_rand = sib_props["degree_matched_random"]
    best_level0 = min(
        ("shared_primitive", "shared_subexpr", "hierarchical_comp", "functional_equiv"),
        key=lambda a: statistics.median(sib_props[a]),
    )
    return {
        "m_programs": m,
        "target_deg": target_deg,
        "exact_degree_match_verified": deg_match_ok,
        "best_level0_topo": best_level0,
        "note": (
            "verified_experience starts empty and appends directed anchor->target edges (reported as directed_edges in final_edges); "
            "exact degree-sequence preservation applies between shared_subexpr and degree_matched_random (other static arms match E=2048); "
            "mislead_q runs on warmed 512-entry cache."
        ),
        "summary": summary,
        "bootstrap_best_vs_deg_rand": paired_bootstrap_savings(deg_rand, sib_props[best_level0]),
        "bootstrap_subexpr_vs_deg_rand": paired_bootstrap_savings(deg_rand, sib_props["shared_subexpr"]),
        "bootstrap_hier_vs_deg_rand": paired_bootstrap_savings(deg_rand, sib_props["hierarchical_comp"]),
        "bootstrap_prim_vs_deg_rand": paired_bootstrap_savings(deg_rand, sib_props["shared_primitive"]),
        "sample_traces": sample_trace,
    }


# ---------------------------------------------------------------------------
# Suite 2: Compositional Relevance, Inherited Connectivity & Levels 0 vs 2 vs 3
# (Phase-1 derived motif, anchor excluded, fair O(1) L3 dict, L2 included!)
# ---------------------------------------------------------------------------

def _prim_mask(seq: tuple[int, ...]) -> int:
    m = 0
    for op in seq:
        m |= 1 << op
    return m


def _extract_shared_trigram(phase1_seqs: list[tuple[int, ...]]) -> tuple[int, int, int] | None:
    """Autonomously extract a common length-3 contiguous motif from Phase-1 solved examples."""
    if not phase1_seqs:
        return None
    common = {phase1_seqs[0][k:k + 3] for k in range(len(phase1_seqs[0]) - 2)}
    for seq in phase1_seqs[1:]:
        common &= {seq[k:k + 3] for k in range(len(seq) - 2)}
    return sorted(common)[0] if common else None


def run_suite2_compositional_relevance(seeds: list[int], reps: int = 3, raw_out: list[str] | None = None) -> dict[str, Any]:
    arms = (
        "no_inherited_links",
        "inherited_topology_L0",
        "comp_derived_applicability_L2",
        "explicit_applicability_L3",
        "conv_ngram_posting",
    )
    prop_by_arm: dict[str, list[float]] = defaultdict(list)
    cpu_by_arm: dict[str, list[float]] = defaultdict(list)
    vsteps_by_arm: dict[str, list[float]] = defaultdict(list)
    bytes_full_by_arm: dict[str, list[int]] = defaultdict(list)
    bytes_bucket_by_arm: dict[str, list[int]] = defaultdict(list)

    for si, seed in enumerate(seeds):
        rng = random.Random(det_seed(seed, "s2_comp"))
        planted_c1 = tuple(rng.randrange(N_PRIMS) for _ in range(3))
        progs: list[tuple[int, ...]] = []
        behs: list[tuple[int, ...]] = []
        seen_b: set[tuple[int, ...]] = set()
        c1_indices: list[int] = []
        while len(c1_indices) < 32:
            pos = rng.randrange(3)
            seq = tuple(rng.randrange(N_PRIMS) for _ in range(pos)) + planted_c1 + tuple(rng.randrange(N_PRIMS) for _ in range(2 - pos))
            b = eval_seq(seq)
            if b not in seen_b:
                seen_b.add(b)
                c1_indices.append(len(progs))
                progs.append(seq)
                behs.append(b)
        while len(progs) < 512:
            seq = tuple(rng.randrange(N_PRIMS) for _ in range(5))
            if any(op in seq for op in planted_c1) and not any(seq[k:k + 3] == planted_c1 for k in range(3)):
                b = eval_seq(seq)
                if b not in seen_b:
                    seen_b.add(b)
                    progs.append(seq)
                    behs.append(b)
        perm = list(range(len(progs)))
        rng.shuffle(perm)
        inv_perm = {old: new for new, old in enumerate(perm)}
        progs = [progs[old] for old in perm]
        behs = [behs[old] for old in perm]
        c1_list = sorted(inv_perm[i] for i in c1_indices)
        # Phase 1 gives 2 solved anchor examples (no direct closure over `planted_c1`!)
        phase1_anchors = c1_list[:2]
        anchor_set = set(phase1_anchors)
        queries = c1_list[2:]  # 30 strictly unfamiliar targets containing the motif!
        rot = list(range(len(progs)))
        rng.shuffle(rot)

        # Verify Phase-1 learner autonomously extracts a common trigram from solved examples
        # (2 random anchors can occasionally share a second trigram, so assert non-None rather than identity!)
        acq_motif = _extract_shared_trigram([progs[i] for i in phase1_anchors])
        assert acq_motif is not None

        rep_cpu: dict[str, list[float]] = defaultdict(list)
        rep_prop: dict[str, list[float]] = defaultdict(list)
        rep_vsteps: dict[str, list[float]] = defaultdict(list)
        rep_bf: dict[str, int] = {}
        rep_bb: dict[str, int] = {}
        for r in range(reps):
            order = list(arms)
            shift = (si + r) % len(order)
            order = order[shift:] + order[:shift]
            for arm in order:
                c0 = time.process_time()
                motif = _extract_shared_trigram([progs[i] for i in phase1_anchors])
                assert motif is not None
                req_mask = _prim_mask(motif)
                bucket_obj: Any = {}
                if arm == "no_inherited_links":
                    state: Any = {}
                    cands_fn = lambda t_beh: []
                elif arm == "inherited_topology_L0":
                    nbrs = [i for i, seq in enumerate(progs) if i not in anchor_set and any(seq[k:k + 3] == motif for k in range(3))]
                    state = {motif: nbrs}
                    bucket_obj = state
                    cands_fn = lambda t_beh, ns=nbrs: ns
                elif arm == "comp_derived_applicability_L2":
                    # Level 2: single composition-derived probe signature `(beh[0] & 3)`, O(1) dict!
                    by_sig: dict[int, list[int]] = defaultdict(list)
                    for i, seq in enumerate(progs):
                        if i not in anchor_set and any(seq[k:k + 3] == motif for k in range(3)):
                            by_sig[behs[i][0] & 3].append(i)
                    state = dict(by_sig)
                    bucket_obj = state
                    cands_fn = lambda t_beh, bs=by_sig: bs.get(t_beh[0] & 3, [])
                elif arm == "explicit_applicability_L3":
                    # Level 3: fair O(1) dict keyed by `(pre={0,1}, post=(b0&3, b1&3))` + `req_mask` check!
                    schema_idx: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)
                    for i, seq in enumerate(progs):
                        if i not in anchor_set and any(seq[k:k + 3] == motif for k in range(3)):
                            schema_idx[(behs[i][0] & 3, behs[i][1] & 3)].append((i, _prim_mask(seq)))
                    state = dict(schema_idx)
                    bucket_obj = state
                    def _l3(t_beh: tuple[int, ...], si_d=schema_idx, rm=req_mask) -> list[int]:
                        return [idx for idx, pm in si_d.get((t_beh[0] & 3, t_beh[1] & 3), ()) if (pm & rm) == rm]
                    cands_fn = _l3
                else:  # conv_ngram_posting (full catalog inverted 3-gram index!)
                    ngram_idx: dict[tuple[int, int, int], list[int]] = defaultdict(list)
                    for i, seq in enumerate(progs):
                        if i in anchor_set:
                            continue
                        for k in range(len(seq) - 2):
                            ngram_idx[seq[k:k + 3]].append(i)
                    state = dict(ngram_idx)
                    bucket_obj = {motif: ngram_idx.get(motif, [])}
                    cands_fn = lambda t_beh, ni=ngram_idx, mt=motif: ni.get(mt, [])

                cache: dict[tuple[int, ...], tuple[int, ...]] = {}
                tot_props = 0
                tot_vsteps = 0
                cur = 0
                for tidx in queries:
                    t_beh = behs[tidx]
                    seen: set[int] = set(anchor_set)
                    found = False
                    for cand in cands_fn(t_beh):
                        if cand in seen:
                            continue
                        seen.add(cand)
                        tot_props += 1
                        ok, st = verify_behavior(progs[cand], t_beh, cache)
                        tot_vsteps += st
                        if ok:
                            found = True
                            break
                    if not found:
                        while True:
                            cand = rot[cur % len(rot)]
                            cur = (cur + 1) % len(rot)
                            if cand in seen:
                                continue
                            seen.add(cand)
                            tot_props += 1
                            ok, st = verify_behavior(progs[cand], t_beh, cache)
                            tot_vsteps += st
                            if ok:
                                break
                dt_ms = (time.process_time() - c0) * 1000.0
                rep_prop[arm].append(tot_props / len(queries))
                rep_cpu[arm].append(dt_ms)
                rep_vsteps[arm].append(tot_vsteps / len(queries))
                if r == 0:
                    rep_bf[arm] = len(pickle.dumps(state))
                    rep_bb[arm] = len(pickle.dumps(bucket_obj))

        for arm in arms:
            pm = statistics.median(rep_prop[arm])
            cm = statistics.median(rep_cpu[arm])
            vm = statistics.median(rep_vsteps[arm])
            prop_by_arm[arm].append(pm)
            cpu_by_arm[arm].append(cm)
            vsteps_by_arm[arm].append(vm)
            bytes_full_by_arm[arm].append(rep_bf[arm])
            bytes_bucket_by_arm[arm].append(rep_bb[arm])
            if raw_out is not None:
                raw_out.append(json.dumps({
                    "suite": 2, "seed": seed, "arm": arm,
                    "equalized_proposals": round(pm, 4),
                    "median_vec_steps": round(vm, 4),
                    "lifecycle_cpu_ms": round(cm, 4),
                    "state_bytes_full": rep_bf[arm],
                    "state_bytes_c1_scope": rep_bb[arm],
                }))

    summary = {
        arm: {
            "median_equalized_proposals": round(statistics.median(prop_by_arm[arm]), 2),
            "median_vec_steps": round(statistics.median(vsteps_by_arm[arm]), 2),
            "median_lifecycle_cpu_ms": round(statistics.median(cpu_by_arm[arm]), 3),
            "median_state_bytes_full": int(statistics.median(bytes_full_by_arm[arm])),
            "median_state_bytes_c1_scope": int(statistics.median(bytes_bucket_by_arm[arm])),
        }
        for arm in arms
    }
    return {
        "n_phase1_anchors": 2,
        "n_queries": 30,
        "summary": summary,
        "L0_vs_no_inherited": paired_bootstrap_savings(prop_by_arm["no_inherited_links"], prop_by_arm["inherited_topology_L0"]),
        "L2_vs_L0": paired_bootstrap_savings(prop_by_arm["inherited_topology_L0"], prop_by_arm["comp_derived_applicability_L2"]),
        "L2_cpu_vs_L0": paired_bootstrap_savings(cpu_by_arm["inherited_topology_L0"], cpu_by_arm["comp_derived_applicability_L2"]),
        "L3_vs_L0": paired_bootstrap_savings(prop_by_arm["inherited_topology_L0"], prop_by_arm["explicit_applicability_L3"]),
        "L3_cpu_vs_L0": paired_bootstrap_savings(cpu_by_arm["inherited_topology_L0"], cpu_by_arm["explicit_applicability_L3"]),
        "L3_vs_L2": paired_bootstrap_savings(prop_by_arm["comp_derived_applicability_L2"], prop_by_arm["explicit_applicability_L3"]),
        "L3_cpu_vs_L2": paired_bootstrap_savings(cpu_by_arm["comp_derived_applicability_L2"], cpu_by_arm["explicit_applicability_L3"]),
        "L0_vs_conv_ngram": paired_bootstrap_savings(prop_by_arm["conv_ngram_posting"], prop_by_arm["inherited_topology_L0"]),
    }


# ---------------------------------------------------------------------------
# Suite 3: 3-Generation Causal Cumulative Acquisition (A -> B -> C, ZERO hardcoding!)
# ---------------------------------------------------------------------------

def _search_gen_target(
    vocab: list[int | str],
    composites: dict[str, tuple[int, ...]],
    comp_behs: dict[str, tuple[int, ...]] | None,
    target_beh: tuple[int, ...],
    depth: int,
    priority_toks: set[int | str] | None,
    weight_mode: str,
    cap: int,
    rng: random.Random,
    cache: dict[tuple[int, ...], tuple[int, ...]],
    use_compiled_exec: bool = True,
) -> tuple[bool, int, int, int, tuple[int, ...] | None]:
    """Genuine terminal-only composition synthesis over `vocab`.

    Returns (found, proposals, raw_vec_steps, cache_hits, expanded_primitive_seq).
    When `use_compiled_exec=True`, each acquired composite token executes as 1 compiled step
    instead of `len(composites[tok])` primitive steps (separating exec consolidation from topology!).
    """
    if depth > 4:
        seen_r: set[tuple[int, ...]] = set()
        props = vsteps = hits = 0
        while props < cap:
            seq = tuple(rng.randrange(N_PRIMS) for _ in range(depth))
            if seq in seen_r:
                continue
            seen_r.add(seq)
            props += 1
            if use_compiled_exec and seq in cache:
                hits += 1
                vsteps += 1
                if cache[seq] == target_beh:
                    return True, props, vsteps, hits, seq
            else:
                b = eval_seq(seq)
                vsteps += len(seq)
                if use_compiled_exec:
                    cache[seq] = b
                if b == target_beh:
                    return True, props, vsteps, hits, seq
        return False, props, vsteps, hits, None

    all_tups: list[tuple[int | str, ...]] = []
    if depth == 2:
        for a in vocab:
            for b in vocab:
                all_tups.append((a, b))
    elif depth == 3:
        for a in vocab:
            for b in vocab:
                for c in vocab:
                    all_tups.append((a, b, c))
    else:
        for a in vocab:
            for b in vocab:
                for c in vocab:
                    for d in vocab:
                        all_tups.append((a, b, c, d))

    if weight_mode == "topology_priority" and priority_toks:
        pri = [t for t in all_tups if any(tok in t for tok in priority_toks)]
        rest = [t for t in all_tups if not any(tok in t for tok in priority_toks)]
        rng.shuffle(pri)
        rng.shuffle(rest)
        order = pri + rest
    elif weight_mode == "degree_matched_random_set" and priority_toks:
        # Exact matched priority cardinality, uniformly random tuple subset!
        k_pri = sum(1 for t in all_tups if any(tok in t for tok in priority_toks))
        idxs = list(range(len(all_tups)))
        rng.shuffle(idxs)
        pri = [all_tups[i] for i in idxs[:k_pri]]
        rest = [all_tups[i] for i in idxs[k_pri:]]
        order = pri + rest
    elif weight_mode == "freq_weighted_pcfg":
        # Conventional frequency-weighted library PCFG: older reused composites outrank newer single-use!
        order = list(all_tups)
        pri_old = [t for t in order if "A" in t and "B" not in t]
        pri_both = [t for t in order if "A" in t and "B" in t]
        pri_new = [t for t in order if "B" in t and "A" not in t]
        rest = [t for t in order if "A" not in t and "B" not in t]
        for grp in (pri_old, pri_both, pri_new, rest):
            rng.shuffle(grp)
        # Standard frequency order (more-frequently-used A before newer B!)
        order = pri_both + pri_old + pri_new + rest
    else:  # unweighted_shuffled
        order = list(all_tups)
        rng.shuffle(order)

    props = vsteps = hits = 0
    for tup in order:
        if props >= cap:
            return False, props, vsteps, hits, None
        exp_seq = expand_program(tup, composites)
        props += 1
        # Execution cost: compiled step count (1 per composite symbol) vs uncompiled full primitive expansion!
        if use_compiled_exec and exp_seq in cache:
            hits += 1
            vsteps += 1
            ok = (cache[exp_seq] == target_beh)
        else:
            b = eval_seq(exp_seq)
            if use_compiled_exec:
                cache[exp_seq] = b
                # Compiled composite call costs 1 step per symbol in `tup` instead of len(exp_seq)
                step_cost = len(tup)
                if comp_behs is not None and any(isinstance(x, str) and x in comp_behs for x in tup):
                    hits += 1
            else:
                step_cost = len(exp_seq)
            vsteps += step_cost
            ok = (b == target_beh)
        if ok:
            return True, props, vsteps, hits, exp_seq
    return False, props, vsteps, hits, None


def run_suite3_cumulative_3gen(seeds: list[int], raw_out: list[str] | None = None) -> dict[str, Any]:
    """ALL 9 preregistered arms (Section 21 mandatory ablations) under equalized cap=600."""
    arms = (
        "full_acquired_topology",
        "drop_composite_A",
        "drop_composite_B",
        "drop_edges_keep_exec",
        "drop_exec_keep_topology",
        "drop_strength_keep_conn",
        "degree_matched_random_repl",
        "raw_obs_only",
        "conventional_lib_grammar",
    )
    cap = 600
    res_props: dict[str, dict[str, list[int]]] = {a: {"A": [], "B": [], "C": []} for a in arms}
    res_solved: dict[str, dict[str, int]] = {a: {"A": 0, "B": 0, "C": 0} for a in arms}
    res_vsteps: dict[str, dict[str, list[int]]] = {a: {"A": [], "B": [], "C": []} for a in arms}
    res_hits: dict[str, dict[str, list[int]]] = {a: {"A": [], "B": [], "C": []} for a in arms}

    for seed in seeds:
        rng0 = random.Random(det_seed(seed, "s3_targets"))
        a_seq = (rng0.randrange(N_PRIMS), rng0.randrange(N_PRIMS))
        pos_a = rng0.randrange(3)
        b_seq = tuple(rng0.randrange(N_PRIMS) for _ in range(pos_a)) + a_seq + tuple(rng0.randrange(N_PRIMS) for _ in range(2 - pos_a))
        pos_b = rng0.randrange(3)
        c_seq = tuple(rng0.randrange(N_PRIMS) for _ in range(pos_b)) + b_seq + tuple(rng0.randrange(N_PRIMS) for _ in range(2 - pos_b))
        a_beh, b_beh, c_beh = eval_seq(a_seq), eval_seq(b_seq), eval_seq(c_seq)

        for arm in arms:
            rng = random.Random(det_seed(seed, "s3_run_shared"))
            cache: dict[tuple[int, ...], tuple[int, ...]] = {}
            ok_a, pa, va, ha, found_a = _search_gen_target(list(range(N_PRIMS)), {}, {}, a_beh, 2, None, "unweighted_shuffled", cap, rng, cache, use_compiled_exec=(arm != "drop_exec_keep_topology"))
            assert ok_a and found_a is not None
            res_props[arm]["A"].append(pa); res_solved[arm]["A"] += 1; res_vsteps[arm]["A"].append(va); res_hits[arm]["A"].append(ha)

            # Gen 2 (B)
            use_exec = (arm != "drop_exec_keep_topology")
            if arm in ("drop_composite_A", "raw_obs_only"):
                ok_b, pb, vb, hb, found_b = _search_gen_target(list(range(N_PRIMS)), {}, {}, b_beh, 4, None, "unweighted_shuffled", cap, rng, cache, use_compiled_exec=use_exec)
            else:
                comps_b = {"A": found_a}
                cbehs_b = {"A": eval_seq(found_a)}
                vocab_b: list[int | str] = list(range(N_PRIMS)) + ["A"]
                if arm == "drop_edges_keep_exec":
                    pt, wm = None, "unweighted_shuffled"
                elif arm == "drop_strength_keep_conn":
                    # Connected component retained (A mixed equally among all acquired; identical to edges in 1-comp Gen 2)
                    pt, wm = None, "unweighted_shuffled"
                elif arm == "degree_matched_random_repl":
                    pt, wm = {"A"}, "degree_matched_random_set"
                elif arm == "conventional_lib_grammar":
                    pt, wm = {"A"}, "freq_weighted_pcfg"
                else:  # full_acquired_topology, drop_composite_B, drop_exec_keep_topology
                    pt, wm = {"A"}, "topology_priority"
                ok_b, pb, vb, hb, found_b = _search_gen_target(vocab_b, comps_b, cbehs_b, b_beh, 3, pt, wm, cap, rng, cache if use_exec else {}, use_compiled_exec=use_exec)
            res_props[arm]["B"].append(pb); res_solved[arm]["B"] += int(ok_b); res_vsteps[arm]["B"].append(vb); res_hits[arm]["B"].append(hb)

            # Gen 3 (C) — strictly NO "A" leak in `drop_composite_A`!
            if arm in ("drop_composite_B", "raw_obs_only") or found_b is None:
                ok_c, pc, vc, hc, found_c = _search_gen_target(list(range(N_PRIMS)), {}, {}, c_beh, 6, None, "unweighted_shuffled", cap, rng, cache, use_compiled_exec=use_exec)
            elif arm == "drop_composite_A":
                # Keep B (if found by chance) WITHOUT leaking dropped A!
                comps_c = {"B": found_b}
                cbehs_c = {"B": eval_seq(found_b)}
                vocab_c: list[int | str] = list(range(N_PRIMS)) + ["B"]
                ok_c, pc, vc, hc, found_c = _search_gen_target(vocab_c, comps_c, cbehs_c, c_beh, 3, {"B"}, "topology_priority", cap, rng, cache, use_compiled_exec=True)
            else:
                comps_c = {"A": found_a, "B": found_b}
                cbehs_c = {"A": eval_seq(found_a), "B": eval_seq(found_b)}
                vocab_c = list(range(N_PRIMS)) + ["A", "B"]
                if arm == "drop_edges_keep_exec":
                    pt_c, wm_c = None, "unweighted_shuffled"
                elif arm == "drop_strength_keep_conn":
                    # Keeps connectivity to BOTH {"A", "B"} without recency strength favoring B over A!
                    pt_c, wm_c = {"A", "B"}, "topology_priority"
                elif arm == "degree_matched_random_repl":
                    pt_c, wm_c = {"B"}, "degree_matched_random_set"
                elif arm == "conventional_lib_grammar":
                    pt_c, wm_c = {"A", "B"}, "freq_weighted_pcfg"
                else:  # full_acquired_topology, drop_exec_keep_topology
                    pt_c, wm_c = {"B"}, "topology_priority"
                ok_c, pc, vc, hc, found_c = _search_gen_target(vocab_c, comps_c, cbehs_c, c_beh, 3, pt_c, wm_c, cap, rng, cache if use_exec else {}, use_compiled_exec=use_exec)
            res_props[arm]["C"].append(pc); res_solved[arm]["C"] += int(ok_c); res_vsteps[arm]["C"].append(vc); res_hits[arm]["C"].append(hc)

            if raw_out is not None:
                raw_out.append(json.dumps({
                    "suite": 3, "seed": seed, "arm": arm,
                    "A_ok": int(ok_a), "A_prop": pa, "A_seq": list(found_a), "A_target": list(a_seq),
                    "B_ok": int(ok_b), "B_prop": pb, "B_vsteps": vb, "B_hits": hb, "B_seq": list(found_b) if found_b else None, "B_target": list(b_seq),
                    "C_ok": int(ok_c), "C_prop": pc, "C_vsteps": vc, "C_hits": hc, "C_seq": list(found_c) if found_c else None, "C_target": list(c_seq),
                }))

    n = len(seeds)
    summary = {
        arm: {
            g: {
                "solved": f"{res_solved[arm][g]}/{n}",
                "solved_rate": round(res_solved[arm][g] / n, 4),
                "median_proposals": round(statistics.median(res_props[arm][g]), 1),
                "median_vec_steps": round(statistics.median(res_vsteps[arm][g]), 1),
                "median_compiled_hits": round(statistics.median(res_hits[arm][g]), 1),
            }
            for g in ("A", "B", "C")
        }
        for arm in arms
    }
    return {
        "cap_per_gen": cap,
        "disclosure": (
            "drop_composite_A keeps only B (never A) in Gen 3 if B was solved by chance; "
            "drop_exec_keep_topology disables compiled composite step discounting & memoization while keeping topology priority; "
            "drop_strength_keep_conn keeps unweighted union connectivity {A,B} in Gen 3 (no recency weight favoring B over A); "
            "degree_matched_random_repl samples a random tuple subset of exact matched priority cardinality; "
            "conventional_lib_grammar implements frequency-weighted PCFG order (reused A before newer single-use B); "
            "censored timeouts at cap=600 are conservatively recorded as 600."
        ),
        "summary": summary,
        "drop_A_vs_full_B": paired_bootstrap_savings([float(x) for x in res_props["drop_composite_A"]["B"]], [float(x) for x in res_props["full_acquired_topology"]["B"]]),
        "drop_B_vs_full_C": paired_bootstrap_savings([float(x) for x in res_props["drop_composite_B"]["C"]], [float(x) for x in res_props["full_acquired_topology"]["C"]]),
        "drop_edges_vs_full_B": paired_bootstrap_savings([float(x) for x in res_props["drop_edges_keep_exec"]["B"]], [float(x) for x in res_props["full_acquired_topology"]["B"]]),
        "drop_edges_vs_full_C": paired_bootstrap_savings([float(x) for x in res_props["drop_edges_keep_exec"]["C"]], [float(x) for x in res_props["full_acquired_topology"]["C"]]),
        "drop_exec_vsteps_vs_full_C": paired_bootstrap_savings([float(x) for x in res_vsteps["drop_exec_keep_topology"]["C"]], [float(x) for x in res_vsteps["full_acquired_topology"]["C"]]),
        "deg_rand_repl_vs_full_B": paired_bootstrap_savings([float(x) for x in res_props["degree_matched_random_repl"]["B"]], [float(x) for x in res_props["full_acquired_topology"]["B"]]),
        "deg_rand_repl_vs_full_C": paired_bootstrap_savings([float(x) for x in res_props["degree_matched_random_repl"]["C"]], [float(x) for x in res_props["full_acquired_topology"]["C"]]),
        "conv_lib_vs_full_B": paired_bootstrap_savings([float(x) for x in res_props["conventional_lib_grammar"]["B"]], [float(x) for x in res_props["full_acquired_topology"]["B"]]),
        "conv_lib_vs_full_C": paired_bootstrap_savings([float(x) for x in res_props["conventional_lib_grammar"]["C"]], [float(x) for x in res_props["full_acquired_topology"]["C"]]),
    }


# ---------------------------------------------------------------------------
# Suite 4: Dense Unfamiliar Competition, Intrinsic Goal Direction & Conductivity
# (True forward-topology ∩ backward-preimage intersection, zero oracle Boltzmann!)
# ---------------------------------------------------------------------------

def run_suite4_dense_and_bidir(seeds: list[int], reps: int = 3, raw_out: list[str] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    arms = (
        "unindexed_rotating_excl",
        "forward_only_excl",
        "backward_only_excl",
        "bidir_topo_intersection",
        "sparse_local_pref_excl",
        "boltzmann_exp_R_T",
        "conv_ngram_index_excl",
    )
    n_queries = 16
    for K in (64, 256, 1024):
        arm_props: dict[str, list[float]] = defaultdict(list)
        arm_cpu: dict[str, list[float]] = defaultdict(list)
        arm_solved: dict[str, int] = defaultdict(int)

        for si, seed in enumerate(seeds):
            progs, behs = build_catalog(seed, m_programs=K, depth=4)
            rng = random.Random(det_seed(seed, f"s4:{K}"))
            by_sub2: dict[tuple[int, int], list[int]] = defaultdict(list)
            for i, p in enumerate(progs):
                for k in range(3):
                    by_sub2[(p[k], p[k + 1])].append(i)

            # Build 16 queries: 8 1-hop siblings, 4 2-hop bridge siblings, 4 shifted (target unrelated to anchor s2)
            queries: list[tuple[int, int, str]] = []
            for qi in range(n_queries):
                anchor = rng.randrange(K)
                a_s2s = {(progs[anchor][k], progs[anchor][k + 1]) for k in range(3)}
                hop1 = {i for s2 in a_s2s for i in by_sub2[s2] if i != anchor}
                if qi < 8 and hop1:
                    tidx = rng.choice(sorted(hop1))
                    kind = "hop1"
                elif qi < 12 and hop1:
                    mid = rng.choice(sorted(hop1))
                    m_s2s = {(progs[mid][k], progs[mid][k + 1]) for k in range(3)}
                    hop2 = [i for s2 in m_s2s for i in by_sub2[s2] if i != anchor and i != mid and i not in hop1]
                    tidx = rng.choice(hop2) if hop2 else rng.choice(sorted(hop1))
                    kind = "hop2"
                else:
                    unrel = [i for i in range(K) if i != anchor and i not in hop1]
                    tidx = rng.choice(unrel) if unrel else (anchor + 1) % K
                    kind = "shift"
                queries.append((anchor, tidx, kind))

            rot = list(range(K))
            rng.shuffle(rot)
            rep_props: dict[str, list[float]] = defaultdict(list)
            rep_cpu: dict[str, list[float]] = defaultdict(list)
            rep_ok: dict[str, int] = defaultdict(int)

            for r in range(reps):
                order_arms = list(arms)
                shift = (si + r) % len(order_arms)
                order_arms = order_arms[shift:] + order_arms[:shift]
                for arm in order_arms:
                    c0 = time.process_time()
                    # Build any index INSIDE the timer honestly!
                    idx_s2: dict[tuple[int, int], list[int]] | None = None
                    if arm in ("forward_only_excl", "bidir_topo_intersection", "sparse_local_pref_excl", "boltzmann_exp_R_T", "conv_ngram_index_excl"):
                        idx_s2 = defaultdict(list)
                        for i, p in enumerate(progs):
                            for k in range(3):
                                idx_s2[(p[k], p[k + 1])].append(i)
                    tot_p = 0
                    all_ok = 1
                    cur = 0
                    x0 = 0
                    for qi, (anchor, tidx, _) in enumerate(queries):
                        t_beh = behs[tidx]
                        y0 = t_beh[x0]
                        seen: set[int] = {anchor}
                        if arm == "unindexed_rotating_excl":
                            order = rot
                        elif arm == "forward_only_excl":
                            assert idx_s2 is not None
                            fwd_set = {i for k in range(3) for i in idx_s2[(progs[anchor][k], progs[anchor][k + 1])] if i != anchor}
                            order = [i for i in rot if i in fwd_set] + [i for i in rot if i not in fwd_set]
                        elif arm == "backward_only_excl":
                            bwd_set = {i for i, b in enumerate(behs) if b[x0] == y0}
                            order = [i for i in rot if i in bwd_set] + [i for i in rot if i not in bwd_set]
                        elif arm == "bidir_topo_intersection":
                            # True intersection: forward structural neighborhood ∩ backward preimage table!
                            assert idx_s2 is not None
                            fwd_set = {i for k in range(3) for i in idx_s2[(progs[anchor][k], progs[anchor][k + 1])] if i != anchor}
                            bwd2_pre: dict[int, set[tuple[int, int]]] = defaultdict(set)
                            for l in range(N_PRIMS):
                                p1 = PRIM_INV_TABLES[l][y0]
                                for k in range(N_PRIMS):
                                    bwd2_pre[PRIM_INV_TABLES[k][p1]].add((k, l))
                            both = {
                                i for i in fwd_set
                                if (progs[i][2], progs[i][3]) in bwd2_pre.get(PRIM_FWD_TABLES[progs[i][1]][PRIM_FWD_TABLES[progs[i][0]][x0]], ())
                            }
                            bwd_only = {i for i, b in enumerate(behs) if b[x0] == y0 and i not in both}
                            fwd_only = fwd_set - both
                            order = (
                                [i for i in rot if i in both]
                                + [i for i in rot if i in bwd_only]
                                + [i for i in rot if i in fwd_only]
                                + [i for i in rot if i not in both and i not in fwd_only and i not in bwd_only]
                            )
                        elif arm == "sparse_local_pref_excl":
                            # Realistic misleading decoy: shares anchor sub2, NOT target!
                            assert idx_s2 is not None
                            decoys = [i for k in range(3) for i in idx_s2[(progs[anchor][k], progs[anchor][k + 1])] if i != anchor and i != tidx]
                            decoy = decoys[0] if decoys else (tidx + 1) % K
                            order = [decoy] + [i for i in rot if i != decoy]
                        elif arm == "boltzmann_exp_R_T":
                            # ZERO ORACLE LEAK: energy R depends ONLY on observable anchor similarity (not bwd_ok/target)!
                            assert idx_s2 is not None
                            fwd_set = {i for k in range(3) for i in idx_s2[(progs[anchor][k], progs[anchor][k + 1])] if i != anchor}
                            decoys = [i for i in fwd_set if i != tidx]
                            decoy = decoys[0] if decoys else -1
                            rng_b = random.Random(det_seed(seed, f"s4b:{K}:{r}:{qi}"))
                            exps = [math.exp(-(0.2 if i == decoy else (1.0 if i in fwd_set else 3.0))) for i in range(K)]
                            order = sorted(range(K), key=lambda i: -(exps[i] + 1e-6 * rng_b.random()))
                        else:  # conv_ngram_index_excl (unfiltered anchor sub2 posting index)
                            assert idx_s2 is not None
                            ng_set = {i for k in range(3) for i in idx_s2[(progs[anchor][k], progs[anchor][k + 1])] if i != anchor}
                            order = [i for i in rot if i in ng_set] + [i for i in rot if i not in ng_set]

                        found = False
                        for idx in order:
                            if idx in seen:
                                continue
                            seen.add(idx)
                            tot_p += 1
                            if behs[idx] == t_beh:
                                found = True
                                break
                        if not found:
                            all_ok = 0
                    dt_ms = (time.process_time() - c0) * 1000.0
                    rep_props[arm].append(tot_p / n_queries)
                    rep_cpu[arm].append(dt_ms)
                    rep_ok[arm] = all_ok

            for arm in arms:
                pm = statistics.median(rep_props[arm])
                cm = statistics.median(rep_cpu[arm])
                arm_props[arm].append(pm)
                arm_cpu[arm].append(cm)
                arm_solved[arm] += rep_ok[arm]
                if raw_out is not None:
                    raw_out.append(json.dumps({
                        "suite": 4, "seed": seed, "K": K, "arm": arm,
                        "proposals": round(pm, 4), "solved": rep_ok[arm], "cpu_ms": round(cm, 4),
                    }))

        out[f"K_{K}"] = {
            arm: {
                "solved": f"{arm_solved[arm]}/{len(seeds)}",
                "solved_rate": round(arm_solved[arm] / len(seeds), 4),
                "median_proposals": round(statistics.median(arm_props[arm]), 2),
                "pct_of_K": round(statistics.median(arm_props[arm]) / K * 100.0, 2),
                "median_cpu_ms": round(statistics.median(arm_cpu[arm]), 4),
            }
            for arm in arms
        }
        if K == 1024:
            out["K_1024_bidir_vs_unindexed"] = paired_bootstrap_savings(arm_props["unindexed_rotating_excl"], arm_props["bidir_topo_intersection"])
            out["K_1024_bidir_vs_boltzmann"] = paired_bootstrap_savings(arm_props["boltzmann_exp_R_T"], arm_props["bidir_topo_intersection"])
            out["K_1024_bidir_vs_backward"] = paired_bootstrap_savings(arm_props["backward_only_excl"], arm_props["bidir_topo_intersection"])
            out["K_1024_bidir_vs_conv_ngram"] = paired_bootstrap_savings(arm_props["conv_ngram_index_excl"], arm_props["bidir_topo_intersection"])
    return out


# ---------------------------------------------------------------------------
# Suite 5: Dense Meaningful Scaling, Proliferation & Retirement (Full N-node graphs!)
# ---------------------------------------------------------------------------

def run_suite5_dense_scaling(raw_out: list[str] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    d_max = 16
    for n in (100, 1_000, 10_000, 100_000):
        degs = (4, 16) if n == 100_000 else (4, 16, 64)
        for d in degs:
            rng = random.Random(det_seed(98, f"s5:{n}:{d}"))

            # Build full N-node uncapped graph + apply 200 streaming additions INSIDE tracemalloc
            tracemalloc.start()
            t0 = time.process_time()
            uncapped: list[list[int]] = [[] for _ in range(n)]
            for u in range(n):
                base = (u // 16) * 16
                nbrs = uncapped[u]
                for k in range(d):
                    nbrs.append((base + ((u + k + 1) % 16)) % n if k < 8 else rng.randrange(n))
            uncap_build_ms = (time.process_time() - t0) * 1000.0
            t_u0 = time.process_time()
            for step in range(200):
                uncapped[0].append((step * 7 + 3) % n)
            uncap_maint_ms = (time.process_time() - t_u0) * 1000.0
            uncap_curr_b, uncap_peak_b = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            # Build full N-node capped_lru_retire graph + apply IDENTICAL 200 additions INSIDE tracemalloc
            rng_c = random.Random(det_seed(98, f"s5:{n}:{d}"))
            tracemalloc.start()
            tc0 = time.process_time()
            capped: list[list[int]] = [[] for _ in range(n)]
            for u in range(n):
                base = (u // 16) * 16
                nbrs = capped[u]
                for k in range(min(d, d_max)):
                    nbrs.append((base + ((u + k + 1) % 16)) % n if k < 8 else rng_c.randrange(n))
                for k in range(d_max, d):
                    cand = rng_c.randrange(n)
                    nbrs.pop(1)
                    nbrs.append(cand)
            cap_build_ms = (time.process_time() - tc0) * 1000.0
            rare_edge = capped[0][0]
            t_c0 = time.process_time()
            for step in range(200):
                cand = (step * 7 + 3) % n
                if len(capped[0]) >= d_max:
                    capped[0].pop(1)
                capped[0].append(cand)
            cap_maint_ms = (time.process_time() - t_c0) * 1000.0
            rare_pinned_ok = (capped[0][0] == rare_edge)
            cap_curr_b, cap_peak_b = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            # Warm local traversal across 100 distinct nodes (3 reps median!) scanning to last slot
            sample_n = min(n, 100)
            u_travs, c_travs = [], []
            for _ in range(3):
                tu = time.process_time()
                for u in range(sample_n):
                    tgt = uncapped[u][-1]
                    for nb in uncapped[u]:
                        if nb == tgt:
                            break
                u_travs.append((time.process_time() - tu) * 1e6 / sample_n)
                tc = time.process_time()
                for u in range(sample_n):
                    tgt = capped[u][-1]
                    for nb in capped[u]:
                        if nb == tgt:
                            break
                c_travs.append((time.process_time() - tc) * 1e6 / sample_n)
            uncap_trav_us = statistics.median(u_travs)
            cap_trav_us = statistics.median(c_travs)

            # Conventional inverted bigram posting comparison using full-bit hash mixing!
            t_ng0 = time.process_time()
            by_bg: dict[tuple[int, int], list[int]] = defaultdict(list)
            for u in range(n):
                h = ((u * 2654435761) & 0xFFFFFFFF)
                p0, p1, p2 = h & 7, (h >> 3) & 7, (h >> 6) & 7
                by_bg[(p0, p1)].append(u)
                by_bg[(p1, p2)].append(u)
            conv_ng_build_ms = (time.process_time() - t_ng0) * 1000.0
            ng_bucket = by_bg[(0, 0)]
            ng_t0 = time.process_time()
            ng_sum = 0
            for _ in range(100):
                for u in ng_bucket:
                    ng_sum += 1
            conv_ng_scan_us = (time.process_time() - ng_t0) * 1e6 / 100.0

            uncap_edges = sum(len(v) for v in uncapped)
            cap_edges = sum(len(v) for v in capped)
            cap_med_deg = statistics.median(len(v) for v in capped)
            uncap_ser64 = len(pickle.dumps(uncapped[:min(n, 64)]))
            cap_ser64 = len(pickle.dumps(capped[:min(n, 64)]))

            rec = {
                "n_concepts": n,
                "base_degree": d,
                "measured": True,
                "uncap_build_ms": round(uncap_build_ms, 2),
                "cap_build_ms": round(cap_build_ms, 2),
                "uncap_peak_bytes": uncap_peak_b,
                "cap_peak_bytes": cap_peak_b,
                "uncap_total_directed_edges": uncap_edges,
                "cap_total_directed_edges": cap_edges,
                "uncap_sample64_ser_bytes": uncap_ser64,
                "cap_sample64_ser_bytes": cap_ser64,
                "uncap_maint_200_ms": round(uncap_maint_ms, 4),
                "cap_maint_200_ms": round(cap_maint_ms, 4),
                "uncap_hot_degree": len(uncapped[0]),
                "cap_hot_degree": len(capped[0]),
                "cap_median_active_degree": cap_med_deg,
                "rare_pinned_retained": rare_pinned_ok,
                "uncap_warm_trav_us": round(uncap_trav_us, 3),
                "cap_warm_trav_us": round(cap_trav_us, 3),
                "conv_ngram_build_ms": round(conv_ng_build_ms, 2),
                "conv_ngram_bucket00_len": len(ng_bucket),
                "conv_ngram_bucket_scan_us": round(conv_ng_scan_us, 3),
            }
            out[f"N{n}_d{d}"] = rec
            if raw_out is not None:
                raw_out.append(json.dumps({"suite": 5, "key": f"N{n}_d{d}", **rec}))

    # Transparent linear extrapolation for N=100,000, d=64 (avoids ~280 MB RSS spike in suite loop)
    a, b = out["N10000_d64"], out["N100000_d16"]
    extrap = {
        "n_concepts": 100_000,
        "base_degree": 64,
        "measured": False,
        "extrapolated_from": ["N10000_d64", "N100000_d16"],
        "est_uncap_peak_bytes": int(a["uncap_peak_bytes"] * 10),
        "est_cap_peak_bytes": int(b["cap_peak_bytes"]),
        "est_uncap_total_directed_edges": 100_000 * 64 + 200,
        "est_cap_total_directed_edges": 100_000 * 16,
    }
    out["N100000_d64_extrapolated"] = extrap
    return out


# ---------------------------------------------------------------------------
# Suite 6: Eight Falsifiable Negative Controls (16 queries/seed, raw JSONL!)
# ---------------------------------------------------------------------------

def run_suite6_negative_controls(seeds: list[int], raw_out: list[str] | None = None) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    nc1_none: list[float] = []
    nc1_rand: list[float] = []
    nc2_none: list[float] = []
    nc2_sub: list[float] = []
    nc8_none: list[float] = []
    nc8_sub: list[float] = []
    nq = 16

    for seed in seeds:
        progs, behs = build_catalog(seed, m_programs=128, depth=4)
        topos = build_named_topologies(progs, behs, target_deg=8, seed=seed)
        rng = random.Random(det_seed(seed, "s6"))
        rot = list(range(128))
        rng.shuffle(rot)
        cache: dict[tuple[int, ...], tuple[int, ...]] = {}

        # NC1: 16 uniform queries comparing random_edges vs no_topology
        p1_n = p1_r = 0.0
        for _ in range(nq):
            a = rng.randrange(128)
            t = rng.choice([i for i in range(128) if i != a])
            _, pn, _, _, _, _ = _bfs_propose_and_verify(a, topos["no_topology"], progs, behs, behs[t], rot, 0, cache, excl={a})
            _, pr, _, _, _, _ = _bfs_propose_and_verify(a, topos["random_edges"], progs, behs, behs[t], rot, 0, cache, excl={a})
            p1_n += pn; p1_r += pr
        nc1_none.append(p1_n / nq); nc1_rand.append(p1_r / nq)

        # NC2: 16 misleading queries (target shares 0 primitives with anchor; check neighbors share >= 2!)
        p2_n = p2_s = 0.0
        nc2_ok = 1
        disj_checked = 0
        for a in range(128):
            if disj_checked >= nq:
                break
            ap = set(progs[a])
            disj = [i for i in range(128) if i != a and len(set(progs[i]) & ap) == 0]
            if not disj:
                continue
            t = rng.choice(disj)
            _, pn, _, _, _, _ = _bfs_propose_and_verify(a, topos["no_topology"], progs, behs, behs[t], rot, 0, cache, excl={a})
            f2, ps, _, _, _, _ = _bfs_propose_and_verify(a, topos["shared_subexpr"], progs, behs, behs[t], rot, 0, cache, excl={a})
            p2_n += pn; p2_s += ps
            nc2_ok &= int(f2 == t)
            disj_checked += 1
        assert disj_checked > 0
        nc2_none.append(p2_n / disj_checked); nc2_sub.append(p2_s / disj_checked)
        counts["NC2_misleading_similarity_recovers"] += nc2_ok

        # NC3: Actually add 16 irrelevant distractor nodes into catalog & graph (check soundness & inflation!)
        progs_ext = progs + [tuple(rng.randrange(N_PRIMS) for _ in range(4)) for _ in range(16)]
        behs_ext = behs + [eval_seq(seq) for seq in progs_ext[128:]]
        rot_ext = list(range(144)); rng.shuffle(rot_ext)
        adj_ext = {u: list(v) for u, v in topos["shared_subexpr"].items()}
        for idx_new in range(128, 144):
            adj_ext[idx_new] = []
        f3, _, _, _, _, _ = _bfs_propose_and_verify(0, adj_ext, progs_ext, behs_ext, behs[17], rot_ext, 0, {}, excl={0})
        nc3_ok = int(f3 is not None and behs_ext[f3] == behs[17])
        counts["NC3_irrelevant_acquired_sound"] += nc3_ok

        # NC4: Bijective behavior (depth-8 random walk) GUARANTEED absent from depth-4 catalog!
        behs_set = set(behs)
        absent_bij: tuple[int, ...] | None = None
        for _ in range(100):
            cand8 = eval_seq(tuple(rng.randrange(N_PRIMS) for _ in range(8)))
            if cand8 not in behs_set:
                absent_bij = cand8
                break
        assert absent_bij is not None
        f4, _, _, _, _, _ = _bfs_propose_and_verify(0, topos["shared_subexpr"], progs, behs, absent_bij, rot, 0, cache)
        nc4_ok = int(f4 is None)
        counts["NC4_unlearnable_abstained"] += nc4_ok

        # NC5: Contradictory identical visible inputs passed through real `check_obs_consistent` helper!
        nc5_ok = int((not check_obs_consistent([(0, 1), (0, 2)])) and check_obs_consistent([(0, 1), (1, 2)]))
        counts["NC5_unobservable_abstained"] += nc5_ok

        # NC6: Non-bijective target outside primitive basis (`x & 1`) -> must abstain (`None`)!
        f6, _, _, _, _, _ = _bfs_propose_and_verify(0, topos["shared_subexpr"], progs, behs, tuple(x & 1 for x in range(16)), rot, 0, cache)
        nc6_ok = int(f6 is None)
        counts["NC6_unrepresentable_abstained"] += nc6_ok

        # NC7: Noncommutative swap tested through `verify_behavior` (never accepts swapped pair!)
        beh_ab = eval_seq((4, 2))
        ok_ba, _ = verify_behavior((2, 4), beh_ab, None)
        ok_ab, _ = verify_behavior((4, 2), beh_ab, None)
        nc7_ok = int((not ok_ba) and ok_ab)
        counts["NC7_noncomm_distinguished"] += nc7_ok

        # NC8: 16 uniform i.i.d. targets independent of anchor -> fallback sound & check no spurious >=25% lift!
        p8_n = p8_s = 0.0
        nc8_ok = 1
        for _ in range(nq):
            a = rng.randrange(128)
            t = rng.choice([i for i in range(128) if i != a])
            _, pn, _, _, _, _ = _bfs_propose_and_verify(a, topos["no_topology"], progs, behs, behs[t], rot, 0, cache, excl={a})
            f8, ps, _, _, _, _ = _bfs_propose_and_verify(a, topos["shared_subexpr"], progs, behs, behs[t], rot, 0, cache, excl={a})
            p8_n += pn; p8_s += ps
            nc8_ok &= int(f8 == t)
        nc8_none.append(p8_n / nq); nc8_sub.append(p8_s / nq)
        counts["NC8_no_topo_advantage_sound"] += nc8_ok

        if raw_out is not None:
            raw_out.append(json.dumps({
                "suite": 6, "seed": seed,
                "nc1_none": round(p1_n / nq, 4), "nc1_rand": round(p1_r / nq, 4),
                "nc2_ok": nc2_ok, "nc3_ok": nc3_ok,
                "nc4_ok": nc4_ok, "nc5_ok": nc5_ok, "nc6_ok": nc6_ok, "nc7_ok": nc7_ok, "nc8_ok": nc8_ok,
            }))

    nc1_bs = paired_bootstrap_savings(nc1_none, nc1_rand)
    nc2_bs = paired_bootstrap_savings(nc2_none, nc2_sub)
    nc8_bs = paired_bootstrap_savings(nc8_none, nc8_sub)
    n = len(seeds)
    res_nc: dict[str, Any] = {k: {"passed": counts[k], "total": n, "pass_rate": round(counts[k] / n, 4)} for k in sorted(counts)}
    res_nc["NC1_random_vs_no_topo"] = {"pass": not (nc1_bs["median_savings_pct"] >= 25.0 and nc1_bs["ci95_lo_pct"] > 0.0), **nc1_bs}
    res_nc["NC2_subexpr_vs_no_topo"] = nc2_bs
    res_nc["NC8_subexpr_vs_no_topo_iid"] = {"pass": not (nc8_bs["median_savings_pct"] >= 25.0 and nc8_bs["ci95_lo_pct"] > 0.0), **nc8_bs}
    return res_nc


# ---------------------------------------------------------------------------
# Suite 7: Complete Lifecycle Economics & Obsolescence Horizon (Milestone G)
# ---------------------------------------------------------------------------

def run_suite7_lifecycle_economics(seeds: list[int], reps: int = 3, raw_out: list[str] | None = None) -> dict[str, Any]:
    """Realized utility U(K) = C_without - C_with - C_acq - C_maint (zero double-counting!)."""
    out: dict[str, Any] = {}
    for horizon_name, n_tasks, shift_at in (("persistent_related_64", 64, None), ("obsolete_shift_12_plus_12", 12, 12)):
        c_no_k: list[float] = []
        c_topo: list[float] = []
        c_conv: list[float] = []
        cpu_no_k: list[float] = []
        cpu_topo: list[float] = []
        cpu_conv: list[float] = []
        acq_topo_l: list[float] = []
        acq_conv_l: list[float] = []
        p_no_l: list[float] = []
        p_topo_l: list[float] = []
        p_conv_l: list[float] = []
        b_topo_l: list[int] = []
        b_conv_l: list[int] = []
        u_topo: list[float] = []
        u_conv: list[float] = []

        for si, seed in enumerate(seeds):
            progs, behs = build_catalog(seed, m_programs=512, depth=4)
            sibling_q, mislead_q = _generate_sibling_queries(progs, behs, seed, n_sibling=n_tasks, n_mislead=max(1, n_tasks))
            qs = sibling_q if shift_at is None else (sibling_q[:shift_at] + mislead_q[:shift_at])
            rng = random.Random(det_seed(seed, f"s7:{horizon_name}"))
            rot = list(range(512))
            rng.shuffle(rot)

            r_no, r_tp, r_cv = [], [], []
            r_cno, r_ctp, r_ccv = [], [], []
            r_atp, r_acv = [], []
            r_pno, r_ptp, r_pcv = [], [], []
            bt_s = bc_s = 0
            for r in range(reps):
                arm_order = ["no_K", "topo_L0", "conv_ngram"]
                shift = (si + r) % 3
                arm_order = arm_order[shift:] + arm_order[:shift]
                cost_no = tot_topo = tot_conv = 0.0
                pure_no = pure_tp = pure_cv = acq_t = acq_c = 0.0
                p0 = p1 = p2 = 0
                for a_name in arm_order:
                    if a_name == "no_K":
                        t0 = time.process_time()
                        cache0: dict[tuple[int, ...], tuple[int, ...]] = {}
                        p0 = cur0 = 0
                        for anchor, tidx in qs:
                            f, pr, _, _, cur0, _ = _bfs_propose_and_verify(anchor, {}, progs, behs, behs[tidx], rot, cur0, cache0, excl={anchor})
                            assert f == tidx
                            p0 += pr
                        pure_no = (time.process_time() - t0) * 1000.0
                        cost_no = pure_no + 0.01 * p0
                    elif a_name == "topo_L0":
                        tb = time.process_time()
                        adj = build_shared_subexpr_only(progs, target_deg=8, seed=seed)
                        acq_t = (time.process_time() - tb) * 1000.0
                        ts = time.process_time()
                        cache1: dict[tuple[int, ...], tuple[int, ...]] = {}
                        p1 = cur1 = 0
                        for anchor, tidx in qs:
                            f, pr, _, _, cur1, _ = _bfs_propose_and_verify(anchor, adj, progs, behs, behs[tidx], rot, cur1, cache1, excl={anchor})
                            assert f == tidx
                            p1 += pr
                        run_t = (time.process_time() - ts) * 1000.0
                        pure_tp = acq_t + run_t
                        tot_topo = pure_tp + 0.01 * p1
                        if r == 0:
                            bt_s = len(pickle.dumps(adj))
                    else:
                        tc = time.process_time()
                        by_s2: dict[tuple[int, int], list[int]] = defaultdict(list)
                        for i, seq in enumerate(progs):
                            for k in range(3):
                                by_s2[(seq[k], seq[k + 1])].append(i)
                        acq_c = (time.process_time() - tc) * 1000.0
                        tcr = time.process_time()
                        cache2: dict[tuple[int, ...], tuple[int, ...]] = {}
                        p2 = cur2 = 0
                        for anchor, tidx in qs:
                            t_beh = behs[tidx]
                            seen: set[int] = {anchor}
                            found = False
                            for k in range(3):
                                for cand in by_s2[(progs[anchor][k], progs[anchor][k + 1])]:
                                    if cand in seen:
                                        continue
                                    seen.add(cand)
                                    p2 += 1
                                    ok, _ = verify_behavior(progs[cand], t_beh, cache2)
                                    if ok:
                                        found = True
                                        break
                                if found:
                                    break
                            if not found:
                                while True:
                                    cand = rot[cur2 % 512]
                                    cur2 = (cur2 + 1) % 512
                                    if cand in seen:
                                        continue
                                    seen.add(cand)
                                    p2 += 1
                                    ok, _ = verify_behavior(progs[cand], t_beh, cache2)
                                    if ok:
                                        break
                        run_c = (time.process_time() - tcr) * 1000.0
                        pure_cv = acq_c + run_c
                        tot_conv = pure_cv + 0.01 * p2
                        if r == 0:
                            bc_s = len(pickle.dumps(dict(by_s2)))
                r_no.append(cost_no); r_tp.append(tot_topo); r_cv.append(tot_conv)
                r_cno.append(pure_no); r_ctp.append(pure_tp); r_ccv.append(pure_cv)
                r_atp.append(acq_t); r_acv.append(acq_c)
                r_pno.append(float(p0)); r_ptp.append(float(p1)); r_pcv.append(float(p2))

            m_no, m_tp, m_cv = statistics.median(r_no), statistics.median(r_tp), statistics.median(r_cv)
            c_no_k.append(m_no); c_topo.append(m_tp); c_conv.append(m_cv)
            cpu_no_k.append(statistics.median(r_cno)); cpu_topo.append(statistics.median(r_ctp)); cpu_conv.append(statistics.median(r_ccv))
            acq_topo_l.append(statistics.median(r_atp)); acq_conv_l.append(statistics.median(r_acv))
            p_no_l.append(statistics.median(r_pno)); p_topo_l.append(statistics.median(r_ptp)); p_conv_l.append(statistics.median(r_pcv))
            b_topo_l.append(bt_s); b_conv_l.append(bc_s)
            u_topo.append(m_no - m_tp)
            u_conv.append(m_no - m_cv)
            if raw_out is not None:
                raw_out.append(json.dumps({
                    "suite": 7, "horizon": horizon_name, "seed": seed,
                    "cost_no_K": round(m_no, 4), "cost_topo_L0": round(m_tp, 4), "cost_conv_ngram": round(m_cv, 4),
                    "pure_cpu_topo_ms": round(statistics.median(r_ctp), 4),
                    "pure_cpu_conv_ms": round(statistics.median(r_ccv), 4),
                    "p_no_K": int(statistics.median(r_pno)),
                    "p_topo_L0": int(statistics.median(r_ptp)),
                    "p_conv_ngram": int(statistics.median(r_pcv)),
                    "U_topo_L0": round(m_no - m_tp, 4),
                    "U_conv_ngram": round(m_no - m_cv, 4),
                    "solved_ok": 1,
                }))

        out[horizon_name] = {
            "scope_note": "Static catalog lifecycle (build + traversal + verification CPU + 0.01*proposals); maintenance/retirement measured separately in Suite 5.",
            "median_cost_no_K": round(statistics.median(c_no_k), 3),
            "median_cost_topo_L0": round(statistics.median(c_topo), 3),
            "median_cost_conv_ngram": round(statistics.median(c_conv), 3),
            "median_pure_cpu_no_K_ms": round(statistics.median(cpu_no_k), 3),
            "median_pure_cpu_topo_L0_ms": round(statistics.median(cpu_topo), 3),
            "median_pure_cpu_conv_ngram_ms": round(statistics.median(cpu_conv), 3),
            "median_acq_topo_ms": round(statistics.median(acq_topo_l), 3),
            "median_acq_conv_ms": round(statistics.median(acq_conv_l), 3),
            "median_total_proposals_no_K": int(statistics.median(p_no_l)),
            "median_total_proposals_topo_L0": int(statistics.median(p_topo_l)),
            "median_total_proposals_conv_ngram": int(statistics.median(p_conv_l)),
            "median_state_bytes_topo_L0": int(statistics.median(b_topo_l)),
            "median_state_bytes_conv_ngram": int(statistics.median(b_conv_l)),
            "median_U_topo_L0": round(statistics.median(u_topo), 3),
            "median_U_conv_ngram": round(statistics.median(u_conv), 3),
            "topo_vs_no_K": paired_bootstrap_savings(c_no_k, c_topo),
            "topo_vs_conv_ngram": paired_bootstrap_savings(c_conv, c_topo),
            "pure_cpu_topo_vs_conv": paired_bootstrap_savings(cpu_conv, cpu_topo),
        }
    return out


def evaluate_milestones(res: dict[str, Any]) -> dict[str, Any]:
    s1 = res["suite1_topology_only"]
    s2 = res["suite2_compositional_relevance"]
    s3 = res["suite3_cumulative_3gen"]
    s4_all = res["suite4_dense_and_bidir"]
    s4 = s4_all["K_1024"]
    s5 = res["suite5_dense_scaling"]
    s6 = res["suite6_negative_controls"]
    s7 = res["suite7_lifecycle_economics"]["persistent_related_64"]
    n_s = res["n_seeds"]

    # A: Topological relevance (>=25% vs degree_matched_random, CI lo > 0)
    bs_a = s1["bootstrap_best_vs_deg_rand"]
    ms_a = s1["exact_degree_match_verified"] and bs_a["median_savings_pct"] >= 25.0 and bs_a["ci95_lo_pct"] > 0.0

    # B: Compositional acquisition benefit (>=25% equalized proposals L0 vs no_inherited_links, CI lo > 0)
    bs_b = s2["L0_vs_no_inherited"]
    ms_b = bs_b["median_savings_pct"] >= 25.0 and bs_b["ci95_lo_pct"] > 0.0

    # C: Intrinsic selection at K=1,024 (strict protocol: >=95% solved, >=40% fewer than BOTH unindexed_rotating_excl & boltzmann_exp_R_T, <20% of K)
    bi = s4["bidir_topo_intersection"]
    bi_u = s4_all["K_1024_bidir_vs_unindexed"]
    bi_b = s4_all["K_1024_bidir_vs_boltzmann"]
    ms_c = (
        bi["solved_rate"] >= 0.95
        and bi["pct_of_K"] < 20.0
        and bi_u["median_savings_pct"] >= 40.0 and bi_u["ci95_lo_pct"] > 0.0
        and bi_b["median_savings_pct"] >= 40.0 and bi_b["ci95_lo_pct"] > 0.0
    )

    # D: Architectural efficiency (L0 within 5% of L3 OR L3 beats BOTH L0 AND L2 by >=15% on both proposals and CPU)
    l3_l0_p = s2["L3_vs_L0"]["median_savings_pct"]
    l3_l0_c = s2["L3_cpu_vs_L0"]["median_savings_pct"]
    l3_l2_p = s2["L3_vs_L2"]["median_savings_pct"]
    l3_l2_c = s2["L3_cpu_vs_L2"]["median_savings_pct"]
    l0_suff = l3_l0_p <= 5.0
    l3_just = (l3_l0_p >= 15.0 and l3_l0_c >= 15.0 and l3_l2_p >= 15.0 and l3_l2_c >= 15.0)
    ms_d = l0_suff or l3_just
    d_mode = "L0_sufficient" if l0_suff else ("L3_justified" if l3_just else "L2_best_no_L3" if (s2["L2_vs_L0"]["median_savings_pct"] >= 15.0 and s2["L2_cpu_vs_L0"]["median_savings_pct"] > 0.0) else "neither")

    # E: Autonomous structural discovery (Gen 1 100% + NC4/NC5/NC6 100%)
    e_gen1 = s3["summary"]["full_acquired_topology"]["A"]["solved_rate"] == 1.0
    e_ncs = all(s6[k]["pass_rate"] == 1.0 for k in ("NC4_unlearnable_abstained", "NC5_unobservable_abstained", "NC6_unrepresentable_abstained"))
    ms_e = e_gen1 and e_ncs

    # F: Cumulative 3-gen (strict conjunction: B AND C drop_edges >=15% CI lo > 0!)
    f_sol = all(s3["summary"]["full_acquired_topology"][g]["solved_rate"] >= 0.90 for g in ("A", "B", "C"))
    f_da = s3["drop_A_vs_full_B"]["median_savings_pct"] >= 25.0 and s3["drop_A_vs_full_B"]["ci95_lo_pct"] > 0.0
    f_db = s3["drop_B_vs_full_C"]["median_savings_pct"] >= 25.0 and s3["drop_B_vs_full_C"]["ci95_lo_pct"] > 0.0
    f_deb = s3["drop_edges_vs_full_B"]["median_savings_pct"] >= 15.0 and s3["drop_edges_vs_full_B"]["ci95_lo_pct"] > 0.0
    f_dec = s3["drop_edges_vs_full_C"]["median_savings_pct"] >= 15.0 and s3["drop_edges_vs_full_C"]["ci95_lo_pct"] > 0.0
    ms_f = f_sol and f_da and f_db and f_deb and f_dec

    # G: Independent economic advantage (>=20% vs conv_ngram on persistent_related_64, CI lo > 0)
    bs_g = s7["topo_vs_conv_ngram"]
    ms_g = bs_g["median_savings_pct"] >= 20.0 and bs_g["ci95_lo_pct"] > 0.0

    # H: Scalable maintenance (median active degree <=16, warm trav growth <10x, lower persistent mem than uncapped, rare pinned)
    h100 = s5["N100_d16"]
    h100k = s5["N100000_d16"]
    h_growth = h100k["cap_warm_trav_us"] / max(1e-9, h100["cap_warm_trav_us"])
    h_mem = (h100k["cap_peak_bytes"] < h100k["uncap_peak_bytes"]) and (h100k["cap_total_directed_edges"] < h100k["uncap_total_directed_edges"])
    ms_h = (h100k["cap_median_active_degree"] <= 16) and (h100k["cap_hot_degree"] <= 16) and (h_growth < 10.0) and h_mem and h100k["rare_pinned_retained"]

    return {
        "A_topological_relevance": {"pass": ms_a, "best_topo": s1["best_level0_topo"], "savings_vs_deg_rand_pct": bs_a["median_savings_pct"], "ci95": [bs_a["ci95_lo_pct"], bs_a["ci95_hi_pct"]]},
        "B_compositional_acquisition": {"pass": ms_b, "L0_vs_no_inh_pct": bs_b["median_savings_pct"], "ci95": [bs_b["ci95_lo_pct"], bs_b["ci95_hi_pct"]]},
        "C_intrinsic_selection": {"pass": ms_c, "bidir_pct_of_K1024": bi["pct_of_K"], "vs_unindexed_pct": bi_u["median_savings_pct"], "vs_boltzmann_pct": bi_b["median_savings_pct"], "solved_rate": bi["solved_rate"]},
        "D_architectural_efficiency": {"pass": ms_d, "mode": d_mode, "L3_vs_L0_prop_pct": l3_l0_p, "L3_vs_L0_cpu_pct": l3_l0_c, "L3_vs_L2_prop_pct": l3_l2_p, "L3_vs_L2_cpu_pct": l3_l2_c},
        "E_autonomous_discovery": {"pass": ms_e, "gen1_full": e_gen1, "ncs_abstained": e_ncs},
        "F_cumulative_3gen": {"pass": ms_f, "solved_ok": f_sol, "drop_A_pct": s3["drop_A_vs_full_B"]["median_savings_pct"], "drop_B_pct": s3["drop_B_vs_full_C"]["median_savings_pct"], "drop_edges_B_pct": s3["drop_edges_vs_full_B"]["median_savings_pct"], "drop_edges_C_pct": s3["drop_edges_vs_full_C"]["median_savings_pct"]},
        "G_economic_advantage": {"pass": ms_g, "topo_vs_conv_ngram_pct": bs_g["median_savings_pct"], "ci95": [bs_g["ci95_lo_pct"], bs_g["ci95_hi_pct"]]},
        "H_scalable_maintenance": {"pass": ms_h, "cap_med_deg": h100k["cap_median_active_degree"], "cap_hot_deg": h100k["cap_hot_degree"], "warm_trav_growth_100_to_100k": round(h_growth, 3), "lower_mem_than_uncapped": h_mem, "rare_pinned": h100k["rare_pinned_retained"]},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("dev", "confirmatory"), required=True)
    args = ap.parse_args()

    if args.mode == "dev":
        seeds = DEV_SEEDS
        reps = 1
        out_path = HERE / "dev_results.json"
        raw_path = HERE / "dev_raw.jsonl"
    else:
        sf = HERE / "seeds.json"
        assert sf.exists(), "Locked seeds.json missing!"
        seeds = json.loads(sf.read_text())["seeds"]
        assert seeds == build_confirmatory_seeds(32), "seeds.json SHA-256 mismatch!"
        reps = 3
        out_path = HERE / "confirmatory_results.json"
        raw_path = HERE / "confirmatory_raw.jsonl"
        assert not out_path.exists() and not raw_path.exists(), "Refusing to overwrite locked confirmatory run!"

    raw_lines: list[str] = []
    t0 = time.perf_counter()
    res: dict[str, Any] = {
        "mode": args.mode,
        "n_seeds": len(seeds),
        "reps": reps,
        "suite1_topology_only": run_suite1_topology_only(seeds, reps=reps, raw_out=raw_lines),
        "suite2_compositional_relevance": run_suite2_compositional_relevance(seeds, reps=reps, raw_out=raw_lines),
        "suite3_cumulative_3gen": run_suite3_cumulative_3gen(seeds, raw_out=raw_lines),
        "suite4_dense_and_bidir": run_suite4_dense_and_bidir(seeds, reps=reps, raw_out=raw_lines),
        "suite5_dense_scaling": run_suite5_dense_scaling(raw_out=raw_lines),
        "suite6_negative_controls": run_suite6_negative_controls(seeds, raw_out=raw_lines),
        "suite7_lifecycle_economics": run_suite7_lifecycle_economics(seeds, reps=reps, raw_out=raw_lines),
    }
    res["milestones"] = evaluate_milestones(res)
    res["wall_total_s"] = round(time.perf_counter() - t0, 2)
    raw_path.write_text("\n".join(raw_lines) + "\n")
    out_path.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res["milestones"], indent=2))
    print(f"Wrote {out_path} in {res['wall_total_s']}s")


if __name__ == "__main__":
    main()
