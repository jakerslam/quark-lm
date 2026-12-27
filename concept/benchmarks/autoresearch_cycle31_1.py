"""Quark Concept — AutoResearch Cycle 31.1 Fortify Verification & Accounting.

Validates ALL 9 real saved Cycle 30 checkpoint-100 learner states end-to-end:
  1. Legacy Cycle 30 restore -> default canonical schema v32 serialize
  2. Complete lossless round-trip verification (all token, source, original, evidence,
     journal, full graph.events, learner metadata fields + save->restore->save stability)
  3. Runtime Python object-level hash-consing stats (zero duplicate runtime objects)
  4. Execute existing capabilities before/after migration
  5. Acquire new capability, consolidate, re-save, restore again & verify continued reasoning
  6. Equivalent-information storage comparison (Cycle 30 vs Cycle 31.1 lossless schema v32)
"""

from __future__ import annotations

from fractions import Fraction
import gzip
import json
from pathlib import Path
import time
from typing import Any

from concept.benchmarks.cycle29_tasks import X, op
from concept.tokens.canonical_dag import pack_recursive_library, verify_dag_roundtrip
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.recursive_library import scope_math

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"

STATE_FILES = [
    ("primary", 3001, "concept_cycle30_state_primary_3001.json"),
    ("primary", 3002, "concept_cycle30_state_primary_3002.json"),
    ("primary", 3003, "concept_cycle30_state_primary_3003.json"),
    ("confirmation", 3101, "concept_cycle30_state_confirmation_3101.json"),
    ("confirmation", 3102, "concept_cycle30_state_confirmation_3102.json"),
    ("confirmation", 3103, "concept_cycle30_state_confirmation_3103.json"),
    ("confirmation_v2", 3201, "concept_cycle30_state_confirmation_v2_3201.json"),
    ("confirmation_v2", 3202, "concept_cycle30_state_confirmation_v2_3202.json"),
    ("confirmation_v2", 3203, "concept_cycle30_state_confirmation_v2_3203.json"),
]


def _gz_len(text: str) -> int:
    return len(gzip.compress(text.encode("utf-8"), compresslevel=9))


