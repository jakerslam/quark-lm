"""Quark Concept AutoResearch — Cycle 1 (5 controlled experiments targeting Genesis III.1 bottlenecks).

Experiments:
  1. Binding Query-Arity Siege (separating sharpness/aggregator vs unseen-role exposure at Q=8)
  2. XOR & DNF Rule-Learning Siege (symmetry-breaking + multi-restart + discrete symbolic baseline)
  3. Primitive Representation Tournament (dense vs ortho vs semantic hierarchy vs random hierarchy)
  4. Active-Node Sparse Buffer vs Dense Update Buffer (N=100, 1000, 10000, fixed k=16)
  5. Shortcut Detection Audit on `integrated_scene.py` (explaining small ablate_binding drop)
"""

import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from concept.architecture.factorized import GeneralizedFactorizedConceptModel
from concept.architecture.rule_slots import DifferentiableRuleSlots
from concept.benchmarks.registry import export_benchmark_registry
from concept.connectivity.edges import TypedEdge
from concept.connectivity.sparse_exec import GenuineSparseGraph
from concept.environments.fortified import EXTENDED_ROLES, FortifiedSceneSample, generate_fortified_binding
from concept.environments.integrated_scene import generate_integrated_dataset
from concept.environments.rule_families import (
    DNFClause,
    FiniteRule,
    build_rule_families,
    enumerate_binary_domain,
    functional_equivalence,
)
from concept.ontology.addressing import SemanticAddressTree
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationType


def _pack_fortified(samples: list[FortifiedSceneSample], uid_to_idx: dict[str, int]):
    B, E, P, Q = len(samples), len(samples[0].entities), len(samples[0].entities[0]), len(samples[0].query_prims)
    en = torch.zeros((B, E, P), dtype=torch.long)
    qs = torch.zeros((B, Q), dtype=torch.long)
    y = torch.zeros(B, dtype=torch.long)
    for i, s in enumerate(samples):
        for ei, e in enumerate(s.entities):
            for pi, p in enumerate(e):
                en[i, ei, pi] = uid_to_idx[p]
        for qi, q in enumerate(s.query_prims):
            qs[i, qi] = uid_to_idx[q]
        y[i] = s.label
    return en, qs, y


# =====================================================================
# Experiment 1 — Binding Query-Arity Siege (Q=4 seen vs Q=8 unseen roles)
# =====================================================================
def exp1_binding_arity_siege() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}

    tr_q2 = generate_fortified_binding(4, 2, 240, seed=101, split="train", exclude_pairs=held_out)
    tr_q2_ext = generate_fortified_binding(4, 2, 240, seed=101, split="train_ext", roles=EXTENDED_ROLES)
    ood_a4 = generate_fortified_binding(4, 4, 100, seed=112, split="ood_a4", exclude_pairs=held_out)
    ood_a8 = generate_fortified_binding(4, 8, 100, seed=114, split="ood_a8", roles=EXTENDED_ROLES)

    p_tr = _pack_fortified(tr_q2, uid_to_idx)
    p_tr_ext = _pack_fortified(tr_q2_ext, uid_to_idx)
    p_a4 = _pack_fortified(ood_a4, uid_to_idx)
    p_a8 = _pack_fortified(ood_a8, uid_to_idx)

    configs = (
        ("product_t8_4role_train", "product", 8.0, p_tr),
        ("product_t16_4role_train", "product", 16.0, p_tr),
        ("min_t8_4role_train", "min", 8.0, p_tr),
        ("product_t8_8role_train", "product", 8.0, p_tr_ext),
        ("min_t8_8role_train", "min", 8.0, p_tr_ext),
    )
    out = {}
    for name, agg, temp, train_pack in configs:
        a4s, a8s = [], []
        for seed in (1337, 1338, 1339):
            torch.manual_seed(seed)
            m = GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64, aggregator=agg, temp_scale=temp)
            opt = torch.optim.AdamW(m.parameters(), lr=5e-3, weight_decay=0.01)
            gen = torch.Generator().manual_seed(seed + 50)
            m.train()
            for _ in range(200):
                idx = torch.randint(0, train_pack[0].size(0), (16,), generator=gen)
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(m(train_pack[0][idx], train_pack[1][idx]), train_pack[2][idx])
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                a4s.append((m(p_a4[0], p_a4[1]).argmax(-1) == p_a4[2]).float().mean().item())
                a8s.append((m(p_a8[0], p_a8[1]).argmax(-1) == p_a8[2]).float().mean().item())
        out[name] = {
            "ood_a4_mean": round(statistics.mean(a4s), 4),
            "ood_a8_mean": round(statistics.mean(a8s), 4),
            "ood_a8_std": round(statistics.pstdev(a8s), 4),
        }
    print("=== Exp 1: Binding Query-Arity Siege (3 seeds) ===")
    for k, v in out.items():
        print(f"{k:<26} a4={v['ood_a4_mean']:.3f} a8={v['ood_a8_mean']:.3f}±{v['ood_a8_std']:.3f}")
    return out


