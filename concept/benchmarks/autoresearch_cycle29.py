"""Run the Cycle 29 campaign and write reproducible research artifacts."""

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
    (DOCS / ("concept_cycle29_" + name + ".json")).write_text(
        json.dumps(printable(data), indent=2, sort_keys=True, default=str) + "\n")


def regressions():
    rows = []
    for directory in ("concept/tests", "tests"):
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", directory]
        start = time.perf_counter()
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        rows.append({"command": ["python3", *cmd[1:]], "exit_code": p.returncode,
                     "seconds": time.perf_counter() - start, "output": p.stdout + p.stderr})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=("all", "baseline", "tournament", "diagnostics", "tests"), default="all")
    part = parser.parse_args().part
    selected = lambda p: part in ("all", p)
    if selected("baseline"):
        from concept.benchmarks.cycle29_baseline import run
        print("Reproducing Cycle 28", flush=True)
        write("baseline", run())
    if selected("tournament"):
        from concept.benchmarks.cycle29_campaign import run
        write("tournament", run(lambda message: print(message, flush=True)))
    if selected("diagnostics"):
        from concept.benchmarks import cycle29_diagnostics as d
        print("Running diagnostics", flush=True)
        write("autopsy", d.autopsy())
        audit, graph = d.recursive_audit(DOCS / "concept_cycle29_learned_graph.json")
        write("recursive_audit", audit)
        write("domains", d.domains())
        write("inspector", d.inspector_experiment(graph))
        write("grounded_transfer", d.grounded_transfer(graph))
        write("operation_parameters", d.operation_parameters(graph))
        write("exploratory_reuse_ablation", d.reuse_ablation())
    if selected("tests"):
        print("Running Concept and Core regressions", flush=True)
        rows = regressions()
        write("regressions", rows)
        if any(r["exit_code"] for r in rows):
            raise SystemExit("Regression failure, see the recorded output")
    files = sorted([*ROOT.glob("concept/benchmarks/cycle29_*.py"),
                    ROOT / "concept/benchmarks/autoresearch_cycle29.py",
                    ROOT / "concept/quantitative/engine.py", ROOT / "concept/quantitative/lazy_search.py",
                    ROOT / "concept/quantitative/bottom_up_synth.py",
                    ROOT / "concept/tokens/abstraction.py", ROOT / "concept/tokens/anti_unify.py",
                    ROOT / "concept/tokens/cognitive_token_lib.py", ROOT / "concept/world/knowledge_engine.py",
                    ROOT / "concept/tokens/recursive_library.py", ROOT / "concept/tokens/autonomous_reasoner.py",
                    ROOT / "concept/tokens/cognitive_inspector.py"])
    write("environment", {"baseline": "6f4c34b", "python": sys.version, "platform": platform.platform(),
          "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}})


if __name__ == "__main__":
    main()
