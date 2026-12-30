# Cycle 99 | Implicit compositional topology

**Retain fragment postings and executable compositions. Eager pairwise projection is optional optimization data.** The exact implicit relation preserved every proposal trace at lower cost than exhaustive pairwise construction. Conventional inverted indexing implemented that same relation and tied its economics. Dense hub selection and generalized recursive acquisition remain open.

## Baseline audit

Latest published Cycle 98 is ed81f9f. Protocol 7bbb914, audited harness 05ff05a, repeated-bigram correction fbfaf9f and fresh-v2 seed lock fd94a5a are ancestors. The archived verifier rechecked all 1,483 rows and 745 discovered programs. The historical v1 aborted before result files after a generator repeated the same index for repeated bigram occurrences. Preserve the v2 confirmation and the original audit. [Baseline verification](c98_check.json) · [Prior report](../c98/README.md).

Independent read-only review identified two crucial distinctions. C98's adjacency is globally capped and ranked; a lossless implicit relation need not preserve that ranking. Also, 64 possible bigrams cause growing hubs with this fixed vocabulary. Holding competition fixed requires another panel. Corrections were committed before fresh seeds. Same investigator implemented and independently replayed output traces. A separate reviewer examined source and protocol. Full baseline experiments were not retimed this cycle.

## Representation and mathematics

A program is an ordered sequence over the original eight bijective operations on 0..15. Let F(p) be its set of adjacent operator pairs, counted once per pair regardless of repeated occurrences. Posting I(f) contains exactly the programs containing f. Neighbors N(p) are the union of I(f) for f in F(p), excluding p. Order fragments by posting size then lexicographically, and visit member IDs ascending with deduplication. This ordering applies to every arm. The equality follows by distributing existential shared membership. No functional equivalence follows from a shared pair.

A fragment of degree k needs k incidences. Its exhaustive projection has k(k−1) directed entries before overlap reduction. Returning all neighbors still costs at least their number. Repeated traversal through a shared hub can cost the sum of posting lengths. This explains why linear storage does not guarantee local reasoning.

The canonical pilot interns primitive, pair and complete-sequence descriptors. It retains executable sequences and fragment lists too. Thus it tests interning overhead, not a completed single-source execution DAG. Sliding pairs are normalized derived fragments, not necessarily literal binary AST children. Primitive order and repeated occurrences remain in the original executable program. Independent learned associations, guard conditions and semantic equivalences require additional evidence beyond constituents. The current representation supplies no justification to delete them.

## Locked equivalence trial

Source/protocol review preceded 32 entropy seeds. Catalogs have 128 distinct length-five sequences. The median number of distinct full behaviors was 120. Queries alternate shared-pair objectives and independent catalog objectives. Each candidate receives the same full-domain terminal test. Exact verifier equivalence can stop before the planted syntax. Anchors are excluded. Some random targets equal their anchor and have no alternative equivalent program; those searches correctly exhaust 127 candidates. Every arm obtains exactly the same result and proposal sequence. This trial compares one-hop exhaustive projections, not C98's two-hop capped graph.

|Arm|Median build ms|Query selection ms|Complete measured CPU ms|Serialized bytes|
|---|---:|---:|---:|---:|
|Explicit projection|0.484|1.176|3.803|14904|
|Implicit postings|0.108|1.283|2.794|7270|
|Interned descriptors|0.174|1.275|2.861|8116|
|Lazy projection|0.108|1.286|2.796|7266|
|Selective warm cache|0.113|1.267|2.762|7271|
|Conventional inverted|0.107|1.290|2.786|7270|

All have median 1252.5 proposals over 32 queries. Implicit, lazy and inverted deliberately use one implementation. Selective caches traversed neighborhoods until mutation, without a learned utility test. Median paired implicit savings against exhaustive projection were **27.55%**, bootstrap 95% interval **26.99–28.17%**. Against inverted the estimate was **0.44%**, interval **−0.46–1.69%**. The priced metric adds 0.01 ms per proposal equally and cannot establish a 20% advantage versus inverted. The CPU-only saving is not Milestone C's full preregistered outcome at a stronger price or broader workload. All measurements include build, serialization, candidate execution, one insertion/removal round and rebuilding. Query fixtures and offline replay excluded. One timing per arm per seed, randomized order, supports coarse differences. Median serialized bytes fell 51%.

The independent checker regenerated all queries and reran first-match correctness and 6,144 ordered traces. Mutations invalidate selective caches and check full neighborhood parity. The first checker asserted every query must solve, overlooking the explicitly excluded anchor case. The raw experiment needed no repair. The checker was corrected to require complete exhaustion and absence of any matching behavior in those cases. [Checks](checks.json).

## Dense stress and retirement

One exploratory catalog each at 100, 1,000, 10,000 and 100,000 unique length-six sequences. 100,000 out of 262,144 possible syntactic strings is a high sampling fraction. No claim that behaviors are all distinct.