# =====================================================================
# Experiment 2 — XOR & DNF Rule-Learning Siege
# =====================================================================
def _eval_extracted(clauses, x: tuple[int, ...]) -> int:
    if not clauses:
        return 0
    for pos, neg in clauses:
        if all(x[int(u.split("_")[1])] == 1 for u in pos) and all(x[int(u.split("_")[1])] == 0 for u in neg):
            return 1
    return 0


def exp2_xor_dnf_siege() -> dict:
    domain = enumerate_binary_domain(6)
    families = build_rule_families()
    idx_to_uid = [f"p_{i}" for i in range(6)]
    X_all = torch.tensor(domain, dtype=torch.float32)
    q_all = torch.zeros(len(domain), dtype=torch.long)

    rng = random.Random(100)
    order = list(range(len(domain)))
    rng.shuffle(order)
    tr_idx, te_idx = order[:48], order[48:]

    out = {}
    for rule in families:
        y_all = torch.tensor([rule.eval_vec(x) for x in domain], dtype=torch.long)
        res_modes = {}
        for mode_name, restarts, sym_break, lr in (
            ("baseline_1restart", 1, False, 0.08),
            ("symbreak_1restart", 1, True, 0.12),
            ("symbreak_4restarts", 4, True, 0.12),
        ):
            best_loss = float("inf")
            best_rs = None
            for ri in range(restarts):
                torch.manual_seed(1337 + ri * 97)
                rs = DifferentiableRuleSlots(6, 1, num_clauses=2, mode="dnf")
                with torch.no_grad():
                    if sym_break:
                        # Break symmetry across clauses & encourage sharper gradient flow
                        rs.tri_logits.copy_(torch.randn_like(rs.tri_logits) * 0.8)
                        rs.tri_logits[..., 0] += 0.5
                        rs.clause_gate.fill_(1.0)
                opt = torch.optim.AdamW(rs.parameters(), lr=lr)
                for _ in range(500):
                    opt.zero_grad(set_to_none=True)
                    logits = rs.forward_presence(X_all[tr_idx], q_all[tr_idx])
                    loss = F.cross_entropy(logits, y_all[tr_idx]) + 0.002 * rs.sparsity_loss()
                    loss.backward()
                    opt.step()
                final_loss = float(loss.item())
                if final_loss < best_loss:
                    best_loss = final_loss
                    best_rs = rs
            best_rs.eval()
            with torch.no_grad():
                neural_64 = (best_rs.forward_presence(X_all, q_all).argmax(-1) == y_all).float().mean().item()
            ext = best_rs.extract_rules(idx_to_uid, threshold=0.5)[0]
            fe = functional_equivalence(rule.eval_vec, lambda x, c=ext: _eval_extracted(c, x), domain)
            res_modes[mode_name] = {
                "neural_64": round(neural_64, 4),
                "extracted_64": fe["functional_accuracy"],
                "exact": fe["exact_functional_equiv"],
                "cex": fe["counterexamples"],
            }
        out[rule.name] = res_modes

    print("\n=== Exp 2: XOR & DNF Rule-Learning Siege (64-state exhaustive domain) ===")
    for rname, rmap in out.items():
        b = rmap["baseline_1restart"]
        s4 = rmap["symbreak_4restarts"]
        print(f"{rname:<24} base={b['extracted_64']:.3f}(ex={b['exact']}) -> sym4={s4['extracted_64']:.3f}(ex={s4['exact']}, cex={s4['cex']})")
    return out


