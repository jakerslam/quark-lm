# Quark-LM — Campaign IV Report

## Summary

Campaign IV establishes Quark-LM as a modular, configuration-validated, mathematically verified research framework supporting:

- **P0 Foundation:** Document-preserving batch packing (`pack_documents`), empty-target zero-NaN safety, GatedDeltaNet document-boundary resets, validated JSON/YAML `QuarkConfig` schema + architecture fingerprints + checkpoint migration ([`config.py`](../config.py)), and exact analytical parameter/FLOP accounting ([`param_solver.py`](../param_solver.py)).
- **P1 Small-Model Efficiency:** Factorized token embeddings (`emb_rank`, optional `untied_lm_head`), asymmetric `v_head_dim`, arbitrary per-layer `ffn_dims` / `ffn_mult` / `shared_ffn`, and per-layer `window_sizes`.
- **P2 Advanced Computation:** Causal tokenwise Adaptive Recurrence (`use_adaptive_recur`, `max_recur_steps`), Manifold-Constrained Hyper-Connections (`n_streams`, `hc_mode="mhc"` via Sinkhorn-Knopp doubly stochastic projection), and Block Attention Residuals (`use_block_attn_resid`).
- **P3 Hierarchical & Elastic Computation:** Strictly causal `StaticPatchLM` (`patch_size` in `{1,2,4,8}`), `DynamicBoundaryCompressor` ([`hierarchy.py`](../hierarchy.py)), and MatFormer nested FFN width ratios (`0.25 / 0.50 / 0.75 / 1.00`).
- **P4 Tournament & Reasoning:** Expanded deterministic reasoning suite ([`eval_reasoning.py`](../eval_reasoning.py)) and reproducible empirical tournament harness ([`tournament.py`](../tournament.py)).

## Controlled CPU Micro-Tournament (`docs/tournament_cpu_micro.json`)

Executed on CPU (`steps=30`, `batch_size=4`, `block_size=64`, `n_embd=128`, `n_head=4`, `n_kv_head=2`, `n_layer=4`, `vocab_size=512`, `optimizer=muon`, WikiText-2 train hash `6707892fa3788b5a`, val hash `4cd0f6876d07a413`):

| Profile | Total Params | Val Loss | Val BPB | Reasoning | Throughput | Wall Time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `efficient` | `951,688` | **`4.130`** | **`4.271`** | `0.000` | `3,609 tok/s` | `2.13s` |
| `memory` | `1,661,697` | `4.175` | `4.317` | `0.000` | `8,144 tok/s` | `0.94s` |
| `recurrent` | `918,920` | `4.205` | `4.348` | `0.000` | `3,678 tok/s` | `2.09s` |
| `reference` | `853,376` | `4.214` | `4.358` | `0.000` | `1,075 tok/s` | `7.14s` |
| `hybrid` | `920,920` | `4.316` | `4.463` | `0.000` | `3,411 tok/s` | `2.25s` |
| `multistream` | `919,008` | `4.382` | `4.532` | `0.000` | `2,114 tok/s` | `3.63s` |
| `deep` | `1,731,216` | `5.190` | `5.367` | `0.000` | `2,347 tok/s` | `3.27s` |

### Observations (strictly limited to this 30-step CPU micro-run)
- `efficient` (`Gated Attention + Value Embeddings + Residual Scaling`) achieved the lowest validation loss (`4.130`) and `bpb` (`4.271`).
- `memory` (`Hashed N-gram + Engram`) placed second (`4.175` / `4.317`) with higher parameter count (`1.66M`) from memory tables.
- `recurrent` slightly outperformed `reference` (`4.205` vs `4.214`).
- **Negative / short-budget results:** `deep` (`n_layer=8`, factorized `emb_rank=32`), `hybrid` (DeltaNet+Attn), and `multistream` (4-stream mHC) trailed `reference` over 30 steps — indicating that deeper factorized embeddings, DeltaNet state matrices, and multi-stream mixers need longer training schedules or tuned per-module LRs rather than assuming instant short-horizon wins.
- `Reasoning = 0.000` across all variants after 30 steps on unformatted WikiText-2 text (no synthetic reasoning formatting in pretraining text).

## Unexecuted Larger-Scale Tournament Commands (MPS / GPU)

To compare profiles at meaningful scale (`micro` ~7.5M params, 5,000 steps) without competing with active user runs:

```sh
python3 tournament.py \
  --train-data data/fineweb-edu-train.txt \
  --val-data data/fineweb-edu-val.txt \
  --profiles reference efficient recurrent memory hybrid multistream \
  --optimizer muon \
  --steps 2000 --batch-size 16 --block-size 512 \
  --n-embd 256 --n-head 8 --n-kv-head 4 --n-layer 6 --vocab-size 4096 \
  --device mps \
  --out-json docs/tournament_mps_micro.json
```
