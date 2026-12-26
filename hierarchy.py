"""Hierarchical sequence compression (Phase 7: static patch & dynamic boundary).

Implements strictly causal sequence compression so expensive global layers
operate on shorter latent patch sequences while preserving token-level alignment
with zero future-token leakage.
"""

import torch
from torch import nn
from torch.nn import functional as F

from model import TransformerBlock, precompute_rope_freqs


class StaticPatchLM(nn.Module):
    """Causal fixed-size patch compressor -> global patch core -> local token head."""

    def __init__(
        self,
        vocab_size: int,
        block_size: int = 256,
        patch_size: int = 4,
        n_embd: int = 128,
        n_head: int = 4,
        n_local_layers: int = 1,
        n_global_layers: int = 2,
        dropout: float = 0.0,
    ):
        super().__init__()
        if patch_size not in (1, 2, 4, 8):
            raise ValueError("patch_size must be 1, 2, 4, or 8")
        self.vocab_size = vocab_size
        self.block_size = block_size
        self.patch_size = patch_size
        self.n_embd = n_embd

        self.token_embedding = nn.Embedding(vocab_size, n_embd)
        self.local_blocks = nn.ModuleList(
            [TransformerBlock(n_embd, n_head, block_size, dropout) for _ in range(n_local_layers)]
        )
        self.patch_proj = nn.Linear(patch_size * n_embd, n_embd, bias=False) if patch_size > 1 else nn.Identity()
        self.global_blocks = nn.ModuleList(
            [TransformerBlock(n_embd, n_head, max(1, block_size // patch_size), dropout) for _ in range(n_global_layers)]
        )
        self.final_norm = nn.RMSNorm(n_embd)
        self.lm_head = nn.Linear(n_embd, vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight

        local_cos, local_sin = precompute_rope_freqs(n_embd // n_head, block_size)
        global_cos, global_sin = precompute_rope_freqs(n_embd // n_head, max(1, block_size // patch_size) + 2)
        self.register_buffer("local_cos", local_cos, persistent=False)
        self.register_buffer("local_sin", local_sin, persistent=False)
        self.register_buffer("global_cos", global_cos, persistent=False)
        self.register_buffer("global_sin", global_sin, persistent=False)

    def forward(
        self, token_ids: torch.Tensor, targets: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        B, T = token_ids.shape
        x = self.token_embedding(token_ids)
        lcos, lsin = self.local_cos[:T], self.local_sin[:T]
        for blk in self.local_blocks:
            x, _, _ = blk(x, lcos, lsin)

        P = self.patch_size
        if P > 1 and T >= P:
            n_full = T // P
            # Strictly causal: each patch k summarizes tokens [k*P .. (k+1)*P - 1],
            # and is shifted right by 1 patch before broadcasting to tokens in patch k+1
            # so token t never sees future tokens within its own or later patches!
            patch_in = x[:, : n_full * P].reshape(B, n_full, P * self.n_embd)
            latents = self.patch_proj(patch_in)
            gcos, gsin = self.global_cos[:n_full], self.global_sin[:n_full]
            for blk in self.global_blocks:
                latents, _, _ = blk(latents, gcos, gsin)
            shifted = torch.cat((latents.new_zeros((B, 1, self.n_embd)), latents[:, :-1]), dim=1)
            broadcast = shifted.repeat_interleave(P, dim=1)
            if T > n_full * P:
                rem = T - n_full * P
                tail = latents[:, -1:].expand(B, rem, self.n_embd)
                broadcast = torch.cat((broadcast, tail), dim=1)
            x = x + broadcast
        elif P == 1:
            gcos, gsin = self.global_cos[:T], self.global_sin[:T]
            for blk in self.global_blocks:
                x, _, _ = blk(x, gcos, gsin)

        logits = self.lm_head(self.final_norm(x))
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.reshape(-1, self.vocab_size), targets.reshape(-1), ignore_index=-100)
        return logits, loss


class DynamicBoundaryCompressor(nn.Module):
    """Causal adjacent-similarity & learned boundary predictor (H-Net/BLT inspired)."""

    def __init__(self, n_embd: int, target_rate: float = 0.25):
        super().__init__()
        self.target_rate = target_rate
        self.boundary_proj = nn.Linear(2 * n_embd, 1, bias=True)
        nn.init.zeros_(self.boundary_proj.weight)
        nn.init.constant_(self.boundary_proj.bias, -1.0)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        # x: (B, T, C) -> causal boundary probs p_t using (x_{t-1}, x_t) only.
        prev = torch.cat((x.new_zeros((x.size(0), 1, x.size(2))), x[:, :-1]), dim=1)
        probs = torch.sigmoid(self.boundary_proj(torch.cat((prev, x), dim=-1))).squeeze(-1)
        # Compression penalty encouraging target_rate average boundary density.
        rate_loss = (probs.mean() - self.target_rate).square()
        # Gated causal pooling representation weighted by boundary probability.
        pooled = x * probs.unsqueeze(-1)
        return pooled, probs, rate_loss
