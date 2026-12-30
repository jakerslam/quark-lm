# Cycle 97 · Can a network learn to make itself easier to search?

**It learned where to route familiar classes of problems. It did not learn how to discover a better class of shortcuts.** All 16 streams recovered the hidden pair of fields using terminal outcomes alone. An ordinary partition learner achieved exactly the same candidate sequence. Conventional whole-program compilation cost less than searching for reusable fragments.

[Prior assessment](assessment.md) · [Protocol c9f9e5f](protocol.md) · [Seeds e8e110f](seeds.json) · [Substrate](lab.py) · [Tournament](trial.py) · [Full results](results.txt) · [Traces and provenance](locked.gz) · [Replay](replay.py)

## Verdicts

16 independent streams, 192 tasks each on the main workload. Intervals are paired stream bootstrap intervals. Each gate applies only to its registered task.

|Gate|Result|Evidence|
|---|---|---|
|A structural discovery|Pass, finite compilation|Each stream formed previously absent executable links. Frozen execution fell from 512 vector operations to 64 per stream against clearing compiled links. Every completion passed replay.|
|B resistance|Pass versus sparse, fail for incremental compilation|36.06% modeled saving [32.29,39.50] versus recent winners. Only 2.48% [−2.22,6.87] versus learned projection alone.|
|C intrinsic selection|Pass warm only|1,024/1,024 frozen first attempts correct at each width 128 and 512. No full scoring on these hits. Cold results below.|
|D adaptive depth|Pass in the registered sense|17.07 attempts per task in first 16 to 1.00 in last 16. Frozen call reductions 99.77% [99.73,99.81] versus clearing navigation and 87.50% versus clearing compilation. Total price 89.67% lower than reset. Stopping and iteration were supplied.|
|E representation|Pass within projection language|16/16 exact field pairs, all frozen labels unseen, 60.21% fewer frozen calls [59.14,61.34] than dropping links. The learner selected a conjunction of coordinates, with no new primitive invented.|
|F cumulative acquisition|Fail|No three-generation chain. Projection can be reconstructed from raw observations. Compiled spans never change which program is accepted or what evidence the learner observes under the attempt budget.|
|G independent economy|Fail|Equal verified coverage. Pressure cost 10.56% more [7.65,13.61] than conventional whole-program compilation. A conventional implementation of the same projection and span policy is also an exact algorithmic tie.|

## Where pressure helped

Eight operations on two small registers form the executable inventory. Each random walk is a candidate program. The learner sees ten raw bits, tries programs and receives one accept/reject result for the complete 16-input behavior of each. No reward identifies a useful intermediate step. A contradiction triggers search for the smallest coordinate set that separates previously accepted IDs. This starts from one undifferentiated state. In the main experiment four guarded links and on average 6.44 compiled maps emerged from zero. The cost heuristic inspected 3,584 span occurrences. Frequency alone compiled 31.63 maps and paid 295.25 certificate operations versus 75.50. Using only complete programs required four maps and 128 proposals.

For span q of length L seen f times, the heuristic estimates f(L−1)−2L vector operations saved assuming the past repeats. The first term values avoided execution, the second charges construction and independent checking. The learner takes the highest positive candidate on an accepted trace until the whole program is cached. Overlapping occurrences, changing demand and lookup overhead make this an optimistic estimate. A map is certified over the entire finite domain, including all compositions of conditional and state-changing operations. An inferred routing link remains defeasible. The full-domain table is a researcher-supplied representation. The elementary computation behind a compiled call is sixteen lookups. This is ordinary specialization, without evidence for parameterized abstraction.

A sparse verified hint plus fallback implements local preference. Choosing a downstream policy in general would minimize immediate cost plus conditional continuation value. This experiment only estimates avoided operations on observed paths. It does not implement a general value function. Global exponential races over historical success scores took 11,421 attempts versus 455 for projection, but differ in feature access by policy choice. The cleaner comparison is adding 20% random first choices to projection, which raised attempts to 549. An ordered two-winner shortlist required 6,463. These are sequential alternatives, not parallel inference. Positive hints and temporary failed-ID exclusion suffice here.

