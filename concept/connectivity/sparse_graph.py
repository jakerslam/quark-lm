"""Actual sparse edge-list execution backend with shared relation-type operators."""

import torch
from torch import nn
from torch.nn import functional as F

from concept.connectivity.edges import EdgeLifecycle, TypedEdge
from concept.ontology.schema import RelationType


class SparseConceptGraph(nn.Module):
    """Persistent trainable sparse conceptual graph (white matter).

    Executes message passing strictly over selected active edge indices via
    indexed gather/scatter — never evaluating inactive edges in dense matmuls.
    Uses shared relation-type linear operators instead of per-edge MLPs.
    """

    def __init__(
        self,
        num_nodes: int,
        dim: int,
        edges: list[TypedEdge],
        num_relations: int = len(RelationType),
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

        # Independently trainable per-edge transmission weights & activation logits
        self.transmission_weight = nn.Parameter(torch.ones(n_e))
        self.activation_logit = nn.Parameter(torch.zeros(n_e))

        # Shared relation-type operators (lightweight parameter sharing across all edges)
        self.rel_ops = nn.ModuleList(
            [nn.Linear(dim, dim, bias=False) for _ in range(num_relations)]
        )
        for op in self.rel_ops:
            nn.init.normal_(op.weight, mean=0.0, std=0.02)

        # Runtime accounting counters
        self.last_edges_total = n_e
        self.last_edges_executed = 0

    def active_edge_indices(self, max_active_edges: int | None = None) -> torch.Tensor:
        """Select non-pruned top-k edges by activation logit (actual sparse subset)."""
        alive = [
            i for i, e in enumerate(self.edges) if e.lifecycle != EdgeLifecycle.PRUNED
        ]
        if not alive:
            return torch.empty(0, dtype=torch.long, device=self.activation_logit.device)
        alive_t = torch.tensor(alive, dtype=torch.long, device=self.activation_logit.device)
        if max_active_edges is None or len(alive) <= max_active_edges:
            return alive_t
        scores = self.activation_logit[alive_t]
        top_local = torch.topk(scores, max_active_edges).indices
        return alive_t[top_local]

    def propagate_sparse(
        self,
        node_states: torch.Tensor,          # (B, N, D)
        max_active_edges: int | None = None,
    ) -> torch.Tensor:
        """Execute ONLY the active edge subset via gather/scatter."""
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
            self.edges[ei].usage_count += 1
        return node_states + delta

    def prune_below(self, threshold: float = 0.05) -> int:
        """Mark weak low-activation edges DORMANT/PRUNED (never alters semantic_confidence)."""
        pruned = 0
        with torch.no_grad():
            for i, e in enumerate(self.edges):
                if e.lifecycle == EdgeLifecycle.PRUNED:
                    continue
                eff = abs(self.transmission_weight[i].item()) * torch.sigmoid(self.activation_logit[i]).item()
                if eff < threshold:
                    e.lifecycle = EdgeLifecycle.PRUNED
                    pruned += 1
        return pruned

    def reactivate_all(self) -> None:
        for e in self.edges:
            if e.lifecycle == EdgeLifecycle.PRUNED:
                e.lifecycle = EdgeLifecycle.CANDIDATE
