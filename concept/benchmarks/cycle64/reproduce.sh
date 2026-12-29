#!/bin/sh
# Run from the repository root. Write outside the historical evidence trees.
set -eu
out=$(mktemp -d)
echo "Saving results in $out"
mkdir "$out/base"
git archive cc95486 | tar -x -C "$out/base"
(
    cd "$out/base"
    for m in pre64 pre64_controls pre64_followup pre64_balance; do
        python3 -m concept.benchmarks.$m > "$out/$m.json"
    done
    python3 -m concept.benchmarks.cycle64.baseline > "$out/parts.json"
)
python3 -m concept.benchmarks.pre64_controls > "$out/controls.json"
for m in chain blind diagnose limits interference; do
    python3 -m concept.benchmarks.cycle64.$m > "$out/$m.json"
done
python3 -m pytest -q -rs tests concept/tests concept/benchmarks/astra62 > "$out/tests.txt"
cat "$out/tests.txt"
