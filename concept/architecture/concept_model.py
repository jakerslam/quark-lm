"""Trainable Quark Concept neural controllers (Flat, Hierarchical, Bound Recurrent)."""

import torch
from torch import nn
from torch.nn import functional as F

from concept.ontology.addressing import SemanticAddressTree
from concept.representations.binding import SlotBindingEncoder
from concept.representations.primitives import FlatPrimitiveEmbedding, HierarchicalPrimitiveEmbedding


class FlatConceptModel(nn.Module):
    """Variant D: Flat primitive embeddings + query-gated pooling + MLP."""

    def __init__(self, num_primitives: int, num_queries: int, dim: int = 64):
        super().__init__()
        self.prim_emb = FlatPrimitiveEmbedding(num_primitives, dim)
        self.query_emb = nn.Embedding(num_queries, dim)
        self.attn_proj = nn.Linear(2 * dim, 1)
        self.classifier = nn.Sequential(
            nn.Linear(2 * dim, dim),
            nn.SiLU(),
            nn.Linear(dim, dim),
            nn.SiLU(),
            nn.Linear(dim, 2),
        )

    def forward(
        self, prim_ids: torch.Tensor, prim_mask: torch.Tensor, query_id: torch.Tensor
    ) -> torch.Tensor:
        # prim_ids: (B, P), query_id: (B,)
        p_vecs = self.prim_emb(prim_ids)                        # (B, P, D)
        q_vec = self.query_emb(query_id)                        # (B, D)
        q_exp = q_vec.unsqueeze(1).expand_as(p_vecs)
        scores = self.attn_proj(torch.cat((p_vecs, q_exp), dim=-1)).squeeze(-1)
        scores = scores.masked_fill(~prim_mask.bool(), -1e4)
        weights = F.softmax(scores, dim=-1).unsqueeze(-1)
        pooled = (weights * p_vecs).sum(dim=1)
        return self.classifier(torch.cat((pooled, q_vec), dim=-1))


class HierarchicalConceptModel(nn.Module):
    """Variant E/H: Ancestral primitive embeddings + adaptive gating + recurrent refinement."""

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        num_queries: int,
        dim: int = 64,
        recur_steps: int = 3,
    ):
        super().__init__()
        self.recur_steps = recur_steps
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.query_emb = nn.Embedding(num_queries, dim)
        self.gate_proj = nn.Linear(2 * dim, 1)
        self.step_cell = nn.GRUCell(dim, dim)
        self.norm = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, 2)

    def forward(
        self, prim_ids: torch.Tensor, prim_mask: torch.Tensor, query_id: torch.Tensor
    ) -> torch.Tensor:
        p_vecs = self.prim_emb(prim_ids)
        q_vec = self.query_emb(query_id)
        q_exp = q_vec.unsqueeze(1).expand_as(p_vecs)
        # Adaptive selective primitive activation gate
        gates = torch.sigmoid(self.gate_proj(torch.cat((p_vecs, q_exp), dim=-1))).squeeze(-1)
        gates = gates * prim_mask.float()
        active_repr = (gates.unsqueeze(-1) * p_vecs).sum(dim=1) / gates.sum(dim=1, keepdim=True).clamp(min=1.0)
        state = q_vec
        for _ in range(self.recur_steps):
            state = self.norm(self.step_cell(active_repr, state))
        return self.head(state)


