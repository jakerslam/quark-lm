# Foundations 111 · Executable Conceptual Construction Agenda

- **Companion report:** [Cycle 111 · Executable Knowledge Construction](../c111/README.md) · [Protocol](protocol.md) · [Implementation](../c111/run_all.py) · [Confirmatory results](../c111/confirmatory_results.json) · [Independent review](../c111/independent-review.md)
- **Baseline:** [Foundations 110 · `RelationalThreadV2`](../f110/README.md) (4-stage serializable task agenda on `3f5717b`).

## Headline Result

Splitting the construction lifecycle into a **6-stage serializable objective agenda** (`ConstructionMap` + `ConstructionThread`) treating a missing executable capability as an ordinary conceptual objective achieved **`5/5` exact parity** with the imperative pipeline across G1 and G2 targets, **`5/5` genuinely suspended** after `advance(2)`, **`5/5` `pickle` suspend/resume ok**, and **`2.4415 ms` vs `2.1800 ms` (`1.120×`)** median runtime.

## 6-Stage Resumable Pipeline

`detect_gap → derive_req → synthesize → verify → register → solve_downstream`

Tested targets (`confirmatory_raw.jsonl.gz`, `suite="F111"`):
| Target Spec | Parity | Suspended at Step 2 | `pickle` Resume OK |
|---|---:|---:|---:|
| `g1_rel` | `true` | `true` | `true` |
| `g1_abs` | `true` | `true` | `true` |
| `g1_pow` | `true` | `true` | `true` |
| `pos_part` | `true` | `true` | `true` |
| `g2_mom` | `true` | `true` | `true` |

## Timing Summary

| Metric | Value |
|---|---:|
| Parity vs imperative bootstrap | **`5/5`** |
| Genuinely suspended after `advance(2)` | **`5/5`** |
| `pickle` round-trip → `advance(10)` resume ok | **`5/5`** |
| Median CPU — imperative bootstrap | `2.1800 ms` |
| Median CPU — `ConstructionThread` | `2.4415 ms` |
| Ratio (`thread / imperative`) | **`1.120×`** |

Independent read-only verification (`docs/c111/verify.py --mode confirmatory`) additionally live-executed `ConstructionThread("g1_rel", g0b, (4, 1), 3)` → `advance(2)` (`"suspended"`) → `pickle.loads(pickle.dumps(th))` → `advance(10)` (`"done"`, `downstream_ok=True`).

## Honest Architectural Disclosure

1. **Scope limit:** `ConstructionThread` is a **granular 6-stage serializable sequential objective agenda** — **not** a general branching cognitive search engine, mid-synthesis suspension point, or human-like metacognition.
2. **Overhead:** At `1.120×` (`~0.26 ms` overhead on `2.18 ms`), agenda dispatch costs slightly more than straight-line execution and is justified only when mid-construction persistence/resumption across stage boundaries is required.
3. **Verification coverage:** `verify.py` live-replays `1` thread (`g1_rel`) directly and aggregates the remaining `4` rows from `confirmatory_raw.jsonl.gz` (see [independent-review.md](../c111/independent-review.md) Round-2 residual note).
4. **Companion ablations (`suite8_f111.ablations`):** Summarized in [docs/c111/README.md](../c111/README.md#suite-8--foundations-111--6-causal-ablations) (`1_no_unit_filter` `4/6` vs `6/6`, `2_no_oeg` `8,898` vs `5,145`, `3_no_g1_for_g2_g3`, `4_no_g2_for_g3`, `5_no_revise_invalidation` summarizing `C6`, `6_no_ambiguity_guard` summarizing `C7`).