def _write_json(name: str, payload: dict[str, Any]) -> None:
    p = DOCS_DIR / name
    p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def run_migration_and_accounting() -> dict[str, Any]:
    rows = []
    for suite, seed, fname in STATE_FILES:
        path = DOCS_DIR / fname
        c30_txt = path.read_text(encoding="utf-8")
        c30_raw_b = len(c30_txt.encode("utf-8"))
        c30_gz_b = _gz_len(c30_txt)

        # 1. Restore legacy Cycle 30 learner
        t0 = time.perf_counter()
        learner = ConsolidatingLearner.restore(c30_txt)
        restore_c30_ms = (time.perf_counter() - t0) * 1000.0

        # 2. Measure runtime sharing stats
        rt_stats = learner.graph.runtime_sharing_stats()

        # 3. Serialize with NEW DEFAULT lossless canonical DAG schema v32 (includes ALL learner meta!)
        t1 = time.perf_counter()
        c31_1_txt = learner.serialize()
        save_c31_1_ms = (time.perf_counter() - t1) * 1000.0
        c31_1_raw_b = len(c31_1_txt.encode("utf-8"))
        c31_1_gz_b = _gz_len(c31_1_txt)

        # 4. Full lossless verification including ALL fields + save->restore->save stability!
        meta = {
            "events": learner.events,
            "seconds": learner.seconds,
            "costs": learner.costs,
            "index_seconds": learner.index_seconds,
        }
        pkg = pack_recursive_library(learner.graph, learner_metadata=meta)
        verify = verify_dag_roundtrip(learner.graph, pkg, learner_metadata=meta)

        # 5. Restore from canonical schema v32 & execute existing sources
        t2 = time.perf_counter()
        restored = ConsolidatingLearner.restore(c31_1_txt)
        restore_c31_1_ms = (time.perf_counter() - t2) * 1000.0

        exec_ok = True
        for sid, src in learner.graph.sources.items():
            for env, expected in src.validation:
                if restored.graph.execute(sid, env) != expected:
                    exec_ok = False
                    break

        # 6. Acquire a new capability on restored canonical learner, consolidate, re-save & re-restore
        new_expr = op("ADD", op("MUL", X, 5), 11)
        new_held = [({"x": Fraction(v)}, Fraction(5 * v + 11)) for v in (2, 4, 6)]
        tid = restored.promote(f"fortify_new_{seed}", new_expr, ("x",), new_held, "number")
        restored.consolidate()
        resaved_txt = restored.serialize()
        final = ConsolidatingLearner.restore(resaved_txt)
        continued_ok = (f"fortify_new_{seed}" in final.graph.sources) and all(
            final.graph.execute(f"fortify_new_{seed}", env) == y for env, y in new_held
        )

        rows.append({
            "suite": suite,
            "seed": seed,
            "file": fname,
            "c30_raw_bytes": c30_raw_b,
            "c30_gzip_bytes": c30_gz_b,
            "c31_1_lossless_raw_bytes": c31_1_raw_b,
            "c31_1_lossless_gzip_bytes": c31_1_gz_b,
            "reduction_raw_pct": round(100.0 * (1.0 - c31_1_raw_b / c30_raw_b), 2),
            "reduction_gzip_pct": round(100.0 * (1.0 - c31_1_gz_b / c30_gz_b), 2),
            "runtime_sharing": rt_stats,
            "verify_roundtrip": verify,
            "existing_exec_ok": exec_ok,
            "new_token_promoted": tid,
            "continued_learning_ok": continued_ok,
            "timings_ms": {
                "restore_c30": round(restore_c30_ms, 2),
                "save_c31_1": round(save_c31_1_ms, 2),
                "restore_c31_1": round(restore_c31_1_ms, 2),
            },
        })

    # Synthetic equivalent-information storage comparison (repeated/parameterized/mixed @ 300)
    from concept.benchmarks.autoresearch_cycle31 import _build_storage_graph
    from concept.tokens.canonical_storage import serialize, split
    synth_rows = []
    for wl in ("repeated", "parameterized", "mixed", "independent"):
        g, naive_b = _build_storage_graph(wl, 300)
        a, ar = split(g)
        c30_b = len(serialize({"active": a, "archive": ar}).encode("utf-8"))
        c30_gz = _gz_len(serialize({"active": a, "archive": ar}))
        pkg = pack_recursive_library(g, share_evidence=True, incremental_history=True)
        vrt = verify_dag_roundtrip(g, pkg)
        synth_rows.append({
            "workload": wl,
            "volume": 300,
            "naive_bytes": naive_b,
            "c30_complete_bytes": c30_b,
            "c30_gzip_bytes": c30_gz,
            "c31_1_lossless_complete_bytes": pkg.stats["complete_bytes"],
            "c31_1_lossless_gzip_bytes": pkg.stats["complete_gzip_bytes"],
            "reduction_vs_c30_pct": round(100.0 * (1.0 - pkg.stats["complete_bytes"] / c30_b), 2),
            "reduction_vs_naive_pct": round(100.0 * (1.0 - pkg.stats["complete_bytes"] / naive_b), 2),
            "runtime_sharing": g.runtime_sharing_stats(),
            "unique_nodes": pkg.stats["unique_nodes"],
            "unique_evidences": pkg.stats["unique_evidences"],
            "roundtrip_ok": vrt["ok"],
            "reserialize_stable": vrt.get("reserialize_stable", False),
        })

    mean_state_raw_red = round(sum(r["reduction_raw_pct"] for r in rows) / len(rows), 2)
    mean_state_gz_red = round(sum(r["reduction_gzip_pct"] for r in rows) / len(rows), 2)
    return {
        "cycle": "31.1",
        "schema_version": 32,
        "states_migrated": len(rows),
        "all_roundtrips_ok": all(r["verify_roundtrip"]["ok"] for r in rows),
        "all_existing_exec_ok": all(r["existing_exec_ok"] for r in rows),
        "all_continued_learning_ok": all(r["continued_learning_ok"] for r in rows),
        "all_zero_duplicate_runtime_objs": all(r["runtime_sharing"]["duplicate_runtime_objects"] == 0 for r in rows),
        "mean_state_reduction_raw_pct": mean_state_raw_red,
        "mean_state_reduction_gzip_pct": mean_state_gz_red,
        "states": rows,
        "synthetic_at_300": synth_rows,
    }


def main() -> None:
    res = run_migration_and_accounting()
    _write_json("concept_cycle31_1_fortify.json", res)

    print("=== Cycle 31.1 Fortify Summary ===")
    print(f"All 9 Cycle 30 states migrated:  rt={res['all_roundtrips_ok']} | exec={res['all_existing_exec_ok']} | cont_learn={res['all_continued_learning_ok']} | zero_dup_runtime={res['all_zero_duplicate_runtime_objs']}")
    print(f"Mean complete learner state reduction (lossless schema v32 vs Cycle 30): raw=-{res['mean_state_reduction_raw_pct']:.1f}% | gzip=-{res['mean_state_reduction_gzip_pct']:.1f}%")
    print("\nSynthetic @ 300 (lossless schema v32 — ALL events + original AST + metadata preserved!):")
    for sr in res["synthetic_at_300"]:
        print(f"  {sr['workload']:14s}: c30={sr['c30_complete_bytes']:7d} B -> c31.1={sr['c31_1_lossless_complete_bytes']:6d} B (vs c30: -{sr['reduction_vs_c30_pct']:.1f}%, vs naive: -{sr['reduction_vs_naive_pct']:.1f}%) | dup_rt={sr['runtime_sharing']['duplicate_runtime_objects']} | rt={sr['roundtrip_ok']} | stable={sr['reserialize_stable']}")


if __name__ == "__main__":
    main()