class BoundConceptModel(nn.Module):
    """Variant F: Explicit entity-slot binding + query-conditioned attention + recurrence."""

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        dim: int = 64,
        recur_steps: int = 2,
    ):
        super().__init__()
        self.recur_steps = recur_steps
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.binder = SlotBindingEncoder(dim)
        self.step_cell = nn.GRUCell(dim, dim)
        self.norm = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, 2)

    def forward(
        self,
        slot_shape_ids: torch.Tensor,   # (B, E)
        slot_attr_ids: torch.Tensor,    # (B, E, K)
        slot_attr_mask: torch.Tensor,   # (B, E, K)
        query_ids: torch.Tensor,        # (B, Q)
    ) -> torch.Tensor:
        shape_vecs = self.prim_emb(slot_shape_ids)
        attr_vecs = self.prim_emb(slot_attr_ids)
        slot_reprs = self.binder.encode_entities(shape_vecs, attr_vecs, slot_attr_mask)  # (B, E, D)

        # Bind query shape + color through the SAME binder so swapped pairs cannot match!
        q_shape = self.prim_emb(query_ids[:, 0:1])                                       # (B, 1, D)
        q_color = self.prim_emb(query_ids[:, 1:2]).unsqueeze(2)                          # (B, 1, 1, D)
        q_mask = torch.ones((query_ids.size(0), 1, 1), device=query_ids.device)
        q_bound = self.binder.encode_entities(q_shape, q_color, q_mask).squeeze(1)       # (B, D)

        state = q_bound
        for _ in range(self.recur_steps):
            slot_scores = (slot_reprs * state.unsqueeze(1)).sum(dim=-1, keepdim=True) / (slot_reprs.size(-1) ** 0.5)
            weights = F.softmax(slot_scores, dim=1)
            ctx = (weights * slot_reprs).sum(dim=1)
            state = self.norm(self.step_cell(ctx + q_bound, state))
        # Compare each bound entity slot directly against the bound query representation.
        slot_match = slot_reprs * state.unsqueeze(1)                                     # (B, E, D)
        return self.head(slot_match.max(dim=1).values)


class FactorizedBoundConceptModel(nn.Module):
    """Factorized role-filler concept matcher (no joint pair MLP).

    Computes independent shape and attribute similarities inside each entity slot,
    combines them with a differentiable soft-AND within each slot, and takes max
    over entity slots — structurally preventing cross-entity swapping and joint
    pair memorization.
    """

    def __init__(self, tree: SemanticAddressTree, uid_to_idx: dict[str, int], dim: int = 64):
        super().__init__()
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.role_proj = nn.Linear(dim, dim, bias=False)
        self.scale = nn.Parameter(torch.tensor(8.0))
        self.bias = nn.Parameter(torch.tensor(-0.5))

    def forward(
        self,
        slot_shape_ids: torch.Tensor,   # (B, E)
        slot_attr_ids: torch.Tensor,    # (B, E, K)
        slot_attr_mask: torch.Tensor,   # (B, E, K)
        query_ids: torch.Tensor,        # (B, 2) -> (query_shape, query_color)
    ) -> torch.Tensor:
        s_vec = F.normalize(self.role_proj(self.prim_emb(slot_shape_ids)), dim=-1, eps=1e-6)   # (B, E, D)
        a_vec = F.normalize(self.role_proj(self.prim_emb(slot_attr_ids)), dim=-1, eps=1e-6)    # (B, E, K, D)
        qs = F.normalize(self.role_proj(self.prim_emb(query_ids[:, 0])), dim=-1, eps=1e-6)     # (B, D)
        qc = F.normalize(self.role_proj(self.prim_emb(query_ids[:, 1])), dim=-1, eps=1e-6)     # (B, D)

        shape_sim = (s_vec * qs.unsqueeze(1)).sum(dim=-1)                                      # (B, E)
        attr_sim = (a_vec * qc.unsqueeze(1).unsqueeze(2)).sum(dim=-1)                          # (B, E, K)
        attr_sim = attr_sim.masked_fill(~slot_attr_mask.bool(), -1e4).max(dim=-1).values       # (B, E)

        # Differentiable soft-AND within each entity slot; max across entity slots.
        shape_p = torch.sigmoid(self.scale * (shape_sim + self.bias))
        attr_p = torch.sigmoid(self.scale * (attr_sim + self.bias))
        scene_p = (shape_p * attr_p).max(dim=1).values.clamp(1e-5, 1.0 - 1e-5)
        logit = torch.logit(scene_p)
        return torch.stack((-logit, logit), dim=-1)
