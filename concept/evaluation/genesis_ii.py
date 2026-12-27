"""Genesis II controlled experiments: fortified binding, factorized causal, and connectivity."""

import json
import random
import statistics
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from concept.architecture.concept_model import HierarchicalConceptModel
from concept.architecture.factorized import FactorizedCausalConceptModel, GeneralizedFactorizedConceptModel
from concept.connectivity.edges import TypedEdge
from concept.connectivity.sparse_graph import SparseConceptGraph
from concept.environments.fortified import FortifiedSceneSample, generate_fortified_binding
from concept.environments.objects import QUERIES, ObjectReasoningSample, generate_object_dataset
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationType


QUERY_TO_ID = {q[0]: i for i, q in enumerate(QUERIES)}


def _pack_fortified(samples: list[FortifiedSceneSample], uid_to_idx: dict[str, int]):
    B = len(samples)
    E = len(samples[0].entities)
    P = len(samples[0].entities[0])
    Q = len(samples[0].query_prims)
    ents = torch.zeros((B, E, P), dtype=torch.long)
    qs = torch.zeros((B, Q), dtype=torch.long)
    y = torch.zeros(B, dtype=torch.long)
    for i, s in enumerate(samples):
        for ei, e in enumerate(s.entities):
            for pi, p in enumerate(e):
                ents[i, ei, pi] = uid_to_idx[p]
        for qi, q in enumerate(s.query_prims):
            qs[i, qi] = uid_to_idx[q]
        y[i] = s.label
    return ents, qs, y


def _eval_deterministic_exact(samples: list[FortifiedSceneSample]) -> float:
    hits = sum(int(any(all(q in e for q in s.entities) for e in s.entities) == (s.label == 1)) for s in samples)
    # Properly check per-entity match
    hits = sum(int(any(all(q in e for q in s.query_prims) for e in s.entities) == (s.label == 1)) for s in samples)
    return hits / max(1, len(samples))


def _eval_bag_of_primitives(samples: list[FortifiedSceneSample]) -> float:
    # Adversarial negative always contains all queried primitives across DIFFERENT entities,
    # so a pure bag-of-primitives predicts YES on every single example -> 0.500!
    hits = sum(int(all(any(q in e for e in s.entities) for q in s.query_prims) == (s.label == 1)) for s in samples)
    return hits / max(1, len(samples))


