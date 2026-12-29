# Reproduction

Start at the repository root on the Astra audit branch. The production baseline is 9eadb05. The intervening compounding72 commits only add research and tests. Use Python 3.12 and repository test dependencies. No training, network or LLM runtime is needed. Run without Python optimization because assertions are checks. Timing varies by host. Some stress tests take minutes.

```sh
D=docs/independent72
python -c 'import json; from concept.benchmarks.independent72.entry import replay; print(json.dumps(replay(),indent=2))' > "$D/gate3.json"
python -m concept.benchmarks.independent72.entry
python -m concept.benchmarks.independent72.ladder > "$D/ladder.jsonl"
python -m concept.benchmarks.independent72.traversal > "$D/traversal.jsonl"
python -m concept.benchmarks.independent72.summary
python -m concept.benchmarks.independent72.noise > "$D/noise.jsonl"
python -m concept.benchmarks.independent72.select > "$D/selection.jsonl"
python -m concept.benchmarks.independent72.construction --small > "$D/small.jsonl"
python -m concept.benchmarks.independent72.construction > "$D/construction.jsonl"
python -m concept.benchmarks.independent72.construction --parent > "$D/parent.jsonl"
python -m concept.benchmarks.independent72.check
python -m pytest -q concept/tests
```

For the earlier disjoint curricula see the [prior reproduction procedure](../compounding72/report.md#reproduction-and-evidence). The [protocol](protocol.md) preceded the ladders. The independent native expression experiment, longer-chain correction, retained graph traversal, split selection and cross-domain probes are additional diagnostics. The first ladder arm called graph is primitive breadth-first intersection projection. The separate traversal run additionally carries a graph of proved implication edges across waves. Its graph is scratch state in the timed process. Each wave also serializes and restores the Concept learner and rechecks certificates. No restart durability is claimed for benchmark caches.

The raw timing units are milliseconds. In the summary, charges denotes the sum of credited certificates over three curricula for each of three rotations at the specified per-curriculum CPU allowance. Execution outputs are checked in the harness before writing logs. The authority and proof checker are the checked-out production implementations. Independent labels use a left-fold relation join. Agreement with those labels is finite evidence. These tests do not constitute an independent formal validation of the entire Tarski checker.
