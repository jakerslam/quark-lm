# Methods and reproducibility

We used the production modules at 35e15c9399eb0e8ba48492c73e6d0de06e6c5990 and 88c4c2a3efa434813201378609fff77dbf483ced. The [runner](run.py) extends the [Astra Cycle 76 experiment](https://github.com/jakerslam/quark-lm/tree/ca3b648/docs/dogfood76). No production files changed.

## Paired streams

Seeds 760 and 761 replay the original 32 requests each. Seeds 770 and 771 each use four nine-request blocks. In every block the teacher presents three new pairs, one new triple, two revisits, a density query and the original unsuccessful disjunction (symmetry or density). Fresh blocks also contain the same harder unsuccessful query, symmetry and density with an even edge count. We chose that conjunction to keep many alternatives consistent with the positives. The parity requirement is outside this library. Failure to fit is appropriate.

Within each stream we select distinct training behaviors without replacement for the new tasks. Each learner starts with the nine benchmark seeds and six additional signed paths. The fresh streams replace five of these six with length-four paths. A + follows an edge forward, a - backward. An independent reachability routine supplies training labels. Training uses every three-node graph plus 128 unique four-node graphs. The fresh seeds also change these four-node samples and each uses a new audit panel. Each audit panel has 512 unique five-node graphs. Each task is scored on its entire panel only after serialization. No audit data enter selection. Trials within a stream share observations. Different streams can share targets. These are purposeful variations of one domain, not independent random draws across intellectual domains.

Each arm receives identical labeled examples. No goals, discovery timing, clauses or task names are supplied to the learner. We request conjunction synthesis, with its default maximum arity of three. Each step starts in a fresh interpreter and restores the previous serialized learner. The arms execute in shuffled order with isolated snapshots. The runner restores each final snapshot again. The initial vocabulary is given. All subsequent expressions are acquired by the production interface.

* **Full** enables promotion and discovery after promotion, with 16 outer attempts and 16 internal calls per request. Discovery decisions within this policy use the revision's ordinary behavior.
* **Default** enables promotion and leaves discovery unspecified. Both revisions leave it off.
* **Static** uses Cycle 77 with promotion off.
* **No prune** runs the Cycle 77 full policy with implication pruning disabled.
* **Unfiltered** runs the Cycle 77 default policy without the positive filter. Canonical deduplication stays on. This isolates filtering under equal retention.
* A separate diagnostic replay drops certificates with post-seed premise IDs from the previous full snapshot. It preserves all expressions. This measures immediate pruning dependence, not effects on future discovery. The control does not continue the stream.

Cycle 76 reruns use full and default. CPU milliseconds cover restore, resolve (including discovery), and serialize, measured by process time. The extra arms, diagnostic replays, teacher data, scoring, interpreter startup, transport and fixture construction are outside each policy's charge. Timing runs shared a host with other jobs including tests. Each policy ran once per request, so treat timings as descriptive. Candidate exams count singleton or compound comparisons, excluding atom evaluation and mask construction. The raw traces record these separately from prover calls and discovery CPU. Unresolved requests have null errors and never count as correct on the audit panel.

## Diagnostics

[Repeat](repeat.py) repeats the prior fixed 128-observation symmetry-and-density probe eight times, warm and restored, with normal and forced discovery on reuse. [Orientation](orientation.py) replays the prior equivalent-converse experiment on a separate eleven-token fixture. [Work](work.py) counts calls to the public expression evaluator inside discovery on a separate replay of the first four requests. These diagnostics are outside the timed streams.

[Scaling](scaling.py) uses the Cycle 77 benchmark fixture with the same first 64 positives and negatives where available. The harder tasks have only 26 and four positives respectively. Each filtered/unfiltered pair uses identical samples. The last task accepts diagonal-only relations with an even edge count. The distinct behaviors column counts different truth vectors over all 512 three-node graphs, without inferring universal equivalence. This synthetic fixture is separate from the growing learners.

[Witness](witness.py) checks a necessary condition for fitting a conjunction. Collect every seed true on every positive. If a negative satisfies all those seeds, any conjunction covering the positives must also cover that negative. Every learned atom here is itself a conjunction of seeds, so the argument includes the whole attainable vocabulary. It does not apply unchanged if the grammar expands. A missing witness gives no guarantee of a fit within the arity limit. This diagnostic uses training data only.

## Run from this branch

Use Python 3.12 with the repository test dependencies. The second worktree must be a new directory.

```sh
root=$PWD
old=$(mktemp -d)/cycle76
git worktree add --detach "$old" 35e15c9
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1
export PYTHONPATH="$root:${PYTHONPATH:-}"
python -m pytest -q concept/tests
cd docs/sustained
for i in 760 761 770 771; do
  STREAM=$i python run.py "$i"
  OLD=1 STREAM=$i PYTHONPATH="$old:$PYTHONPATH" python run.py "$i"
done
for probe in repeat orientation work scaling witness guard early; do
  python "$probe.py" > "$probe.json"
done
python summary.py > summary.json
```

The published runs interleaved revision jobs. The commands above run them sequentially. The [summary script](summary.py) also checks the saved raw traces without rerunning the experiments.

## Separate feasibility experiment

[Guard test](guard.py) compiles a process-local copy of the pinned synthesis function with one inserted condition after mask construction. This is an experimental variant, excluded from all production comparisons. Intersect the negative bits of every surviving atom. If any bit remains, skip candidate search and let the existing unresolved path handle the request. Both arms restore the same snapshot independently. Each uses promotion with discovery off. The harness alternates call order, checks identical status, clauses, promotion, expression and byte-identical serialized state, and advances from the stock snapshot. These timings cover resolve only. Each fresh stream runs in one process for this diagnostic.

[Early check](early.py) is an exploratory follow-up chosen after seeing the first guard's result. It builds the same masks one negative graph at a time across all survivors. When every survivor accepts a negative, it stops evaluating graphs. It shuffles all training observations with seed 1776 in both arms to avoid exploiting graph enumeration order. Compare only against its own paired baseline. Neither check was used to produce the main findings.
