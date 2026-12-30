# Independent Audit of Cycle 97 (`b7362c1` / Lock `c9f9e5f`)

Audited `docs/c97/` (`protocol.md`, `README.md`, `assessment.md`, `lab.py`, `trial.py`, `replay.py`, `prior.py`, `post.py`, `stress.py`, `controls.py`, `auxiliary.py`, `summarize.py`, `results.txt`, `credit.txt`, `post.txt`, `stress.txt`, `check.txt`, `seeds.json`) plus direct recomputation against `locked.gz` (912 rows), `locked-credit.gz` (128 rows), and `../f97b/flow.jsonl` (8 pairs). `b7362c1` did not alter any locked executable file from `c9f9e5f`. All 26 CI lines in `results.txt`, all `credit.txt` means, and `prior.py` match their archives. `python3 replay.py locked` prints `912 rows checked`.

**Headline:** Cycle 97's negative verdict on fragment consolidation holds and is sharper than `docs/c97/README.md` reports. Three structural issues dominate the results: (1) 97.51% of `novel parts` saved calls occur on rejected candidates (82.77% from accidental bigram/trigram collisions on unrelated random walks), (2) a single-timing CPU noise floor of ~3.59% (exposed by the no-op `irrelevant` control beating `pressure` in 14/16 seeds), and (3) a circular/incomplete `replay.py` alongside a post-dedup overwrite bug in `world(kind="novel")` that generated 100% of `novel` first hits from one seed.

## 1. Decomposition of `novel` Fragment Savings

Recomputed directly from `locked.gz` (64 frozen episodes × 16 seeds, greedy left-to-right longest-match loop matching `lab.py`):

| Arm | Compiled bigrams / 64 | Frozen attempts (ok / fail) | Frozen calls (`wcalls`) | Saved calls: correct | Saved calls: failed | Failed share | `novel` price vs `index` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `index` | 0.00 | 64.00 / 6,158.88 | 49,783.00 | 0.00 | 0.00 | — | 159.42 ms |
| `library` | 0.00 | 64.00 / 6,158.88 | 48,008.06 | 5.69 | 1,769.25 | **99.68%** | 175.49 ms (`−10.19%`) |
| `pressure` | 1.81 | 64.00 / 6,158.88 | 46,619.44 | 66.19 | 3,097.38 | **97.91%** | 175.18 ms (`−9.93%`) |
| `parts` | **21.88** | 64.00 / 6,158.88 | 35,893.63 | **346.13** | **13,543.25** | **97.51%** | **153.52 ms (`+3.43% [1.52, 5.30]`)** |

(`13,543.25 / 13,889.38 = 97.508%`.)

1. **96:1 failed-to-correct multiplier:** `world(kind="novel")` swaps targets from `0..63` to siblings in `64..127` at `t=128`, while `solve()` retains stale `tab`/`winners` pointing to `0..63` and scans `range(128)` linearly from ID `0` (64.00 correct attempts vs 6,158.88 failed attempts).
2. **`p not in macros` disables mining in `pressure`, while `parts` floods the bigram alphabet:** `pressure` stops mining fragments for winner `p` once the whole length-8 walk is cached (mean episode 18.6 in `base`), leaving 1.81 bigrams and 0.31 trigrams/stream. `parts` (`q != p`) compiles ~101.6 proper spans/stream, including **21.88 / 64 (34.2%)** of the bigram alphabet (~23.7 / 512 trigrams).
3. **82.77% of `novel parts` savings are accidental collisions on unrelated random walks:**

| Candidate category | Tries | Calls | Saved calls | % of all saved | Saved / try |
|---|---:|---:|---:|---:|---:|
| `correct` (true new sibling) | 64.00 | 165.88 | 346.13 | 2.49% | 5.41 (`67.6%` of 512) |
| `other_sibling_target` (3 wrong siblings) | 97.56 | 250.25 | 530.25 | 3.82% | 5.44 |
| `old_winner` (4 stale cached programs) | 252.75 | 505.50 | 1,516.50 | 10.92% | 6.00 |
| `other_old_half` (unrelated IDs `0..63`) | 3,791.25 | 22,861.69 | 7,468.31 | 53.77% | 1.97 |
| `other_new_half` (unrelated IDs `64..127`) | 2,017.31 | 12,110.31 | 4,028.19 | 29.00% | 2.00 |

Macro-length breakdown of `novel parts` failed saved calls: len 2 = `9,125.1`, len 3 = `2,112.2`, len 4 = `251.1`, len 5 = `36.5`, len 6 = `417.8`, len 7 = `1,600.5`. Unrelated walks (`other_old_half + other_new_half`) account for `11,496.50 / 13,889.38` (**82.77%** of all saved, **84.89%** of failed saved). Under C97's pricing formula, `novel parts` beat `novel index` by **`+3.43% [1.52, 5.30]`** with **zero** reduction in discovery cost (identical `6,222.88` attempts, `0.8125/64` first hits).

## 2. Bugs, Leakage, Noise Floor, and Edge Cases

