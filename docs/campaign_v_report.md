# Quark-LM — Campaign V Report (MPS Golf Tournament)

## Controlled 2-Seed MPS Golf Tournament (`docs/tournament_golf_mps.json`)

Executed on Apple MPS (`steps=400`, `batch_size=16`, `block_size=512`, `n_embd=256`, `n_head=8`, `n_kv_head=4`, `n_layer=6`, `optimizer=muon`, `--amp` bfloat16, FineWeb-Edu train `b79a59c0f4693884` / val `748ba65eb8941e6e`, `seeds=[1337, 1338]`, `val_blocks=64`):

| Rank | Variant | Params | Val Loss | Val BPB (mean±std) | `tok/s` | Total Time (2 seeds) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `golf_combined` (`SmearGate+XSA+Gated+QKGain+PartialRoPE+Memory`) | `7,035,221` | **`3.587`** | **`2.261±0.002`** | `13,053` | `502.1s` |
| 2 | **`xsa`** (Exclusive Self Attention — **0 extra params**) | `5,475,968` | **`3.640`** | **`2.294±0.005`** | `12,107` | `547.4s` |
| 3 | **`parallel_resid`** (Parallel Attn+FFN — **0 extra params**) | `5,475,968` | **`3.666`** | **`2.311±0.001`** | `17,917` | `365.8s` |
| 4 | `qk_gain` | `5,476,040` | `3.687` | `2.324±0.002` | `12,954` | `508.8s` |
| 5 | `reference` (dense baseline) | `5,475,968` | `3.690` | `2.326±0.002` | **`18,097`** | `362.1s` |
| 6 | `smear_gate` | `5,541,760` | `3.703` | `2.334±0.010` | `17,062` | `384.2s` |
| 7 | `partial_rope_0.5` | `5,475,968` | `3.705` | `2.335±0.002` | `16,672` | `393.1s` |

## Empirical Findings

- **Two zero-parameter winners verified at 5.48M:**
  - **`XSA`** improved validation BPB by **`-0.032` (`-1.38%`, >6σ)** with **zero additional parameters** (`5,475,968`), at a ~33% MPS throughput cost (`12.1k` vs `18.1k tok/s`).
  - **`Parallel Residuals`** improved validation BPB by **`-0.015` (`-0.64%`, >7σ)** with **zero additional parameters** and virtually **zero slowdown** (`17,917` vs `18,097 tok/s`, 99.0% speed).
- **Reversals vs 30-step CPU screen:** `smear_gate` (`2.334±0.010`) and `partial_rope_0.5` (`2.335±0.002`) both slightly underperformed `reference` (`2.326±0.002`) over 400 steps on 5.48M FineWeb-Edu, reinforcing that short CPU screening does not predict 5.5M confirmation outcomes.
- **`qk_gain`** was essentially neutral (`2.324±0.002`) while reducing throughput to `12.95k tok/s`.
- **`golf_combined`** reached `2.261±0.002` BPB (lowest observed across 400-step FineWeb-Edu runs), driven primarily by `Memory` (`Hashed N-gram + Engram`) + `XSA` (`7.04M` total params).

## Next Recommended Confirmation Run
Combine only the empirically proven winners (**`XSA` + `Parallel Residuals` + `Memory` + `Recurrent`**) without the neutral/negative `SmearGate`, `PartialRoPE`, or `QKGain`, and compare at matched parameters over 2,000 steps.
