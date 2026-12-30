# Cycle 96 · What makes the next computation happen?

**A computed result can select the next operation economically compared with blind retries. A conventional contextual cache reproduced every attempt.** The most useful additional state in this experiment was a record of failed trials. We have evidence for adaptive execution and no evidence that Concept has learned to organize its own learning.

[Cycle 95 verification and historical autopsy](autopsy.md) · [lock ff5336f](protocol.md) · [measurements](results.txt) · [all traces](locked.gz) · [substrate](loop.py)

## Locked results

32 independent streams × 96 problems per arm per condition. Percentages refer to whole verified problems. Intervals resample streams together. No invalid completion in replay.

|Gate|Verdict|Evidence|
|---|---|---|
|A computation|Pass|2,798/3,072 solved, 91.08% [90.53,91.60]. Mean 5.72 successful steps per problem including failures. Correct hints at 96.31% of activations. 2,607 solved paths changed operation.|
|B causal benefit|Pass within cap|Coverage advantage in points over position-only after first step 85.03 [81.71,88.05], irrelevant feedback 87.27 [84.93,89.36], fixed retrieval plus fallback 84.08 [82.45,85.71].|
|C dense competition|Fail|100,000 records with eight plausible options yielded 91.08%. With 128 plausible and winners spread throughout, 0/3,072. Price per success undefined. Planner averaged 9.875 successes per 96.|
|D recovery|Pass narrowly in scope|499 successful episodes after a rejection, 15.59 per stream versus required 10. Total coverage only 37.21% [36.26,38.09] under 16-episode changes. Planner solved 54.97/96 against 35.72.|
|E cumulative discovery|Fail|Blocking each successive lookup delayed the next first success by 29.69 [14.84,44.53], 32.47 [17.69,47.28] and 26.34 [11.72,41.03] episodes. Dummy deletion zero. All four keys use identical induction on an imposed route.|
|F independent economics|Fail|At identical coverage and identical attempts, savings versus first-coordinate cache −0.014% [−0.217,0.182]. The identical ordinary cache also ties by construction.|

### What the learner received

For each stream a hidden function maps 16 residues to actions. In the main condition each of eight actions wins twice. The runtime supplies a key starting with k = x mod 16 and redundant shifted residues. A successful action a commits x′ = 3(x+a+1) mod 65521. Failure leaves x unchanged and excludes that trial locally. The next key is computed from x′. The environment precomputes its own reference trajectory to check actions. The selector gets the current key, callable outcomes and termination, never the target sequence. Six successful transitions terminate the main task. This is a supplied progress test and a powerful intermediate oracle. The code shares a process and is inspectable, with no security boundary.

Persistent table H maps a key to its most recent accepted action. Activation order is H(k) followed by unused compatible postings. On acceptance set H(k) ← a outside frozen episodes. Temporary state expires at episode end. An unsuccessful proposal cannot install a winner. A partially successful path can update the table even when the final problem fails. No implication is certified by this update. A dependency, constraint or equivalence would require its own validity semantics. A directed posting only provides a common dispatch interface.

The runtime supplies iteration, a finite budget and rejection handling. It never chooses the next winning ID. This is local conditional execution with monotone verified prefix length, without a global energy, backward credit assignment or a learned controller. The relationship learned is a contextual winner. No new executable expression, guard vocabulary, discovery operator or autonomous decision to invest was learned. Fresh numeric inputs reuse the same residue classes. Even perfect frozen transfer (16/16) is weak evidence for abstraction.

## Tournament and lifecycle

Means per main stream. Price in modeled ms equals process CPU plus 0.1 ms per charged operation unit. Timing is machine dependent. Every failed trial counts. The ten-attempt limit is equal across arms, with no equal wall deadline.

|Method|Solved /96|Attempts|CPU ms|Price ms|
|---|---:|---:|---:|---:|
|Single proposal without fallback|0|108.94|0.43|11.33|
|Fixed hint plus search|6.72|937.19|1.45|95.17|
|Initial key and position program memo|21.38|894.50|1.86|91.31|
|Repeated contextual scan|87.44|618.22|2.43|64.25|
|Indexed loop|87.44|618.22|1.89|63.71|
|Sufficient-coordinate cache|87.44|618.22|1.88|63.70|
|Smoothed success per cost|88.34|614.84|3.52|65.00|
|Adaptive exclusion planner|89.38|611.84|2.06|63.25|

Planner advantage 2.02 points [1.56,2.51]. It retains failed alternatives across episodes and clears exclusions on observed invalidation or exhaustion. After a stale hint, its local skip reference can still reflect prior exclusions until the next activation. The first-coordinate baseline is given that projection. The full-key cache needs no such knowledge. Coverage differs for planner and weighted arms, so price rankings alone cannot establish F.

Loop mean 553.25 activations, 534.84 first successes (96.67%), 532.84 retrieved edges and 618.22 primitive trials with intermediate validation. Policy 168 serialized bytes vs 104 for projection. Maximum serialized episode log averaged 99 bytes, a working trace proxy excluding interpreter heap. Index 0.0074 ms, successful update region 0.201 ms, final verification 0.127 ms. Other CPU includes selection, execution, intermediate checks, failed attempts, counters, and serialization. Learning timer nests in computation. Planner negative updates are charged in compute. Full component counters in locked.gz. No disk persistence or world construction in price. Simulated execution dominates. On CPU alone blind used 1.54 ms for far fewer successes.