## Lifecycle economics

Mean per 192 requests. All rows solve 192. For a retained structure K define realized utility over horizon H as total baseline charge minus treatment charge, including acquisition and maintenance once. Price in ms equals process CPU plus .01 per terminal trial and .001 per vector step including compilation and verification. The prices are assumptions. Percent intervals above use paired ratios, not ratios of these means.

|Policy|Attempts|Execution steps|CPU ms|Priced ms|Persistent bytes|
|---|---:|---:|---:|---:|---:|
|Recent winners|735|5,881|4.90|18.13|3,554|
|Learned projection|455|3,639|3.76|11.94|3,593|
|Projection and per-query shared prefixes|455|3,266|4.39|12.20|3,593|
|Projection and frequency|455|2,337|4.99|12.17|6,362|
|Projection and pressure|455|2,360|4.71|11.70|5,203|
|Projection and whole programs|455|2,368|3.59|10.57|3,829|

Pressure paid 0.055 ms setup, 2.717 ms routing, execution and terminal checks, 1.882 ms learning and bookkeeping, 0.058 ms serialization. The maximum counted working records averaged 104, excluding heap overhead. CPU alone favors projection over pressure. Storage covers serialized learner state once, excluding the common catalog and experimental logging. Setup excludes constructing immutable primitives' candidate walks and world generation. The experiment charges all failed trials. It bounds attempts per query, with no hard time or total memory guarantee. Guard induction and compilation occur synchronously. The candidate cursor persists inside a query. No evidence for constant instantaneous work across arbitrary inventories.

[Post-lock accounting](post.txt) uses per-episode timers plus up-front setup and final serialization. This broader timer includes extra clock calls. Estimated acquisition-phase and frozen prices were 10.73 and 1.03 ms for pressure, 10.25 and 1.77 for projection and 9.61 and 1.02 for whole programs. Pressure reached sustained break-even versus sparse in 16 streams, versus projection in 11 and versus whole programs in one by episode 192. The irrelevant deletion arm was 3.59% cheaper despite identical useful state. Small timing differences warrant caution.

## Failure analysis

**Dense competition.** All candidates are callable. At 512 the first 16 tasks required 59.52 attempts each. Warm success reflects four recurring winners and a stable low-dimensional law. At 128 with only ten attempts the learner solved 20.875/192. At 100,000 candidates with 128 attempts, all 128 cold tasks failed. Fallback restarts near the same IDs. In [a post-lock diagnostic](stress.py) rotating previously untried IDs forward during training raised ten-attempt coverage to 83.94/192 with 1,174 versus 1,734 trials. Both variants used the slower reference executor. A trial rejected in one context remains possible in another. This is conventional exploration, without a new representation.

**Transfer to different programs.** At freeze, replace each target with a sibling sharing six leading operations and resample two trailing operations. A resampled suffix can reproduce an earlier behavior. Pressure achieved 0.81/64 first hits and cost 9.93% more than projection. Restricting compilation to proper fragments saved 27.84% [26.89,28.69] frozen calls, yet 13,543 of 13,889 saved calls per stream arose on rejected candidates. Correct paths also saved 346 calls. [Independent decomposition](post.py) reconstructs longest matches from recorded provenance. Shared computation helps execute a search without identifying which new program to try.

**Change and revision.** Pressure lost to projection on short runs (5.93% cost premium), random tasks (5.25%) and depth 16 (7.28%). After substitutions at 64 and 128 it averaged zero first hits in the frozen block. History conflicts can force exact-label storage. No autonomous eviction exists. The equivalent-copy case offers expensive alternatives later in ID order, favoring the cheap equivalent. That case cannot establish autonomous cost optimization.

**Causality.** Clearing guards retains recent winners and compiled programs. Clearing compilation retains guards. Rebuilding guards from raw experience matched behavior. Shifting IDs worsened price, while dummy deletion left attempts unchanged. The mechanisms can each help execution. Every base pressure candidate trace equals its uncompiled projection counterpart. Therefore earlier compilation cannot enable later discovery here. No valid chain was available for generation-specific knockout tests. Raw reconstruction still uses the compiled library. It is a control for guard reconstruction only.

