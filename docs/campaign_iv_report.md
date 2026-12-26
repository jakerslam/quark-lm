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

## Controlled MPS Micro-Tournament (`docs/tournament_mps_micro.json`)

Executed on Apple MPS (`steps=400`, `batch_size=16`, `block_size=512`, `n_embd=256`, `n_head=8`, `n_kv_head=4`, `n_layer=6`, `vocab_size=4096`, `optimizer=muon`, `--amp` bfloat16, FineWeb-Edu 150M-char train `b79a59c0f4693884` / val `748ba65eb8941e6e`, `3,276,800` tokens):

| Rank | Profile | Params | Est. FLOPs | Val Loss | Val BPB | Throughput | Time |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `memory` (`N-gram + Engram`) | `6,576,129` | `87.0T` | **`3.593`** | **`2.265`** | `18,795 tok/s` | `174.34s` |
| 2 | `recurrent` (middle core ×2) | `5,869,196` | `94.8T` | **`3.634`** | **`2.290`** | `11,823 tok/s` | `277.16s` |
| 3 | `efficient` (`Gated + ValueEmb + ResidScale`) | `6,393,484` | `105.1T` | `3.651` | `2.301` | `18,726 tok/s` | `174.98s` |
| 4 | `hybrid` (`DeltaNet + Attn`) | `5,881,436` | `95.0T` | `3.661` | `2.308` | `2,173 tok/s` | `1,507.83s` |
| 5 | `reference` (dense baseline) | `5,475,968` | `87.0T` | `3.668` | `2.312` | `20,196 tok/s` | `162.25s` |
| 6 | `multistream` (4-stream mHC) | `5,869,328` | `94.8T` | `3.787` | `2.387` | `13,088 tok/s` | `250.37s` |

### MPS Tournament Findings
- **`memory` won decisively** (`-0.047 bpb` vs `reference`) at identical estimated training FLOPs (`87.0T`) and nearly identical wall-clock speed (`18.8k` vs `20.2k tok/s`).
- **`recurrent` placed 2nd** (`2.290 bpb`), outperforming `efficient` (`2.301 bpb`) with 524k fewer parameters (`5.87M` vs `6.39M`), trading ~1.6× speed (`11.8k tok/s`) for depth `10` vs `6`.
- **`hybrid` (`GatedDeltaNet`)** slightly beat `reference` (`3.661` vs `3.668`), but the pure-Python `for t in range(512)` loop ran ~9× slower (`2.17k tok/s`), pointing directly to chunkwise parallelization as future work.
- **`multistream` (mHC)** underperformed `reference` over 400 steps (`2.387` vs `2.312 bpb`).
- **AMP `RMSNorm` dtype fix:** the MPS run exposed a `float32` weight / `bfloat16` activation mismatch preventing fused `rms_norm`; fixed via `RMSNorm` weight casting in `modules.py`/`model.py`.
