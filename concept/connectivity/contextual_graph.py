"""Contextual white-matter sparse graph with vectorized backends (Genesis III Phase 3/4).

Separates persistent edge strength (slow structural prior) from temporary query-dependent
relevance, supports differentiable straight-through top-k routing, and provides three
mathematically equivalent propagation backends:
  - "loop":       Python edge-loop reference oracle (from Genesis II)
  - "vectorized": batched gather/scatter grouped by relation type (fast on CPU/MPS)
  - "contextual": query-gated sparse routing with indexed local candidate filtering
"""

import random

import torch
from torch import nn
from torch.nn import functional as F

from concept.connectivity.edges import EdgeLifecycle, TypedEdge
from concept.ontology.schema import RelationType


def degree_matched_random_edges(
    edges: list[TypedEdge], num_nodes: int, seed: int = 42
) -> list[TypedEdge]:
    """Generate a degree-matched randomized graph preserving in/out degree counts."""
    rng = random.Random(seed)
    srcs = [e.src_idx for e in edges]
    dsts = [e.dst_idx for e in edges]
    rels = [e.relation for e in edges]
    rng.shuffle(dsts)
    return [
        TypedEdge(s % num_nodes, d % num_nodes, r, provenance="degree_matched_random")
        for s, d, r in zip(srcs, dsts, rels)
    ]


