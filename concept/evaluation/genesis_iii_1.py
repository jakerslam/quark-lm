"""Genesis III.1 Scientific Fortification & Genuine Architectural Integration Suite (Gates A-F)."""

import json
import platform
import random
import statistics
import time
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from concept.architecture.factorized import GeneralizedFactorizedConceptModel
from concept.architecture.integrated_concept import IntegratedQuarkConcept
from concept.architecture.rule_slots import DifferentiableRuleSlots
from concept.connectivity.edges import TypedEdge
from concept.connectivity.sparse_exec import GenuineSparseGraph
from concept.environments.fortified import FortifiedSceneSample, exact_binding_oracle, generate_fortified_binding
from concept.environments.integrated_scene import generate_integrated_dataset
from concept.environments.multihop import LABEL_FALSE, LABEL_TRUE, LABEL_UNPROVABLE, MultiHopSample, generate_multihop_dataset
from concept.environments.rule_families import (
    build_rule_families,
    check_identifiability_against_observations,
    enumerate_binary_domain,
    enumerate_candidate_rules_bounded,
    functional_equivalence,
    select_observations,
)
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import RelationType


# =====================================================================
# Gate A — Genuine Sparse Execution Verification (with forward hooks!)
# =====================================================================
def run_sparse_execution_v2() -> dict:
    rng = random.Random(42)
    N, D, E, B, TOP_K = 40, 16, 100, 4, 10
    edges = [
        TypedEdge(rng.randrange(N), rng.randrange(N), rng.choice(list(RelationType)))
        for _ in range(E)
    ]
    torch.manual_seed(7)
    g = GenuineSparseGraph(N, D, edges, context_dim=D)

    # Independent PyTorch forward hook counting EXACT input vectors transformed by rel_ops!
    hook_count = {"vectors": 0, "calls": 0}

    def _hook(_mod, inp, _out):
        hook_count["vectors"] += int(inp[0].shape[0])
        hook_count["calls"] += 1

    handles = [op.register_forward_hook(_hook) for op in g.rel_ops]

    x = torch.randn(B, N, D)
    q = torch.randn(B, D)  # distinct query per batch example -> different pathways!
    g.eval()
    with torch.no_grad():
        y_sparse, counters = g.forward_sparse(x, q, top_k=TOP_K)
    for h in handles:
        h.remove()
    with torch.no_grad():
        y_ref = g.forward_masked_dense_ref(x, q, top_k=TOP_K)
        max_diff = (y_sparse - y_ref).abs().max().item()

    # Test straight-through gradient flow during genuine sparse training
    g.train()
    y_tr, c_tr = g.forward_sparse(x, q, top_k=TOP_K)
    y_tr.sum().backward()
    has_grads = {
        "transmission_weight": g.transmission_weight.grad is not None and g.transmission_weight.grad.abs().sum().item() > 0,
        "activation_logit": g.activation_logit.grad is not None and g.activation_logit.grad.abs().sum().item() > 0,
        "edge_key_emb": g.edge_key_emb.grad is not None and g.edge_key_emb.grad.abs().sum().item() > 0,
        "query_proj": g.query_proj.weight.grad is not None and g.query_proj.weight.grad.abs().sum().item() > 0,
    }

    # Test indexed CSR retrieval around a small frontier (2 nodes)
    with torch.no_grad():
        _, c_idx = g.forward_sparse(x, q, top_k=TOP_K, active_nodes={0, 1})

    result = {
        "graph_edges": E,
        "batch_size": B,
        "requested_top_k": TOP_K,
        "expected_batch_edge_pairs": B * TOP_K,
        "counter_executed_batch_edge_pairs": counters.executed_batch_edge_pairs,
        "hook_verified_transformed_vectors": hook_count["vectors"],
        "hook_verified_op_calls": hook_count["calls"],
        "hook_matches_counter": hook_count["vectors"] == counters.executed_batch_edge_pairs == B * TOP_K,
        "max_abs_diff_vs_masked_dense_ref": round(max_diff, 8),
        "indexed_frontier_2nodes_retrieved": c_idx.candidate_edges_retrieved,
        "indexed_frontier_2nodes_total": c_idx.total_stored_edges,
        "sparse_train_gradients": has_grads,
        "gate_a_passed": bool(
            hook_count["vectors"] == B * TOP_K
            and max_diff < 1e-5
            and all(has_grads.values())
        ),
    }
    Path("docs/concept_sparse_execution_v2.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("=== Gate A: Genuine Sparse Contextual Execution (100 edges, top_k=10, B=4) ===")
    print(f"Hook transformed vecs : {hook_count['vectors']} (expected {B*TOP_K}, dense would be {B*E})")
    print(f"Max diff vs dense ref : {max_diff:.2e}")
    print(f"Indexed 2-node cand   : {c_idx.candidate_edges_retrieved}/{c_idx.total_stored_edges}")
    print(f"Gate A PASSED         : {result['gate_a_passed']}")
    return result


# =====================================================================
# Gate B — Repaired Structured Transformer & Fair Binding Controls V4
# =====================================================================
class RepairedStructuredTransformerBinding(nn.Module):
    """Structured transformer WITH explicit entity-ID embeddings, role embeddings & query pooling."""

    def __init__(self, vocab_size: int, max_entities: int = 32, max_roles: int = 8, dim: int = 32, n_head: int = 4):
        super().__init__()
        self.prim_emb = nn.Embedding(vocab_size, dim)
        self.entity_pos_emb = nn.Embedding(max_entities, dim)
        self.role_emb = nn.Embedding(max_roles, dim)
        self.type_emb = nn.Embedding(2, dim)  # 0=entity prim, 1=query prim
        layer = nn.TransformerEncoderLayer(
            d_model=dim, nhead=n_head, dim_feedforward=2 * dim, batch_first=True, activation="gelu", dropout=0.0
        )
        self.enc = nn.TransformerEncoder(layer, num_layers=2)
        self.head = nn.Linear(dim, 2)

    def forward(self, ents: torch.Tensor, qs: torch.Tensor) -> torch.Tensor:
        B, E, P = ents.shape
        Q = qs.size(1)
        device = ents.device
        e_pos = torch.arange(E, device=device).view(1, E, 1).expand(B, E, P) % self.entity_pos_emb.num_embeddings
        r_pos = torch.arange(P, device=device).view(1, 1, P).expand(B, E, P) % self.role_emb.num_embeddings
        e_tok = self.prim_emb(ents) + self.entity_pos_emb(e_pos) + self.role_emb(r_pos) + self.type_emb.weight[0]
        e_flat = e_tok.view(B, E * P, -1)
        q_tok = self.prim_emb(qs) + self.type_emb.weight[1]
        seq = torch.cat((q_tok, e_flat), dim=1)
        h = self.enc(seq)
        # Pool query tokens (attended across all entity-tagged tokens!)
        return self.head(h[:, :Q, :].mean(dim=1))


def run_binding_controls_v4() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    V = len(uid_to_idx)
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}

    tr = generate_fortified_binding(4, 2, 240, seed=101, split="train", exclude_pairs=held_out)
    iid = generate_fortified_binding(4, 2, 100, seed=102, split="iid", exclude_pairs=held_out)
    ood_combo = generate_fortified_binding(4, 2, 100, seed=103, split="ood_combo", require_pair=("prim:cylinder", "prim:orange"))
    ood_e16 = generate_fortified_binding(16, 2, 100, seed=104, split="ood_e16", exclude_pairs=held_out)
    ood_a4 = generate_fortified_binding(4, 4, 100, seed=105, split="ood_a4", exclude_pairs=held_out)

    def _pack(samples: list[FortifiedSceneSample]):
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

    packed = {k: _pack(v) for k, v in (("train", tr), ("iid", iid), ("ood_combo", ood_combo), ("ood_e16", ood_e16), ("ood_a4", ood_a4))}
    en_tr, qs_tr, y_tr = packed["train"]

    # 1. Overfit diagnostic on 32 training examples for RepairedStructuredTransformer
    torch.manual_seed(1337)
    tx_ov = RepairedStructuredTransformerBinding(V, max_entities=32, max_roles=8, dim=32, n_head=4)
    opt_ov = torch.optim.AdamW(tx_ov.parameters(), lr=3e-3)
    for _ in range(250):
        opt_ov.zero_grad(set_to_none=True)
        loss = F.cross_entropy(tx_ov(en_tr[:32], qs_tr[:32]), y_tr[:32])
        loss.backward()
        opt_ov.step()
    tx_ov.eval()
    with torch.no_grad():
        overfit_acc = (tx_ov(en_tr[:32], qs_tr[:32]).argmax(-1) == y_tr[:32]).float().mean().item()

    # 2. Full fair comparison across 3 seeds
    results: dict[str, dict] = {
        "overfit_diagnostic_32ex": {"repaired_structured_transformer_acc": round(overfit_acc, 4)},
        "exact_symbolic": {
            k: round(sum(exact_binding_oracle(s.entities, s.query_prims) == s.label for s in v) / len(v), 4)
            for k, v in (("iid", iid), ("ood_combo", ood_combo), ("ood_e16", ood_e16), ("ood_a4", ood_a4))
        },
        "models": {},
    }

    for name, ctor, steps, lr in (
        ("repaired_structured_transformer", lambda: RepairedStructuredTransformerBinding(V, max_entities=32, max_roles=8, dim=32, n_head=4), 400, 3e-3),
        ("generalized_factorized_product", lambda: GeneralizedFactorizedConceptModel(reg.primitives, uid_to_idx, dim=64, aggregator="product"), 250, 5e-3),
    ):
        acc_map: dict[str, list[float]] = {k: [] for k in ("train", "iid", "ood_combo", "ood_e16", "ood_a4")}
        n_params = 0
        for seed in (1337, 1338, 1339):
            torch.manual_seed(seed)
            m = ctor()
            n_params = sum(p.numel() for p in m.parameters())
            opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
            gen = torch.Generator().manual_seed(seed + 100)
            m.train()
            for _ in range(steps):
                idx = torch.randint(0, en_tr.size(0), (32,), generator=gen)
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(m(en_tr[idx], qs_tr[idx]), y_tr[idx])
                loss.backward()
                opt.step()
            m.eval()
            with torch.no_grad():
                for k in acc_map:
                    en, qs, y = packed[k]
                    acc_map[k].append((m(en, qs).argmax(-1) == y).float().mean().item())
        results["models"][name] = {
            "params": n_params,
            "mean": {k: round(statistics.mean(v), 4) for k, v in acc_map.items()},
            "std": {k: round(statistics.pstdev(v), 4) for k, v in acc_map.items()},
        }

    Path("docs/concept_binding_controls_v4.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n=== Gate B: Binding Controls V4 (Repaired Transformer + Overfit Diagnostic) ===")
    print(f"Repaired TX 32-ex overfit: {overfit_acc:.3f}")
    for k, v in results["models"].items():
        m = v["mean"]
        print(f"{k:<32} params={v['params']:>6,} | tr={m['train']:.3f} iid={m['iid']:.3f} combo={m['ood_combo']:.3f} e16={m['ood_e16']:.3f} a4={m['ood_a4']:.3f}")
    return results


