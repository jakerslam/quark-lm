"""Generalized factorized binding and factorized causal reasoning models (Genesis II)."""

import torch
from torch import nn
from torch.nn import functional as F

from concept.ontology.addressing import SemanticAddressTree
from concept.representations.primitives import HierarchicalPrimitiveEmbedding


class GeneralizedFactorizedConceptModel(nn.Module):
    """Variable-entity-count, variable-query-arity factorized role-filler matcher.

    For each entity slot e and each query primitive q_k:
        sim(e, q_k) = max_{p in entity_e} cos_sim(role(p), role(q_k))
    A slot matches iff ALL query primitives match inside that SAME slot e
    (differentiable product soft-AND across query arity Q).
    The scene matches iff EXISTS slot e that matches (max over E).
    """

    def __init__(self, tree: SemanticAddressTree, uid_to_idx: dict[str, int], dim: int = 64):
        super().__init__()
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.role_proj = nn.Linear(dim, dim, bias=False)
        self.scale = nn.Parameter(torch.tensor(8.0))
        self.bias = nn.Parameter(torch.tensor(-0.5))

    def forward(
        self,
        entity_prim_ids: torch.Tensor,   # (B, E, P)
        query_prim_ids: torch.Tensor,    # (B, Q)
        query_mask: torch.Tensor | None = None,  # (B, Q)
    ) -> torch.Tensor:
        e_vec = F.normalize(self.role_proj(self.prim_emb(entity_prim_ids)), dim=-1, eps=1e-6)  # (B, E, P, D)
        q_vec = F.normalize(self.role_proj(self.prim_emb(query_prim_ids)), dim=-1, eps=1e-6)   # (B, Q, D)

        # Pairwise cosine similarity between every primitive in entity e and every query prim q
        sim = torch.einsum("bepd,bqd->beqp", e_vec, q_vec)                                     # (B, E, Q, P)
        best_per_q = sim.max(dim=-1).values                                                    # (B, E, Q)
        match_p = torch.sigmoid(self.scale * (best_per_q + self.bias))                         # (B, E, Q)

        if query_mask is not None:
            m = query_mask.unsqueeze(1).float()
            # Masked positions contribute 1.0 (identity element for product AND)
            match_p = torch.where(m > 0.5, match_p, torch.ones_like(match_p))

        # Soft-AND across all query primitives inside the SAME entity slot e
        slot_p = match_p.prod(dim=-1)                                                          # (B, E)
        scene_p = slot_p.max(dim=-1).values.clamp(1e-5, 1.0 - 1e-5)
        logit = torch.logit(scene_p)
        return torch.stack((-logit, logit), dim=-1)


class FactorizedCausalConceptModel(nn.Module):
    """Per-primitive additive causal scoring (Regime B: learns reusable rules without rule labels).

    Unlike HierarchicalConceptModel's dense entangled GRUCell, each primitive p
    contributes independently to query q:
        logit(x, q) = bias(q) + sum_{p in x} gate(p, q) * contrib(p, q)
    Because contributions decompose additively over individual primitives, unseen
    combinations like (cylinder, elastic) generalize cleanly when each constituent
    primitive's causal role has been seen independently!
    """

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        num_queries: int,
        dim: int = 32,
    ):
        super().__init__()
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.query_emb = nn.Embedding(num_queries, dim)
        self.query_bias = nn.Embedding(num_queries, 1)
        nn.init.zeros_(self.query_bias.weight)
        self.contrib_net = nn.Sequential(
            nn.Linear(2 * dim, dim),
            nn.SiLU(),
            nn.Linear(dim, 1),
        )
        self.gate_net = nn.Sequential(
            nn.Linear(2 * dim, dim),
            nn.SiLU(),
            nn.Linear(dim, 1),
        )

    def forward(
        self, prim_ids: torch.Tensor, prim_mask: torch.Tensor, query_id: torch.Tensor
    ) -> torch.Tensor:
        p_vec = self.prim_emb(prim_ids)                        # (B, P, D)
        q_vec = self.query_emb(query_id).unsqueeze(1).expand_as(p_vec)
        pair = torch.cat((p_vec, q_vec), dim=-1)
        gate = torch.sigmoid(self.gate_net(pair)).squeeze(-1) * prim_mask.float()
        contrib = self.contrib_net(pair).squeeze(-1)
        logit = self.query_bias(query_id).squeeze(-1) + (gate * contrib).sum(dim=-1)
        return torch.stack((-logit, logit), dim=-1)
