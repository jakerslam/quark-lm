# Foundations 125 · Stochastic cognition and experiential learning

**Verified first-witness search worked. The learned relationship scores did not justify promotion.** In these structured route and planning tasks, a last-success cache captured much of the benefit of practice. The canonical model remains unchanged.

[Preregistration](protocol.md) · [Previous research](autopsy.md) · [Verified literature](literature.md) · [Independent review](independent-review.md)

## What ran

The experimental loop qualifies caller-supplied procedure partitions, chooses one eligible arm, executes existing cumulative-model route or guarded-planning definitions, and independently replays the witness against the original inputs. It takes another loop if an arm does not solve the problem. The policies change scheduling only. Static physical scope, missing evidence and hypothesis truth remain separate from learned usefulness. Each procedure uses ordinary canonical search internally. The prototype does not choose stochastically at every low-level decision.

For routes, a verified checkpoint prefix can survive a failed suffix within the same request. Its cache key and scope are request-local, so changed inputs cannot silently reuse a conclusion. A single quickest prefix may miss a feasible slower lower-energy prefix. All-branch failure therefore triggers full canonical fallback if budget remains. Limits cover arm attempts, host calls and finite guarded-plan expansion per invocation. The original route host is noninterruptible. Elapsed time and CPU are measured without promising a hard wall deadline.

The same feasibility contract applies to fixed ordering, sampling without replacement, random restart, last-success, success-rate, cost-sensitive and a contextual UCB-style comparator. The indexed full-canonical arm supplies a strong direct baseline and can also establish an optimum. Under an exact request the wrapper calls the canonical engine and preserves its classification. Under consistency requests, the unchanged resistor formulation checks conflicting observations before a downstream energy decision. No random method is compared against a stronger exact contract as evidence of feasibility speed.

## Results

The independent checker replayed **472,320** request records, including 466,944 ordinary requests, 2,304 scaling requests and 3,072 transfer evaluations. It independently reconstructed outcomes and search counters and summed the recorded phase times. The ordinary no-replacement policies returned a verified result on all 24,576 requests per family. Random restart with replacement returned 24,440 per family at the same limits. [Raw recomputation](reviewer-recompute.txt)

| Stable batches of 128 requests | Route CPU median | Plan CPU median | Attempts per request |
|---|---:|---:|---:|
| Full canonical search | 23.71 ms | 49.76 ms | One canonical solve |
| Fixed arm order | 25.75 ms | 46.19 ms | 2.00 |
| Uniform without replacement | 24.42 ms | 47.23 ms | 1.66 |
| Uniform without prefix reuse | 27.51 ms | — | 1.66 |
| Last success | 20.24 ms | 37.29 ms | 1.01 |
| Success-rate preference | 22.72 ms | 40.66 ms | 1.07 |
| Cost-sensitive preference | 23.56 ms | 41.67 ms | 1.07 |
| Contextual UCB-style ordering | 25.18 ms | 41.56 ms | 1.09 |

Sampling improved over the tested fixed ordering on stable routes, and ran slightly slower on stable plans. It also lost to fixed ordering under every-request route changes. In the equal-utility regime, uniform and last-success needed one attempt and scored updates had little work to eliminate. Prefix reuse reduced stable uniform calls from 3.32 to 2.66 per route while preserving the same selected pathways. The difference isolates request-local memoization, not learning.

At 64 alternatives, uniform verified only 15.6% within the eight-attempt limit. Last-success and full canonical search verified every request on the two test seeds. Cost-aware selection verified 95.3%. Last-success used 21.17 ms for routes and 53.15 ms for plans, versus 75.64 and 158.22 ms for full canonical search over the same 32 requests. These cases have a supplied partition, a stable target, and two seeds. Full canonical search computes an optimum internally, and equally applicable ordinary structural bounds can avoid many losing partitions.

Cost-sensitive median paired CPU savings versus last-success were negative in all 16 ordinary family-by-regime cells. Stable paired savings were −7.16% for routes and −4.90% for plans. Against success-rate ordering the stable differences were +0.71% and −0.16%, respectively, with intervals overlapping zero. On stable batches the last-success policy reached sustained CPU break-even against uniform in 21/24 route seeds and 24/24 plan seeds, at median requests 65 and 32.5 among seeds that did. Cost-aware did so in 17/24 and 22/24, at medians 53 and 31. There was no consistent economic break-even for cost-aware ordering against last-success. [Full statistics](results.txt)

