#!/bin/sh
# Run from repository root. Never overwrite pinned historical evidence.
set -eu
dir=${1:-"$(mktemp -d)"}
mkdir -p "$dir/after"
dir=$(cd "$dir" && pwd)
echo "Results in $dir"
root=$PWD
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
(cd "$scratch" && PYTHONPATH="$root" python3 -m concept.benchmarks.autoresearch_cycle62)
cp "$scratch/docs/concept_autoresearch_cycle62.json" "$dir/after/replay.json"
for probe in integrity live autonomy pressure generations stream; do
    python3 -m "concept.benchmarks.astra62.$probe" > "$dir/after/$probe.json"
done
for probe in composition economics scaling transfer paired; do
    python3 -m "concept.benchmarks.cycle63.$probe" > "$dir/$probe.json"
done
python3 -m pytest -q -rs tests concept/tests concept/benchmarks/astra62 > "$dir/after/tests.txt"
cat "$dir/after/tests.txt"
