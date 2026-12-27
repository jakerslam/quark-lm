"""Reproduce key Cycle 28 results from its unmodified Git tree."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]

SCRIPT = """
import json
from pathlib import Path
from concept.benchmarks.cycle28_families import acquire_families
from concept.benchmarks.cycle28_search import historical_interference
from concept.benchmarks.cycle28_cumulative import run
idx, f = acquire_families(Path('families.json'))
h = historical_interference(idx)
c = run(lambda _: None)
print(json.dumps({
    'families': len(f['families']),
    'unseen_correct': sum(r['correct'] for r in f['unseen']),
    'historical_100': {r['mode']: r['result']['correct'] for r in h['rows'] if r['size'] == 100},
    'checkpoint_100': [{'seed': s['seed'],
        'unique': {k: v['acquisition']['unique_validated'] for k, v in s['checkpoints']['100'].items()},
        'frozen': {k: v['frozen']['solved'] for k, v in s['checkpoints']['100'].items()}} for s in c['seeds']]}))
"""


def run():
    archive = subprocess.run(["git", "archive", "6f4c34b", "concept"], cwd=ROOT,
                             check=True, capture_output=True).stdout
    with tempfile.TemporaryDirectory(prefix="concept-c29-baseline-") as tmp:
        subprocess.run(["tar", "-x"], input=archive, cwd=tmp, check=True)
        p = subprocess.run([sys.executable, "-c", SCRIPT], cwd=tmp, check=True, text=True, capture_output=True)
    observed = json.loads(p.stdout)
    docs = ROOT / "docs"
    cumulative = json.loads((docs / "concept_cumulative_learning_tournament_v3.json").read_text())
    expected = [{"seed": s["seed"],
                 "unique": {k: v["acquisition"]["unique_validated"] for k, v in s["checkpoints"]["100"].items()},
                 "frozen": {k: v["frozen"]["solved"] for k, v in s["checkpoints"]["100"].items()}}
                for s in cumulative["seeds"]]
    old_history = json.loads((docs / "concept_cycle28_historical_interference.json").read_text())
    historical = {r["mode"]: r["result"]["correct"] for r in old_history["rows"] if r["size"] == 100}
    return {"baseline": "6f4c34b", "observed": observed,
            "matches": {"cumulative": observed["checkpoint_100"] == expected,
                        "historical_100": observed["historical_100"] == historical,
                        "families": observed["families"] == 3 and observed["unseen_correct"] == 6}}