# =====================================================================
# Gate C & Phase 5 — Functional Rule Recovery, Identifiability & Targeted Learning
# =====================================================================
def run_rule_recovery_and_targeted_learning() -> tuple[dict, dict, dict]:
    domain = enumerate_binary_domain(6)  # ALL 64 unique states!
    families = build_rule_families()
    cands_2lit = enumerate_candidate_rules_bounded(6, max_lits=2)
    idx_to_uid = [f"prop:{chr(65+i)}" for i in range(6)]
    uid_to_idx = {u: i for i, u in enumerate(idx_to_uid)}

    def _eval_extracted_clauses(clauses, x: tuple[int, ...]) -> int:
        if not clauses:
            return 0
        for pos, neg in clauses:
            if all(x[uid_to_idx[u]] == 1 for u in pos) and all(x[uid_to_idx[u]] == 0 for u in neg):
                return 1
        return 0

    recovery_results = {}
    ident_results = {}
    for rule in families:
        obs_all = [(x, rule.eval_vec(x)) for x in domain]
        ident_results[rule.name] = check_identifiability_against_observations(obs_all, cands_2lit, domain)

        # Train DifferentiableRuleSlots(dnf, clauses=2) on 48 unique states (hold out 16 unique states)
        rng = random.Random(100)
        order = list(range(len(domain)))
        rng.shuffle(order)
        tr_idx, te_idx = order[:48], order[48:]
        X_all = torch.tensor(domain, dtype=torch.float32)
        y_all = torch.tensor([rule.eval_vec(x) for x in domain], dtype=torch.long)
        q_all = torch.zeros(len(domain), dtype=torch.long)

        torch.manual_seed(1337)
        rs = DifferentiableRuleSlots(6, 1, num_clauses=2, mode="dnf")
        opt = torch.optim.AdamW(rs.parameters(), lr=0.08, weight_decay=0.0)
        for _ in range(400):
            opt.zero_grad(set_to_none=True)
            logits = rs.forward_presence(X_all[tr_idx], q_all[tr_idx])
            loss = F.cross_entropy(logits, y_all[tr_idx]) + 0.005 * rs.sparsity_loss()
            loss.backward()
            opt.step()

        rs.eval()
        with torch.no_grad():
            neural_te = (rs.forward_presence(X_all[te_idx], q_all[te_idx]).argmax(-1) == y_all[te_idx]).float().mean().item()
            neural_dom = (rs.forward_presence(X_all, q_all).argmax(-1) == y_all).float().mean().item()
        extracted = rs.extract_rules(idx_to_uid, threshold=0.5)[0]
        func_eq = functional_equivalence(
            lambda x, r=rule: r.eval_vec(x),
            lambda x, c=extracted: _eval_extracted_clauses(c, x),
            domain,
        )
        recovery_results[rule.name] = {
            "family": rule.family,
            "neural_held_out_16_acc": round(neural_te, 4),
            "neural_full_domain_64_acc": round(neural_dom, 4),
            "extracted_clause_count": len(extracted),
            "extracted_rule_functional": func_eq,
        }

    # Phase 5: Targeted Learning on identifiable 2-literal rules (mono_AB, signed_A_notB)
    targeted_out: dict[str, dict] = {}
    for strategy in ("random", "balanced", "counterfactual", "info_gain"):
        strat_scores = {}
        for k in (4, 8, 12, 16, 24, 32):
            equiv_hits = 0
            acc_list = []
            for rule in families[:2]:  # mono_AB, signed_A_notB (both in 2-lit version space)
                for seed in (0, 1, 2):
                    obs = select_observations(rule, domain, k=k, strategy=strategy, seed=seed, candidates=cands_2lit)
                    id_check = check_identifiability_against_observations(obs, cands_2lit, domain)
                    if id_check["identifiable"]:
                        equiv_hits += 1
                    # Train compact DifferentiableRuleSlots on ONLY these k observations
                    Xk = torch.tensor([x for x, _ in obs], dtype=torch.float32)
                    yk = torch.tensor([y for _, y in obs], dtype=torch.long)
                    qk = torch.zeros(len(obs), dtype=torch.long)
                    torch.manual_seed(1337 + seed)
                    m = DifferentiableRuleSlots(6, 1, num_clauses=1, mode="signed")
                    opt = torch.optim.AdamW(m.parameters(), lr=0.1)
                    for _ in range(250):
                        opt.zero_grad(set_to_none=True)
                        loss = F.cross_entropy(m.forward_presence(Xk, qk), yk) + 0.005 * m.sparsity_loss()
                        loss.backward()
                        opt.step()
                    m.eval()
                    X_dom = torch.tensor(domain, dtype=torch.float32)
                    y_dom = torch.tensor([rule.eval_vec(x) for x in domain], dtype=torch.long)
                    with torch.no_grad():
                        dom_acc = (m.forward_presence(X_dom, torch.zeros(len(domain), dtype=torch.long)).argmax(-1) == y_dom).float().mean().item()
                    acc_list.append(dom_acc)
            strat_scores[f"k={k}"] = {
                "mean_domain_acc": round(statistics.mean(acc_list), 4),
                "version_space_identifiable_rate": round(equiv_hits / 6.0, 4),
            }
        targeted_out[strategy] = strat_scores

    Path("docs/concept_rule_functional_recovery.json").write_text(json.dumps(recovery_results, indent=2), encoding="utf-8")
    Path("docs/concept_rule_identifiability.json").write_text(json.dumps(ident_results, indent=2), encoding="utf-8")
    Path("docs/concept_targeted_learning.json").write_text(json.dumps(targeted_out, indent=2), encoding="utf-8")
    print("\n=== Gate C: Functional Rule Recovery (6 families, exhaustive 64-state domain) ===")
    for k, v in recovery_results.items():
        fe = v["extracted_rule_functional"]
        print(f"{k:<24} neural_te={v['neural_held_out_16_acc']:.3f} neural_64={v['neural_full_domain_64_acc']:.3f} | extracted_64={fe['functional_accuracy']:.3f} exact={fe['exact_functional_equiv']} cex={fe['counterexamples']}")
    print("\n=== Phase 5: Targeted Learning (mean full-domain acc by unique observations k) ===")
    for strat, scores in targeted_out.items():
        line = " ".join(f"{k}:{v['mean_domain_acc']:.3f}(id={v['version_space_identifiable_rate']:.2f})" for k, v in scores.items())
        print(f"{strat:<15} {line}")
    return recovery_results, ident_results, targeted_out


