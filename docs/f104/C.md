# 104C · When relative position really matters

**A displacement pattern can justify reusing an entire investigation across different starting points.** The reason is a symmetry of executable relationships. A conventional graph algorithm can recover it. The physical location of a point is dispensable once the symmetry is known.

## First observation

[Translation experiment](translation.py) · [Data](translation.jsonl) · [Summary](C.txt). The vertex here is an executable state with outgoing labeled operations. This is a different experimental object from the catalog of program roots in B. Do not infer that arbitrary concept inventories have the same symmetries.

In twelve synthetic graphs randomly relabel 128 points on a ring. Expose an observed successor S and eight other operation tables. The learner follows S from point zero, allocating successive integer coordinates. For each operation, eight observed edges propose the most frequent modular displacement. The verifier then checks every remaining transition. Only an exact law can be used without exception handling. The last operation is also traced separately. The ring generator and exploration rule are supplied. No latent ordering or correct shift is handed over. This computational exercise simulates withholding links through a code boundary, without process isolation.

|Family|Correct unseen links of 960, median|Globally exact rules of 8|Raw transition snapshot B|Alternative packet B|
|---|---:|---:|---:|---:|
|Aligned rotations|960|8|2,349|1,102|
|Two destinations exchanged per operation|945|0|2,349|1,182|
|Unstructured permutations|7.5|0|2,349|3,126|

The packet stores a modal shift plus exact exceptions when the record beats its raw table, otherwise the raw table. It includes the learned frame. The experiment retains full authoritative maps separately for verification. These packet lengths are a potential replacement encoding, not realized resident savings. Discovery includes the full-domain pass. Conditional access to all outputs was paid in CPU. No claim of fewer external verification observations.

On the intact family, randomizing the frame before learning reduced predictions to 7.5/960. The sequential ID order gave 9. Spatial reuse built one depth-eight search table, versus a median 79.5 distinct source tables for unnormalized memoization. Connected-component exclusion alone left 50.5 source tables. All 128 goals per stream agreed with independent source search, including unavailable pathways. The structural arm intentionally uses exactly the same successor ordering. Its equality is an algorithmic equivalence, not an independent implementation.

**Unexpected observation.** Sixteen exceptions across 1,024 transitions barely affected description length. They destroyed the universal single-table certificate, and median successful goals changed from 67 to 128. High predictive accuracy is a poor measure of whether a hard constraint is safe. This prompted the smaller-symmetry experiment below.

## Follow-up · a reusable proof about paths

[Algorithm](periods.py) · [Results](P.txt) · [Revision trials](revision.jsonl). New exploratory seeds 20–31. Remove the privileged designation of the successor and shuffle the operation inventory. Try every operation whose orbit visits all n states. For each frame index the vertices in orbit order. Let f denote an operation in these coordinates, δ_f(i) = f(i) − i modulo n. Find its smallest period dividing n. The least common multiple p of the individual periods satisfies

    δ_f(i + p) = δ_f(i)   ⇔   f(i + p) = f(i) + p     (mod n).

This is commutation with translation by p. If every operation satisfies it, then every word does, by induction on length. For a query x → y, subtract the same multiple of p from both endpoints to move x into [0,p). A word is a valid witness before normalization exactly when it is a witness afterward. Operation order is unchanged. Therefore p source tables suffice for every target at the given horizon. The search explores reachable states. It never indexes a bit for every possible syntax. Complexity of stored full paths can still grow with reachable states and horizon. Use of the same operation costs and an objective invariant under simultaneous translation is essential. A goal-dependent guard, mutable binding, or new operator can break the proof.

The ordinary graph comparator checks f composed with S^p against S^p composed with f directly. Its test is mathematically equivalent. Another implementation could use the same optimized coordinate arithmetic. No exclusive spatial capability follows from a timing difference between these two Python loops.

