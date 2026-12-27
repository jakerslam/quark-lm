"""Run preregistered Cycle 30 experiments and write repository-relative artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

from concept.benchmarks.cycle28_families import printable

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"


def write(name, data):
    (DOCS / ("concept_cycle30_" + name + ".json")).write_text(
        json.dumps(printable(data), sort_keys=True, indent=2, default=str) + "\n")


def tests():
    rows = []
    for directory in ("concept/tests", "tests"):
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", directory]
        start = time.perf_counter()
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        rows.append({"command":["python3",*cmd[1:]],"exit_code":p.returncode,
                     "seconds":time.perf_counter()-start,"output":p.stdout+p.stderr})
    write("regressions",rows)
    if any(r["exit_code"] for r in rows): raise SystemExit("Regression failure")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--part",choices=("all","baseline","tournament","confirmation","confirmation_v2","diagnostics","tests"),default="all")
    args = p.parse_args()
    selected = lambda name: args.part in ("all",name)
    if selected("baseline"):
        from concept.benchmarks.cycle30_diagnostics import baseline
        print("Reproducing Cycle 29",flush=True)
        write("baseline",baseline())
    if selected("tournament"):
        from concept.benchmarks.cycle30_campaign import run
        write("tournament",run(lambda s:print(s,flush=True)))
    if selected("confirmation"):
        from concept.benchmarks.cycle30_campaign import run
        write("confirmation",run(lambda s:print(s,flush=True),confirm=True))
    if selected("confirmation_v2"):
        from concept.benchmarks.cycle30_campaign import run
        write("confirmation_v2",run(lambda s:print(s,flush=True),confirm=2))
    if selected("diagnostics"):
        from concept.benchmarks.cycle30_diagnostics import run
        print("Running diagnostics",flush=True)
        for name,data in run().items(): write(name,data)
    if selected("diagnostics"):
        from concept.benchmarks.cycle30_accounting import run
        write("warmup_accounting",run())
        from concept.benchmarks.cycle30_followthrough import run as followthrough
        write("causal_followthrough",followthrough())
    if selected("tests"): tests()
    files = sorted([*ROOT.glob("concept/benchmarks/cycle30_*.py"),
                    ROOT/"concept/benchmarks/autoresearch_cycle30.py",
                    *ROOT.glob("concept/tokens/*constructive*.py"),
                    ROOT/"concept/tokens/structural_transfer.py", ROOT/"concept/tokens/structural_families.py", ROOT/"concept/tokens/structural_matching.py",
                    ROOT/"concept/tokens/abstraction.py", ROOT/"concept/tokens/cognitive_inspector.py",
                    ROOT/"concept/tokens/canonical_storage.py",
                    ROOT/"concept/tokens/recursive_library.py",ROOT/"concept/tokens/autonomous_reasoner.py",
                    ROOT/"concept/quantitative/engine.py",ROOT/"concept/quantitative/lazy_search.py",
                    ROOT/"concept/quantitative/bottom_up_synth.py",ROOT/"concept/tests/test_cycle30.py"])
    write("environment",{"baseline":"a5ad706","python":sys.version,"platform":platform.platform(),
          "source_sha256":{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}})


if __name__ == "__main__": main()