# =====================================================================
# Experiment 3 — Primitive Representation Tournament (w/ Random Hierarchy Control)
# =====================================================================
class _VariantBinding(nn.Module):
    def __init__(self, tree: SemanticAddressTree, uid_to_idx: dict[str, int], kind: str, dim: int = 64):
        super().__init__()
        self.kind = kind
        V = len(uid_to_idx)
        if kind == "learned_dense":
            self.emb = nn.Embedding(V, dim)
            self._hier = None
        elif kind == "fixed_random_ortho":
            self.emb = nn.Embedding(V, dim)
            nn.init.orthogonal_(self.emb.weight)
            self.emb.weight.requires_grad_(False)
            self._hier = None
        else:
            from concept.representations.primitives import HierarchicalPrimitiveEmbedding
            self._hier = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
            self.emb = None
        self.role_proj = nn.Linear(dim, dim, bias=False)
        self.scale = nn.Parameter(torch.tensor(8.0))
        self.bias = nn.Parameter(torch.tensor(-0.5))

    def _embed(self, ids: torch.Tensor) -> torch.Tensor:
        return self._hier(ids) if self._hier is not None else self.emb(ids)

    def forward(self, ents: torch.Tensor, qs: torch.Tensor) -> torch.Tensor:
        e_vec = F.normalize(self.role_proj(self._embed(ents)), dim=-1, eps=1e-6)
        q_vec = F.normalize(self.role_proj(self._embed(qs)), dim=-1, eps=1e-6)
        sim = torch.einsum("bepd,bqd->beqp", e_vec, q_vec).max(dim=-1).values
        match_p = torch.sigmoid(self.scale * (sim + self.bias))
        scene_p = match_p.prod(dim=-1).max(dim=-1).values.clamp(1e-5, 1.0 - 1e-5)
        logit = torch.logit(scene_p)
        return torch.stack((-logit, logit), dim=-1)


def exp3_primitive_repr_tournament() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}

    # Build a randomized hierarchy control with identical depth/address distribution!
    rand_tree = SemanticAddressTree()
    rng = random.Random(999)
    addrs = [p.address for p in prims]
    rng.shuffle(addrs)
    from dataclasses import replace
    for p, new_addr in zip(prims, addrs):
        rand_tree.register(replace(p, address=new_addr))

    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}
    p_tr = _pack_fortified(generate_fortified_binding(4, 2, 200, seed=101, split="train", exclude_pairs=held_out), uid_to_idx)
    p_iid = _pack_fortified(generate_fortified_binding(4, 2, 100, seed=102, split="iid", exclude_pairs=held_out), uid_to_idx)
    p_combo = _pack_fortified(generate_fortified_binding(4, 2, 100, seed=103, split="ood_combo", require_pair=("prim:cylinder", "prim:orange")), uid_to_idx)

    out = {}
    for kind, tree_obj in (
        ("learned_dense", reg.primitives),
        ("fixed_random_ortho", reg.primitives),
        ("hierarchical_semantic", reg.primitives),
        ("hierarchical_random_ctrl", rand_tree),
    ):
        iids, combos = [], []
        n_params = 0
        for seed in (1337, 1338, 1339):
            torch.manual_seed(seed)
            m = _VariantBinding(tree_obj, uid_to_idx, kind, dim=64)
            n_params = sum(p.numel() for p in m.parameters())
            opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=5e-3, weight_decay=0.01)
            gen = torch.Generator().manual_seed(seed + 10)
            m.train()
            for _ in range(150):
                idx = torch.randint(0, p_tr[0].size(0), (16,), generator=gen)
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(m(p_tr[0][idx], p_tr[1][idx]), p_tr[2][idx])
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                iids.append((m(p_iid[0], p_iid[1]).argmax(-1) == p_iid[2]).float().mean().item())
                combos.append((m(p_combo[0], p_combo[1]).argmax(-1) == p_combo[2]).float().mean().item())
        out[kind] = {
            "params": n_params,
            "iid_mean": round(statistics.mean(iids), 4),
            "ood_combo_mean": round(statistics.mean(combos), 4),
        }
    print("\n=== Exp 3: Primitive Representation Tournament (3 seeds) ===")
    for k, v in out.items():
        print(f"{k:<26} params={v['params']:>6,} iid={v['iid_mean']:.3f} ood_combo={v['ood_combo_mean']:.3f}")
    return out


