"""Generalized factorized binding and factorized causal reasoning models (Genesis II/III)."""

import torch
from torch import nn
from torch.nn import functional as F

from concept.ontology.addressing import SemanticAddressTree
from concept.representations.primitives import HierarchicalPrimitiveEmbedding


VALID_AGGREGATORS = ("product", "min", "geom_mean", "log_space")


class GeneralizedFactorizedConceptModel(nn.Module):
    """Variable-entity-count, variable-query-arity factorized role-filler matcher.

    Supports explicit:
      - entity_mask (B, E): padded entities cannot match
      - prop_mask (B, E, P): padded/missing properties cannot match
      - query_mask (B, Q): padded query positions are identity
      - query_neg_mask (B, Q): negated query predicates (NOT p)
      - aggregator: "product", "min", "geom_mean", or "log_space" soft-AND
    """

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        dim: int = 64,
        aggregator: str = "product",
        temp_scale: float = 8.0,
    ):
        super().__init__()
        if aggregator not in VALID_AGGREGATORS:
            raise ValueError(f"aggregator must be one of {VALID_AGGREGATORS}")
        self.aggregator = aggregator
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.role_proj = nn.Linear(dim, dim, bias=False)
        self.scale = nn.Parameter(torch.tensor(float(temp_scale)))
        self.bias = nn.Parameter(torch.tensor(-0.5))

    def _aggregate_conjunction(
        self, match_p: torch.Tensor, q_valid: torch.Tensor | None
    ) -> torch.Tensor:
        """Aggregate per-query match probabilities (B, E, Q) -> slot score (B, E)."""
        eps = 1e-6
        if self.aggregator == "product":
            if q_valid is not None:
                match_p = torch.where(q_valid, match_p, torch.ones_like(match_p))
            return match_p.prod(dim=-1)
        if self.aggregator == "min":
            if q_valid is not None:
                match_p = torch.where(q_valid, match_p, torch.ones_like(match_p))
            return match_p.min(dim=-1).values
        if self.aggregator == "geom_mean":
            log_p = torch.log(match_p.clamp(min=eps))
            if q_valid is not None:
                w = q_valid.float()
                denom = w.sum(dim=-1).clamp(min=1.0)
                return torch.exp((log_p * w).sum(dim=-1) / denom)
            return torch.exp(log_p.mean(dim=-1))
        # log_space: calibrated soft-AND with log-sum-exp-free damped sum of log probabilities
        log_p = torch.log(match_p.clamp(min=eps))
        if q_valid is not None:
            w = q_valid.float()
            n_q = w.sum(dim=-1).clamp(min=1.0)
            # Mild sqrt normalization keeps gradients healthy across Q=1..8+
            return torch.exp((log_p * w).sum(dim=-1) / torch.sqrt(n_q))
        n_q = float(match_p.size(-1))
        return torch.exp(log_p.sum(dim=-1) / (n_q**0.5))

    def forward(
        self,
        entity_prim_ids: torch.Tensor,              # (B, E, P)
        query_prim_ids: torch.Tensor,               # (B, Q)
        query_mask: torch.Tensor | None = None,     # (B, Q)
        entity_mask: torch.Tensor | None = None,    # (B, E)
        prop_mask: torch.Tensor | None = None,      # (B, E, P)
        query_neg_mask: torch.Tensor | None = None, # (B, Q)
    ) -> torch.Tensor:
        e_vec = F.normalize(self.role_proj(self.prim_emb(entity_prim_ids)), dim=-1, eps=1e-6)
        q_vec = F.normalize(self.role_proj(self.prim_emb(query_prim_ids)), dim=-1, eps=1e-6)

        # Pairwise cosine similarity between every primitive in entity e and every query prim q
        sim = torch.einsum("bepd,bqd->beqp", e_vec, q_vec)  # (B, E, Q, P)
        if prop_mask is not None:
            pm = prop_mask.unsqueeze(2) > 0.5               # (B, E, 1, P)
            sim = sim.masked_fill(~pm, -1e4)
        best_per_q = sim.max(dim=-1).values                 # (B, E, Q)
        match_p = torch.sigmoid(self.scale * (best_per_q + self.bias))

        # Handle explicit negated query predicates (NOT q)
        if query_neg_mask is not None:
            neg_m = query_neg_mask.unsqueeze(1) > 0.5
            match_p = torch.where(neg_m, 1.0 - match_p, match_p)

        q_valid = (query_mask.unsqueeze(1) > 0.5) if query_mask is not None else None
        slot_p = self._aggregate_conjunction(match_p, q_valid)  # (B, E)

        # Padded entities cannot satisfy a query
        if entity_mask is not None:
            em = entity_mask > 0.5
            slot_p = torch.where(em, slot_p, torch.zeros_like(slot_p))

        scene_p = slot_p.max(dim=-1).values

        # Empty queries (no valid query tokens) deterministically return False (p ~ 0)
        if query_mask is not None:
            has_q = (query_mask > 0.5).any(dim=-1)
            scene_p = torch.where(has_q, scene_p, torch.zeros_like(scene_p))

        scene_p = scene_p.clamp(1e-5, 1.0 - 1e-5)
        logit = torch.logit(scene_p)
        return torch.stack((-logit, logit), dim=-1)


class FactorizedCausalConceptModel(nn.Module):
    """Per-primitive additive causal scoring (Regime B baseline from Genesis II)."""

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
        p_vec = self.prim_emb(prim_ids)
        q_vec = self.query_emb(query_id).unsqueeze(1).expand_as(p_vec)
        pair = torch.cat((p_vec, q_vec), dim=-1)
        gate = torch.sigmoid(self.gate_net(pair)).squeeze(-1) * prim_mask.float()
        contrib = self.contrib_net(pair).squeeze(-1)
        logit = self.query_bias(query_id).squeeze(-1) + (gate * contrib).sum(dim=-1)
        return torch.stack((-logit, logit), dim=-1)
