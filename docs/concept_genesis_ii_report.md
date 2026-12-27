# Quark Concept — Genesis II Report

## Summary
Genesis II preserves `quark-core-v1` and `quark-concept-genesis-i` tags, fortifies the Genesis I benchmarks with deduplication/shuffling/untrained controls, generalizes factorized binding to variable entity counts and query arities, tests factorized causal reasoning (`ZORB_*`), and introduces the first trainable white-matter sparse connectivity backend (`concept/connectivity/`).

## 1. Fortified Binding Benchmark (`docs/concept_binding_fortified.json`)
Deduplicated scenes, randomized entity order (positives target any entity), adversarial negatives (swapped cross-entity attributes):

| Model / Control | `iid` (`E=4, Q=2`) | `ood_combo` | `ood_e16` (`E=16, Q=2`)* | `ood_a4` (`E=4, Q=4`) |
| --- | ---: | ---: | ---: | ---: |
| Exact symbolic | `1.000` | `1.000` | `1.000` | `1.000` |
| Bag-of-primitives | `0.500` | `0.500` | `0.943` | `0.500` |
| Untrained `GeneralizedFactorized` (10 seeds) | `0.528` | `0.528` | `0.943` | `0.542` |
| **Trained `GeneralizedFactorized` (3 seeds, `7,554` params)** | **`1.000`** | **`1.000`** | **`1.000`** | **`1.000`** |

_\*Caveat: in `ood_e16`, random 16-entity sampling exhausted valid adversarial negatives before reaching 50/50 balance, making `ood_e16` ~94.3% positive (as reflected in `Bag-of-primitives` = `0.943`). On balanced `iid`, `ood_combo`, and `ood_a4`, `Bag-of-primitives` scores `0.500` and untrained initialization scores `0.528–0.542`, proving **`GeneralizedFactorized` genuinely requires learning** and generalizes zero-shot to unseen combinations and higher query arity (`Q=4`)._

## 2. Factorized Causal Reasoning (`docs/concept_factorized_causal.json`)
Regime B (learned rules, no rule definitions provided) on `ZORB_*`, 3 seeds:

| Model | Params | `TrainAcc` | `IIDAcc` | `OODAcc` |
| --- | ---: | ---: | ---: | ---: |
| `HierarchicalConcept` | `29,123` | `1.000` | `0.979` | **`0.594±0.020`** |
| `FactorizedCausal` (additive) | `6,119` | `0.902` | `0.849` | `0.556±0.107` |

- **Honest negative finding:** Pure additive per-primitive contributions (`4.8×` smaller) cannot cleanly represent multi-property **conjunctions/exceptions** (`hollow AND closed AND lightweight`, `elastic AND NOT brittle`). Next step: learnable conjunction/product rule slots (Regime B differentiable logic).

## 3. White-Matter Connectivity Tournament (`docs/concept_connectivity_tournament.json`)
Actual sparse gather/scatter execution (`SparseConceptGraph`, shared relation-type operators, skipping inactive edges):

| Variant | Final MSE | Edges Executed / Total | Time |
| --- | ---: | ---: | ---: |
| `trainable_semantic_sparse` | **`0.73659`** | `6 / 6` | `0.06s` |
| `static_semantic_sparse` | `0.73743` | `6 / 6` | `0.04s` |
| `trainable_semantic_topk6` | `1.58554` | `6 / 12` | `0.06s` |
| `static_random_sparse` | `1.96299` | `6 / 6` | `0.05s` |
| `trainable_random_sparse` | `1.96299` | `6 / 6` | `0.06s` |

- **H10 supported:** Semantic connectivity achieved **2.66× lower MSE** than degree-matched random sparse connectivity (`0.737` vs `1.963`).
- **`trainable_semantic_topk6`** actually skipped half of the graph (`6/12` executed) and still beat random (`1.586` vs `1.963`), though uniform `0.0` initial activation logits dropped some valid edges before learning converged.