class ContextualSparseGraph(nn.Module):
    """Persistent white-matter graph with query-dependent routing & vectorized propagation."""

    def __init__(
        self,
        num_nodes: int,
        dim: int,
        edges: list[TypedEdge],
        num_relations: int = len(RelationType),
        context_dim: int | None = None,
    ):
        super().__init__()
        self.num_nodes = num_nodes
        self.dim = dim
        self.edges = list(edges)
        self.rel_names = list(RelationType)
        self.rel_to_id = {r: i for i, r in enumerate(self.rel_names)}

        n_e = len(self.edges)
        src = torch.tensor([e.src_idx for e in self.edges], dtype=torch.long)
        dst = torch.tensor([e.dst_idx for e in self.edges], dtype=torch.long)
        rel = torch.tensor([self.rel_to_id[e.relation] for e in self.edges], dtype=torch.long)
        self.register_buffer("src_idx", src)
        self.register_buffer("dst_idx", dst)
        self.register_buffer("rel_idx", rel)

        # Persistent structural prior (slow white-matter strength)
        self.transmission_weight = nn.Parameter(torch.ones(n_e))
        self.activation_logit = nn.Parameter(torch.zeros(n_e))

        # Shared relation-type operators
        self.rel_ops = nn.ModuleList(
            [nn.Linear(dim, dim, bias=False) for _ in range(num_relations)]
        )
        for op in self.rel_ops:
            nn.init.normal_(op.weight, mean=0.0, std=0.02)

        # Temporary query-dependent routing (separate from persistent strength!)
        c_dim = context_dim or dim
        self.query_proj = nn.Linear(c_dim, dim, bias=False)
        self.edge_key_emb = nn.Parameter(torch.randn(n_e, dim) * 0.1)

        # Precompute static edge groups per relation for fast vectorized scatter
        self._rel_groups: dict[int, list[int]] = {}
        for i, e in enumerate(self.edges):
            rid = self.rel_to_id[e.relation]
            self._rel_groups.setdefault(rid, []).append(i)

        self.last_edges_total = n_e
        self.last_edges_executed = 0

    def _alive_mask(self) -> torch.Tensor:
        return torch.tensor(
            [e.lifecycle != EdgeLifecycle.PRUNED for e in self.edges],
            dtype=torch.bool,
            device=self.activation_logit.device,
        )

    def active_edge_indices(self, max_active_edges: int | None = None) -> torch.Tensor:
        alive = torch.nonzero(self._alive_mask(), as_tuple=False).squeeze(-1)
        if alive.numel() == 0 or max_active_edges is None or alive.numel() <= max_active_edges:
            return alive
        top_local = torch.topk(self.activation_logit[alive], max_active_edges).indices
        return alive[top_local]

    def propagate_loop_oracle(
        self,
        node_states: torch.Tensor,  # (B, N, D)
        max_active_edges: int | None = None,
    ) -> torch.Tensor:
        """Reference Python edge-loop propagation (exact mathematical oracle)."""
        active_idx = self.active_edge_indices(max_active_edges)
        self.last_edges_total = len(self.edges)
        self.last_edges_executed = int(active_idx.numel())
        if active_idx.numel() == 0:
            return node_states
        delta = torch.zeros_like(node_states)
        for ei in active_idx.tolist():
            s = int(self.src_idx[ei].item())
            d = int(self.dst_idx[ei].item())
            r = int(self.rel_idx[ei].item())
            w = self.transmission_weight[ei] * torch.sigmoid(self.activation_logit[ei])
            msg = self.rel_ops[r](node_states[:, s, :]) * w
            delta[:, d, :] = delta[:, d, :] + msg
        return node_states + delta

    def propagate_vectorized(
        self,
        node_states: torch.Tensor,  # (B, N, D)
        max_active_edges: int | None = None,
        edge_gates: torch.Tensor | None = None,  # optional (B, E) or (E,) multipliers
    ) -> torch.Tensor:
        """Batched gather/scatter grouped by relation type (no per-edge Python loop)."""
        active_idx = self.active_edge_indices(max_active_edges)
        self.last_edges_total = len(self.edges)
        self.last_edges_executed = int(active_idx.numel())
        if active_idx.numel() == 0:
            return node_states

        B, N, D = node_states.shape
        delta = torch.zeros_like(node_states)
        active_rels = self.rel_idx[active_idx]
        base_w = self.transmission_weight[active_idx] * torch.sigmoid(self.activation_logit[active_idx])

        for rid in self._rel_groups:
            sel = active_rels == rid
            if not bool(sel.any().item()):
                continue
            g_idx = active_idx[sel]
            s_idx = self.src_idx[g_idx]           # (K,)
            d_idx = self.dst_idx[g_idx]           # (K,)
            w = base_w[sel].view(1, -1, 1)        # (1, K, 1)
            if edge_gates is not None:
                eg = edge_gates[:, g_idx].unsqueeze(-1) if edge_gates.dim() == 2 else edge_gates[g_idx].view(1, -1, 1)
                w = w * eg
            src_h = node_states[:, s_idx, :]      # (B, K, D)
            msg = self.rel_ops[rid](src_h) * w    # (B, K, D)
            scatter_idx = d_idx.view(1, -1, 1).expand(B, -1, D)
            delta.scatter_add_(1, scatter_idx, msg)
        return node_states + delta

    def propagate_contextual(
        self,
        node_states: torch.Tensor,          # (B, N, D)
        query_context: torch.Tensor,        # (B, C)
        top_k: int | None = None,
        straight_through: bool = True,
        candidate_nodes: set[int] | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Query-dependent contextual routing with persistent prior + temporary relevance.

        Returns (updated_node_states, routing_weights (B, E)).
        """
        B, N, D = node_states.shape
        E = len(self.edges)
        self.last_edges_total = E
        if E == 0:
            return node_states, torch.zeros((B, 0), device=node_states.device)

        q = self.query_proj(query_context)  # (B, D)
        # Temporary relevance score from query x edge key
        rel_score = torch.einsum("bd,ed->be", q, self.edge_key_emb) / (D**0.5)
        # Combined with persistent structural prior logit
        combined = rel_score + self.activation_logit.unsqueeze(0)

        alive = self._alive_mask()
        if candidate_nodes is not None:
            cand_mask = torch.tensor(
                [(e.src_idx in candidate_nodes) or (e.dst_idx in candidate_nodes) for e in self.edges],
                dtype=torch.bool,
                device=node_states.device,
            )
            alive = alive & cand_mask
        combined = combined.masked_fill(~alive.unsqueeze(0), -1e4)

        soft_w = torch.sigmoid(combined)
        if top_k is not None and top_k < int(alive.sum().item()):
            top_idx = torch.topk(combined, top_k, dim=-1).indices
            hard_m = torch.zeros_like(soft_w).scatter_(1, top_idx, 1.0)
            if straight_through:
                gates = soft_w * hard_m + (soft_w - soft_w.detach())
            else:
                gates = soft_w * hard_m
            executed_count = top_k
        else:
            gates = soft_w
            executed_count = int(alive.sum().item())

        out = self.propagate_vectorized(node_states, max_active_edges=None, edge_gates=gates)
        self.last_edges_executed = executed_count
        return out, gates
