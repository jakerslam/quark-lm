"""A small decoder-only transformer language model implemented in PyTorch."""

import torch
from torch import nn
from torch.nn import functional as F


def precompute_rope_freqs(
    head_size: int, block_size: int, base: float = 10000.0
) -> tuple[torch.Tensor, torch.Tensor]:
    if head_size % 2 != 0:
        raise ValueError("head_size must be even for RoPE")
    inv_freq = 1.0 / (base ** (torch.arange(0, head_size, 2).float() / head_size))
    positions = torch.arange(block_size).float()
    angles = torch.outer(positions, inv_freq)
    return angles.cos(), angles.sin()


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    # x: (batch, n_head, seq_len, head_size)
    # cos, sin: (seq_len, head_size // 2) -> broadcast to (1, 1, seq_len, head_size // 2)
    cos = cos.unsqueeze(0).unsqueeze(0).to(x.dtype)
    sin = sin.unsqueeze(0).unsqueeze(0).to(x.dtype)
    x_even = x[..., 0::2]
    x_odd = x[..., 1::2]
    rotated_even = x_even * cos - x_odd * sin
    rotated_odd = x_even * sin + x_odd * cos
    return torch.stack((rotated_even, rotated_odd), dim=-1).flatten(-2)


class CausalSelfAttention(nn.Module):
    def __init__(
        self,
        n_embd: int,
        n_head: int,
        block_size: int,
        dropout: float,
        n_kv_head: int | None = None,
    ):
        super().__init__()
        if n_embd % n_head != 0:
            raise ValueError("n_embd must be divisible by n_head")
        n_kv_head = n_head if n_kv_head is None else n_kv_head
        if n_head % n_kv_head != 0:
            raise ValueError("n_head must be divisible by n_kv_head")

        self.n_head = n_head
        self.n_kv_head = n_kv_head
        self.kv_repeats = n_head // n_kv_head
        self.head_size = n_embd // n_head
        self.q_proj = nn.Linear(n_embd, n_head * self.head_size, bias=False)
        self.k_proj = nn.Linear(n_embd, n_kv_head * self.head_size, bias=False)
        self.v_proj = nn.Linear(n_embd, n_kv_head * self.head_size, bias=False)
        self.projection = nn.Linear(n_embd, n_embd, bias=False)
        self.dropout = dropout
        self.residual_dropout = nn.Dropout(dropout)

    def forward(
        self, x: torch.Tensor, rope_cos: torch.Tensor, rope_sin: torch.Tensor
    ) -> torch.Tensor:
        batch_size, sequence_length, n_embd = x.shape
        q = self.q_proj(x).view(batch_size, sequence_length, self.n_head, self.head_size).transpose(1, 2)
        k = self.k_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.head_size).transpose(1, 2)
        v = self.v_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.head_size).transpose(1, 2)

        q = apply_rope(q, rope_cos, rope_sin)
        k = apply_rope(k, rope_cos, rope_sin)

        if self.kv_repeats > 1:
            k = k.repeat_interleave(self.kv_repeats, dim=1)
            v = v.repeat_interleave(self.kv_repeats, dim=1)

        attended = F.scaled_dot_product_attention(
            q,
            k,
            v,
            dropout_p=self.dropout if self.training else 0.0,
            is_causal=True,
        )

        attended = attended.transpose(1, 2).contiguous().view(batch_size, sequence_length, n_embd)
        return self.residual_dropout(self.projection(attended))


class FeedForward(nn.Module):
    """SwiGLU feed-forward network (Llama-style gated MLP)."""

    def __init__(self, n_embd: int, dropout: float):
        super().__init__()
        # Use ~8/3 * n_embd (rounded up to a multiple of 64) to match the parameter
        # count of a standard 4x two-layer MLP.
        hidden_dim = int(8 * n_embd / 3)
        hidden_dim = ((hidden_dim + 63) // 64) * 64
        self.gate_proj = nn.Linear(n_embd, hidden_dim, bias=False)
        self.up_proj = nn.Linear(n_embd, hidden_dim, bias=False)
        self.down_proj = nn.Linear(hidden_dim, n_embd, bias=False)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x)))


class TransformerBlock(nn.Module):
    def __init__(
        self,
        n_embd: int,
        n_head: int,
        block_size: int,
        dropout: float,
        n_kv_head: int | None = None,
    ):
        super().__init__()
        self.attention_norm = nn.RMSNorm(n_embd)
        self.attention = CausalSelfAttention(n_embd, n_head, block_size, dropout, n_kv_head)
        self.feed_forward_norm = nn.RMSNorm(n_embd)
        self.feed_forward = FeedForward(n_embd, dropout)

    def forward(
        self, x: torch.Tensor, rope_cos: torch.Tensor, rope_sin: torch.Tensor
    ) -> torch.Tensor:
        x = x + self.attention(self.attention_norm(x), rope_cos, rope_sin)
        return x + self.feed_forward(self.feed_forward_norm(x))


class GPTLanguageModel(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        block_size: int = 128,
        n_embd: int = 128,
        n_head: int = 4,
        n_layer: int = 4,
        dropout: float = 0.1,
        n_kv_head: int | None = None,
        n_recur: int = 1,
    ):
        super().__init__()
        if n_recur < 1:
            raise ValueError("n_recur must be at least 1")
        self.block_size = block_size
        self.n_recur = n_recur
        self.token_embedding = nn.Embedding(vocab_size, n_embd)
        self.blocks = nn.ModuleList(
            [
                TransformerBlock(n_embd, n_head, block_size, dropout, n_kv_head)
                for _ in range(n_layer)
            ]
        )
        rope_cos, rope_sin = precompute_rope_freqs(n_embd // n_head, block_size)
        self.register_buffer("rope_cos", rope_cos, persistent=False)
        self.register_buffer("rope_sin", rope_sin, persistent=False)
        self.final_norm = nn.RMSNorm(n_embd)
        self.language_model_head = nn.Linear(n_embd, vocab_size, bias=False)
        self.language_model_head.weight = self.token_embedding.weight
        self.apply(self._initialize_weights)

    @staticmethod
    def _initialize_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(
        self, token_ids: torch.Tensor, targets: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        _, sequence_length = token_ids.shape
        if sequence_length > self.block_size:
            raise ValueError(f"sequence length exceeds context size {self.block_size}")

        x = self.token_embedding(token_ids)
        rope_cos = self.rope_cos[:sequence_length]
        rope_sin = self.rope_sin[:sequence_length]
        for _ in range(self.n_recur):
            for block in self.blocks:
                x = block(x, rope_cos, rope_sin)
        logits = self.language_model_head(self.final_norm(x))

        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        token_ids: torch.Tensor,
        max_new_tokens: int,
        temperature: float = 0.8,
        top_k: int | None = 40,
    ) -> torch.Tensor:
        if temperature <= 0:
            raise ValueError("temperature must be greater than zero")

        for _ in range(max_new_tokens):
            context = token_ids[:, -self.block_size :]
            logits, _ = self(context)
            next_logits = logits[:, -1, :] / temperature
            if top_k is not None:
                k = min(top_k, next_logits.size(-1))
                threshold = torch.topk(next_logits, k).values[:, [-1]]
                next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
            probabilities = F.softmax(next_logits, dim=-1)
            next_token = torch.multinomial(probabilities, num_samples=1)
            token_ids = torch.cat((token_ids, next_token), dim=1)
        return token_ids

