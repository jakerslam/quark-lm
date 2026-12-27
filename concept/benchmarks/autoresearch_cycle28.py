"""Run Cycle 28 experiments and write repository-relative research artifacts."""

from __future__ import annotations

import argparse
import cProfile
import hashlib
import json
import os
from pathlib import Path
import platform
import pstats
import subprocess
import sys
import tempfile
import time

from concept.benchmarks.cycle28_families import acquire_families, composition_experiment, marginal_reuse, printable
from concept.benchmarks.cycle28_grounded import run as grounded

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
BASELINE = "563df0e"


def write(name, data):
    (DOCS / name).write_text(json.dumps(printable(data), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def history():
    """Run the unmodified historical source in a temporary directory."""
    with tempfile.TemporaryDirectory(prefix="quark-c28-history-") as tmp:
        archive = subprocess.run(["git", "archive", BASELINE, "concept"], cwd=ROOT,
                                 check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x"], input=archive, cwd=tmp, check=True)
        start = time.perf_counter()
        p = subprocess.run([sys.executable, "-m", "concept.benchmarks.autoresearch_cycle27"],
                           cwd=tmp, text=True, capture_output=True, check=True)
        elapsed = time.perf_counter() - start
        names = ("concept_selective_activation_tournament.json", "concept_cumulative_learning_tournament_v2.json",
                 "concept_complexity_frontier_v2.json", "concept_acquired_intelligence_scaling.json",
                 "concept_grounded_intelligence_expansion.json")
        results = {}

        def stable(x):
            if isinstance(x, dict):
                return {k: stable(v) for k, v in x.items()
                        if not any(s in k.lower() for s in ("time", "seconds", "_sec", "_ms", "per_sec", "rank_ms"))}
            if isinstance(x, list):
                return [stable(v) for v in x]
            return x

        for name in names:
            original = json.loads((DOCS / name).read_text())
            reproduced = json.loads((Path(tmp) / "docs" / name).read_text())
            results[name] = {"stable_fields_match": stable(original) == stable(reproduced),
                             "reproduced": reproduced}
        profile_path = Path(tmp) / "profile.stats"
        code = ("import cProfile; from concept.benchmarks.autoresearch_cycle27 import "
                "run_acquired_intelligence_scaling; cProfile.run('run_acquired_intelligence_scaling()', 'profile.stats')")
        subprocess.run([sys.executable, "-c", code], cwd=tmp, check=True, capture_output=True)
        stats = pstats.Stats(str(profile_path)).stats
        top = sorted(stats.items(), key=lambda item: item[1][3], reverse=True)[:20]
        profile = [{"function": f"{Path(k[0]).name}:{k[1]}:{k[2]}", "calls": v[1],
                    "self_seconds": v[2], "cumulative_seconds": v[3]} for k, v in top]
        return {"baseline": BASELINE, "seconds": elapsed, "results": results,
                "profile": profile, "summary": p.stdout.split("=== Cycle 27 Summary ===")[-1].strip()}


def regressions():
    results = []
    for directory in ("concept/tests", "tests"):
        command = [sys.executable, "-m", "unittest", "discover", "-s", directory]
        start = time.perf_counter()
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        results.append({"command": ["python3", *command[1:]], "exit_code": result.returncode,
                        "seconds": time.perf_counter() - start, "output": result.stdout + result.stderr})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=("all", "history", "families", "search", "cumulative", "grounded", "rss", "profile", "tests"),
                        default="all")
    args = parser.parse_args()
    DOCS.mkdir(exist_ok=True)
    selected = lambda part: args.part in ("all", part)
    if selected("history"):
        print("Reproducing Cycle 27", flush=True)
        h = history()
        write("concept_cycle28_historical_reproduction.json", h)
        write("concept_runtime_profile_v2.json", {"baseline": BASELINE, "workload": "Cycle 27 acquired scaling",
                                                 "functions": h["profile"]})
    if any(selected(p) for p in ("families", "search", "grounded")):
        library_path = DOCS / "concept_cycle28_library.json"
        print("Acquiring and validating families", flush=True)
        index, family_report = acquire_families(library_path)
        if selected("families"):
            composition = composition_experiment(index)
            index.save(library_path)
            write("concept_capability_family_discovery.json", family_report)
            write("concept_hierarchical_abstraction.json", {"families": family_report["families"],
                  "templates": family_report["templates"], "operation_composition": composition,
                  "persistent_library": "docs/concept_cycle28_library.json"})
            write("concept_unseen_parameter_inference.json", {"tasks": family_report["unseen"],
                  "edge_cases": family_report["edge_cases"]})
            write("concept_abstraction_compression.json", {"discovery": family_report["discovery"],
                  "persistent_bytes": family_report["persistent_bytes"],
                  "storage": family_report["storage"],
                  "discovery_seconds": family_report["discovery_seconds"],
                  "acquisition_seconds": family_report["total_seconds"]})
            write("concept_cycle28_controlled_marginal.json", marginal_reuse(index))
        if selected("search"):
            from concept.benchmarks.cycle28_search import run as search_run, historical_interference
            print("Measuring search and library scaling", flush=True)
            result = search_run(index)
            historical = historical_interference(index)
            write("concept_cycle28_historical_interference.json", historical)
            write("concept_lazy_search_tournament.json", {"schedules": result["schedules"],
                  "cold": result["cold"], "notes": result["notes"]})
            write("concept_large_library_scaling.json", {"rows": result["stress"], "notes": result["notes"]})
            amortization = []
            for row in result["stress"]:
                if row["mode"] != "E_hierarchical" or row["size"] == 0:
                    continue
                base = next(r for r in result["stress"] if r["size"] == row["size"]
                            and r["task"] == row["task"] and r["mode"] == "B_flat")
                saving = base["timing"]["median_seconds"] - row["timing"]["median_seconds"]
                cost = family_report["total_seconds"]
                import math
                amortization.append({"size": row["size"], "task": row["task"],
                                     "measured_warm_saving_seconds": saving,
                                     "full_family_acquisition_seconds": cost,
                                     "estimated_break_even_successful_uses": math.ceil(cost / saving) if saving > 0
                                     and base["result"]["correct"] and row["result"]["correct"] else None,
                                     "both_correct": base["result"]["correct"] and row["result"]["correct"]})
            for row in historical["rows"]:
                if row["mode"] != "E_hierarchical":
                    continue
                base = next(r for r in historical["rows"] if r["size"] == row["size"] and r["mode"] == "D_lazy")
                saving = base["timing"]["median_seconds"] - row["timing"]["median_seconds"]
                both = base["result"]["correct"] and row["result"]["correct"]
                amortization.append({"size": row["size"], "task": "cycle27_target_D_vs_E",
                    "measured_warm_saving_seconds": saving, "full_family_acquisition_seconds": family_report["total_seconds"],
                    "estimated_break_even_successful_uses": math.ceil(family_report["total_seconds"] / saving)
                    if saving > 0 and both else None, "both_correct": both})
            write("concept_abstraction_amortization.json", {"rows": amortization,
                  "method": "Full source acquisition and family discovery divided by median warm time saved. "
                            "Break-even is meaningful only when both methods solve the task."})
        if selected("grounded"):
            result = grounded(index, DOCS / "concept_cycle28_household_package.json")
            write("concept_grounded_abstraction_transfer.json", result)
    if selected("cumulative"):
        from concept.benchmarks.cycle28_cumulative import run as cumulative
        result = cumulative(lambda s: print(s, flush=True))
        write("concept_cumulative_learning_tournament_v3.json", result)
        write("concept_marginal_learning_productivity_v8.json", {
            "seeds": [{"seed": s["seed"], "checkpoints": {
                k: {c: v["marginal"] for c, v in cp.items()} for k, cp in s["checkpoints"].items()
            }} for s in result["seeds"]]})
    if selected("rss"):
        from concept.benchmarks.cycle28_rss import run as rss
        print("Measuring independent process memory", flush=True)
        write("concept_cycle28_process_memory.json", rss())
    if selected("profile"):
        from concept.benchmarks.cycle28_profile import run as profile
        print("Profiling search and acquisition", flush=True)
        write("concept_cycle28_search_profile.json", profile())
    if selected("tests"):
        print("Running Concept and Core regressions", flush=True)
        results = regressions()
        write("concept_cycle28_regressions.json", results)
        if any(r["exit_code"] for r in results):
            raise SystemExit("Regression failure, see concept_cycle28_regressions.json")
    sources = sorted(str(p.relative_to(ROOT)) for folder in ("concept/quantitative", "concept/tokens", "concept/world", "concept/benchmarks")
                     for p in (ROOT / folder).glob("*.py"))
    write("concept_cycle28_environment.json", {"baseline": BASELINE, "python": sys.version,
          "platform": platform.platform(), "machine": platform.machine(),
          "cpu_count": os.cpu_count(), "seeds": [2801, 2802, 2803],
          "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources}})


if __name__ == "__main__":
    main()