# =====================================================================
# Gate D — Genuine Integrated Reasoning, Gradient Audit & Ablations
# =====================================================================
def run_integrated_reasoning() -> dict:
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    rel_to_id = {r: i for i, r in enumerate(RelationType)}

    held_out = {("prim:cylinder", "prim:elastic")}
    tr = generate_integrated_dataset(4, 240, seed=42, split="train", exclude_pairs=held_out)
    iid = generate_integrated_dataset(4, 120, seed=43, split="iid", exclude_pairs=held_out)
    ood = generate_integrated_dataset(4, 120, seed=44, split="ood", require_pair=("prim:cylinder", "prim:elastic"))

    def _pack(samples):
        B = len(samples)
        E = max(len(s.entities) for s in samples)
        P = len(samples[0].entities[0])
        M = max(len(s.edges) for s in samples)
        en = torch.zeros((B, E, P), dtype=torch.long)
        es = torch.zeros((B, M), dtype=torch.long)
        ed = torch.zeros((B, M), dtype=torch.long)
        er = torch.zeros((B, M), dtype=torch.long)
        em = torch.zeros((B, M), dtype=torch.float32)
        y = torch.zeros(B, dtype=torch.long)
        for i, s in enumerate(samples):
            for ei, e in enumerate(s.entities):
                for pi, p in enumerate(e):
                    en[i, ei, pi] = uid_to_idx[p]
            for mi, (u, v, r) in enumerate(s.edges):
                es[i, mi] = u
                ed[i, mi] = v
                er[i, mi] = rel_to_id[r]
                em[i, mi] = 1.0
            y[i] = s.label
        return en, es, ed, er, em, y

    tr_p = _pack(tr)
    iid_p = _pack(iid)
    ood_p = _pack(ood)

    out = {}
    for name, ab_bind, ab_route, ab_graph in (
        ("integrated_full", False, False, False),
        ("ablate_binding", True, False, False),
        ("ablate_routing", False, True, False),
        ("ablate_graph", False, False, True),
    ):
        torch.manual_seed(1337)
        m = IntegratedQuarkConcept(
            reg.primitives, uid_to_idx, dim=32,
            ablate_binding=ab_bind, ablate_routing=ab_route, ablate_graph=ab_graph,
        )
        opt = torch.optim.AdamW(m.parameters(), lr=8e-3, weight_decay=0.01)
        gen = torch.Generator().manual_seed(999)
        grad_norms = {}
        m.train()
        for step in range(300):
            idx = torch.randint(0, tr_p[0].size(0), (24,), generator=gen)
            opt.zero_grad(set_to_none=True)
            logits, _ = m(tr_p[0][idx], tr_p[1][idx], tr_p[2][idx], tr_p[3][idx], tr_p[4][idx])
            loss = F.cross_entropy(logits, tr_p[5][idx])
            loss.backward()
            if step == 10:
                grad_norms = {
                    "prim_emb": round(float(m.prim_emb.emb.weight.grad.norm().item()), 5) if m.prim_emb.emb.weight.grad is not None else 0.0,
                    "bind_proj": round(float(m.bind_proj.weight.grad.norm().item()), 5) if m.bind_proj.weight.grad is not None else 0.0,
                    "query_vec": round(float(m.query_vec.grad.norm().item()), 5) if m.query_vec.grad is not None else 0.0,
                    "rel_key": round(float(m.rel_key.weight.grad.norm().item()), 5) if m.rel_key.weight.grad is not None else 0.0,
                    "rule_net_0": round(float(m.rule_net[0].weight.grad.norm().item()), 5) if m.rule_net[0].weight.grad is not None else 0.0,
                }
            opt.step()
        m.eval()
        with torch.no_grad():
            li_iid, st_iid = m(iid_p[0], iid_p[1], iid_p[2], iid_p[3], iid_p[4])
            li_ood, _ = m(ood_p[0], ood_p[1], ood_p[2], ood_p[3], ood_p[4])
            iid_acc = (li_iid.argmax(-1) == iid_p[5]).float().mean().item()
            ood_acc = (li_ood.argmax(-1) == ood_p[5]).float().mean().item()
        out[name] = {
            "params": sum(p.numel() for p in m.parameters()),
            "iid_acc": round(iid_acc, 4),
            "ood_acc": round(ood_acc, 4),
            "eval_executed_messages": st_iid.executed_messages,
            "eval_total_edges": st_iid.total_edges,
            "grad_norms_step10": grad_norms,
        }
    Path("docs/concept_integrated_reasoning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Gate D: Integrated Reasoning & Component Ablations (single task loss) ===")
    for k, v in out.items():
        print(f"{k:<18} iid={v['iid_acc']:.3f} ood={v['ood_acc']:.3f} exec={v['eval_executed_messages']}/{v['eval_total_edges']} grads={v['grad_norms_step10']}")
    return out


