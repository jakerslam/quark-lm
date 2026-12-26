"""Spectral embedding initialization from training-corpus co-occurrence SVD."""

import torch


@torch.no_grad()
def spectral_embedding_init(
    token_ids: torch.Tensor,
    vocab_size: int,
    emb_dim: int,
    window: int = 4,
    max_tokens: int = 200_000,
) -> torch.Tensor:
    """Compute rank-`emb_dim` PPMI SVD embedding matrix strictly from training tokens."""
    flat = token_ids.reshape(-1)[:max_tokens].cpu()
    cooc = torch.zeros((vocab_size, vocab_size), dtype=torch.float32)
    for offset in range(1, window + 1):
        if flat.numel() <= offset:
            break
        src = flat[:-offset]
        dst = flat[offset:]
        cooc.index_put_((src, dst), torch.ones_like(src, dtype=torch.float32), accumulate=True)
        cooc.index_put_((dst, src), torch.ones_like(src, dtype=torch.float32), accumulate=True)
    # Log-transformed PPMI-style smoothing
    mat = torch.log1p(cooc)
    k = min(emb_dim, vocab_size - 1)
    u, s, _ = torch.svd_lowrank(mat, q=k)
    emb = u * s.sqrt().unsqueeze(0)
    if emb.size(1) < emb_dim:
        pad = torch.randn(vocab_size, emb_dim - emb.size(1)) * 0.02
        emb = torch.cat((emb, pad), dim=1)
    # Normalize variance to match standard std=0.02 scale
    std = emb.std().clamp(min=1e-6)
    return emb * (0.02 / std)
