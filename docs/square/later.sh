set -eu
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git archive 10ba197 concept/architecture | tar -x -C "$temp"
PYTHONPATH=. python3 docs/square/later.py "$temp/concept/architecture"
