# Quark Core — Campaign VI Report: Architecture Confirmation & V5 Selection

**Repository:** `https://github.com/jakerslam/quark-lm`
**Measured Artifacts:**
- `docs/experiment_registry.json` (schema v2 — corrected unique parameter counts & best-vs-final V4 metrics)
- `docs/core_v4_baseline_eval.json` (uniform 64-block FineWeb-Edu audit of preserved `artifacts/quark-micro-v4-edu.pt`)
- `docs/core_v5_confirmation.json` (9-variant × 2-seed = 18 MPS runs, 400 steps, matched batches, 64-block validation)

---

## 1. Registry Corrections & V4 Baseline Audit

Two accounting bugs in `docs/experiment_registry.json` were corrected (with full provenance in the `corrections` array):

1. **Tied-embedding double count (V3 & V4):** `total_params` previously summed `state_dict` tensors (`7,442,060`), double-counting tied `token_embedding.weight` and `language_model_head.weight` (`+4096 × 256 = 1,048,576`). True unique parameter count for both V3 and V4 is **`6,393,484`**.
2. **Best vs final V4 metrics:** Separated best saved checkpoint (`best_step=13400`, `best_val_loss=2.3387`, `best_val_bpb=1.474`) from final step (`final_step=15000`, `final_val_loss=2.357`, `final_val_bpb=1.486`).

**Uniform V4 Baseline Evaluation** (`artifacts/quark-micro-v4-edu.pt`, MPS):
- Unique params: **`6,393,484`** | Serialized size: `59.0 MiB`
- Deterministic 64-block FineWeb-Edu val: `loss=2.3634`, **`bpb=1.4897`**, `ppl=10.63`
- Latency: `prefill_128=9.30ms`, `decode=17.4 tok/s`
- Zero-shot reasoning (all 12 buckets in `eval_reasoning.py`): **`0.000`** (general pretraining at 6.4M params shows zero unprompted reasoning format transfer)

---

## 2. Campaign VI Stage 1 Confirmation Tournament (MPS, FineWeb-Edu)

All 9 configurations ran under identical conditions: `vocab=4096` (V4 tokenizer), `block_size=512`, `batch_size=16`, `steps=400` (`3.28M` processed tokens), `optimizer=muon`, `lr=3e-4`, `amp=bfloat16`, deterministic 64-block validation, isolated matched batch RNG, seeds `1337` & `1338`. Four exact-matched baselines (`reference`, `parallel_resid`, `xsa`, `golf_combined`) were reused from `docs/tournament_golf_mps.json`; the 5 new combinations were executed fresh on MPS.

| Variant | Unique Params | Active Depth | Val BPB (mean±std) | tok/s | Pareto Frontier |
|---|---:|---:|---:|---:|---|
| **`parallel_xsa_memory` (V5)** | **`6,576,129`** | 6 | **`2.2607±0.0015`** | `12,821` | **YES — #1 quality** |
| `golf_combined` | `7,035,221` | 6 | `2.2608±0.0015` | `13,053` | Dominated on params (+459K) |
| `parallel_memory_recur` | `6,576,129` | 8 | `2.2694±0.0007` | `11,482` | Dominated by V5 |
| `parallel_memory` | `6,576,129` | 6 | `2.2736±0.0009` | `12,441` | Dominated by V5 |
| **`parallel_xsa`** | **`5,475,968`** | 6 | **`2.2878±0.0011`** | `11,904` | **YES — best 5.48M BPB** |
| `xsa` | `5,475,968` | 6 | `2.2944±0.0048` | `12,107` | Dominated by `parallel_xsa` |
| `v4_efficient` | `6,393,484` | 6 | `2.3052±0.0037` | `13,790` | Dominated by `parallel_xsa` & V5 |
| **`parallel_resid`** | **`5,475,968`** | 6 | **`2.3108±0.0011`** | **`17,917`** | **YES — throughput leader** |
| `reference` | `5,475,968` | 6 | `2.3262±0.0018` | `18,097` | Control baseline |

### Key Empirical Findings

1. **Zero-param gains stack cleanly:** `parallel_resid` (`2.3108`) + `xsa` (`2.2944`) → `parallel_xsa` (`2.2878±0.0011`), beating **`v4_efficient` (`6.39M`, `2.3052±0.0037`) with 917,516 fewer unique parameters**.
2. **Simpler V5 beats `golf_combined`:** `parallel_xsa_memory` (`2.2607±0.0015`, `6,576,129` params) matches/beats `golf_combined` (`2.2608±0.0015`, `7,035,221` params) while dropping `459,092` params and eliminating SmearGate, Gated Attention, QK-Gain, Residual Scaling, and Partial RoPE.
3. **Strong V5 advantage over V4:** At nearly identical scale (`6.58M` vs `6.39M`, `+2.9%` params) and `93%` of V4's MPS throughput (`12,821` vs `13,790 tok/s`), V5 achieves **`-0.0445 BPB` (`1.93%` lower BPB)** than V4 at 400 steps.
4. **Honest negative finding:** Selective recurrence (`parallel_memory_recur`, depth 8) was slightly worse than non-recurrent `parallel_xsa_memory` (`2.2694` vs `2.2607`) and slower (`11,482` vs `12,821 tok/s`).

---

## 3. Selected V5 Architecture (`profiles.py` → `"v5"`)

```python
{
    "vocab_size": 4096,
    "block_size": 512,
    "n_embd": 256,
    "n_head": 8,
    "n_kv_head": 4,
    "n_layer": 6,
    "use_parallel_resid": True,
    "use_xsa": True,
    "use_ngram_emb": True,
    "ngram_buckets": 2053,
    "ngram_rank": 64,
    "use_engram": True,
    "engram_slots": 4099,
    "engram_dim": 64,
}
```

- Unique parameters: **`6,576,129`** (`100%` exact match between `estimate_params` and `GPTLanguageModel`).
- Preserves clean interfaces for future Quark Hybrid integration without adding speculative Concept coupling to Core.

---

## 4. Full 15,000-Step V5 Base Training (Ready to Launch)

At `~12,800 tok/s` on MPS, a full 15,000-step FineWeb-Edu run (`~122.88M` processed tokens, matching V4) takes approximately **2.6 hours** — intentionally left as a standalone command rather than blocking this session:

```bash
python3 train.py \
  --data data/fineweb-edu-train.txt \
  --val-data data/fineweb-edu-val.txt \
  --output artifacts/quark-micro-v5-edu.pt \
  --steps 15000 \
  --batch-size 16 \
  --block-size 512 \
  --n-embd 256 --n-head 8 --n-kv-head 4 --n-layer 6 \
  --optimizer muon \
  --use-parallel-resid \
  --use-xsa \
  --use-ngram-emb --ngram-buckets 2053 --ngram-rank 64 \
  --use-engram --engram-slots 4099 --engram-dim 64 \
  --amp
```

### Remaining Optional Follow-Ups
- Launch the 15,000-step V5 base training run above (`docs/core_v5_training.json`) and evaluate against `docs/core_v4_baseline_eval.json` under the identical 64-block protocol.
- Optional 15M–25M parameter scale confirmation once V5 finishes.
