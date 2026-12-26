"""Standalone Phase 2 research modules for quark-lm.

Kept separate from the baseline dense transformer in `model.py` so each
mechanism can be tested, benchmarked, and ablated independently:
- HashedNGramEmbedding: strictly causal bigram/trigram multi-hash embeddings
- EngramMemory: Engram-inspired conditional memory with retrieval gating
- ContentAttentionResidual: per-token content-dependent depth attention
- UNetSkipGate: learnable scalar or channel-wise skip gate for layer pairing
"""

import torch
from torch import nn
from torch.nn import functional as F


def _causal_ngram_hashes(
    token_ids: torch.Tensor,
    order: int,
    num_buckets: int,
    seed: int = 1,
) -> torch.Tensor:
    """Compute strictly causal deterministic hashes for adjacent n-grams."""
    if order < 2:
        raise ValueError("n-gram order must be at least 2")
    batch_size, seq_len = token_ids.shape
    primes = (1000003, 1000033, 1000037, 1000039, 1000081)
    h = torch.full((batch_size, seq_len), seed, dtype=torch.long, device=token_ids.device)
    for shift in range(order):
        if shift == 0:
            shifted = token_ids
        else:
            pad = torch.zeros((batch_size, shift), dtype=torch.long, device=token_ids.device)
            shifted = torch.cat((pad, token_ids[:, :-shift]), dim=1)
        h = (h * primes[shift % len(primes)] + shifted + 1) % num_buckets
    return h


class HashedNGramEmbedding(nn.Module):
    """Causal multi-hash bigram/trigram embedding with context-dependent injection gate."""

    def __init__(
        self,
        n_embd: int,
        num_buckets: int = 8192,
        orders: tuple[int, ...] = (2, 3),
        n_hashes: int = 2,
    ):
        super().__init__()
        self.n_embd = n_embd
        self.num_buckets = num_buckets
        self.orders = orders
        self.n_hashes = n_hashes
        total_tables = len(orders) * n_hashes
        self.tables = nn.ModuleList(
            [nn.Embedding(num_buckets, n_embd) for _ in range(total_tables)]
        )
        for tbl in self.tables:
            nn.init.normal_(tbl.weight, mean=0.0, std=0.02 / (total_tables**0.5))
        self.gate = nn.Linear(n_embd, 1, bias=True)
        nn.init.zeros_(self.gate.weight)
        nn.init.constant_(self.gate.bias, -2.0)

    def forward(self, token_ids: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        emb = torch.zeros_like(x)
        idx = 0
        for order in self.orders:
            for h_i in range(self.n_hashes):
                buckets = _causal_ngram_hashes(
                    token_ids, order=order, num_buckets=self.num_buckets, seed=17 * order + h_i * 31 + 1
                )
                emb = emb + self.tables[idx](buckets)
                idx += 1
        gate = torch.sigmoid(self.gate(x))
        return x + gate * emb

    @torch.no_grad()
    def collision_rate(self, token_ids: torch.Tensor, order: int = 2) -> float:
        """Estimate bucket collision fraction across unique n-grams in token_ids."""
        flat = token_ids.reshape(-1)
        if flat.numel() < order:
            return 0.0
        ngrams = {tuple(flat[i : i + order].tolist()) for i in range(flat.numel() - order + 1)}
        if not ngrams:
            return 0.0
        seen_buckets = set()
        for ng in ngrams:
            h = 17 * order + 1
            for s, tok in enumerate(reversed(ng)):
                h = (h * (1000003 + 30 * s) + tok + 1) % self.num_buckets
            seen_buckets.add(h)
        return 1.0 - (len(seen_buckets) / len(ngrams))


class EngramMemory(nn.Module):
    """Engram-inspired conditional memory with deterministic addressing and gated retrieval."""

    def __init__(self, n_embd: int, mem_dim: int = 128, num_slots: int = 16384, order: int = 3):
        super().__init__()
        self.num_slots = num_slots
        self.order = order
        self.memory = nn.Embedding(num_slots, mem_dim)
        nn.init.normal_(self.memory.weight, mean=0.0, std=0.02)
        self.key_proj = nn.Linear(mem_dim, n_embd, bias=False)
        self.val_proj = nn.Linear(mem_dim, n_embd, bias=False)
        self.query_norm = nn.RMSNorm(n_embd)
        self.key_norm = nn.RMSNorm(n_embd)
        self.scale = n_embd**-0.5

    def forward(self, token_ids: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        slots = _causal_ngram_hashes(token_ids, order=self.order, num_buckets=self.num_slots, seed=97)
        mem = self.memory(slots)
        q = self.query_norm(x)
        k = self.key_norm(self.key_proj(mem))
        gate = torch.sigmoid((q * k).sum(dim=-1, keepdim=True) * self.scale)
        return x + gate * self.val_proj(mem)


class ContentAttentionResidual(nn.Module):
    """Per-token content-dependent Attention Residuals over preceding layer outputs."""

    def __init__(self, n_embd: int):
        super().__init__()
        self.query = nn.Parameter(torch.zeros(n_embd))
        self.norm = nn.RMSNorm(n_embd)
        self.scale = n_embd**-0.5

    def forward(self, history: list[torch.Tensor]) -> torch.Tensor:
        # history: list of (B, T, C) tensors -> stacked (B, T, L, C)
        stacked = torch.stack(history, dim=2)
        keys = self.norm(stacked)
        scores = torch.einsum("btlc,c->btl", keys, self.query) * self.scale
        weights = F.softmax(scores, dim=-1).unsqueeze(-1)
        return (weights * stacked).sum(dim=2)


class UNetSkipGate(nn.Module):
    """Learned scalar or channel-wise skip connection between paired layers."""

    def __init__(self, n_embd: int, channel_wise: bool = True):
        super().__init__()
        shape = (1, 1, n_embd) if channel_wise else (1, 1, 1)
        self.alpha = nn.Parameter(torch.zeros(shape))

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        return x + self.alpha * skip