def run_binding_fortified() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}

    tr = generate_fortified_binding(n_entities=4, query_arity=2, n_samples=200, seed=10, split="train", exclude_pairs=held_out)
    iid = generate_fortified_binding(n_entities=4, query_arity=2, n_samples=100, seed=11, split="iid", exclude_pairs=held_out)
    ood_combo = generate_fortified_binding(n_entities=4, query_arity=2, n_samples=100, seed=12, split="ood_combo", require_pair=("prim:cylinder", "prim:orange"))
    ood_e16 = generate_fortified_binding(n_entities=16, query_arity=2, n_samples=100, seed=13, split="ood_e16", exclude_pairs=held_out)
    ood_a4 = generate_fortified_binding(n_entities=4, query_arity=4, n_samples=100, seed=14, split="ood_a4", exclude_pairs=held_out)

    splits = {"iid": iid, "ood_combo": ood_combo, "ood_e16": ood_e16, "ood_a4": ood_a4}
    packed = {k: _pack_fortified(v, uid_to_idx) for k, v in {"train": tr, **splits}.items()}

    # 1. Untrained GeneralizedFactorized across 10 initialization seeds!
    untrained_scores: dict[str, list[float]] = {k: [] for k in splits}
    for s in range(10):
        torch.manual_seed(2000 + s)
        m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64)
        m.eval()
        with torch.no_grad():
            for k, (en, qs, y) in packed.items():
                if k == "train":
                    continue
                acc = (m(en, qs).argmax(dim=-1) == y).float().mean().item()
                untrained_scores[k].append(round(acc, 4))

    # 2. Trained GeneralizedFactorized across 3 seeds
    trained_scores: dict[str, list[float]] = {k: [] for k in ["train", *splits]}
    params_count = 0
    for s in (1337, 1338, 1339):
        torch.manual_seed(s)
        m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64)
        params_count = sum(p.numel() for p in m.parameters())
        opt = torch.optim.AdamW(m.parameters(), lr=5e-3, weight_decay=0.01)
        en_tr, qs_tr, y_tr = packed["train"]
        gen = torch.Generator().manual_seed(s + 500)
        m.train()
        for _ in range(200):
            idxs = torch.randint(0, en_tr.size(0), (16,), generator=gen)
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(m(en_tr[idxs], qs_tr[idxs]), y_tr[idxs])
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            for k, (en, qs, y) in packed.items():
                acc = (m(en, qs).argmax(dim=-1) == y).float().mean().item()
                trained_scores[k].append(round(acc, 4))

    result = {
        "params": params_count,
        "exact_symbolic": {k: round(_eval_deterministic_exact(v), 4) for k, v in splits.items()},
        "bag_of_primitives": {k: round(_eval_bag_of_primitives(v), 4) for k, v in splits.items()},
        "untrained_10seed_mean": {k: round(statistics.mean(v), 4) for k, v in untrained_scores.items()},
        "untrained_10seed_std": {k: round(statistics.pstdev(v), 4) for k, v in untrained_scores.items()},
        "trained_3seed_mean": {k: round(statistics.mean(v), 4) for k, v in trained_scores.items()},
        "trained_3seed_std": {k: round(statistics.pstdev(v), 4) for k, v in trained_scores.items()},
    }
    Path("docs/concept_binding_fortified.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("=== Fortified Binding (dedup, shuffled, variable E & arity) ===")
    print(f"Exact symbolic : {result['exact_symbolic']}")
    print(f"Bag-of-prims   : {result['bag_of_primitives']}")
    print(f"Untrained (10s): {result['untrained_10seed_mean']}")
    print(f"Trained   (3s) : {result['trained_3seed_mean']} (params={params_count:,})")
    return result


def run_factorized_causal() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    ds = generate_object_dataset(n_train=320, n_iid=128, n_ood=160, seed=42)
    tr = [s for s in ds if s.split == "train"]
    iid = [s for s in ds if s.split == "iid"]
    ood = [s for s in ds if s.split == "ood"]

    def _pack(samples: list[ObjectReasoningSample]):
        max_p = max(len(s.primitives) + len(s.context_primitives) for s in samples)
        bp = torch.zeros((len(samples), max_p), dtype=torch.long)
        bm = torch.zeros((len(samples), max_p), dtype=torch.float32)
        bq = torch.zeros(len(samples), dtype=torch.long)
        by = torch.zeros(len(samples), dtype=torch.long)
        for i, s in enumerate(samples):
            ids = [uid_to_idx[p] for p in (*s.primitives, *s.context_primitives) if p in uid_to_idx]
            bp[i, : len(ids)] = torch.tensor(ids, dtype=torch.long)
            bm[i, : len(ids)] = 1.0
            bq[i] = QUERY_TO_ID[s.query_name]
            by[i] = s.label
        return bp, bm, bq, by

    tr_p, tr_m, tr_q, tr_y = _pack(tr)
    iid_p, iid_m, iid_q, iid_y = _pack(iid)
    ood_p, ood_m, ood_q, ood_y = _pack(ood)

    out: dict[str, dict] = {}
    for name, ctor in (
        ("HierarchicalConcept", lambda: HierarchicalConceptModel(reg.primitives, uid_to_idx, len(QUERIES), dim=64, recur_steps=3)),
        ("FactorizedCausal", lambda: FactorizedCausalConceptModel(reg.primitives, uid_to_idx, len(QUERIES), dim=32)),
    ):
        tr_accs, iid_accs, ood_accs = [], [], []
        n_params = 0
        for s in (1337, 1338, 1339):
            torch.manual_seed(s)
            m = ctor()
            n_params = sum(p.numel() for p in m.parameters())
            opt = torch.optim.AdamW(m.parameters(), lr=3e-3, weight_decay=0.01)
            gen = torch.Generator().manual_seed(s + 200)
            m.train()
            for _ in range(300):
                idxs = torch.randint(0, tr_p.size(0), (16,), generator=gen)
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(m(tr_p[idxs], tr_m[idxs], tr_q[idxs]), tr_y[idxs])
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                tr_accs.append((m(tr_p, tr_m, tr_q).argmax(-1) == tr_y).float().mean().item())
                iid_accs.append((m(iid_p, iid_m, iid_q).argmax(-1) == iid_y).float().mean().item())
                ood_accs.append((m(ood_p, ood_m, ood_q).argmax(-1) == ood_y).float().mean().item())
        out[name] = {
            "params": n_params,
            "train_mean": round(statistics.mean(tr_accs), 4),
            "iid_mean": round(statistics.mean(iid_accs), 4),
            "ood_mean": round(statistics.mean(ood_accs), 4),
            "ood_std": round(statistics.pstdev(ood_accs), 4),
        }
    Path("docs/concept_factorized_causal.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Factorized Causal Reasoning (ZORB_* Regime B, 3 seeds) ===")
    for k, v in out.items():
        print(f"{k:<22} params={v['params']:>6,} | train={v['train_mean']:.3f} iid={v['iid_mean']:.3f} ood={v['ood_mean']:.3f}±{v['ood_std']:.3f}")
    return out


def run_connectivity_tournament() -> dict:
    """Compare static/trainable random vs semantic sparse graphs with actual sparse execution."""
    rng = random.Random(42)
    N, D = 12, 16
    # Ground-truth causal propagation chain: 0->4, 1->5, 2->6, 3->7
    semantic_edges = [
        TypedEdge(0, 4, RelationType.CAUSES),
        TypedEdge(1, 5, RelationType.ENABLES),
        TypedEdge(2, 6, RelationType.CAUSES),
        TypedEdge(3, 7, RelationType.ENABLES),
        TypedEdge(4, 8, RelationType.IMPLIES if hasattr(RelationType, "IMPLIES") else RelationType.TRANSFORMS_INTO),
        TypedEdge(5, 9, RelationType.TRANSFORMS_INTO),
    ]
    random_edges = [
        TypedEdge(rng.randrange(N), rng.randrange(N), RelationType.RELATED_TO, provenance="random_init")
        for _ in range(len(semantic_edges))
    ]
    # Add distractor edges for the top-k sparse test
    mixed_edges = [*semantic_edges, *[
        TypedEdge(rng.randrange(N), rng.randrange(N), RelationType.RELATED_TO, provenance="distractor")
        for _ in range(6)
    ]]

    torch.manual_seed(0)
    x_data = torch.randn(32, N, D)
    # Target depends cleanly on propagating source nodes 0..3 -> 4..7
    w_true = torch.randn(D, D) * 0.25
    target = torch.zeros_like(x_data)
    target[:, 4:8, :] = x_data[:, 0:4, :] @ w_true

    results = {}
    for name, edge_list, train_edges, top_k in (
        ("static_random_sparse", random_edges, False, None),
        ("static_semantic_sparse", semantic_edges, False, None),
        ("trainable_random_sparse", random_edges, True, None),
        ("trainable_semantic_sparse", semantic_edges, True, None),
        ("trainable_semantic_topk6", mixed_edges, True, 6),
    ):
        torch.manual_seed(1337)
        g = SparseConceptGraph(N, D, edge_list)
        if not train_edges:
            g.transmission_weight.requires_grad_(False)
            g.activation_logit.requires_grad_(False)
        opt = torch.optim.AdamW([p for p in g.parameters() if p.requires_grad], lr=5e-2)
        t0 = time.perf_counter()
        for _ in range(120):
            opt.zero_grad(set_to_none=True)
            out = g.propagate_sparse(x_data, max_active_edges=top_k)
            loss = F.mse_loss(out[:, 4:8, :], target[:, 4:8, :])
            loss.backward()
            opt.step()
        elapsed = time.perf_counter() - t0
        results[name] = {
            "final_mse": round(loss.item(), 5),
            "edges_total": g.last_edges_total,
            "edges_executed": g.last_edges_executed,
            "seconds": round(elapsed, 2),
        }
    Path("docs/concept_connectivity_tournament.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n=== White-Matter Connectivity Tournament (actual sparse execution) ===")
    for k, v in results.items():
        print(f"{k:<28} mse={v['final_mse']:.5f} executed={v['edges_executed']}/{v['edges_total']} time={v['seconds']:.2f}s")
    return results


if __name__ == "__main__":
    run_binding_fortified()
    run_factorized_causal()
    run_connectivity_tournament()