**Terminal credit and goals.** [Auxiliary controls](credit.txt) used a joint endpoint constraint with a useless middle action, two valid endpoints and announced changes. Persistent whole-path exclusion solved 95.69/96 in 110 trials. Uniform and locally damped reinforcement both solved 92 in 236 trials. Sparse recall solved 86, sampling 78.19, traces 65.88, intervention 58 and one-step TD 55.88. These implementations use different update rules and no hyperparameter sweep. The intervention changes one action at a time and pays for every query. Exclusion benefits from announced resets. Separate four-node graph examples show forward enumeration, inverse-set propagation and a bidirectional join return identical solution sets including ambiguous, many-to-one and contradictory constraints. These tiny checks establish correctness only.

## Review and limits

Same-investigator review with separate computational formulations, no outside reviewer. Replay checked all 912 trajectory rows, candidate uniqueness, terminal outcomes and span origins. [Post-check](post.py) independently reconciled frozen execution counts for the main and sibling tests. No failed locked runs. No production or LLM changes. This is a standalone experimental substrate. The learner and private reference share a process. Only the equality branch reads the target in solve. The generator supplies the finite state space, program inventory, distribution with a two-coordinate sufficient key, span grammar and training boundary. Distinct labels reuse stable classes. Terminal verification is very informative. Acquisition pressure never participates in a terminal program's internal credit assignment.

This is partial coverage of the broader research agenda. There is no learned hierarchy, autonomous topology retirement, parallel message passing, full goal-conditioned planning tournament or live test of choosing a costly diagnostic based on learned downstream value. Independent graph density and simultaneous constraint complexity were not swept. The registered depth test addresses retained knowledge across episodes. It does not isolate pausing and restoring an in-flight search. The architecture cannot support a strong claim about the minimum requirements of cumulative cognition from these data.

## Answers and decision

1. Pressure forms useful direct links when behavior repeats.
2. Stable solutions become first choices after learning the relevant field pair.
3. Deterministic fallback preserves alternatives until fuel runs out.
4. Local routing succeeds after discovery. Cold discovery remains expensive.
5. The learner picks locations inside successful traces within a supplied grammar.
6. Useful finite compiled fragments emerged. General abstraction remains open.
7. Projection improved navigation on unseen labels.
8. Navigation and execution both fell, with the strongest economics from conventional whole-program caching.
9. No later acquisition depended on earlier compilation.
10. Familiarity reduced activity through reuse and supplied stopping. No distinct cognitive faculty was demonstrated.
11. Keep state refinement, checked transitions, sparse dispatch and scoped exploration. Remove continuous global scoring and unrestricted span mining from the default.
12. A minimum for cumulative learning is still unknown. The smallest supported baseline is a mutable context partition, tried alternatives, executable transitions and terminal verification, with optional whole-program caching.

**Next experiment.** Keep the execution budget binding and give both systems rotating exploration and a conventional whole-program cache. Change programs while preserving an undisclosed relationship between the old and new behavior. Require an acquired fragment to reduce trials to the first verified new program. Delete only that fragment, preserve history and force equal execution prices. This separates better acquisition from cheaper rejection.

## Reproduce

Use Python 3.12 in docs/c97. Existing logs can be audited directly. To regenerate use a fresh checkout at e8e110f with the archived seeds. The writers refuse overwrites. Post-lock scripts are on the reporting commit.

```
python prior.py
python trial.py locked
python replay.py locked
python summarize.py locked
python controls.py locked
python post.py
python stress.py
```

Each gzip JSON line stores seed, case, policy, counters, episode records, link provenance, final projection and bindings. Episodes store attempted program IDs, acceptance, vector calls, projection after learning, elapsed ns and cumulative certification work. Provenance stores episode, winning ID, span and observed count. In results.txt the exact-field indicator is computed only for base. Non-base zeros in that column are placeholders. The trailing interval rows identify treatment, control and metric. Credit traces are in locked-credit.gz.
