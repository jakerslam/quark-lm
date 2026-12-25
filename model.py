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
        use_qk_norm: bool = True,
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
        self.use_qk_norm = use_qk_norm
        self.q_proj = nn.Linear(n_embd, n_head * self.head_size, bias=False)
        self.k_proj = nn.Linear(n_embd, n_kv_head * self.head_size, bias=False)
        self.v_proj = nn.Linear(n_embd, n_kv_head * self.head_size, bias=False)
        self.projection = nn.Linear(n_embd, n_embd, bias=False)
        if use_qk_norm:
            self.q_norm = nn.RMSNorm(self.head_size)
            self.k_norm = nn.RMSNorm(self.head_size)
        self.dropout = dropout
        self.residual_dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        rope_cos: torch.Tensor,
        rope_sin: torch.Tensor,
        kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor]]:
        batch_size, sequence_length, n_embd = x.shape
        q = self.q_proj(x).view(batch_size, sequence_length, self.n_head, self.head_size).transpose(1, 2)
        k = self.k_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.head_size).transpose(1, 2)
        v = self.v_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.head_size).transpose(1, 2)

        if self.use_qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)

        q = apply_rope(q, rope_cos, rope_sin)
        k = apply_rope(k, rope_cos, rope_sin)

        if kv_cache is not None:
            past_k, past_v = kv_cache
            k = torch.cat((past_k, k), dim=2)
            v = torch.cat((past_v, v), dim=2)
        new_cache = (k, v)

        if self.kv_repeats > 1:
            k_attn = k.repeat_interleave(self.kv_repeats, dim=1)
            v_attn = v.repeat_interleave(self.kv_repeats, dim=1)
        else:
            k_attn, v_attn = k, v

        is_causal = kv_cache is None and sequence_length > 1
        attended = F.scaled_dot_product_attention(
            q,
            k_attn,
            v_attn,
            dropout_p=self.dropout if self.training else 0.0,
            is_causal=is_causal,
        )

        attended = attended.transpose(1, 2).contiguous().view(batch_size, sequence_length, n_embd)
        return self.residual_dropout(self.projection(attended)), new_cache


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


class MoELayer(nn.Module):
    """Sparse Mixture-of-Experts layer with top-k routing over SwiGLU experts."""

    def __init__(self, n_embd: int, dropout: float, n_experts: int, top_k: int = 2):
        super().__init__()
        if top_k < 1 or top_k > n_experts:
            raise ValueError("top_k must be between 1 and n_experts")
        self.n_experts = n_experts
        self.top_k = top_k
        self.router = nn.Linear(n_embd, n_experts, bias=False)
        self.experts = nn.ModuleList([FeedForward(n_embd, dropout) for _ in range(n_experts)])
        self.aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        orig_shape = x.shape
        flat_x = x.reshape(-1, orig_shape[-1])
        logits = self.router(flat_x)
        probs = F.softmax(logits, dim=-1)
        top_vals, top_idx = torch.topk(logits, self.top_k, dim=-1)
        top_weights = F.softmax(top_vals, dim=-1)

        # Switch-style auxiliary load-balancing loss to prevent router collapse:
        # encourages uniform token routing across all experts.
        if self.training:
            one_hot = F.one_hot(top_idx, num_classes=self.n_experts).float()
            tokens_per_expert = one_hot.sum(dim=1).mean(dim=0) / self.top_k
            mean_prob_per_expert = probs.mean(dim=0)
            self.aux_loss = self.n_experts * torch.sum(tokens_per_expert * mean_prob_per_expert)
        else:
            self.aux_loss = None

        output = torch.zeros_like(flat_x)
        for expert_id, expert in enumerate(self.experts):
            mask = top_idx == expert_id
            if not mask.any():
                continue
            token_idx, slot_idx = torch.where(mask)
            expert_out = expert(flat_x[token_idx])
            output.index_add_(0, token_idx, expert_out * top_weights[token_idx, slot_idx].unsqueeze(-1))
        return output.reshape(orig_shape)


