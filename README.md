# quark-lm

A decoder-only transformer language model implemented in PyTorch from scratch with no pretrained weights.

## Measured Checkpoints

| Checkpoint | Params | Dataset | Optimizer & Key Flags | `val loss` | `val bpb` |
| --- | ---: | --- | --- | ---: | ---: |
| `artifacts/quark-wiki103.pt` (v2) | `3,147,712` (~3.15M) | WikiText-103 | AdamW, `n_embd=192, n_layer=4, block_size=1024` | `2.276` | `1.486` |
| `artifacts/quark-micro-v3.pt` (v3) | `6,393,484` (~6.39M)* | WikiText-103 | Muon + Gated Attn + Value Emb + Resid Scale, `n_embd=256, n_layer=6, block_size=512` | **`2.193`** | **`1.443`** |
| `artifacts/quark-micro-v4-edu.pt` (v4) | `6,393,484` (~6.39M)* | FineWeb-Edu | Muon + Gated Attn + Value Emb + Resid Scale + byte-fallback BPE (15k steps; best ckpt step 13.4k `2.339`) | `2.357` | `1.486` |

_\*Unique parameter count (`model.parameters()`). Earlier `7.44M` counts included the tied `token_embedding.weight` / `language_model_head.weight` pair twice (`+4096×256 = 1,048,576`)._

### Key Tournament Findings
- **3-seed matched ~6.58M Memory Ablation (FineWeb-Edu):** `F_memory_recurrent` won at **`2.282±0.002` BPB** vs dense controls `2.307` (`docs/tournament_memory_ablation.json`).
- **2-seed MPS Golf Tournament (`5.48M`):** **`XSA`** (`2.294±0.005`, `-1.38%`) and **`Parallel Residuals`** (`2.311±0.001`, `-0.64%`, 99% speed) both beat `reference` (`2.326±0.002`) with **0 extra parameters** (`docs/campaign_v_report.md`).
- **Synthetic Reasoning Tournament (MPS):** All conventional/memory variants memorized `train` (`96.9%–100%`) while struggling on `ood` (`15.6%–30.2%`), motivating **Quark Concept** (`docs/tournament_reasoning.json`).

## Quark Concept (`concept/`)

An isolated experimental conceptual reasoning package alongside **Quark Core** (tagged `quark-core-v1`):

- Typed primitive ontology (64 primitives, `TRUE`/`FALSE`/`UNKNOWN`/`DISPUTED`), decoupled hierarchical addressing, cross-branch graph, and rule cache invalidation.
- Deterministic set engine (FCA intent/extent, minimal distinguishing descriptions), logic/contradiction/reachability, and geometric/topological operators.
- Adaptive semantic resolution (`IDENTITY → MINIMAL → ACTIVE → EXPANDED`), HRR + `SlotBindingEncoder`, and `FactorizedBoundConceptModel`.
- **Genesis Tournament (3 seeds, `docs/concept_genesis_report.md`):**
  - **Task 1 (`ZORB_*` unseen objects):** `SymbolicControl` `1.000` OOD · `HierarchicalConcept` (`29k` params) `0.979±0.015` IID / `0.588±0.005` OOD · `QuarkCoreTransformer` (`69k` params) `0.547±0.050` IID / `0.492±0.060` OOD.
  - **Task 2 (role-bound anti-bag-of-words):** **`FactorizedBound` (`7,554` params) `1.000±0.000` train / `1.000±0.000` OOD** · `BoundConcept` (`49k`) `0.889` train / `0.489` OOD · `QuarkCoreTransformer` (`67k`) `0.500` train / `0.500` OOD.

Full run metadata is tracked in [`docs/experiment_registry.json`](docs/experiment_registry.json). Mechanism sources and fidelity notes live in [`docs/research_registry.md`](docs/research_registry.md), [`docs/golf_acquisition_registry.md`](docs/golf_acquisition_registry.md), [`docs/campaign_iv_report.md`](docs/campaign_iv_report.md), [`docs/campaign_v_report.md`](docs/campaign_v_report.md), and [`docs/concept_genesis_report.md`](docs/concept_genesis_report.md).

## Architecture

`quark-lm` implements a modern Llama-style transformer core in [`model.py`](model.py) with independently configurable opt-in research extensions:

- **Core (default):** Fused causal self-attention (`F.scaled_dot_product_attention` with native `enable_gqa=True`), **RoPE**, **RMSNorm**, **QK-Norm**, **SwiGLU**, **residual projection init scaling**, **tied embeddings**, and **KV cache**.
- **Attention variants:** Qwen-style **Gated Attention** (`--use-gated-attn`), **Differential Attention** (`--use-diff-attn`), **Sliding-Window Attention** with bounded local KV cache (`--window-size`), **Document-Aware Masking** (`doc_ids`), and **Hybrid RoPE/NoPE** (`--nope-every`).
- **Residual & embedding variants:** **Value Residual** (`--use-value-residual`), **Value Embeddings** (`--use-value-emb`), **Learned Residual Scaling** (`--use-resid-scale`), **Post-Norm / Sandwich Norm** (`--use-post-norm`), **Static & Content-Dependent Attention Residuals** (`--use-attn-resid`, `--use-content-attn-resid`), **U-Net Depth Skip Gates** (`--use-unet-skip`), **Hashed N-gram Embeddings** (`--use-ngram-emb`), and **Engram-inspired Conditional Memory** (`--use-engram`).
- **FFN, MoE & heads:** **ReLU²** (`--ffn-act relu2`), **Sparse MoE** with load-balancing aux loss and **shared experts** (`--n-experts`, `--top-k-experts`, `--n-shared-experts`), **Multi-Token Prediction** (`--use-mtp`), **cross-layer weight sharing** (`--n-recur`), and **logit soft-capping** (`--logit-softcap`).
- **Standalone reference:** [`deltanet.py`](deltanet.py) provides a numerically checked **Gated DeltaNet** reference implementation.

## Training & Evaluation Pipeline

1. **Data ([`download_data.py`](download_data.py)):** Shakespeare, WikiText-2, WikiText-103 (`--wikitext103`), Dolly 15k, and streaming **FineWeb-Edu** (`--fineweb-edu`).
2. **Tokenizer ([`tokenizer.py`](tokenizer.py)):** BPE with default **UTF-8 byte-level fallback** (`<0x00>..<0xFF>`) for lossless Unicode round-trips (`--no-byte-fallback` to disable).
3. **Pretraining ([`train.py`](train.py)):** `AdamW` or **`MuonAdamW`** (`--optimizer muon`, [`muon.py`](muon.py)) with configurable `--muon-weight-decay`, linear warmup + cosine LR decay, gradient accumulation, `bfloat16` AMP, disk token caching (`data/.cache/`), `--reset-optimizer`, and `bpb` / `tok/s` / `ETA` logging.
4. **SFT & Alignment ([`train_sft.py`](train_sft.py), [`train_dpo.py`](train_dpo.py)):** Masked instruction tuning (supports both `{"prompt", "response"}` and Dolly-15k `{"instruction", "context", "response"}` schemas) and Direct Preference Optimization.
5. **Generation ([`generate.py`](generate.py)):** KV-cached autoregressive sampling with temperature and top-k filtering.
6. **Benchmarks & Solver:** [`param_solver.py`](param_solver.py) (`nano`/`micro`/`mini`/`small`/`base`), [`benchmark.py`](benchmark.py) throughput tournament, and [`eval_reasoning.py`](eval_reasoning.py) deterministic synthetic reasoning suite.

## Quick start

PyTorch automatically uses Apple MPS when available (or CUDA / CPU).

```sh
# Download clean FineWeb-Edu (150M train chars + 2M val split)
python3 download_data.py --fineweb-edu --fineweb-chars 150000000

# Train quark-micro-v4 (~7.44M params, Muon + Gated Attn + Value Emb + Resid Scale)
python3 train.py \
  --data data/fineweb-edu-train.txt \
  --val-data data/fineweb-edu-val.txt \
  --output artifacts/quark-micro-v4-edu.pt \
  --steps 15000 \
  --batch-size 16 \
  --block-size 512 \
  --n-embd 256 --n-head 8 --n-kv-head 4 --n-layer 6 \
  --optimizer muon \
  --use-gated-attn \
  --use-value-emb \
  --use-resid-scale \
  --amp
```

Resume pretraining:

```sh
python3 train.py --resume artifacts/quark-micro-v4-edu.pt --output artifacts/quark-micro-v4-edu.pt --steps 5000 --learning-rate 1e-4
```

Instruction-tune and generate:

```sh
python3 train_sft.py \
  --checkpoint artifacts/quark-micro-v3.pt \
  --output artifacts/quark-micro-v3-sft.pt \
  --data data/instructions.jsonl --data data/dolly-15k.jsonl \
  --steps 1000 --learning-rate 5e-5

python3 generate.py \
  --checkpoint artifacts/quark-micro-v3-sft.pt \
  --prompt $'User: Explain what a variable is.\nAssistant:'
```

Run the empirical tournament across versioned profiles:

