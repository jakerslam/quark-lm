#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
echo "Results in $out"
mkdir "$out/prod" "$out/gen"
git -C ../.. archive acd98ad5 concept | tar xf - -C "$out/gen"
git -C ../.. archive 10ba197 concept | tar xf - -C "$out/prod"
PYTHONPATH="$out/gen" python genesis.py > "$out/genesis.json"
export PYTHONPATH="$out/prod:${PYTHONPATH:-}"
python controls.py > "$out/controls.json"
python circuits.py > "$out/circuits.json"
python loops.py > "$out/loops.jsonl"
python tape.py > "$out/tape.jsonl"
python verify.py "$out"
