# quark-lm

A decoder-only transformer language model implemented in PyTorch from scratch with no pretrained weights. The current WikiText-103 checkpoint (`artifacts/quark-wiki103.pt`) has **3,147,712 (~3.15M) parameters** (`n_embd=192`, `n_head=6`, `n_kv_head=2`, `n_layer=4`, `block_size=1024`, `vocab_size=4096`).

## Architecture

`quark-lm` implements a modern Llama-style transformer core in [`model.py`](model.py) with opt-in experimental extensions:

- **Fused causal self-attention** via `F.scaled_dot_product_attention(..., is_causal=True)` with native **GQA** (`enable_gqa=True`)
- **RoPE** (Rotary Positional Embeddings)
- **RMSNorm** and **QK-Norm**
- **SwiGLU** (default) or **ReLU²** (`--ffn-act relu2`) feed-forward networks
- **Residual projection init scaling** (`0.02 / sqrt(2 * n_layer * n_recur)`)
- **Tied input/output embeddings**
- **KV cache** for autoregressive generation
- **Sparse MoE** (`--n-experts`, `--top-k-experts`) with Switch-style load-balancing auxiliary loss and optional **shared experts** (`--n-shared-experts`)
- **Multi-Token Prediction (MTP)** auxiliary head (`--use-mtp`)
- **Cross-layer weight sharing** (`--n-recur`)
- **Value residual connections** with a learnable per-head gate (`--use-value-residual`)
- **Post-norm / sandwich norm** (`--use-post-norm`)
- **Gemma-2 style logit soft-capping** (`--logit-softcap`)
- **Differential attention** (`--use-diff-attn`)

## Training pipeline

1. **Pretraining ([`train.py`](train.py)):** Next-token prediction with AdamW weight decay groups, linear warmup + cosine LR decay, gradient clipping, gradient accumulation, optional `bfloat16` AMP, disk-cached tokenization (`data/.cache/`), and throughput/ETA logging.
2. **Supervised fine-tuning ([`train_sft.py`](train_sft.py)):** Prompt/answer formatting with loss masking so only answer tokens are scored.
3. **Preference alignment ([`train_dpo.py`](train_dpo.py)):** Direct Preference Optimization (DPO) on preference pairs.
4. **Generation ([`generate.py`](generate.py)):** KV-cached autoregressive sampling with temperature and top-k filtering.

## Quick start

PyTorch automatically uses Apple MPS when available (or CUDA / CPU).

```sh
python3 download_data.py --wikitext103
```

Pretrain on WikiText-103:

```sh
python3 train.py \
  --data data/wikitext-103/wiki.train.raw \
  --val-data data/wikitext-103/wiki.valid.raw \
  --output artifacts/quark-wiki103.pt \
  --steps 5000 \
  --n-embd 192 --n-head 6 --n-kv-head 2 --n-layer 4 \
  --block-size 1024 \
  --amp
```

Resume from a checkpoint:

```sh
python3 train.py --resume artifacts/quark-wiki103.pt --output artifacts/quark-wiki103.pt --steps 3000 --learning-rate 1e-4
```

Example run enabling the newer architecture options:

```sh
python3 train.py \
  --data data/wikitext-103/wiki.train.raw \
  --val-data data/wikitext-103/wiki.valid.raw \
  --n-embd 256 --n-head 8 --n-kv-head 2 --n-layer 6 \
  --n-experts 4 --n-shared-experts 1 \
  --use-value-residual --use-post-norm --logit-softcap 30.0 --use-diff-attn \
  --amp --output artifacts/quark-v3.pt
```

Instruction-tune and generate:

```sh
python3 train_sft.py \
  --checkpoint artifacts/quark-wiki103.pt \
  --output artifacts/instruction-tuned.pt \
  --data data/instructions.jsonl --data data/dolly-15k.jsonl \
  --steps 1000

python3 generate.py \
  --checkpoint artifacts/instruction-tuned.pt \
  --prompt $'User: Explain what a variable is.\nAssistant:'
```

## Project layout

- [`model.py`](model.py): Transformer architecture, attention variants, MoE, MTP, and KV-cached generation.
- [`tokenizer.py`](tokenizer.py): BPE and character tokenizers.
- [`train.py`](train.py): Pretraining loop with token caching, validation eval, and checkpointing.
- [`train_sft.py`](train_sft.py): Masked instruction fine-tuning.
- [`train_dpo.py`](train_dpo.py): Direct Preference Optimization (DPO) training script.
- [`generate.py`](generate.py): CLI for sampling from saved checkpoints.
- [`download_data.py`](download_data.py): Downloads Shakespeare, WikiText-2, optional WikiText-103, and Dolly 15k.

## Data sources

- [Project Gutenberg eBook 100](https://www.gutenberg.org/ebooks/100) — Shakespeare's complete works (public domain in the USA).
- [WikiText-2](https://huggingface.co/datasets/Salesforce/wikitext) & [WikiText-103](https://huggingface.co/datasets/mattdangerw/wikitext-103-raw) — Wikipedia-derived articles (CC BY-SA / GFDL).
- [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) — Instruction-following dataset (CC BY-SA 3.0).

## Optional environment setup

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```