**Investigator-supplied structure.** The generator includes a full-cycle action and eight other random operations. In the periodic panel one of these is deliberately constructed with a repeating eight-location displacement pattern. The search knows to try cyclic frames and their divisors. It receives neither the designated generator nor the intended period. The positive control demonstrates detectability, not natural prevalence. A broken panel swaps two outputs of the patterned action. The noise panel includes the same full-cycle opportunity with random other actions. The historical panel uses the original unmodified eight Cycle 98 primitives on 16 states. No assumed symmetry is accepted without exhaustive certification.

|256 goals, depth ≤6|Common period|Tables used|Offset method ms|Ordinary source memo ms|
|---|---:|---:|---:|---:|
|Rotations|1|1|0.242|7.930|
|Periodic|8|8|0.958|7.665|
|Broken|128|112|8.118|8.224|
|Noise|128|112|7.633|7.687|
|Historical primitives|16|16|0.246|0.168|

In the periodic panel full graph commutation cost 1.180 ms and uncached BFS 12.732 ms. The offset method paid 0.453 ms discovery, 0.468 ms investigation and replay, 0.084 ms serialization. Medians need not sum. Snapshot 12,714 versus 137,022 bytes for ordinary memoization. At **eight** goals, discovery lost, 0.702 ms versus 0.473 for memo and 0.377 for uncached BFS. All returned words including first shortest witnesses matched. Shared graph generation is excluded. Both cached algorithms store explicit example words and perform the same final replay. An optimized production solver could store parents or bidirectional search frontiers. These are exploratory costs.

The original primitive set provided a useful failure case. In the frame obtained by repeated addition of three, individual periods in primitive order were 16,16,8,4,1,1,8,4. Two operations break every nontrivial common period in that frame. None of the full-cycle primitive frames yielded a global saving. A restricted grammar could retain local symmetry only while proving which operators are available.

## The decisive distinction

[Remap control](remap.py) · [Measurements](remap.txt). Changing logical frame before discovery removes a predictive feature. Changing physical addresses **after** discovery should preserve everything if the logical feature survives. Randomize all address assignments, rebuild outgoing vectors in the new frame, carry the old certificate by stable identity and replay 256 queries × 12 streams × 3 families. All 9,216 path results matched, including unavailable results. Source tables remained 1, 8 and a median 112 respectively. The randomized periodic run used 12,436 snapshot bytes, identical to original under the remap harness. The storage layout did not cause the reduction.

A separate scalar audit of all ordered pairs on seed 211 covered 65,792 distances including the historical case. It reconstructed reachability by unrestricted queue search and checked distance preservation under normalization. This is a second implementation check by the investigator. The separately appointed review covers A and early B only.

## What learning and revision actually accomplished

* **Local proof repair.** Replace one operation by exchanging two outputs. Recheck one period and recombine the existing certificates in a fixed frame. In 24 trials this matched recomputation of all component periods. Median local cost 13.6 µs versus 63.8 µs. The common period rose to 128. A median 47 full source tables changed at least one witness. Localizing the proof check does not localize all its consequences. Discard or revalidate dependent routes. The timing covers the check only, excluding rebuilding those routes.
* **Abstraction.** A verified shift is executable, and a verified period can restrict the source subproblems of any new word. It is an ordinary symmetry quotient of ordered source-target pairs. The system does not discover the notion of a group action or invent the test for commutation.
* **Organization.** Exact signature neighborhoods formed from observed computation in B. Repeated offsets formed in C only when supported by the generator. No autonomous arithmetic or logic department appeared. These are classifications and reusable mathematical structure, not demonstrated emergent cognitive faculties.
* **Cumulative acquisition.** Earlier structure saves later search and rechecking. No test established that this makes the acquisition of a different law cheaper across successive generations. Table reuse and repeated period detection cannot earn that credit. No online decision to invest was learned.

**Subtraction.** Keep symmetry as an optional verified relation, disposable when unprofitable. No permanent spatial identity, fixed ring geometry, global scoring, dedicated analogy engine or new cognitive controller is justified. The next test should measure whether useful symmetries can be acquired economically when no full-cycle primitive is guaranteed.
