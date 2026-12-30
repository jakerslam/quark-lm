set -eu
# Run in a disposable copy of docs/f104 with sibling historical sources.
python address.py >address.jsonl
python growth.py >growth.jsonl
python placement.py >placement.jsonl
: >pilot-traces.jsonl
: >traces.jsonl
python pilot.py >pilot.jsonl
mv traces.jsonl pilot-traces.jsonl
python doors.py >doors.jsonl
python dynamic.py >dynamic.jsonl
python dynamic.py shift >dynamic-shift.jsonl
python threads.py >threads.jsonl
python extra.py >extra.txt
python translation.py >translation.jsonl
python periods.py >periods.jsonl
python remap.py >remap.txt
sh verify.sh
