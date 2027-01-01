# Cycle 123 · Relational generalization

Concept now solves six additional structured objectives, with **nine definitions and ten role contracts**. Four objectives share one constrained proportional inverse. Two direct forward laws reuse the existing exact product. **178/178** generated cases, **940** historical expectations and **288** archived Cycle 122 cases passed. The original Cycle 122 reviewer outcomes also replayed.

[Baseline and capability gaps](autopsy.md) · [Independent review](independent-review.md) · [Two-interval example](plan-example.json) · [Portable inverse](mass-portable.json)

## Capability density

| Objective | Additional definitions first needed | Role rows | Outcome and scope |
|---|---:|---:|---|
| `mass.solutions` | 2 | 1 | Reuses exact linear inversion and adds a domain restriction. Given signed net force and acceleration on the same axis, zero/zero admits every positive mass, and nonzero/zero admits none. The legacy numeric objective remains separately callable. |
| `flow.required_rate` | 1 | 1 | Constant nonnegative inflow given delivered volume and elapsed time. |
| `power.solutions` | 1 | 1 | Constant nonnegative draw given consumed energy and elapsed time. |
| `motion.elapsed` | 1 | 1 | Nonnegative elapsed time from signed displacement and uniform signed velocity. |
| `netflow.change` | 2 | 2 | Signed net volume change from nonnegative inflow and outflow magnitudes and a known constant net rate. Initial or available volume requires separate evidence. |
| `plan.within_budget` | 2 | 4 | Charges two separately accounted constant-power intervals to one energy budget. Each interval has its own rate, duration and applicability observation. |

Singleton inverses are checked by substitution into the original law. For zero coefficient and zero target, the equation holds for every value in the quantity's domain. For a nonzero target it holds for none. For nonzero coefficient the unique rational root is checked against that domain. An empty set is a solved impossibility result. Missing inputs are unknown, duplicate bindings are ambiguous, and a failed applicable-scope assertion is blocked. Conditional caller assumptions remain visible. The model does not represent arbitrary finite unions, general intervals or nonlinear inverses.

The reviewer specified 50 direct cases and six withheld cases. The direct cases yielded 24 exact decisions or sets and 26 expected safe refusals. Another 1,024 rational inverse probes checked solution sets. The reviewer also replayed full and sliced JSON closures. Variable flow was blocked even at zero elapsed time because the scoped interface requires the constant-rate assertion. No applicability was induced from finite observations.

## Semantic wiring

The final withheld objective uses two sequential stages. Net flow in one stage determines a volume, which is transferred at a specified rate. The duration of that second stage is also the duration for delivering ideal lift work. The reviewer supplied two role rows establishing those connections. The existing net-flow, work, duration and power-inverse relationships provided the computations. There were **zero new executable definitions** and nine definitions in the restored dependency closure. It returned a fractional setting, a unique zero, an empty set, an unrestricted nonnegative set, and two correct refusals.

The resolver selected the inputs by exact declared role and derived the intermediate quantities. It did not infer that the transfer and lift occur throughout the same interval. Per-interval constant-rate assertions, shared budget identity, and bindings between distinct physical processes remain problem evidence. Same-unit distractors resolve only when the semantic roles identify the applicable fact. Duplicate bindings preserve ambiguity. An incorrectly labeled observation can still corrupt an answer.

The six shipped objectives required ten role rows. After the first inverse, each further inverse reused it with one typed wrapper and one role row. The held-out composition needed only role connections. This is lower marginal implementation effort in these examples. Two connections on this task and three on Cycle 122's tank-and-heater task measure different compositions and cannot establish a trend in manual wiring.

## Subtraction and conventional comparison

The initial direct accumulation helper wrapped an existing scalar product and a nonnegative-time guard. Removing the helper kept guard checks in the two typed wrappers and reused the existing multiplication implementation. The same 178 cases passed. The inverse helper survived because it centralizes the solution-set/domain intersection across four families.

