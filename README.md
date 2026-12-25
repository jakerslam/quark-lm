# quark-lm

A small decoder-only language model built in readable PyTorch to learn how modern LLMs work — from scratch, with no pretrained weights.

## Architecture

`quark-lm` uses a modern Llama-style transformer core in [`model.py`](model.py):

- **Fused causal self-attention** via `F.scaled_dot_product_attention(..., is_causal=True)`
- **RoPE** (Rotary Positional Embeddings) for relative position awareness
- **RMSNorm** instead of `LayerNorm`
- **SwiGLU** gated feed-forward network instead of a 2-layer `GELU` MLP
- **Tied input/output embeddings**

## Training stages

1. **Pretraining:** learn next-token patterns from Shakespeare and WikiText-2 using AdamW, linear warmup + cosine LR decay, and gradient clipping.
2. **Instruction tuning:** continue from the pretraining checkpoint on prompt/answer data. Loss is masked so only answer tokens are scored.
3. **Generation:** compare base and instruction-tuned checkpoints on the same prompts.

## Run on macOS

PyTorch automatically uses Apple MPS when available.

```sh
python3 download_data.py
python3 train.py --output artifacts/mixed-pretrain-v2.pt --steps 3000
python3 train_sft.py --checkpoint artifacts/mixed-pretrain-v2.pt --output artifacts/instruction-tuned-v2.pt
python3 generate.py --checkpoint artifacts/instruction-tuned-v2.pt
```

Resume pretraining from an existing checkpoint:

```sh
python3 train.py --resume artifacts/mixed-pretrain-v2.pt --steps 3000 --learning-rate 1e-4
```

Train instruction tuning on the full Dolly 15k dataset instead of the 1,000-example sample:

```sh
python3 train_sft.py --checkpoint artifacts/mixed-pretrain-v2.pt --output artifacts/instruction-tuned-v2.pt --data data/instructions.jsonl --data data/dolly-15k.jsonl --steps 1000
```

Compare before and after instruction tuning:

```sh
python3 generate.py --checkpoint artifacts/mixed-pretrain-v2.pt --prompt $'User: Explain what a variable is.\nAssistant:'
python3 generate.py --checkpoint artifacts/instruction-tuned-v2.pt --prompt $'User: Explain what a variable is.\nAssistant:'
```

You can edit or add examples in `data/instructions.jsonl` and run `python3 train_sft.py` again. Keep some examples out of training if you want a more honest check of whether the model learned the response pattern.

The current run is intentionally tiny. It demonstrates how the stages fit together, but generated answers may still be garbled. If training loss keeps falling while validation loss rises, the model is memorizing its examples; use that signal to stop or change the data.

## What each file teaches

- `tokenizer.py`: a basic character tokenizer and a BPE tokenizer that repeatedly merges frequent adjacent pieces.
- `model.py`: token and position embeddings, masked self-attention, feed-forward layers, and next-token prediction.
- `train.py`: mixed-corpus pretraining, validation loss, AdamW updates, and checkpoint saving.
- `train_sft.py`: prompt/answer formatting and loss masking so only answer tokens are scored.
- `generate.py`: autoregressive sampling from a saved checkpoint.
- `download_data.py`: downloads and extracts the small tutorial corpora, then prepares the Dolly sample.

## Data sources

- [Project Gutenberg eBook 100](https://www.gutenberg.org/ebooks/100) supplies Shakespeare's complete works text; Gutenberg lists it as public domain in the USA.
- [WikiText-2](https://huggingface.co/datasets/Salesforce/wikitext) supplies Wikipedia-derived articles. Its dataset card lists CC BY-SA and GFDL licensing; preserve attribution and those terms if you share derived data or artifacts.
- [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) supplies instruction-following examples across answering, summarizing, classifying, and writing. Databricks licenses it under CC BY-SA 3.0; include attribution and share-alike terms if you redistribute the dataset or derived material.

## Optional environment setup

If you want a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

