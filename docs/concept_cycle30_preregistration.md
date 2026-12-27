# Cycle 30 preregistration

Baseline a5ad706. Primary workloads and seeds are in concept/benchmarks/cycle30_tasks.py. Seeds 3001–3003, checkpoints 0, 10, 30, 100. Freeze the task definitions and partition rules before implementation. Examples used for selection and verification have disjoint input partitions. Workload generators are visible only to the benchmark. Record hashes of tasks and examples.

## Hypotheses

H314: backward goal refinement constructs valid programs absent from bounded bottom-up search. H315: forward anchors and backward refinement together improve the novel frontier. H316: typed structural alignment transfers useful structure while rejecting incompatible roles. H317: verified ordinary experience enables causal downstream learning under matched budgets. H318: shared executable storage reduces total bytes as redundancy increases, including archives. H319: the same bounded construction mechanism can learn a Boolean relationship from examples. H320: learned strategies improve over fixed search without hidden oracle assistance.

## Primary comparisons

A fresh foundational enumeration; B frozen Cycle 29 recursive search; C backward decomposition using primitive leaves; D combined forward/backward search with a frozen acquired library and structural analogy; E D with autonomous acquisition and consolidation. B, D and E receive the same Cycle 29 warmup graph, with its cost reported. A and C have no acquired library. D versus C includes both forward anchors and library access; paired ablations isolate these. Every condition receives the same observations, primitive semantics, validation and candidate/primitive limits. Record cold and warm cost, execution traces, distinct verified tasks and actual reuse separately. No neural inference.

Frozen problems include nonlinear, branching, shared prerequisites, unseen compositions, contradictory evidence and insufficient information. Structural novelty is checked against the warm and stream programs by symbolic equivalence where supported, and unsupported comparisons are labeled. Non-arithmetic learning uses independently sampled Boolean input/output observations without supplied source programs.

## Primary causal test

Fork identical E states. Both solve the initial task; only one may promote. Run five predeclared downstream levels: parameter change, new composition, shared intermediate, different grounded context, and deeper recursive composition. Include irrelevant and misleading controls. Ablate new executable dependencies and record direct calls, accuracy, construction, primitive and elapsed costs. A contribution requires a verified downstream improvement with a newly acquired dependency actually executed, and loss or increased cost under ablation. Report all forks including unsuccessful acquisition. Three seeds and distinct task families. Include promotion, validation, consolidation and index costs. Do not count exploratory examples as acceptance.

## Storage and diagnostics

Measure canonical active, archive and complete serialized bytes at increasing volume and diversity, including references, evidence and journal. Validate restoration. Diagnose Cycle 29 failures by representability, construction, ranking, rejection and verification; privileged witnesses are separate from oracle ranking of existing candidates. Report failures and limitations. Keep Core unchanged. No paid compute.

## Gates

Report passed, failed, blocked or deferred for each requirement. A positive gate requires measured evidence. In particular, self-reinforcement requires causal improvement on unfamiliar downstream tasks, and strategy learning requires a learned decision rule tested against a fixed policy. Record any protocol amendments before reruns and label post hoc analysis exploratory.

## Implementation clarifications

Before the formal campaign, the marginal workload was extended to two sets of five levels and negative controls. The Boolean experiment uses three-variable truth tables split into six observations and two independent rows. It compares a learned procedure and an ablation against the same constructive search. The structural transfer experiment supplies explicit role and dimension contracts; semantic interpretation is not inferred from numbers. The primary comparison uses a bounded forward bank and inverse refinement, with an additional diagnostic ablation of the forward bank and acquired library.

## Amendment after the first campaign

The first implementation was run on the registered workloads. Its results are preserved in docs/concept_cycle30_initial_tournament.json. After inspecting it, implementation work added shared matching, exact linear deduplication and separate storage accounting. The original workload is no longer a blind test for the revised implementation. Before the revised run, an additional confirmation suite and fresh seeds 3101–3103 were specified in cycle30_tasks.py. The original gates remain unchanged. Confirmation results are reported separately and cannot retroactively establish the initial hypothesis.

## Follow-through diagnostic

After examining the primary results, a separate diagnostic replay was added. Both branches attempt to promote the downstream solution, with only the fork allowed to promote the initial solution. It records actual dependency execution, subsequent promotion and total elapsed cost. This post hoc follow-through does not replace the registered causal gate.

## Family activation correction

An audit of the revised tournament found that the warm graph contained no
parameterized families. The analogy condition therefore never invoked parameter
inference. The revised results are preserved in the compressed pre-family
artifacts. Before another run, the existing Cycle 28 family discovery mechanism
will be applied to verified warm sources, with the resulting families shared by
B, D and E. The Cycle 29 search algorithm remains unchanged. Retrieval and
inference counts will be reported. The primary and first confirmation suites
have been seen. A further confirmation suite with seeds 3201–3203 is specified
before the corrected run. This correction is a new experimental condition.