# =====================================================================
# Gate E — Multi-hop Depth Generalization Tournament (3-class + halting!)
# =====================================================================
def _eval_iterative_mp_3class(sample: MultiHopSample, max_hops: int, halt_policy: str = "fixed") -> tuple[int, int]:
    """Iterative frontier message-passing reachability solver with explicit 3-class output.

    Returns (predicted_label in {FALSE=0, TRUE=1, UNPROVABLE=2}, hops_executed).
    """
    adj: list[list[int]] = [[] for _ in range(sample.num_nodes)]
    for u, v in sample.edges:
        adj[u].append(v)
    reached = {sample.src}
    frontier = {sample.src}
    hops = 0
    for _ in range(max_hops):
        if sample.dst in reached:
            return LABEL_TRUE, hops
        nxt = set()
        for u in frontier:
            for v in adj[u]:
                if v not in reached:
                    nxt.add(v)
        hops += 1
        if not nxt:
            if halt_policy == "frontier_exhausted":
                # Frontier exhausted with dst still unreached -> UNPROVABLE (or FALSE when binary)
                return LABEL_UNPROVABLE, hops
            break
        reached.update(nxt)
        frontier = nxt
        if sample.dst in reached:
            return LABEL_TRUE, hops
    return LABEL_UNPROVABLE, hops


