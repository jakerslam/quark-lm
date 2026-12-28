# Post-Cycle 51 focused Siege

At ee343b9 the scheduler already asks the right question. Its residual join computes a missing behavior vector and checks the active bank. On a miss, that vector can also identify a dormant capability. The harder unsolved problem is deciding when to spend effort generating the vector and which request to try first.

[Probe](../concept/benchmarks/post51_requests.py) · [raw trials](concept_post51_requests.json) · [stream and implementation audit](concept_post51_stream.md) · [stream records](concept_post51_stream.json)

Run `python3 -m concept.benchmarks.post51_requests` and `python3 -m concept.benchmarks.post51_stream` from the repository root. Production code unchanged. These are exploratory controls, including follow-ups after observing direct-lookup losses.

## 1. Turn a failed join into a request

The private copy of solve adds one hook at the existing bank miss. Given a partial expression A and a goal B, existing inverse logic derives C for the open argument. Probe a posting for C's first three values, execute each hit on all five demonstrations, and return a verified term to the same join. The original anchor, frontier and enclosing goal survive. Multiple parents share per-query results including misses for an immutable library. A failed binding rejects that binding only. A missing posting does not disprove a composition. The ordinary scheduler can still widen.

Fixture restrictions matter. Numeric unary validated reciprocal tokens 1/(x+k) only, fixed first three x coordinates −3, −1, 1 and no hard exclusions. These are precomputed behavioral descriptors, not cached task answers. Unknown coordinates require another backend or abstention. Only the first matching behavior is retained, so observational collisions can hurt. An open production request needs scope, input coordinates, type, role, hard exclusions, library revision and evidence status in its key. Intersect known constraints on each arrival. Widening must reconsider earlier negative matches and propagate new choices through dependent holes. For repeated higher-order parameters, intersect requirements for the same variable across occurrences, then check the entire bound program. Do not treat individual row compatibility as a joint solution. This extension was not tested here.

## 2. Where selection pays

Use the same scheduler settings and 400 evaluations / 100000 charged operations as Cycle 51. All and global use unmodified solve. Global uses Cycle 51 goal selection then in-place expansion. Request adds the bank hook to global. Replay additionally tries a learned request first. Direct tries a whole-target posting first, then request. Policy learns a choice among those five. Every miss retains the remaining budget. Two held inputs verify independently.

Each size tests the first and last offset on four tasks, x² minus a reciprocal, x² plus a reciprocal, x²+x and the reciprocal alone. The easy control repeats. Test libraries start at k=41 and overlap across sizes. No inference about independent populations. All arms verified 8/8 per size. Figures are charged search work and sum of median query milliseconds, including selection, failed attempts and verification. One warmup and three shuffled repetitions per task, seed 51.

| Path | 2 tokens | 8 tokens | 32 tokens |
|---|---:|---:|---:|
| All |1550 / 4.80|3390 / 11.38|10447 / 90.16|
| Global |12620 / 38.01|13820 / 40.22|17300 / 53.36|
| Request |5110 / 16.13|5510 / 18.02|6670 / 20.53|
| Replay |4800 / 15.39|5200 / 16.59|6360 / 19.87|
| Direct + request |1070 / 3.81|1070 / 3.78|1070 / 3.76|
| Policy |800 / 2.89|800 / 2.93|800 / 3.08|

Request alone crossed broad search between 8 and 32 on this mix. Global was faster at 32 despite greater charged work. Direct lookup erased most of the need for expansion. This is a homogeneous high-specificity fixture with no serious posting collisions. No general size cutoff follows. Mixed domains, sparse coordinates, ambiguous partial requirements and changed task frequencies are essential controls.

## 3. What was actually learned?

Three successful request traces with k=12,14,16 yielded the same primitive anchor x², operator SUB and side 0. Keep that triple and count only when the joined call appears in the verified solution. Replay constructs x² anew, subtracts the goal from its values and requests the missing callable. No token ID survives in the rule. All six matching test cases executed it, with disjoint IDs and changed demonstration and verification inputs. Search fell from 185 to 40 per case. On addition the wrong attempt raised 180 to 190. Exact trace recurrence supports transfer across bindings only. It is also a partial program skeleton. No evidence yet of learning a general decomposition algorithm. A production miner must reject anchors containing instance IDs or abstract them with scoped anti-unification.

In a separate follow-up, compare actions on 12 calibration episodes with k=11,13,15. Hand-supplied context features are a goal posting hit, fitted polynomial degree or unfit. Minimize total charged work with failure penalty within each context. The learned choices were direct for hits, global for degree two and replay for unfit. Unseen contexts default to all. Policy does not use size or test labels. It optimizes charged work, not elapsed time. The action vocabulary and features were engineered. The selector used costly paired experiments, not passive trace learning.

### Cost ledger

- Across the three suites, all / global / request / replay / direct / policy evaluated 566 / 1686 / 730 / 694 / 198 / 156 candidates. Each incurred 144 extra held verification primitives. Raw records include requests, distinct vectors, hits, CALLs, programs and timers. Charges omit hash, descriptor and Python costs captured in elapsed time.
- Shared test learner build times were 0.27 / 1.03 / 6.76 ms. Extra posting construction cost 0.06 / 0.22 / 0.94 ms and 12 / 48 / 192 primitives respectively. Count each setup once per size despite repeated metadata. No online maintenance or persistent strategy storage in these frozen tests.
- Three training episodes including training library, index and rule counting took 4.94 ms and 555 search operations. Policy calibration took 146.90 ms and 41760 search operations. Together verification added 384 primitives plus 36 index primitives. Timing excludes benchmark output serialization and instrumentation installation. No extra replay solves hidden in promotion.
- Warm policy saved about 2.45 ms over direct across 24 queries. Against this strong fixed path, about 62 such suites would be needed to repay 151.84 ms at unchanged rates. This extrapolation is sensitive to noise. Charging setup and training, policy took roughly 170 ms versus 21 ms for direct. No demonstrated lifetime advantage.

## Decision for Cycle 51.1

1. Correct the historical stream and instrument actual event counts. Fix higher-order eligibility leakage and missing frontier/constraint updates before trusting activation ablations.
2. Give the existing join a positive candidate iterator with versioned request sharing. Start with a cheap direct probe when compatible. Retain broad search for cheap small problems. Remove initial global enumeration and measure posting maintenance separately.
3. Collect verified winning requests as scoped evidence. Generalize repeated subtrees with existing anti-unification, validate fresh bindings and keep fallback. Sample one counterfactual occasionally instead of five solves per episode. Track elapsed regret, failed probes, match multiplicity, expansion and distribution drift. Compare with direct plus request on untouched streams including regime reversals.
4. Permit exploratory Cycle 52 extraction in isolation. Defer claims about reconstructed intelligence improving navigation until restored and original graphs agree on eligibility, coverage and verification, and an online strategy repays acquisition and maintenance on a frozen mixed stream.