- **Post-dedup overwrite in `world(kind="novel")`:** `bank[i + n//2] = bank[i][:-2] + random_2` executes *after* behavioral deduplication, creating 20 duplicates across 16 seeds (mean 1.25/seed). Exactly 1/64 target sibling pairs collided (`seed=88516977711514`, ID `33` == ID `97`), producing **all 13/1,024 (`0.8125/64`)** `novel` first hits; the other 15 seeds got `0/960`.
- **Undocumented length-10 quirk in `world(kind="copies")`:** `bank[n//2 + i] = bank[i] + (0, 0)` builds length-10 walks and skips dedup for `bank[:64]`; linear `range(128)` scanning yields `0/64` winning targets with ID ≥ 64, reducing `copies` to `base` at `n=64` (322.69 vs 454.88 attempts).
- **Single-timing CPU noise floor (~3.59%):** No-op control `irrelevant` beat `pressure` in **14/16 seeds** (`−3.59% [−5.52, −1.77]`, mean `4.288` vs `4.712` ms; median `4.024` vs `4.461` ms). `raw` also beat `pressure` by `2.69%` despite extra work at `t=128`. Differences comparable to ~3.5% (`pressure` vs `index` `+2.48%`, `flush` `+3.64%`, `frequency` `+4.22%`, `cse` `+4.71%`) lie near or inside noise; only `library` (`−10.56%`) and `sparse` (`+36.06%`) clearly exceed it.
- **Unfair `bytes` and incomplete `working`:** `solve()` always pickles `(macros, tab, g, freq, hist, winners, scores)`, charging `sparse`/`uniform`/`soft`/`beam` 3,554 B for unused fields, while `working` omits all persistent tables (`macros`, `tab`, `freq`, `hist`, `winners`, `scores`), making `parts` (100.9 macros) and `index` (0 macros) tie at `working = 104.125`.
- **Internal span double-counting:** `freq.update(spans)` counts repeated substrings inside a single walk multiple times (13/64 winning programs).
- **Timer & accounting bugs in `post.py`, `stress.py`, `auxiliary.py`:** `post.py` folds `learn` into per-episode `ns` (`+0.065` to `+0.078 ms` inflation) and front-loads final `save` at episode 0. `stress.py` uses slower `reference()`, omits `setup`/`save`, serializes a different tuple, writes no trace log, and is unverified by `replay.py`; `rotate` collapses to `range(128)` once all IDs have been seen during training. `intervene` re-tests duplicate perturbations (4 duplicate-attempt episodes in `locked-credit.gz`) and keeps sampling after solving (`858.44` tries). `locked-credit.gz` has zero replay verification.
- **Weak/circular `replay.py`:** Imports `trial`/`lab` and verifies using the same `step()` executor rather than independent `reference()`. Never checks `calls`/`wcalls`, `cert`, `reuse`, `proposals`, `splits`, `edges`, `compiled`, `first`, `transfer`, `warm`, `bytes`, `cpu`, `price`, `proofs` validity, `g`/`tab`, or candidate ordering invariants.

## 3. Gate Verdicts vs Audit

| Gate | Verdict | Audit Notes |
|---|---|---|
| A (structural discovery) | Pass (whole-program only) | 64/64 frozen hits on `base pressure` are length-8 macros; proper fragments yield 0 frozen calls. |
| B (resistance) | Pass vs `sparse` (`36.06%`); fail vs `index` (`2.48%`) | `pressure` vs `index` is inside no-op noise (`library` vs `index` `11.86%`). |
| C (intrinsic selection) | Pass (warm only) | 1,024/1,024 warm first hits; cold `cap` 20.88/192, `large` 0/128. |
| D (adaptive depth) | Pass (registered spec) | `reset` clears both `tab` and `winners`; `flush` CI is degenerate `[87.50, 87.50]`. |
| E (representation) | Pass (conjunction bias) | 16/16 exact for `pressure`, `index`, `library`, `raw`. |
| F (cumulative acquisition) | Fail | `pressure` candidate trace equals `index` on 16/16 streams (0 compilation-enabled discoveries). |
| G (independent economy) | Fail | `pressure` costs `10.56% [7.65, 13.61]` more than `library`. |

## 4. Design Lessons Enforced in Cycle 98

1. Primary gates use **equalized `proposals_to_first_verified` (1.0 unit per candidate)**, separating candidate selection from rejected-candidate execution savings (`raw_vec_steps`, `rejected_saved_steps`).
2. Strict post-construction behavioral deduplication and ID permutation in catalogs (`Suite 1`, `Suite 2`, `Suite 4`) so zero accidental collisions or ID-order biases leak into first hits.
3. No linear stale-ID fallback without rotation; rotating untried fallback identical across arms.
4. Acquired composites must actively **route / prioritize / expand** hypotheses (never passive lookup-only caches) and are tested against matched `degree_matched_random` (Maslov–Sneppen exact degree-preserving rewiring), `conv_ngram_posting`, and `conventional_lib_grammar` under shared RNG.
5. `verify.py` and timing checks must be tightened prior to lock (no shared-build division, independent verification of proposals/edges/degrees/milestones, per-arm serialization only, and explicit noise caveats on single-shot CPU timings).