The independent reviewer exercised 528 calls over two withheld structures, changed observations and permutations. Forty-four of 144 accepted early witnesses were suboptimal in time or energy and remained valid. Exact optima matched independent enumeration. The restart control exhausted eight feasible requests over the separate repeated challenge. Zero budget and partial-search failures never produced a claim of impossibility. The reviewer also reproduced the case where the quickest prefix consumed too much energy for the suffix. Full fallback recovered the alternate route when one more canonical call was permitted.

## Learning, drift and transfer

With repeated stable requests, a small history can move successful procedures forward. Costs still include eligibility checks, preference lookups and updates, each failed or successful attempt, independent replay, policy export and restoration. The cost-aware arm uses verified success and a billed work proxy based on canonical calls, input records and witness steps. CPU is measured separately. The randomized restart arm can repeat a failed procedure and may consume its allowance. The no-replacement control cannot duplicate a tried top-level arm. Prefix credit goes to the procedure that first pays for it, which can bias comparisons of historical arm cost. Unknown or host-exhausted attempts produce no learning update.

Some original drift conditions share a viable procedure across both phases. They therefore test changes in available work, but may leave one learned preference useful throughout. An exploratory disjoint-winner replay and a conventional shallow bound use the same underlying constraints. The bound knows the fixture’s series chains and nonincreasing stock, and its checks are charged. That comparator is specific to those verified structural assumptions. After a forced switch, the mean last-success policy needed 1.4 attempts over the first five affected requests. The charged shallow bound needed one in each window and ran near last-success CPU. [Diagnostic results](diagnostics.txt) · [Raw diagnostic batches](diagnostic-raw.jsonl.gz)

The transfer panel moves route preferences into a distinct guarded-plan implementation with manually supplied arm-affinity codes. Reversing the correspondence destroys that semantic alignment. The locked warm condition carries forward both history and RNG state. A separate diagnostic holds starting RNG state equal. Aligned preferences moved mean attempts from 1.078 to 1.064 and median target CPU from 10.92 to 10.98 ms before charging 19.31 ms of route training. Reversed preferences raised attempts to 1.391 and median target CPU from 10.32 to 12.78 ms. Training and target costs are available separately and together. This is transfer given a mapping. It does not show that Concept inferred which operations correspond across domains.

## Footprint, limits and retention

The research loop is 11,455 Python source bytes and imports the existing model and standard library. In stable workloads its median serialized history was 24 bytes for last-success and 80 bytes for cost-sensitive ordering, excluding the portable random generator state. Stable-workload traced peaks for last-success were about 100 KB for routes and 107 KB for planning, versus 110 KB and 108 KB for cost-sensitive ordering. Tracing covers the whole measured query batch after common model loading and input generation.

The published implementation adds no runtime source, definitions, roles or persistent state to the cumulative model. The research wrapper retains a bounded set of at most 16 context tables, each with an entry for an observed arm. Last-success uses one key per tracked context. Richer policies store counts for attempts, successes and work. Serialization includes the random generator state. CPU in each timed solve covers all internal phases, with setup, export and restoration timed separately. Phase counters expose host calls, input rows, loops, prefix hits and witness verification. Individual inner phases do not have isolated CPU timers. Evaluation is synthetic and uses real canonical operations, not observational field data.

The practical architecture is ordinary exact qualification, a bounded without-replacement loop, independent witness replay and scoped prefix memoization. In a stable workload, last-success is the smallest tested adaptive mechanism. Defaults remain unchanged. The next operational step should establish where a verified feasibility witness is sufficient and test cheap admissible gates before invoking a heavyweight solver. Candidate ordering can be revisited when independently measured costs show a gap after conventional bounds, direct search and small caches.

## Replay

Run from `docs/f125`. The implementation lock is `07dd639`; independently committed inputs were revealed at `6138e20`.

```sh
python tournament.py --seeds reviewer-seeds.json --output replay.jsonl.gz
python summarize.py replay.jsonl.gz
python reviewer.py
python reviewer-recompute.py confirmatory.jsonl.gz
python diagnostics.py
python ../f124/reviewer-repair.py
bash ../f124/regressions.sh
```

Use [archived measurements](confirmatory.jsonl.gz), [learning curves](learning.png) and [loop traces](traces.json) to inspect results. The older Foundations 124 contradiction and revision regressions and all canonical historical workloads were rerun before publication.