def run_multihop_tournament() -> dict:
    splits = {
        "iid_1_3": generate_multihop_dataset(120, 1, 3, n_distractors=4, seed=10, split="iid", include_unprovable=False),
        "ood_4_8": generate_multihop_dataset(120, 4, 8, n_distractors=4, seed=11, split="ood", include_unprovable=False),
        "stress_9_16": generate_multihop_dataset(120, 9, 16, n_distractors=4, seed=12, split="stress", include_unprovable=False),
    }
    # For FALSE vs TRUE binary check (when frontier exhausted -> FALSE)
    out = {}
    for policy, budget in (
        ("fixed_3", 3),
        ("fixed_8", 8),
        ("fixed_16", 16),
        ("frontier_exhausted_16", 16),
    ):
        hp = "frontier_exhausted" if "frontier" in policy else "fixed"
        scores = {}
        for sk, ds in splits.items():
            hits = 0
            total_hops = 0
            for s in ds:
                pred_raw, h = _eval_iterative_mp_3class(s, max_hops=budget, halt_policy=hp)
                pred = LABEL_TRUE if pred_raw == LABEL_TRUE else LABEL_FALSE
                hits += int(pred == s.label)
                total_hops += h
            scores[sk] = {
                "acc": round(hits / max(1, len(ds)), 4),
                "mean_hops": round(total_hops / max(1, len(ds)), 2),
            }
        out[policy] = scores
    # Also verify 3-class TRUE/FALSE/UNPROVABLE distinctness
    ds3 = generate_multihop_dataset(90, 1, 3, n_distractors=4, seed=19, split="3class", include_unprovable=True)
    out["three_class_counts"] = {
        "TRUE": sum(s.label == LABEL_TRUE for s in ds3),
        "FALSE": sum(s.label == LABEL_FALSE for s in ds3),
        "UNPROVABLE": sum(s.label == LABEL_UNPROVABLE for s in ds3),
    }
    Path("docs/concept_multihop_tournament.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Gate E: Multi-hop Depth Generalization & Halting Policies ===")
    for k, v in out.items():
        if k == "three_class_counts":
            print(f"3-class counts: {v}")
            continue
        print(f"{k:<22} iid={v['iid_1_3']['acc']:.3f}({v['iid_1_3']['mean_hops']}h) ood={v['ood_4_8']['acc']:.3f}({v['ood_4_8']['mean_hops']}h) stress={v['stress_9_16']['acc']:.3f}({v['stress_9_16']['mean_hops']}h)")
    return out


