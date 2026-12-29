# Does strategy learning pay more at greater depth?

**No sustained recursive economic advantage demonstrated.** At 3d2f009 the existing strategy representation is already a flat macro. The strongest evidence is a causal ladder under a depth cap. A single learned sequence plus conventional iteration reproduced its entire coverage.

## Frozen comparison

[Protocol](protocol.md), original commit adb5a49. [Raw runs](runs.json). Five seeds, five acquisitions, one longer transfer after each. Every arm solved all 25 acquisitions and 25 transfers. Each request gets 250 ms process CPU, 40 prover calls, 64 steps per tail. Deadlines scored retrospectively, late work charged, late promotions discarded. Time includes selection, proof construction, verification, effective trace extraction, registration, serialization and in-process restoration. Excludes fixture generation, initial common learner creation and experimental ablations. No fresh interpreter claim. The production proof verifier checks every result. A separate replay of all four ladder files reverified 1,240 successful proofs including late answers and counterfactuals through the same proof kernel.

| Arm | Median CPU ms per ten requests | Stage 1 acquisition | Stage 5 acquisition |
|---|---:|---:|---:|
| Atomic BFS | 677 | 25.1 | 108.8 |
| Learned sequences | 352 | 25.6 | 57.7 |
| Effective-trace macro | 346 | 25.1 | 55.2 |
| Goal-directed rewrite | 171 | 6.2 | 27.7 |
| Signature-filtered | 346 | 25.1 | 56.8 |
| Two-transition learned | 346 | 25.0 | 58.0 |

The macro comparator uses the same BFS, retaining only steps that changed the training state. Both get 20 transitions except the explicitly restricted arm. Rewrite projects intersection leaves left first and applies existing goal-conditioned normalization. Its success here does not imply equal generality. Rewrite/learned acquisition CPU rose from 0.32–0.38× early to 0.42–0.49× late but never exceeded parity (0/5). Even the absolute gap widened. Scores concern one controlled relational grammar, not arbitrary strategy invention. Seeds vary distractors and path contents, not independent problem families.

With two transitions, dropping the latest record broke stages two and three across all seeds. Stages four and five survived from older records. With 20 transitions every deletion survived. At stage five median CPU was 57.7 ms with all records, 62.0 without the latest, 36.0 with only the latest. Older methods can help or interfere. The drop arm retains the rest of the library and tests access, not logical dependence. Transfers repeat the same structure with longer words.

## Exploratory stronger dependence

[Doubling](double.json), [latest active](latest.json), [iteration](repeat.json). Competing paths double from 1 to 16. In the ordinary orientation the target sorts last. Two-transition BFS with all records achieved four stages, then exceeded the deadline at 622 ms despite eventually producing a valid proof. Newest-first training still missed at 356 ms. Activating only the newest throughout reached all five stages with all five transfers per seed. Removing the latest while keeping older records blocked **20/20** transitions. The mirrored target sorts first, needs no further new record and survives every deletion. This is an artificial prerequisite curriculum. The newest-first intervention changes training order only. Selection of the most recent record is researcher policy.

| Median CPU ms for the full doubling trajectory | Ordinary | Mirrored |
|---|---:|---:|
| Latest-only bounded | 571 | 375 |
| Latest-only conventional macro | 574 | 375 |
| Rewrite left first | 380 | 9.5 |
| Rewrite right first | 10.3 | 397 |
| First acquired method repeated until stable | 41.8 | 32.3 |

The first acquisition learns a projection and reassociation. On deeper expressions, reassociation silently skips an intersection. The same pair can therefore project repeatedly until it reaches a composition. Stage five stored 32 operations with 17 effective changes. Iteration uses cycle detection and at most 20 passes. It is a researcher-supplied control. It learns once per orientation, with no later acquisition. These results reject the necessity of a growing strategy ladder here. They do not establish automatic loop discovery. The best rewrite order changes with the task. Neither order gets oracle credit.

## Retrieval, negative transfer and heterogeneous selection

[Direction switch](cross.json), [effective traces](cross_macro.json). A single acquired method failed all ten opposite-side probes. After learning the second direction, try matching records in order, repeat each and verify. Raw records solved 60/80, effective traces 80/80. Both share the same signature. A projection skipped during shallow learning can execute inside a deeper intersection and divert the proof. Removing such steps is an experimental generalization, not an equivalence proof. Keep the original evidence, verify each application and test both variants on genuinely different structures.

[Selection](selection.json), [mixed controls](mixed_controls.json), [rewrite with fallback](fallback.json). Shuffle 54 same-scope predicates including five ladder premises, one fixed goal. The harness offers every premise, automatically records verified nonempty sequences and registers checked implications. Cycle 84 itself takes supplied macros. The harness supplies no winning record IDs. All stored strategies shared the same coarse signature. This is limited autonomy. Each arm matched exhaustive scalar applicability across all 512 graphs per seed.

| Arm | Certificates | Median setup ms | Median 512 queries ms |
|---|---:|---:|---:|
| No discovery | 0 | 6 | 239 |
| Atomic | 16 | 814 | 212 |
| Signature-filtered | 16 | 622 | 211 |
| All learned | 16 | 642 | 211 |
| Effective macro | 16 | 644 | 210 |
| Rewrite only | 7 | 320 | 227 |
| Rewrite + atomic fallback | 16 | 749 | 209 |

Setup includes the proof sweep, save, restore and indexing. Mixed sweeps use the call limit, not the ladder deadline. Signatures reduced setup relative to atomic search but show no convincing separation from ordinary macros. Average leaf checks fell from 53.27 to 48.96. The 512 queries did not repay discovery. Heterogeneity here means predicate structures within relation algebra, not cross-domain transfer.

## Next falsification

Blindly mix left, right and interior targets within each trajectory. Vary projection and normalization order so a fixed repetition cannot solve the stream. Compare autonomous acquisition of a continuation or stopping condition against verified repetition, effective macros and bidirectional rewrite. Require causal deletion losses under equal CPU and lower total cost on unseen families. Preserve proof verification. No production changes recommended from this experiment alone.

## Reproduce

Run from repository root with Python 3.13. File names below are modules under concept.benchmarks. Timing and deadline outcomes can vary. CPU and wall fields in ladder files are milliseconds. Mixed setup and per-query times are seconds. Each query row stores leaf checks, semantic exclusions and elapsed CPU. All later interventions are exploratory. The scripts include follow-up arms added after the initial comparison.

```sh
for module in depth84 depth84_double depth84_latest depth84_repeat depth84_cross depth84_selection depth84_check
do
  python3 -m concept.benchmarks.$module || exit 1
done
```