### Siege and subtraction

* Enlarging the plausible set to 128 while keeping winners in the first eight left coverage unchanged. This is an ordering artifact. The dense condition samples 16 distinct winners from 128. A cold key whose winner is beyond the cap keeps retrying the same prefix. The planner can cross that boundary. Library setup grew to about 3.17 ms. Copies deliberately trail their cheaper equivalents. Extra guard coordinates carry no extra entropy. These tests cannot settle scaling for truly independent simultaneous conditions.
* With shifts every four episodes only 9.91/96 solved. Frozen transfer during the slower shift solved zero. Stable hints do not confer permanent validity. Hidden and conflicting key projections yielded 5.03 and 4.88 successes per 96. Random hints, broken lookup direction and no memory each solved zero main problems. The broken direction arm creates misses, so it establishes a need for usable retrieval only. Allowing a duplicate attempt had no effect on stationary coverage. On one-step tasks fixed, blind and loop all solved 61.47/96. Impossible tasks never passed. Random laws yielded 0.0625/96 via checked trials.
* For independent trials the exchange inequality cᵢ + (1−pᵢ)cⱼ ≤ cⱼ + (1−pⱼ)cᵢ gives ascending c/p. Weighted uses Laplace-smoothed success frequencies for the first hint. No learned downstream value. In [public graph controls](paths.py), local resistance prefers a misleading self-loop sink then a long cheap corridor. Width-one beam gets stuck. With cycle suppression uniform cost and A* (unit nonterminal lower bound) find cost five through a four-unit shortcut on every graph. See [outputs](paths.txt). A fixed point can be wrong. This auxiliary comparison counts expansions and path costs only. Dijkstra (1959) and Hart, Nilsson & Raphael (1968) assume accessible successors here. A hidden transition trial needs different information. Exclusion is unary domain filtering. With direct observed outcomes, no supplied joint factors or justified global energy, these data do not test general belief propagation or iterative latent inference. See [prior literature](../f95/literature.md).
* Chain deletion suppresses retrieval by discovery rank. Censoring at 97 amplifies persistent stalls. The fifth deletion inserts and removes an unused entry. Numerical delay is compatible with simple retry savings. Acquisition of genuinely different downstream distinctions remains open.

### Diagnostic replay only

[Script](diagnostic.py) and [results](extra.txt) change both ordering and cap, using shuffled compatible libraries and enough trials for exhaustive search. All five methods solve all 96. At width 128 loop and planner each use 1,635.53 attempts versus 6,943.72 for memo and 27,841.97 for blind. At width eight the corresponding counts are 632, 932.31 and 2,053.47. Thus coverage separation is budget sensitive. The execution savings survive. The changed variables preclude attributing magnitudes to cap alone.

## Review and reproduction

Separate implementation checks by the same investigator, without outside reviewer sign-off. Pre-lock replay validated development traces against regenerated worlds, alternative arithmetic and trial charges. Post-lock crosscheck verified 3,840 rows, seed/arm completeness and exact equality of all main scan, loop and projection traces. Replay shares generation and checks logged paths, not every timing or counter. No independent lab replication. The direct cache is a conventional recurrent policy. No claim to a full tournament of synthesis or factor-graph systems. Randomness and conflicts here test predictive error, with no general proof acceptance interface. Noisy keys also change key shape. The blind and fixed controls help bound this confound.

From docs/c96 with Python 3 use a clean checkout of ff5336f for a fresh run (exclusive file creation). On the published branch skip generation and verify existing data.

```
python trial.py locked
python review.py locked
python stats96.py locked
python paths.py
python crosscheck.py
python diagnostic.py
```

Last two scripts added after lock. In results.txt the final 30 rows are intervals in stats96.py order, nine coverage contrasts, five price savings, four discovery delays then coverage and recovery fraction for six conditions. Trace triples are residue, library index, acceptance. The empty pilot predates the lock. No failed locked runs.

## Architectural decision

1. A current binding and applicable posting activate an operation.
2. Its verified output can supply the next binding.
3. Directional routing organizes multistep execution under a supplied progress test.
4. Conventional adaptive search reproduced or exceeded the benefit.
5. Local resistance is cheap only when estimation and scoring cost little. Downstream effects can reverse its ranking.
6. Rejection permits local recovery. Rapid revision remains weak.
7. Reusable bindings help. Plausible alternatives beyond the trial horizon obstruct learning.
8. No evidence here for improving the acquisition machinery itself.
9. Remove full rescoring, duplicate guard metadata and any separate controller from this minimum. Keep direct indexing, checked state and bounded negative evidence.
10. The unexplained part is how a learner invents a useful state distinction and validates progress without being given either.

**Next test.** Hide the sufficient key among independent features, expose only terminal verification and allow paid intermediate probes. Compare learned state splitting with the same exclusion planner plus conventional partition refinement. Require a newly inferred distinction to change acquisition on disjoint tasks after matching total trials and probe cost. Delete that distinction while retaining raw observations. This targets the two privileges that made this loop easy.