| Variant | Definitions | Encoded executable body bytes | Compact definition bytes |
|---|---:|---:|---:|
| Both new helpers, before subtraction | 52 | 3,444 | 17,905 |
| Retained inverse helper | 51 | 3,388 | 17,498 |
| Inlined typed specializations | 50 | 3,407 | 17,005 |

The surviving helper removes repeated executable structure while increasing total serialized size by 493 bytes over inlining. Its case rests on a shared place to maintain inverse behavior. One paired tournament pass showed noisy timing differences and offers no speed claim. The matched conventional typed-functions control also covered the 50 reviewer direct requests, with the same scoped observations and role validation. It delivered the same outcomes substantially faster, with fewer traced Python allocations. It emits outcomes without constructing recipes or traces. The product, linear constraint and exact observational binding are established methods.

A bounded acquisition probe prioritized the known net-rate-times-time shape under a supplied bilinear grammar, using observations from the net-flow law. Primitive enumeration found an algebraically equivalent candidate on attempt eight. Both the retained shape and an equivalently informed conventional macro found it on attempt one. Basis checks certify the result for the supplied grammar. No executable promotion or autonomous applicability or semantic discovery occurred. [Probe](acquisition.txt)

## Matched operational costs

Twelve alternating fresh-process pairs compare Cycle 122 at `e9d9d72` with Cycle 123. The workloads include 344 archived recipes, 192 Cycle 121 formulation requests and 288 Cycle 122 formulation requests. Memory reports traced Python allocations. Initialization includes full catalog validation. Restoration includes parsing, dependency validation and replay of definition evidence. Query verification is comparison with the existing reference, separate from reference construction and export checks.

| Median metric | Cycle 122 | Cycle 123 |
|---|---:|---:|
| Runtime Python source bytes | 44,032 | 45,298 |
| Knowledge pack bytes | 30,167 | 39,476 |
| Role metadata bytes | 1,830 | 2,754 |
| Retained model and registry bytes | 122,517 | 169,116 |
| Peak initialization bytes | 161,188 | 218,080 |
| Initialization CPU, ms | 5.51 | 8.59 |
| Full definition restoration CPU, ms | 4.77 | 7.38 |
| 344 archived bound recipes CPU, ms | 69.59 | 67.87 |
| 192 Cycle 121 formulations CPU, ms | 9.83 | 10.43 |
| 192 Cycle 121 recipe executions CPU, ms | 16.31 | 15.67 |
| 536 archived comparisons CPU, ms | 10.63 | 12.07 |
| 288 Cycle 122 formulations CPU, ms | 6.70 | 7.20 |
| 288 Cycle 122 executions CPU, ms | 16.76 | 15.29 |
| 288 Cycle 122 comparisons CPU, ms | 0.22 | 0.16 |
| 288 Cycle 122 queries peak allocation, bytes | 903,334 | 904,664 |

Retained allocations rose about 38%, and median initialization and full restoration CPU rose about 56% and 55% respectively. Formulation on the archived Cycle 122 workload rose about 7%, while execution fell about 9%. These timings describe the sampled run. [Raw trials](matched.json) Query peak memory stays close on the matched workloads. The resolver, guarded planner, routing engine and storage architecture needed no changes. A profile of the full tournament attributes most of the harness cost to repeated portable export, deep copying and revalidation. Execution and formulation dominate the measured query path, depending on the workload. No new cache was added.

The next operational target is to connect rate laws to explicitly identified intervals and resource accounts, then test whether those connections reduce repeated role wiring across unseen compositions. The fundamental remaining gap is grounding applicability and semantic correspondence in observations.

## Replay

Run from `docs/c123` with assertions enabled. Set `C122` to a checkout at `e9d9d72`.

```sh
python tournament.py
python reviewer.py | diff -u reviewer-after.txt -
python reviewer-direct.py
python portability.py | diff -u portability.txt -
python matched.py --baseline "$C122/docs/synthetic/cumulative" --repeats 12
python acquisition.py
cd ../c119
python prior.py
```

From `docs/synthetic/cumulative`, run `python formulation.py ../../c123/plan-example.json`. The reproducible core lock was `d0e4496`. The reviewer replayed the final implementation after subtraction and validation hardening.
