#!/usr/bin/env bash
# Replay in a fresh directory, keeping the original measurements intact.
set -euo pipefail
cd "$(dirname "$0")"
src="$PWD"
out="$(mktemp -d)"
echo "Replaying in $out"
cd "$out"
python "$src/run.py" > raw.jsonl
python "$src/certify.py" > audit.jsonl
python "$src/summary.py" > summary.txt
python "$src/acquire.py" > questions.jsonl
python "$src/frontier.py" > frontier.jsonl
python "$src/questions.py" > questions.txt
python "$src/compare.py" "$src" "$out"
