# Selective activation and recursive construction

**A verified exact-scope index prevented global catalog growth from increasing warm lookup work. Feedback helped inside crowded buckets only when applicability repeated. The strongest conventional control, repeated squaring of a bitset relation, reproduced the recursive construction and had lower measured cost.**

This exploratory study starts from Cycle 108 a5d6714. It is a standalone positive control for activation and reuse, with no changes to production or to the Concept planner. It uses independently replayed exact-length reachability on 48-node directed graphs. Eight fixed seeds, three catalog sizes and three collision loads produce 72 paired histories. A history includes four stages at lengths 2, 4, 8 and 16. All executable answers were checked against step-by-step set traversal.

## Results

|Question|Finding|
|---|---|
|Selective activation|A dictionary keyed by revision and required path length isolates the requested scope. Catalog growth from 100 to 100,000 records does not require more warm global probes. Startup still builds the entire index.|
|Relational conductivity|A verified last-success pointer per binding bucket cut selection probes from about 17,074 to 1,051 at length 16 with 1,024 same-scope decoys. The comparison uses a fixed order for the same bucket. This feedback is ordinary caching of a successful candidate.|
|Automatic abstraction recognition|The learner tests candidate compositions on eight observed inputs. It accepts a length-compatible construction and independently checks all 48 outputs. Accepted relations supply inputs for the next stage. A finite composition grammar and the required length are provided. The conventional power arm computes the same composition directly.|
|Marginal utility|At 100,000 catalog entries and 1,024 decoys, the warm median net benefit versus source memoization was −0.69, −0.67, +0.04 and +2.00 ms across successive stages. Warm pricing excludes the reusable catalog build but charges stage acquisition and applicability-index construction. Length 16 broke even by query 23 in all eight histories at this setting.|
|Large-library recursion|The 16-step relation remained verifiable with 100,000 metadata records present. No full cold-history win follows. Charging the catalog build to the stage, mean length-16 CPU was 115.56 ms for feedback versus 4.91 for source memoization and 0.69 for conventional powering. This cost boundary is a conservative single-stage charge rather than amortization across a long-lived session.|

[Aggregate results](summary.txt) · [Paired raw traces](results.jsonl.gz)

## Where feedback fails

The drift probe gives ranking no authority to certify applicability. It verifies the cached candidate first and falls back to a scoped scan upon failure. With 1,024 candidates and a stationary binding, total probes dropped from about 287,890 to 28,357 over 512 queries. When relevance changed every 64 queries, the reduction was about 278,724 to 57,401. When it changed every query, feedback had zero hits and performed slightly more probes. The probe includes queries for which every candidate fails. These are controlled applicability fixtures, not learned semantic relationships. A conventional last-success cache implements the same policy. [Drift data](drift.txt)

## Scope and accounting

The main experiment intentionally separates total catalog size from in-scope competition. The catalog entries are metadata for other revisions. They are not 100,000 loaded executable composites. The in-scope decoys use synthetic applicability flags, with one helpful relation each stage. The positive signal repeats across binding buckets. Neither test shows that Concept can discover a relevance key for semantically heterogeneous expressions. Whole-table saturation can simplify the deeper graph tasks. The experiment compares four stages inside one supplied task grammar, with no cross-domain claim.

The pricing includes query checks and instrumentation, stage composition, observation reconstruction, table comparison and applicability-index construction where used. The strong conventional control charges repeated squaring once per stage. Ground-truth reference generation is offline. Measurements are one CPU run per arm per seed, with randomized ordering. Peak memory, persisted restoration and selective invalidation of proof dependencies were not measured. The drift probe tests stale rankings, not knowledge revision.

The next discriminating test is a same-scope workload with independently useful competing expressions, changing requirements and a strong conventional system allowed the same semantic features, observation access and compilation. Measure whether acquired applicability conditions can eliminate candidates beyond what exact indexing and cached last success already do. Charge validation and index maintenance over the full stream.

## Replay

From docs/a109, run `python study.py`, `python summarize.py > summary.txt` and `python drift.py > drift.txt` with assertions enabled. Seeds and raw prefix CPU are preserved. The initial full-scan pilot was stopped after it showed prohibitive scaling. The published panel runs that intentionally weak control only at 100 records and retains indexed comparisons at all sizes.
