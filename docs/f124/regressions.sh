#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
(
  cd ../c119
  python prior.py
)
(
  cd ../c122
  scratch=$(mktemp)
  trap 'rm -f "$scratch"' EXIT
  python tournament.py --out "$scratch" | tail -1
  PYTHONPATH=../synthetic/cumulative python reviewer.py | tail -n +2 | diff -u <(tail -n +2 reviewer-after.txt) -
  printf '%s\n' 'Cycle 122 independent outcome log replayed.'
)
(
  cd ../c123
  scratch=$(mktemp)
  trap 'rm -f "$scratch"' EXIT
  python tournament.py "$scratch" | grep '178 correct'
  python reviewer.py | diff -u reviewer-after.txt -
  printf '%s\n' 'Cycle 123 reviewer log, 288 archived cases and 1,024 inverse probes replayed.'
)
