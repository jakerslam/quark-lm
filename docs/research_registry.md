# Quark-LM Research Registry

Tracks every architectural, optimization, and tokenization mechanism in `quark-lm`. Clearly distinguishes **faithful reproductions** from **simplified / inspired variants**, and records only measured results (never fabricated numbers).

| Mechanism | Status | Fidelity | Source | Notes & Known Limitations |
| --- | --- | --- | --- | --- |
| **RMSNorm** | Implemented (default) | Faithful | PyTorch `nn.RMSNorm` / Zhang & Sennrich (2019) | Zero extra config overhead; default in all blocks. |
| **RoPE** | Implemented (default) | Faithful | Su et al. (2021) | `base=10000.0`; precomputed up to `block_size`. |
| **QK-Norm** | Implemented (default) | Faithful | Dehghani et al. (2023) / Gemma 2 | Per-head `RMSNorm` on Q and K before RoPE. |
| **Grouped-Query Attention (GQA)** | Implemented | Faithful | Ainslie et al. (2023) | Uses native `F.scaled_dot_product_attention(..., enable_gqa=True)`. |
| **SwiGLU FFN** | Implemented (default) | Faithful | Shazeer (2020) / Llama | Hidden dim `~8/3 * n_embd`, rounded to multiple of 64. |
| **ReLU² FFN** | Implemented (opt-in) | Faithful | So et al. (2021) / modded-nanoGPT | 2-layer `4 * n_embd` MLP with `relu(x)^2`. |
| **Residual projection init scaling** | Implemented (default) | Faithful | GPT-2 / Llama | `0.02 / sqrt(2 * n_layer * n_recur)` applied to attn out-proj and FFN `down_proj` (including MoE routed + shared experts). |
| **Gated Attention** | Implemented (opt-in) | Faithful (simplified per-head vs full) | Qwen Gated Attention (`arxiv:2505.06708`) | Learned sigmoid gate on SDPA output prior to `projection`. |
| **Muon + AdamW (`MuonAdamW`)** | Implemented (opt-in) | Simplified faithful | Keller Jordan / Moonshot AI (`arxiv:2502.16982`) | 5-step Newton-Schulz orthogonalization + Nesterov momentum for 2D block weights (excl. embeddings, LM head, routers, norms, scalars). Configurable Muon weight decay. |
| **Sparse MoE + Shared Experts** | Implemented (opt-in) | Simplified | Switch Transformer / DeepSeek-V2/V3 | Top-k routing with top-1 probability-preserving gradient fix and load-balancing aux loss; Python loop dispatch (not yet fused/batched). |
| **Multi-Token Prediction (MTP)** | Implemented (opt-in) | Simplified | Gloeckle et al. (2024) / DeepSeek-V3 | Single auxiliary next-next-token linear head; masked at document boundaries; excluded from `eval()` loss. |
| **Value Residual** | Implemented (opt-in) | Inspired variant | modded-nanoGPT / ResFormer | Learnable per-head sigmoid gate mixing layer 0 values into deeper layers. |
| **Value Embeddings** | Implemented (opt-in) | Inspired variant | nanochat | Learned token embedding injected into attention `v`. |
| **Learned Residual Scaling** | Implemented (opt-in) | Faithful | LayerScale / nanochat | Per-layer scalar multiplier on attn and FFN branch outputs before residual add. |
| **Post-Norm / Sandwich Norm** | Implemented (opt-in) | Faithful | Gemma 2 | Optional `RMSNorm` on branch outputs before residual add. |
| **Logit Soft-Capping** | Implemented (opt-in) | Faithful | Gemma 2 | `cap * tanh(logits / cap)` on final logits. |
| **Differential Attention** | Implemented (opt-in) | Simplified | Ye et al. (2024) | Full-width `v` with split Q/K halves and learnable per-head `diff_lambda` + `RMSNorm(head_size)`. |
| **Sliding-Window Attention** | Implemented (opt-in) | Faithful (bounded cache) | Mistral / Gemma | Local KV-cache truncation to `window_size` tokens on local layers with offset-aware masking for both prefill and single-token decode. |
| **Document-Aware Masking** | Implemented (opt-in) | Faithful | SmolLM3 / FlashAttn varlen | Per-token `doc_ids` prevents cross-document attention and masks cross-boundary CE/MTP targets. |
| **Hybrid RoPE/NoPE** | Implemented (opt-in) | Faithful | SmolLM3 | `--nope-every K` skips RoPE on every K-th layer. |
| **Static Attention Residuals** | Implemented (opt-in) | Simplified / inspired | Kimi Attention Residuals (`arxiv:2603.15031`) | Softmax-weighted static learned mix over previous layer outputs (distinct from content-dependent Attention Residuals). |
| **Content-Dependent Attention Residuals** | Implemented (opt-in) | Target faithful | Kimi Attention Residuals (`arxiv:2603.15031`) | Per-token learned query attending over preceding layer representations (`--use-content-attn-resid`). |
| **Hashed N-gram Embeddings** | Implemented (opt-in) | Inspired variant | OpenAI Parameter Golf | Causal bigram/trigram hashed embedding tables with context gating and collision diagnostics (`--use-ngram-emb`). |
| **Engram-Inspired Conditional Memory** | Implemented (opt-in) | Inspired variant | DeepSeek Engram | Deterministic compound addressing, retrieval gating, inserted after layer 0 (`--use-engram`). |
| **U-Net Depth Skip Gates** | Implemented (opt-in) | Faithful | U-Net / modded-nanoGPT | Symmetric encoder/decoder channel-wise skip gates (`--use-unet-skip`). |
| **Byte-level BPE Fallback** | Implemented (opt-in, new default in CLI) | Faithful | GPT-2 / Llama byte fallback | `<0x00>..<0xFF>` byte tokens for lossless UTF-8 round-trip; legacy checkpoints preserved. |
| **Gated DeltaNet** | Implemented (standalone reference) | Reference implementation | Yang et al. (`arxiv:2412.06464`) | Recurrent state update with input-dependent forget/write gates in `deltanet.py`; sequential state caching verified against full pass. |

## Scale Tiers

| Tier | Nominal Params | Typical Config (`vocab_size=4096`) | Purpose |
| --- | --- | --- | --- |
| Nano | 0.2M–1M | `n_embd=128, n_head=4, n_kv_head=2, n_layer=4` | Rapid mechanism & correctness validation |
| Micro | 3M–10M | `n_embd=192–256, n_layer=4–6` | Controlled architecture experiments |
| Mini | 30M–50M | `n_embd=512, n_head=8, n_layer=8` | Language-learning experiments |
| Small | 100M–150M | `n_embd=768, n_head=12, n_layer=12` | Competitive small-model evaluation |
| Base | 350M–500M | `n_embd=1024, n_head=16, n_layer=24` | Scaling validation |