# =====================================================================
# Gate F — Robust Repeated Benchmarks (Warmup + Median/P90, CPU + MPS)
# =====================================================================
def _bench_ms(fn, warmup: int = 5, reps: int = 20, device: str = "cpu") -> dict:
    for _ in range(warmup):
        fn()
    if device == "mps":
        torch.mps.synchronize()
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        if device == "mps":
            torch.mps.synchronize()
        times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    p90_idx = min(len(times) - 1, int(0.9 * len(times)))
    return {
        "median_ms": round(statistics.median(times), 3),
        "p90_ms": round(times[p90_idx], 3),
        "min_ms": round(times[0], 3),
        "max_ms": round(times[-1], 3),
    }


def run_performance_benchmarks_v2() -> dict:
    devices = ["cpu"]
    if torch.backends.mps.is_available():
        devices.append("mps")
    rng = random.Random(123)
    B, D, FIXED_K = 4, 32, 16
    results = {
        "hardware": {"platform": platform.platform(), "torch": torch.__version__, "devices": devices},
        "scaling": {},
    }
    for dev in devices:
        dev_out = {}
        for N in (100, 1000):
            E = 4 * N
            edges = [
                TypedEdge(rng.randrange(N), rng.randrange(N), rng.choice(list(RelationType)))
                for _ in range(E)
            ]
            torch.manual_seed(0)
            g = GenuineSparseGraph(N, D, edges, context_dim=D).to(dev)
            x = torch.randn(B, N, D, device=dev)
            q = torch.randn(B, D, device=dev)
            g.eval()
            with torch.no_grad():
                t_full = _bench_ms(lambda: g.forward_sparse(x, q, top_k=None), warmup=3, reps=12, device=dev)
                t_k16 = _bench_ms(lambda: g.forward_sparse(x, q, top_k=FIXED_K), warmup=3, reps=12, device=dev)
                # Indexed local frontier around 4 active nodes
                t_idx16 = _bench_ms(lambda: g.forward_sparse(x, q, top_k=FIXED_K, active_nodes={0, 1, 2, 3}), warmup=3, reps=12, device=dev)
            dev_out[f"N{N}_E{E}"] = {
                "full_sparse_median_ms": t_full["median_ms"],
                "full_sparse_p90_ms": t_full["p90_ms"],
                "fixed_k16_median_ms": t_k16["median_ms"],
                "fixed_k16_p90_ms": t_k16["p90_ms"],
                "indexed_k16_median_ms": t_idx16["median_ms"],
                "indexed_k16_p90_ms": t_idx16["p90_ms"],
                "speedup_k16_vs_full": round(t_full["median_ms"] / max(1e-6, t_k16["median_ms"]), 2),
                "speedup_indexed_vs_full": round(t_full["median_ms"] / max(1e-6, t_idx16["median_ms"]), 2),
            }
        results["scaling"][dev] = dev_out

    Path("docs/concept_performance_benchmarks_v2.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n=== Gate F: Robust Performance Benchmarks V2 (median/p90, fixed k=16 vs full) ===")
    for dev, dmap in results["scaling"].items():
        for gk, gv in dmap.items():
            print(f"{dev:<4} {gk:<12} full={gv['full_sparse_median_ms']:>7.3f}ms k16={gv['fixed_k16_median_ms']:>6.3f}ms ({gv['speedup_k16_vs_full']}x) idx_k16={gv['indexed_k16_median_ms']:>6.3f}ms ({gv['speedup_indexed_vs_full']}x)")
    return results


if __name__ == "__main__":
    run_sparse_execution_v2()
    run_binding_controls_v4()
    run_rule_recovery_and_targeted_learning()
    run_integrated_reasoning()
    run_multihop_tournament()
    run_performance_benchmarks_v2()