class TransformerBlock(nn.Module):
    def __init__(
        self,
        n_embd: int,
        n_head: int,
        block_size: int,
        dropout: float,
        n_kv_head: int | None = None,
        use_qk_norm: bool = True,
        n_experts: int = 1,
        top_k_experts: int = 2,
    ):
        super().__init__()
        self.attention_norm = nn.RMSNorm(n_embd)
        self.attention = CausalSelfAttention(
            n_embd, n_head, block_size, dropout, n_kv_head, use_qk_norm
        )
        self.feed_forward_norm = nn.RMSNorm(n_embd)
        if n_experts > 1:
            self.feed_forward = MoELayer(n_embd, dropout, n_experts, top_k_experts)
        else:
            self.feed_forward = FeedForward(n_embd, dropout)

    def forward(
        self,
        x: torch.Tensor,
        rope_cos: torch.Tensor,
        rope_sin: torch.Tensor,
        kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor]]:
        attn_out, new_cache = self.attention(self.attention_norm(x), rope_cos, rope_sin, kv_cache)
        x = x + attn_out
        return x + self.feed_forward(self.feed_forward_norm(x)), new_cache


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
        use_qk_norm: bool = True,
        n_experts: int = 1,
        top_k_experts: int = 2,
        moe_aux_weight: float = 0.01,
        use_mtp: bool = False,
        mtp_weight: float = 0.3,
    ):
        super().__init__()
        if n_recur < 1:
            raise ValueError("n_recur must be at least 1")
        self.block_size = block_size
        self.n_recur = n_recur
        self.moe_aux_weight = moe_aux_weight
        self.use_mtp = use_mtp
        self.mtp_weight = mtp_weight
        self.token_embedding = nn.Embedding(vocab_size, n_embd)
        self.blocks = nn.ModuleList(
            [
                TransformerBlock(
                    n_embd,
                    n_head,
                    block_size,
                    dropout,
                    n_kv_head,
                    use_qk_norm,
                    n_experts,
                    top_k_experts,
                )
                for _ in range(n_layer)
            ]
        )
        rope_cos, rope_sin = precompute_rope_freqs(n_embd // n_head, block_size)
        self.register_buffer("rope_cos", rope_cos, persistent=False)
        self.register_buffer("rope_sin", rope_sin, persistent=False)
        self.final_norm = nn.RMSNorm(n_embd)
        self.language_model_head = nn.Linear(n_embd, vocab_size, bias=False)
        self.language_model_head.weight = self.token_embedding.weight
        if use_mtp:
            self.mtp_head = nn.Linear(n_embd, vocab_size, bias=False)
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
        self,
        token_ids: torch.Tensor,
        targets: torch.Tensor | None = None,
        kv_caches: list[tuple[torch.Tensor, torch.Tensor] | None] | None = None,
        pos_offset: int = 0,
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        _, sequence_length = token_ids.shape
        if pos_offset + sequence_length > self.block_size:
            raise ValueError(f"sequence length exceeds context size {self.block_size}")

        x = self.token_embedding(token_ids)
        rope_cos = self.rope_cos[pos_offset : pos_offset + sequence_length]
        rope_sin = self.rope_sin[pos_offset : pos_offset + sequence_length]
        cache_idx = 0
        for _ in range(self.n_recur):
            for block in self.blocks:
                cache = None if kv_caches is None else kv_caches[cache_idx]
                x, new_cache = block(x, rope_cos, rope_sin, cache)
                if kv_caches is not None:
                    kv_caches[cache_idx] = new_cache
                cache_idx += 1
        hidden = self.final_norm(x)
        logits = self.language_model_head(hidden)

        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
            if self.use_mtp and hidden.size(1) > 1:
                mtp_logits = self.mtp_head(hidden[:, :-1, :])
                mtp_targets = targets[:, 1:]
                mtp_loss = F.cross_entropy(
                    mtp_logits.reshape(-1, mtp_logits.size(-1)), mtp_targets.reshape(-1)
                )
                loss = loss + self.mtp_weight * mtp_loss
            if self.moe_aux_weight > 0 and self.training:
                aux_losses = [
                    block.feed_forward.aux_loss
                    for block in self.blocks
                    if isinstance(block.feed_forward, MoELayer)
                    and block.feed_forward.aux_loss is not None
                ]
                if aux_losses:
                    loss = loss + self.moe_aux_weight * (sum(aux_losses) / len(aux_losses))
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

        context = token_ids[:, -self.block_size :]
        kv_caches: list[tuple[torch.Tensor, torch.Tensor] | None] = [
            None
        ] * (len(self.blocks) * self.n_recur)
        logits, _ = self(context, kv_caches=kv_caches, pos_offset=0)
        pos_offset = context.size(1)

        for _ in range(max_new_tokens):
            next_logits = logits[:, -1, :] / temperature
            if top_k is not None:
                k = min(top_k, next_logits.size(-1))
                threshold = torch.topk(next_logits, k).values[:, [-1]]
                next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
            probabilities = F.softmax(next_logits, dim=-1)
            next_token = torch.multinomial(probabilities, num_samples=1)
            token_ids = torch.cat((token_ids, next_token), dim=1)

            if pos_offset >= self.block_size:
                context = token_ids[:, -self.block_size :]
                kv_caches = [None] * (len(self.blocks) * self.n_recur)
                logits, _ = self(context, kv_caches=kv_caches, pos_offset=0)
                pos_offset = context.size(1)
            else:
                logits, _ = self(next_token, kv_caches=kv_caches, pos_offset=pos_offset)
                pos_offset += 1
        return token_ids