```sh
python3 tournament.py \
  --train-data data/fineweb-edu-train.txt \
  --val-data data/fineweb-edu-val.txt \
  --tokenizer-from artifacts/quark-micro-v4-edu.pt \
  --profiles reference efficient recurrent memory hybrid multistream \
  --optimizer muon --steps 400 --batch-size 16 --block-size 512 \
  --n-embd 256 --n-head 8 --n-kv-head 4 --n-layer 6 \
  --amp --device mps --out-json docs/tournament_mps_micro.json
```

Run tests (Quark Core + Quark Concept):

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s concept/tests -v
```

Run the Quark Concept Genesis Tournament and CLI registry inspector:

```sh
python3 -m concept.evaluation.tournament --steps 300 --seeds 1337 1338 1339
python3 -m concept.tools.inspect_registry --intersect prim:orange prim:sphere
```

## Project layout

- [`model.py`](model.py): Transformer architecture, attention/residual/MoE/MTP/mHC/XSA/SmearGate/adaptive-recurrence options, and KV-cached generation.
- [`config.py`](config.py): Validated `QuarkConfig` schema, JSON/YAML loader, architecture fingerprints, and checkpoint migration.
- [`profiles.py`](profiles.py): Versioned Campaign III–V profiles (`reference`, `efficient`, `deep`, `recurrent`, `memory`, `efficient_memory`, `golf`, `hybrid`, `multistream`, `experimental`) and matched ablation suites.
- [`modules.py`](modules.py): Stateful `SmearGate`, compound N-gram embeddings, Engram memory, Attention Residuals, Block Attention Residuals, Sinkhorn mHC, AMP `RMSNorm`, and adaptive halting gates.
- [`hierarchy.py`](hierarchy.py): Strictly causal `StaticPatchLM` and `DynamicBoundaryCompressor` for latent sequence compression.
- [`deltanet.py`](deltanet.py): Chunkwise WY & sequential reference Gated DeltaNet recurrent linear-attention module with document-boundary resets.
- [`muon.py`](muon.py): `MuonAdamW` hybrid optimizer with Newton-Schulz orthogonalization, momentum warmup, and per-group LR multipliers.
- [`ema.py`](ema.py): FP32 `ExponentialMovingAverage` (EMA) and `StochasticWeightAveraging` (SWA).
- [`caseops.py`](caseops.py): Lossless reversible CaseOps capitalization encoding.
- [`quantize.py`](quantize.py): Portable group-wise INT8/INT4 weight quantization and serialized byte accounting.
- [`tokenizer.py`](tokenizer.py): Character and BPE tokenizers with default UTF-8 byte-level fallback.
- [`train.py`](train.py): Pretraining loop with `--config`/`--profile`, `--pack-docs`, `--lr-schedule` (`cosine`/`wsd`/`linear_warmdown`), `--ema-decay`, `--swa-start`, token caching, `bpb`/ETA logging, and checkpointing.
- [`train_sft.py`](train_sft.py): Masked instruction fine-tuning with Dolly-15k & prompt/response support.
- [`train_dpo.py`](train_dpo.py): Direct Preference Optimization (DPO) training script.
- [`generate.py`](generate.py): CLI for sampling from saved checkpoints.
- [`download_data.py`](download_data.py): Downloads Shakespeare, WikiText-2, WikiText-103, Dolly 15k, and FineWeb-Edu.
- [`param_solver.py`](param_solver.py): Analytical parameter, active-parameter, and recurrence-aware FLOP budget solver across standardized tiers.
- [`tournament.py`](tournament.py): Controlled empirical LM & synthetic reasoning tournament (`--suite profiles|memory_ablation|golf`, `--mode lm|reasoning`, multi-seed, isolated batch RNG).
- [`benchmark.py`](benchmark.py): Throughput/stability smoke benchmark harness.
- [`eval_reasoning.py`](eval_reasoning.py): Deterministic synthetic reasoning & OOD generalization benchmark with greedy model evaluation.
- [`tests/test_model.py`](tests/test_model.py): 31-test CPU regression and mathematical invariant suite (also run in GitHub Actions CI).
- [`docs/`](docs/): Research registry, Parameter Golf acquisition registry, experiment registry, Campaign IV report, and tournament outputs.

## Data sources

- [Project Gutenberg eBook 100](https://www.gutenberg.org/ebooks/100) — Shakespeare's complete works (public domain in the USA).
- [WikiText-2](https://huggingface.co/datasets/Salesforce/wikitext) & [WikiText-103](https://huggingface.co/datasets/mattdangerw/wikitext-103-raw) — Wikipedia-derived articles (CC BY-SA / GFDL).
- [FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) — Filtered educational web text (ODC-By).
- [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) — Instruction-following dataset (CC BY-SA 3.0).

## Optional environment setup

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```