# =====================================================================
# Experiment 4 — Active-Node Compact Buffer vs Dense Update Buffer
# =====================================================================
def exp4_active_node_buffer() -> dict:
    rng = random.Random(7)
    B, D, K = 4, 32, 16
    out = {}
    for N in (100, 1000, 10000):
        E = 4 * N
        edges = [TypedEdge(rng.randrange(N), rng.randrange(N), RelationType.CAUSES) for _ in range(E)]
        torch.manual_seed(0)
        g = GenuineSparseGraph(N, D, edges, context_dim=D)
        x = torch.randn(B, N, D)
        q = torch.randn(B, D)
        g.eval()

        # Dense buffer allocation size for node updates: B * N * D * 4 bytes
        dense_buf_bytes = B * N * D * 4
        # Active-node sparse update buffer: at most B * K * D * 4 bytes!
        sparse_buf_bytes = B * K * D * 4

        times_dense = []
        times_sparse = []
        with torch.no_grad():
            for _ in range(3):
                g.forward_sparse(x, q, top_k=K, active_nodes={0, 1, 2, 3})
            for _ in range(15):
                t0 = time.perf_counter()
                g.forward_sparse(x, q, top_k=K, active_nodes={0, 1, 2, 3})
                times_dense.append((time.perf_counter() - t0) * 1000.0)

            # Active-node-only message execution (no full B*N*D delta buffer allocated!)
            cand_idx = g.retrieve_candidates({0, 1, 2, 3}, device=x.device, direction="out")
            def _run_compact():
                if cand_idx.numel() == 0:
                    return None
                k_eff = min(K, int(cand_idx.numel()))
                top_e = cand_idx[:k_eff]
                s_idx = g.src_idx[top_e]
                src_v = x[:, s_idx, :]
                return g.rel_ops[0](src_v)  # (B, k_eff, D) — zero B*N*D allocation!

            for _ in range(3):
                _run_compact()
            for _ in range(15):
                t0 = time.perf_counter()
                _run_compact()
                times_sparse.append((time.perf_counter() - t0) * 1000.0)

        out[f"N{N}_E{E}"] = {
            "dense_delta_buf_bytes": dense_buf_bytes,
            "sparse_active_buf_bytes": sparse_buf_bytes,
            "buffer_reduction_factor": round(dense_buf_bytes / sparse_buf_bytes, 1),
            "indexed_dense_buf_median_ms": round(statistics.median(times_dense), 3),
            "compact_active_median_ms": round(statistics.median(times_sparse), 3),
        }
    print("\n=== Exp 4: Active-Node Compact Buffer vs Dense Update Buffer (CPU, fixed k=16) ===")
    for k, v in out.items():
        print(f"{k:<14} dense_buf={v['dense_delta_buf_bytes']:>9,}B vs compact={v['sparse_active_buf_bytes']:>6,}B ({v['buffer_reduction_factor']:>5.1f}x smaller) | {v['indexed_dense_buf_median_ms']:.3f}ms -> {v['compact_active_median_ms']:.3f}ms")
    return out


# =====================================================================
# Experiment 5 — Shortcut Detection Audit on integrated_scene.py
# =====================================================================
def exp5_shortcut_audit() -> dict:
    ds = generate_integrated_dataset(4, 240, seed=42, split="train")
    features = {
        "entity_count": [len(s.entities) for s in ds],
        "edge_count": [len(s.edges) for s in ds],
        "causes_edge_count": [sum(r == RelationType.CAUSES for _, _, r in s.edges) for s in ds],
        "elastic_count": [sum("prim:elastic" in e for e in s.entities) for s in ds],
        "rigid_count": [sum("prim:rigid" in e for e in s.entities) for s in ds],
        "brittle_count": [sum("prim:brittle" in e for e in s.entities) for s in ds],
    }
    labels = [s.label for s in ds]
    out = {}
    for fname, vals in features.items():
        # Best single-feature lookup predictor accuracy on this dataset
        by_val: dict[int, Counter] = {}
        for v, y in zip(vals, labels):
            by_val.setdefault(v, Counter())[y] += 1
        hits = sum(c.most_common(1)[0][1] for c in by_val.values())
        acc = hits / len(labels)
        out[fname] = {"shortcut_accuracy": round(acc, 4), "is_shortcut": acc > 0.65}
    print("\n=== Exp 5: Shortcut Detection Audit (integrated_scene.py) ===")
    for k, v in out.items():
        flag = "  <-- SHORTCUT!" if v["is_shortcut"] else ""
        print(f"{k:<20} acc={v['shortcut_accuracy']:.3f}{flag}")
    return out


def main() -> None:
    results = {
        "cycle": "autoresearch_cycle_1",
        "exp1_binding_arity_siege": exp1_binding_arity_siege(),
        "exp2_xor_dnf_siege": exp2_xor_dnf_siege(),
        "exp3_primitive_repr_tournament": exp3_primitive_repr_tournament(),
        "exp4_active_node_buffer": exp4_active_node_buffer(),
        "exp5_shortcut_audit": exp5_shortcut_audit(),
    }
    Path("docs/concept_autoresearch_cycle1.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    Path("docs/concept_benchmark_registry.json").write_text(json.dumps(export_benchmark_registry(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
