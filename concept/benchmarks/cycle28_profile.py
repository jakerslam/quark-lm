"""Profile representative new search paths and family acquisition."""

import cProfile
from fractions import Fraction
from pathlib import Path
import pstats
import tempfile

from concept.benchmarks.cycle28_families import acquire_families, observations
from concept.benchmarks.cycle28_search import evaluate_mode, stress_library
from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.selective_synth import build_descriptor_index
from concept.tokens.abstraction import FamilyIndex


def profile(fn):
    profiler = cProfile.Profile()
    profiler.runcall(fn)
    stats = pstats.Stats(profiler).stats
    return [{"function": f"{Path(k[0]).name}:{k[1]}:{k[2]}", "calls": v[1],
             "self_seconds": v[2], "cumulative_seconds": v[3]}
            for k, v in sorted(stats.items(), key=lambda item: item[1][3], reverse=True)[:25]]


def run():
    root = Path(__file__).resolve().parents[2]
    index = FamilyIndex.load(root / "docs/concept_cycle28_library.json")
    rows = []
    for size in (30, 1000):
        lib = stress_library(index, size)
        behavior = BehaviorIndex(lib)
        old, _ = build_descriptor_index(lib)
        demos = observations(lambda x: x + 17, (2, 5, 8, 11))
        held = observations(lambda x: x + 17, (Fraction(1, 2), -3, 19))
        for mode in ("B_flat", "C_cycle27", "D_lazy", "E_hierarchical"):
            def task():
                for _ in range(5):
                    evaluate_mode(mode, lib, behavior, old, index, demos, held)
            rows.append({"size": size, "mode": mode, "functions": profile(task)})
    with tempfile.TemporaryDirectory() as tmp:
        acquisition = profile(lambda: acquire_families(Path(tmp) / "library.json"))
    return {"method": "cProfile, five warm searches per mode. Profiling adds overhead. Index construction is outside the search profile.",
            "search": rows, "family_acquisition": acquisition}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2))
