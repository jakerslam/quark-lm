"""Flat vs Hierarchical ancestral primitive embeddings."""

import torch
from torch import nn

from concept.ontology.addressing import SemanticAddressTree


class FlatPrimitiveEmbedding(nn.Module):
    """Standard flat embedding table per primitive (neural control)."""

    def __init__(self, num_primitives: int, dim: int):
        super().__init__()
        self.emb = nn.Embedding(num_primitives, dim)
        nn.init.normal_(self.emb.weight, mean=0.0, std=0.02)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        return self.emb(ids)


class HierarchicalPrimitiveEmbedding(nn.Module):
    """Additive ancestral embedding: E(node) = E(root) + ... + E(parent) + E(node)."""

    def __init__(self, tree: SemanticAddressTree, uid_to_idx: dict[str, int], dim: int):
        super().__init__()
        num_prims = len(uid_to_idx)
        self.emb = nn.Embedding(num_prims, dim)
        nn.init.normal_(self.emb.weight, mean=0.0, std=0.02)

        # Precompute ancestor index chains padded with -1.
        chains: list[list[int]] = [[] for _ in range(num_prims)]
        max_len = 1
        for uid, idx in uid_to_idx.items():
            ancs = [uid_to_idx[p.uid] for p in tree.ancestors(uid) if p.uid in uid_to_idx]
            chain = [*ancs, idx]
            chains[idx] = chain
            max_len = max(max_len, len(chain))

        anc_table = torch.full((num_prims, max_len), 0, dtype=torch.long)
        anc_mask = torch.zeros((num_prims, max_len), dtype=torch.float32)
        for idx, chain in enumerate(chains):
            for j, aidx in enumerate(chain):
                anc_table[idx, j] = aidx
                anc_mask[idx, j] = 1.0
        self.register_buffer("anc_table", anc_table)
        self.register_buffer("anc_mask", anc_mask)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        anc_ids = self.anc_table[ids]                 # (..., depth)
        mask = self.anc_mask[ids].unsqueeze(-1)       # (..., depth, 1)
        vecs = self.emb(anc_ids) * mask
        counts = mask.sum(dim=-2).clamp(min=1.0)
        return vecs.sum(dim=-2) / counts.sqrt()