|Catalog|Build ms|Serialized bytes|First-query µs|Neighbor count|Cap16 full recall|
|---:|---:|---:|---:|---:|---:|
|100|0.304|7412|10|31|51.61%|
|1000|1.812|75386|27|206|7.77%|
|10000|18.193|766002|232|1928|0.83%|
|100000|223.277|8208297|644|6934|0.23%|

The first program changes across catalogs. These are stress samples, not paired fixed-competition scaling. Cold serialization at 100,000 took 73.8 ms. All neighborhoods remain accessible without a cap. No proof of economical cold discovery among thousands of plausible neighbors. A cap protects work by sacrificing recall. Explicit exhaustive projection at this size was not attempted. Add/remove traverses constituent postings locally, while eager projection rebuilds all neighborhoods. Selective retirement drops optimization cache entries without deleting executable knowledge. Real revision and confidence changes were not implemented.

## Stronger transfer probe, exploratory

32 original seeds, five targets per seed. An older composite is followed by an irrelevant recent one. Test older reuse, two older parents, moved fragment, reversed fragment and random target, shuffled. Both systems receive identical ordered composite operands and generic concatenation search. The primitive-only control searches the same candidate lengths under 600 proposals. Retention solved 126/160 at median 45 proposals. Removing older composites solved 74/160 at median cap600. Primitive-only solved 84/160 at median507.5. The conventional library arm exactly matched retention. Failures and programs are in acquisition.json.

This confirms discovery access beyond most-recent reuse on a deliberately engineered catalog. Retained composites are supplied independently from the primary query trial. No acquisition chain or autonomous proposal hierarchy was demonstrated. The reversal and random tasks can be outside the bounded operand grammar. Raw observations reconstruction, semantic-link discovery, bidirectional preimage amortization and conditional applicability remain untested here. C98's Level2 behavior is retained in the baseline, without new integration claims.

## Complexity ledger

All arms retain eight executable primitives, one sequence composition operator, one verifier and one fallback loop. Two fundamental relational operations are membership and inverse membership. No new learned cognitive rule. Full programs remain the authority. Fragment incidence and reverse postings are derived indexes. Explicit adds one materialized pair category. Selective adds one disposable neighbor cache. Interned pilot adds a duplicated descriptor map. No specialized controller was added. This is evidence for subtracting projected adjacency, not for final unification of every conceptual responsibility.

## Milestones and questions

A partial, exact lossless one-hop ordering parity passed but original capped C98 acquisition was not rerun with replacement. B passed, storage fell 51%. C partial, CPU improved 27.55% at identical outcomes but proposal-priced lifecycle gain and longer workloads not established. D untested at fixed competition and failed as a general claim from dense stress. E partial, older knowledge improved controlled discovery. F untested. G failed versus equally privileged inverted indexing. H partial, no new execution primitives, yet canonical pilot duplicates data. I partial for local cache invalidation and exact add/remove only.

Concepts can supply connectivity through constituent incidence. Ordered dependency and inherited membership are implied; functional equivalence and contextual utility need evidence. Hierarchy can follow actual nesting, but this sequence pilot derives pair overlap. Goals can constrain evaluation through existing finite behavior or preimages, with costs charged. Explicit schemas deserve no presumption of superiority. Unfamiliar semantic discovery and general cumulative growth remain unestablished. The simplest supported architecture is executable composition plus a derived reverse-constituent index, scoped evidence, exact evaluation and reversible local caching. This is conventional implicit graph representation.

Next test a truly canonical DAG through native execution and update its reverse-constituent view, while giving conventional interning the same semantics. Preserve C98 acquisition controls and add unrelated recent items. Freeze a fixed-degree panel and a genuinely growing viable-neighbor panel. Count full proposal traces and maintain all alternatives. Do not expand to another selection controller before that representation passes parity.

## Reproduce

Python standard library, from repository root. python3 docs/c98/verify.py docs/c98/confirmatory_raw.jsonl.gz --results docs/c98/confirmatory_results.json --mode confirmatory. Use a disposable copy for python3 docs/c99/experiment.py, then audit.py, scale.py and acquire.py. Scripts overwrite research result files. Raw times are CPU ns. No physical energy or full process resident memory measurement. This report is a standalone research result with explicit incomplete gates.

### Final independent-review corrections

[Read-only review](review.md) identified additional scope limits after the locked run. Selective-cache bytes were measured empty. Parity validation then warms every anchor before timing mutation, so that arm's total includes validation-induced cache disposal. The all-neighbor parity check itself is outside timers. Common fallback code repeatedly constructs set(ordered) inside a list comprehension, adding avoidable O(N times neighborhood-size) work. Consequently the paired CPU difference describes this harness, and does not certify minimal lifecycle implementations. The 51% storage result applies to explicit versus uncached implicit state. Selective total-state memory remains unmeasured. Cap16 figures are retained-neighbor fractions only. The transfer catalog supplies macros. Treat E as exploratory bounded vocabulary reuse. F remains untested. Original raw results and source are preserved. These findings narrow C and I further.
