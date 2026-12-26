# Quark-LM — Parameter Golf Acquisition Registry

Reference: [openai/parameter-golf](https://github.com/openai/parameter-golf) and adjacent small-LM literature.

## Audit Note: V4 vs Tournament Parameter Discrepancy
- `artifacts/quark-micro-v4-edu.pt` (`7,442,060`) vs `tournament.py` `efficient` (`6,393,484`) differed by **`1,048,576` (`vocab_size 4096 × n_embd 256`)**.
- Cause: `v4` reported `sum(v.numel() for v in ckpt['model_state'].values())`, which double-counts the tied `token_embedding.weight` and `language_model_head.weight` serialized in `state_dict`, whereas `model.parameters()` deduplicates tied parameters (`6,393,484` unique parameters). Both refer to the exact same `n_embd=256, n_head=8, n_kv_head=4, n_layer=6` architecture!

## Acquired Mechanisms

| Mechanism | Source / Reference | Fidelity | Quark Status | Notes & Known Limitations |
| --- | --- | --- | --- | --- |
| **SmearGate** | Parameter Golf submissions | Faithful causal variant | Implemented (`modules.py`, `model.py`, `--use-smear-gate`) | Blends current and previous token embeddings with learned gate + explicit `prev_emb` state for exact streaming decode & doc-boundary reset. |
| **Exclusive Self Attention (XSA)** | Parameter Golf submissions | Faithful projection removal | Implemented (`model.py`, `--use-xsa`) | Subtracts component of attention output aligned with normalized current value vector (`y - proj(y, v_cur)`), GQA-compatible & zero-norm safe. |
| **BigramHash / Hashed N-grams** | Parameter Golf / DeepSeek Engram | Inspired multi-hash variant | Implemented (`modules.py`, `--use-ngram-emb`) | Causal multi-order prime-table hashing with low-rank projection and explicit `prev_tokens` state. |
| **Learned QK Gains** | Parameter Golf / ViT/LLM scaling | Faithful | Implemented (`model.py`, `--use-qk-gain`) | Per-head learnable `q_gain` / `k_gain` multipliers compatible with QK-Norm. |
| **Partial RoPE** | GPT-NeoX / Gemma / Golf | Faithful | Implemented (`model.py`, `--rope-frac`) | Rotates first `rope_frac` fraction of head dims, leaving remaining dims position-invariant. |
| **Parallel Attention + FFN** | GPT-J / PaLM / Golf | Faithful variant | Implemented (`model.py`, `--use-parallel-resid`) | `x + attn(norm_a(x)) + ffn(norm_f(x))` with independent branch RMSNorms. |
| **Muon Optimizer Extensions** | Keller Jordan / Moonshot AI (`arxiv:2502.16982`) | Faithful | Implemented (`muon.py`) | Added linear momentum warmup (`0.85→0.95`) + per-group LR multipliers (`embed_lr_scale`, `head_lr_scale`, `memory_lr_scale`) + configurable Muon weight decay. |
| **Orthogonal Initialization** | Saxe et al. / Golf submissions | Faithful | Implemented (`model.py`, `--init-mode orthogonal`) | Semi-orthogonal `nn.init.orthogonal_` for 2D attention/FFN weights with residual depth scaling preserved. |
| **EMA & SWA** | Polyak / Izmailov et al. / Golf | Faithful | Implemented (`ema.py`, `--ema-decay`, `--swa-start`) | FP32 EMA shadow weights + late-training SWA checkpoint averaging without overwriting raw weights. |
| **Warmup-Stable-Decay (WSD) & Linear Warmdown** | MiniCPM / Golf schedules | Faithful | Implemented (`train.py`, `--lr-schedule`) | `cosine`, `wsd`, and `linear_warmdown` schedules. |
| **CaseOps Tokenizer** | Parameter Golf CaseOps | Inspired lossless variant | Implemented (`caseops.py`, `tokenizer.py`, `--use-caseops`) | Lossless reversible capitalization encoding (`<cap>`, `<upper>`) integrated into `BPETokenizer` with byte fallback. |
| **INT8 / INT4 Group Quantization** | Parameter Golf / GPTQ baselines | Reference group-wise | Implemented (`quantize.py`, `eval_golf.py`) | Portable symmetric group-wise INT8/INT4 quantization + dequantization + exact artifact byte reporting. |
| **Ternary Linear (BitNet b1.58)** | Ma et al. (2024) / Golf ternary | Reference STE layer | Implemented (`modules.py` `TernaryLinear`) | Absmean ternary quantization with FP32 master-weight STE gradient propagation. |
| **JEPA Latent Predictor** | LeCun JEPA / Golf SSM+JEPA | Inspired causal variant | Implemented (`modules.py` `JEPALatentPredictor`) | Causal future latent prediction with stop-grad targets + std anti-collapse regularization. |
| **Spectral Embedding Init** | Golf spectral init | Corpus SVD variant | Implemented (`spectral_init.py`) | Training-only PPMI co-occurrence SVD embedding initialization (`svd_lowrank`). |
| **Progressive Context & Recurrence** | Golf / MiniCPM curricula | Faithful | Implemented (`train.py` `--progressive-context`, `--progressive-recur`) | Grows context (`128→256→512`) and middle-core recurrence depth across training progress. |
| **Official-Style Golf Evaluator** | Parameter Golf eval protocol | Compatible local adapter | Implemented (`eval_golf.py`, `train.py --full-val`) | Token-weighted sliding-window BPB + serialized FP32/INT8/INT4 artifact size verification. |
| **Chunkwise Gated DeltaNet** | Yang et al. (`arxiv:2412.06464`) / FLA | Vectorized reference | Implemented (`deltanet.py`, `chunk_size`) | Chunk-batched matrix operations with exact sequential equivalence (`atol=1e-4`). |
| **AMP `RMSNorm` Dtype Dispatch** | PyTorch MPS / BF16 AMP | Faithful | Implemented (`modules.py`) | Casts `RMSNorm` weights to input dtype during forward so fused `F.rms_norm` runs without warnings while preserving FP32 master weights. |
