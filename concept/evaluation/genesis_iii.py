"""Genesis III controlled experiments (P0-P4): binding v3, learnable rules, contextual routing, sparse bench, unified model."""

import json
import random
import statistics
import time
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from concept.architecture.concept_model import HierarchicalConceptModel
from concept.architecture.factorized import (
    VALID_AGGREGATORS,
    FactorizedCausalConceptModel,
    GeneralizedFactorizedConceptModel,
)
from concept.architecture.rule_slots import DifferentiableRuleSlots, rule_recovery_metrics
from concept.architecture.unified import UnifiedQuarkConceptModel
from concept.connectivity.contextual_graph import ContextualSparseGraph, degree_matched_random_edges
from concept.connectivity.edges import TypedEdge
from concept.environments.causal_world import (
    build_procedural_causal_world,
    check_rule_identifiability,
    generate_causal_world_dataset,
)
from concept.environments.fortified import (
    EXTENDED_ROLES,
    FortifiedSceneSample,
    _scene_signature,
    compute_dataset_stats,
    exact_binding_oracle,
    generate_fortified_binding,
)
from concept.environments.multihop import generate_multihop_dataset
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationType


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


def _bow_features(ents: torch.Tensor, qs: torch.Tensor, vocab_size: int) -> torch.Tensor:
    B = ents.size(0)
    ef = torch.zeros((B, vocab_size), dtype=torch.float32)
    qf = torch.zeros((B, vocab_size), dtype=torch.float32)
    ef.scatter_add_(1, ents.view(B, -1), torch.ones((B, ents.numel() // B)))
    qf.scatter_add_(1, qs, torch.ones_like(qs, dtype=torch.float32))
    ef = ef.clamp(0.0, 1.0)
    qf = qf.clamp(0.0, 1.0)
    return torch.cat((ef, qf, ef * qf), dim=-1)


class _DeepSetsBinding(nn.Module):
    def __init__(self, vocab_size: int, dim: int = 32):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, dim)
        self.phi = nn.Sequential(nn.Linear(2 * dim, dim), nn.ReLU(), nn.Linear(dim, dim))
        self.head = nn.Linear(dim, 2)

    def forward(self, ents: torch.Tensor, qs: torch.Tensor) -> torch.Tensor:
        e_vec = self.emb(ents).mean(dim=2)                  # (B, E, D)
        q_vec = self.emb(qs).mean(dim=1, keepdim=True).expand_as(e_vec)
        slot = self.phi(torch.cat((e_vec, q_vec), dim=-1))  # (B, E, D)
        pooled = slot.max(dim=1).values                     # (B, D)
        return self.head(pooled)


class _StructuredTransformerBinding(nn.Module):
    """Compact structured-input transformer with direct binary classification head."""

    def __init__(self, vocab_size: int, dim: int = 32, n_head: int = 4):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, dim)
        self.type_emb = nn.Embedding(2, dim)
        layer = nn.TransformerEncoderLayer(
            d_model=dim, nhead=n_head, dim_feedforward=2 * dim, batch_first=True, activation="gelu"
        )
        self.enc = nn.TransformerEncoder(layer, num_layers=2)
        self.head = nn.Linear(dim, 2)

    def forward(self, ents: torch.Tensor, qs: torch.Tensor) -> torch.Tensor:
        B, E, P = ents.shape
        e_tok = self.emb(ents.view(B, E * P)) + self.type_emb.weight[0]
        q_tok = self.emb(qs) + self.type_emb.weight[1]
        seq = torch.cat((q_tok, e_tok), dim=1)
        h = self.enc(seq)
        return self.head(h.mean(dim=1))


def run_binding_v3() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    V = len(uid_to_idx)
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}

    seen_sigs: set[tuple] = set()
    tr, tr_stats = generate_fortified_binding(
        n_entities=4, query_arity=2, n_samples=240, seed=101, split="train",
        exclude_pairs=held_out, existing_sigs=seen_sigs, return_stats=True,
    )
    train_sigs = {_scene_signature(s.entities, s.query_prims) for s in tr}

    splits_raw: dict[str, list[FortifiedSceneSample]] = {}
    dataset_stats: dict[str, dict] = {"train": tr_stats}
    for name, n_ent, arity, seed, req, exc, roles in (
        ("iid", 4, 2, 102, None, held_out, None),
        ("ood_combo", 4, 2, 103, ("prim:cylinder", "prim:orange"), None, None),
        ("ood_e2", 2, 2, 104, None, held_out, None),
        ("ood_e8", 8, 2, 105, None, held_out, None),
        ("ood_e16", 16, 2, 106, None, held_out, None),
        ("ood_e32", 32, 2, 107, None, held_out, None),
        ("ood_e64", 64, 2, 108, None, held_out, None),
        ("ood_e128", 128, 2, 109, None, held_out, None),
        ("ood_a1", 4, 1, 110, None, held_out, None),
        ("ood_a3", 4, 3, 111, None, held_out, None),
        ("ood_a4", 4, 4, 112, None, held_out, None),
        ("ood_a6", 4, 6, 113, None, None, EXTENDED_ROLES),
        ("ood_a8", 4, 8, 114, None, None, EXTENDED_ROLES),
    ):
        kw = {"roles": roles} if roles is not None else {}
        ds, st = generate_fortified_binding(
            n_entities=n_ent, query_arity=arity, n_samples=100, seed=seed, split=name,
            exclude_pairs=exc, require_pair=req, existing_sigs=seen_sigs, return_stats=True, **kw,
        )
        # Recompute overlap against train_sigs explicitly
        st["train_eval_overlap"] = compute_dataset_stats(ds, train_sigs=train_sigs)["train_eval_overlap"]
        splits_raw[name] = ds
        dataset_stats[name] = st

    packed = {k: _pack_fortified(v, uid_to_idx) for k, v in {"train": tr, **splits_raw}.items()}
    eval_keys = ["iid", "ood_combo", "ood_e2", "ood_e8", "ood_e16", "ood_e32", "ood_e64", "ood_e128", "ood_a1", "ood_a3", "ood_a4"]
    ext_keys = ["ood_a6", "ood_a8"]

    # Deterministic symbolic & bag-of-primitives controls
    exact_scores = {
        k: round(sum(exact_binding_oracle(s.entities, s.query_prims) == s.label for s in splits_raw[k]) / max(1, len(splits_raw[k])), 4)
        for k in (*eval_keys, *ext_keys)
    }
    bow_scores = {
        k: round(sum(int(all(any(q in e for e in s.entities) for q in s.query_prims)) == s.label for s in splits_raw[k]) / max(1, len(splits_raw[k])), 4)
        for k in (*eval_keys, *ext_keys)
    }

    def _train_eval_baseline(name: str, ctor, forward_fn, steps: int = 200, keys=eval_keys):
        torch.manual_seed(1337)
        m = ctor()
        n_params = sum(p.numel() for p in m.parameters())
        opt = torch.optim.AdamW(m.parameters(), lr=5e-3, weight_decay=0.01)
        en_tr, qs_tr, y_tr = packed["train"]
        gen = torch.Generator().manual_seed(1837)
        m.train()
        for _ in range(steps):
            idx = torch.randint(0, en_tr.size(0), (16,), generator=gen)
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(forward_fn(m, en_tr[idx], qs_tr[idx]), y_tr[idx])
            loss.backward()
            opt.step()
        m.eval()
        scores = {}
        with torch.no_grad():
            for k in keys:
                en, qs, y = packed[k]
                scores[k] = round((forward_fn(m, en, qs).argmax(-1) == y).float().mean().item(), 4)
        return {"params": n_params, "scores": scores}

    baselines = {
        "linear_bow": _train_eval_baseline(
            "linear_bow", lambda: nn.Linear(3 * V, 2), lambda m, e, q: m(_bow_features(e, q, V))
        ),
        "mlp_bow": _train_eval_baseline(
            "mlp_bow",
            lambda: nn.Sequential(nn.Linear(3 * V, 32), nn.ReLU(), nn.Linear(32, 2)),
            lambda m, e, q: m(_bow_features(e, q, V)),
        ),
        "deepsets": _train_eval_baseline(
            "deepsets", lambda: _DeepSetsBinding(V, 32), lambda m, e, q: m(e, q)
        ),
        "structured_transformer": _train_eval_baseline(
            "structured_transformer",
            lambda: _StructuredTransformerBinding(V, 32, 4),
            lambda m, e, q: m(e, q),
            steps=250,
            keys=["iid", "ood_combo", "ood_e2", "ood_e8", "ood_e16", "ood_a1", "ood_a3", "ood_a4"],
        ),
    }

    # Untrained GeneralizedFactorized (10 seeds)
    untrained_scores = {k: [] for k in eval_keys}
    for s in range(10):
        torch.manual_seed(3000 + s)
        m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64, aggregator="product")
        m.eval()
        with torch.no_grad():
            for k in eval_keys:
                en, qs, y = packed[k]
                untrained_scores[k].append((m(en, qs).argmax(-1) == y).float().mean().item())

    # Trained GeneralizedFactorized across soft-conjunction aggregators (3 seeds each)
    agg_results = {}
    for agg in VALID_AGGREGATORS:
        seed_scores: dict[str, list[float]] = {k: [] for k in (*eval_keys, *ext_keys)}
        n_params = 0
        for s in (1337, 1338, 1339):
            torch.manual_seed(s)
            m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64, aggregator=agg)
            n_params = sum(p.numel() for p in m.parameters())
            opt = torch.optim.AdamW(m.parameters(), lr=5e-3, weight_decay=0.01)
            en_tr, qs_tr, y_tr = packed["train"]
            gen = torch.Generator().manual_seed(s + 500)
            m.train()
            for _ in range(200):
                idx = torch.randint(0, en_tr.size(0), (16,), generator=gen)
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(m(en_tr[idx], qs_tr[idx]), y_tr[idx])
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                for k in (*eval_keys, *ext_keys):
                    en, qs, y = packed[k]
                    seed_scores[k].append((m(en, qs).argmax(-1) == y).float().mean().item())
        agg_results[agg] = {
            "params": n_params,
            "mean": {k: round(statistics.mean(v), 4) for k, v in seed_scores.items()},
            "std": {k: round(statistics.pstdev(v), 4) for k, v in seed_scores.items()},
        }

    result = {
        "dataset_stats": dataset_stats,
        "exact_symbolic": exact_scores,
        "bag_of_primitives": bow_scores,
        "baselines": baselines,
        "untrained_factorized_10seed_mean": {k: round(statistics.mean(v), 4) for k, v in untrained_scores.items()},
        "aggregators_3seed": agg_results,
    }
    Path("docs/concept_binding_v3.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("=== P0: Binding V3 (Constructive 50/50 Balance, E=2..128, Q=1..8) ===")
    print(f"ood_e16 stats  : {dataset_stats['ood_e16']}")
    print(f"ood_e128 stats : {dataset_stats['ood_e128']}")
    print(f"Exact symbolic : iid={exact_scores['iid']} e128={exact_scores['ood_e128']} a8={exact_scores['ood_a8']}")
    print(f"Bag-of-prims   : iid={bow_scores['iid']} e128={bow_scores['ood_e128']} a1={bow_scores['ood_a1']} a4={bow_scores['ood_a4']}")
    for bn, bv in baselines.items():
        print(f"{bn:<22} params={bv['params']:>6,} iid={bv['scores']['iid']:.3f} ood_combo={bv['scores']['ood_combo']:.3f} e16={bv['scores']['ood_e16']:.3f} a4={bv['scores']['ood_a4']:.3f}")
    for agg, av in agg_results.items():
        m = av["mean"]
        print(f"factorized:{agg:<11} params={av['params']:>6,} iid={m['iid']:.3f} combo={m['ood_combo']:.3f} e128={m['ood_e128']:.3f} a4={m['ood_a4']:.3f} a8={m['ood_a8']:.3f}")
    return result


def run_rule_tournament() -> tuple[dict, dict]:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    idx_to_uid = [p.uid for p in prims]
    V = len(uid_to_idx)

    model_specs = (
        ("HierarchicalConcept", lambda nq: HierarchicalConceptModel(reg.primitives, uid_to_idx, nq, dim=48, recur_steps=2), 0.0, 3e-3),
        ("FactorizedCausal", lambda nq: FactorizedCausalConceptModel(reg.primitives, uid_to_idx, nq, dim=32), 0.0, 3e-3),
        ("RuleSlots_monotonic", lambda nq: DifferentiableRuleSlots(V, nq, num_clauses=1, mode="monotonic"), 0.002, 5e-2),
        ("RuleSlots_signed", lambda nq: DifferentiableRuleSlots(V, nq, num_clauses=1, mode="signed"), 0.002, 5e-2),
        ("RuleSlots_dnf2", lambda nq: DifferentiableRuleSlots(V, nq, num_clauses=2, mode="dnf"), 0.002, 5e-2),
        ("RuleSlots_ctx2", lambda nq: DifferentiableRuleSlots(V, nq, num_clauses=2, mode="context_conditioned"), 0.002, 3e-2),
    )

    agg: dict[str, dict] = {}
    recovery_out: dict[str, dict] = {}
    identifiability_out: dict[str, dict] = {}

    for world_id in (0, 1, 2):
        world = build_procedural_causal_world(world_id)
        identifiability_out[f"world_{world_id}"] = check_rule_identifiability(world)
        gold_rules = {qid: list(r.clauses) for qid, r in enumerate(world.rules)}
        ds = generate_causal_world_dataset(world, n_train=400, n_iid=160, n_ood=160, seed=500 + world_id)

        def _pack(split_name: str):
            sub = [s for s in ds if s.split == split_name]
            max_p = max(len(s.primitives) for s in sub)
            bp = torch.zeros((len(sub), max_p), dtype=torch.long)
            bm = torch.zeros((len(sub), max_p), dtype=torch.float32)
            bq = torch.zeros(len(sub), dtype=torch.long)
            by = torch.zeros(len(sub), dtype=torch.long)
            for i, s in enumerate(sub):
                ids = [uid_to_idx[p] for p in s.primitives]
                bp[i, : len(ids)] = torch.tensor(ids, dtype=torch.long)
                bm[i, : len(ids)] = 1.0
                bq[i] = s.query_id
                by[i] = s.label
            return bp, bm, bq, by

        tr_p, tr_m, tr_q, tr_y = _pack("train")
        iid_p, iid_m, iid_q, iid_y = _pack("iid")
        ood_p, ood_m, ood_q, ood_y = _pack("ood")

        for name, ctor, l1_w, lr in model_specs:
            entry = agg.setdefault(name, {"params": 0, "train": [], "iid": [], "ood": []})
            rec_entry = recovery_out.setdefault(name, {"f1": [], "exact_rule_rate": [], "avg_active_literals": []}) if name.startswith("RuleSlots") else None
            for seed in (1337, 1338, 1339):
                torch.manual_seed(seed + world_id * 100)
                m = ctor(len(world.rules))
                entry["params"] = sum(p.numel() for p in m.parameters())
                opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
                gen = torch.Generator().manual_seed(seed + world_id * 10)
                m.train()
                for _ in range(300):
                    idx = torch.randint(0, tr_p.size(0), (32,), generator=gen)
                    opt.zero_grad(set_to_none=True)
                    loss = F.cross_entropy(m(tr_p[idx], tr_m[idx], tr_q[idx]), tr_y[idx])
                    if l1_w > 0 and hasattr(m, "sparsity_loss"):
                        loss = loss + l1_w * m.sparsity_loss()
                    loss.backward()
                    opt.step()
                m.eval()
                with torch.no_grad():
                    entry["train"].append((m(tr_p, tr_m, tr_q).argmax(-1) == tr_y).float().mean().item())
                    entry["iid"].append((m(iid_p, iid_m, iid_q).argmax(-1) == iid_y).float().mean().item())
                    entry["ood"].append((m(ood_p, ood_m, ood_q).argmax(-1) == ood_y).float().mean().item())
                    if rec_entry is not None and hasattr(m, "extract_rules"):
                        ext = m.extract_rules(idx_to_uid, threshold=0.5)
                        rm = rule_recovery_metrics(ext, gold_rules)
                        rec_entry["f1"].append(rm["f1"])
                        rec_entry["exact_rule_rate"].append(rm["exact_rule_rate"])
                        rec_entry["avg_active_literals"].append(rm["avg_active_literals"])

    summary = {
        "identifiability": identifiability_out,
        "models_3world_3seed": {
            k: {
                "params": v["params"],
                "train_mean": round(statistics.mean(v["train"]), 4),
                "iid_mean": round(statistics.mean(v["iid"]), 4),
                "ood_mean": round(statistics.mean(v["ood"]), 4),
                "ood_std": round(statistics.pstdev(v["ood"]), 4),
            }
            for k, v in agg.items()
        },
    }
    rec_summary = {
        k: {
            "f1_mean": round(statistics.mean(v["f1"]), 4),
            "exact_rule_rate_mean": round(statistics.mean(v["exact_rule_rate"]), 4),
            "avg_active_literals_mean": round(statistics.mean(v["avg_active_literals"]), 2),
        }
        for k, v in recovery_out.items()
    }
    Path("docs/concept_rule_tournament.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    Path("docs/concept_rule_recovery.json").write_text(json.dumps(rec_summary, indent=2), encoding="utf-8")
    print("\n=== P1: Causal Rule Tournament (3 worlds x 3 seeds = 9 runs/model) ===")
    for k, v in summary["models_3world_3seed"].items():
        extra = ""
        if k in rec_summary:
            r = rec_summary[k]
            extra = f" | rule_f1={r['f1_mean']:.3f} exact={r['exact_rule_rate_mean']:.3f} lits={r['avg_active_literals_mean']:.1f}"
        print(f"{k:<22} params={v['params']:>6,} | tr={v['train_mean']:.3f} iid={v['iid_mean']:.3f} ood={v['ood_mean']:.3f}±{v['ood_std']:.3f}{extra}")
    return summary, rec_summary


def run_contextual_connectivity() -> dict:
    """Fix Genesis II residual-vs-delta mismatch & test query-dependent routing on held-out states."""
    N, D = 12, 16
    # Two disjoint causal pathways: task A uses 0->4, 1->5; task B uses 2->6, 3->7
    pathway_a = [TypedEdge(0, 4, RelationType.CAUSES), TypedEdge(1, 5, RelationType.ENABLES)]
    pathway_b = [TypedEdge(2, 6, RelationType.CAUSES), TypedEdge(3, 7, RelationType.ENABLES)]
    distractors = [
        TypedEdge(8, 4, RelationType.RELATED_TO),
        TypedEdge(9, 5, RelationType.RELATED_TO),
        TypedEdge(10, 6, RelationType.RELATED_TO),
        TypedEdge(11, 7, RelationType.RELATED_TO),
        TypedEdge(8, 10, RelationType.RELATED_TO),
        TypedEdge(9, 11, RelationType.RELATED_TO),
    ]
    all_semantic = [*pathway_a, *pathway_b, *distractors]
    deg_random = degree_matched_random_edges(all_semantic, N, seed=99)

    torch.manual_seed(0)
    w_true = torch.randn(D, D) * 0.35
    x_tr = torch.randn(64, N, D)
    x_te = torch.randn(32, N, D)
    # Task 0 targets 4..5, Task 1 targets 6..7 (RESIDUAL target = x + delta!)
    q_tr = torch.randint(0, 2, (64,))
    q_te = torch.randint(0, 2, (32,))

    def _make_target(x: torch.Tensor, q: torch.Tensor) -> torch.Tensor:
        y = x.clone()
        for i in range(x.size(0)):
            if q[i].item() == 0:
                y[i, 4:6, :] = x[i, 4:6, :] + x[i, 0:2, :] @ w_true
            else:
                y[i, 6:8, :] = x[i, 6:8, :] + x[i, 2:4, :] @ w_true
        return y

    y_tr = _make_target(x_tr, q_tr)
    y_te = _make_target(x_te, q_te)

    results = {}
    for name, edges, mode, top_k in (
        ("static_degree_random", deg_random, "static", None),
        ("trainable_degree_random", deg_random, "trainable", None),
        ("trainable_semantic_all", all_semantic, "trainable", None),
        ("contextual_semantic_topk4", all_semantic, "contextual", 4),
    ):
        torch.manual_seed(1337)
        g = ContextualSparseGraph(N, D, edges, context_dim=2)
        if mode == "static":
            g.transmission_weight.requires_grad_(False)
            g.activation_logit.requires_grad_(False)
        opt = torch.optim.AdamW([p for p in g.parameters() if p.requires_grad], lr=5e-2)
        for _ in range(150):
            opt.zero_grad(set_to_none=True)
            if mode == "contextual":
                q_oh = F.one_hot(q_tr, 2).float()
                out, _ = g.propagate_contextual(x_tr, q_oh, top_k=top_k, straight_through=True)
            else:
                out = g.propagate_vectorized(x_tr, max_active_edges=top_k)
            loss = F.mse_loss(out[:, 4:8, :], y_tr[:, 4:8, :])
            loss.backward()
            opt.step()
        g.eval()
        with torch.no_grad():
            if mode == "contextual":
                q_oh_te = F.one_hot(q_te, 2).float()
                out_te, _ = g.propagate_contextual(x_te, q_oh_te, top_k=top_k, straight_through=True)
            else:
                out_te = g.propagate_vectorized(x_te, max_active_edges=top_k)
            test_mse = F.mse_loss(out_te[:, 4:8, :], y_te[:, 4:8, :]).item()
        results[name] = {
            "train_mse": round(loss.item(), 5),
            "held_out_mse": round(test_mse, 5),
            "edges_executed": g.last_edges_executed,
            "edges_total": g.last_edges_total,
        }
    Path("docs/concept_contextual_connectivity.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n=== P2: Contextual White-Matter Connectivity (held-out node states, fixed delta target) ===")
    for k, v in results.items():
        print(f"{k:<28} train_mse={v['train_mse']:.5f} test_mse={v['held_out_mse']:.5f} exec={v['edges_executed']}/{v['edges_total']}")
    return results


def run_sparse_benchmarks() -> dict:
    rng = random.Random(7)
    N, D, B = 64, 32, 8
    out = {}
    for n_edges in (32, 128, 512, 2048):
        edges = [
            TypedEdge(rng.randrange(N), rng.randrange(N), rng.choice(list(RelationType)))
            for _ in range(n_edges)
        ]
        torch.manual_seed(0)
        g = ContextualSparseGraph(N, D, edges)
        x = torch.randn(B, N, D)

        t0 = time.perf_counter()
        y_loop = g.propagate_loop_oracle(x)
        t_loop = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        y_vec = g.propagate_vectorized(x)
        t_vec = (time.perf_counter() - t1) * 1000.0

        max_diff = (y_loop - y_vec).abs().max().item()
        out[f"E{n_edges}"] = {
            "loop_ms": round(t_loop, 3),
            "vectorized_ms": round(t_vec, 3),
            "speedup": round(t_loop / max(1e-6, t_vec), 2),
            "max_abs_diff": round(max_diff, 7),
        }
    Path("docs/concept_sparse_benchmarks.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== P3: Vectorized vs Loop Oracle Sparse Propagation (CPU) ===")
    for k, v in out.items():
        print(f"{k:<6} loop={v['loop_ms']:>7.3f}ms vec={v['vectorized_ms']:>6.3f}ms speedup={v['speedup']:>5.2f}x max_diff={v['max_abs_diff']:.2e}")
    return out


def run_unified_tournament() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    world = build_procedural_causal_world(0)
    ds = generate_causal_world_dataset(world, n_train=256, n_iid=96, n_ood=96, seed=77)
    edges = [TypedEdge(i, i + 4, RelationType.CAUSES) for i in range(4)]

    torch.manual_seed(1337)
    model = UnifiedQuarkConceptModel(
        tree=reg.primitives,
        uid_to_idx=uid_to_idx,
        num_queries=len(world.rules),
        edges=edges,
        num_nodes=8,
        dim=32,
        rule_mode="dnf",
        num_clauses=2,
        binding_aggregator="product",
        max_hops=4,
    )
    breakdown = model.parameter_breakdown()

    # Train binding + rules inside the unified model jointly (no Core transformer!)
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}
    b_tr = generate_fortified_binding(4, 2, 160, seed=201, split="train", exclude_pairs=held_out)
    b_ood = generate_fortified_binding(16, 2, 80, seed=202, split="ood_e16", exclude_pairs=held_out)
    b_a4 = generate_fortified_binding(4, 4, 80, seed=203, split="ood_a4", exclude_pairs=held_out)
    ben_tr, bqs_tr, by_tr = _pack_fortified(b_tr, uid_to_idx)
    ben_ood, bqs_ood, by_ood = _pack_fortified(b_ood, uid_to_idx)
    ben_a4, bqs_a4, by_a4 = _pack_fortified(b_a4, uid_to_idx)

    def _pack_r(sp):
        sub = [s for s in ds if s.split == sp]
        mp = max(len(s.primitives) for s in sub)
        bp = torch.zeros((len(sub), mp), dtype=torch.long)
        bm = torch.zeros((len(sub), mp), dtype=torch.float32)
        bq = torch.zeros(len(sub), dtype=torch.long)
        by = torch.zeros(len(sub), dtype=torch.long)
        for i, s in enumerate(sub):
            ids = [uid_to_idx[p] for p in s.primitives]
            bp[i, : len(ids)] = torch.tensor(ids, dtype=torch.long)
            bm[i, : len(ids)] = 1.0
            bq[i] = s.query_id
            by[i] = s.label
        return bp, bm, bq, by

    rp_tr, rm_tr, rq_tr, ry_tr = _pack_r("train")
    rp_ood, rm_ood, rq_ood, ry_ood = _pack_r("ood")

    opt = torch.optim.AdamW(model.parameters(), lr=3e-2, weight_decay=0.01)
    gen = torch.Generator().manual_seed(999)
    model.train()
    for _ in range(250):
        bi = torch.randint(0, ben_tr.size(0), (16,), generator=gen)
        ri = torch.randint(0, rp_tr.size(0), (32,), generator=gen)
        opt.zero_grad(set_to_none=True)
        loss_b = F.cross_entropy(model.forward_binding(ben_tr[bi], bqs_tr[bi]), by_tr[bi])
        loss_r = F.cross_entropy(model.forward_rules(rp_tr[ri], rm_tr[ri], rq_tr[ri]), ry_tr[ri])
        loss = loss_b + loss_r + 0.002 * model.rules.sparsity_loss()
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        bind_e16 = (model.forward_binding(ben_ood, bqs_ood).argmax(-1) == by_ood).float().mean().item()
        bind_a4 = (model.forward_binding(ben_a4, bqs_a4).argmax(-1) == by_a4).float().mean().item()
        rule_ood = (model.forward_rules(rp_ood, rm_ood, rq_ood).argmax(-1) == ry_ood).float().mean().item()
        _, _, hops_used = model.forward_propagate(torch.randn(4, 8, 32), torch.zeros(4, dtype=torch.long), adaptive_halt=True)

    # Also verify multihop generator stats (TRUE/FALSE/UNPROVABLE distinctness)
    mh_iid = generate_multihop_dataset(n_samples=60, min_depth=1, max_depth=3, seed=1, split="iid")
    mh_ood = generate_multihop_dataset(n_samples=60, min_depth=4, max_depth=8, seed=2, split="ood")

    result = {
        "parameter_breakdown": breakdown,
        "binding_ood_e16": round(bind_e16, 4),
        "binding_ood_a4": round(bind_a4, 4),
        "rules_ood_acc": round(rule_ood, 4),
        "adaptive_halt_hops_used": hops_used,
        "multihop_iid_samples": len(mh_iid),
        "multihop_ood_samples": len(mh_ood),
    }
    Path("docs/concept_unified_tournament.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("\n=== P4: Unified Quark Concept Model (Zero Core Transformer Dependency) ===")
    print(f"Params         : {breakdown}")
    print(f"Binding ood_e16: {result['binding_ood_e16']:.3f} | ood_a4: {result['binding_ood_a4']:.3f}")
    print(f"Rules ood_acc  : {result['rules_ood_acc']:.3f} | adaptive_halt_hops={hops_used}")
    return result


if __name__ == "__main__":
    run_binding_v3()
    run_rule_tournament()
    run_contextual_connectivity()
    run_sparse_benchmarks()
    run_unified_tournament()
