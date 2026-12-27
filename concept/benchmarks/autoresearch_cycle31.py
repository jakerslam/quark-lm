"""Quark Concept — AutoResearch Cycle 31: Foundational Architecture Consolidation.

Pure Python, zero PyTorch, zero Rust, zero Core changes.
Executes:
  1. Part A Storage Autopsy (byte-level breakdown of Cycle 30 at 300 sources)
  2. Part A Storage Tournament (A..E across 10, 30, 100, 300, 1000 sources & 4 workloads)
  3. Part B Causal Learning Autopsy & Diagnostic Interventions on REAL Cycle 30 ckpt-100 states
  4. Part B Marginal-Learning Experiment comparing Cycle 30 retrieval vs recency-protected retrieval
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from fractions import Fraction
import gzip
import json
from pathlib import Path
import time
from typing import Any

from concept.benchmarks.cycle29_tasks import X, Y, op
from concept.benchmarks.cycle30_campaign import acquire, depth, execute, lib_of
from concept.benchmarks.cycle30_tasks import Task, confirmation, confirmation_v2, workloads
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.canonical_dag import pack_recursive_library, verify_dag_roundtrip
from concept.tokens.canonical_storage import serialize, sizes, split
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Constructor, Work
from concept.tokens.recursive_library import RecursiveLibrary, scope_math

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> Path:
    p = DOCS_DIR / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return p


def _build_storage_graph(workload: str, volume: int) -> tuple[RecursiveLibrary, int]:
    """Construct reproducible storage workload graphs matching Cycle 30's taxonomy."""
    g = RecursiveLibrary()
    add = lambda a, b: scope_math(op("ADD", a, b))
    mul = lambda a, b: scope_math(op("MUL", a, b))
    sub = lambda a, b: scope_math(op("SUB", a, b))

    base_val = [({"x": Fraction(i)}, Fraction(0)) for i in (1, 2, 3)]
    for i in range(volume):
        if workload == "repeated":
            body = add(mul(X, 2), 3)
            val = [({"x": Fraction(v)}, Fraction(2 * v + 3)) for v in (1, 2, 3)]
        elif workload == "parameterized":
            a = 2 + (i % 5)
            b = 1 + (i % 7)
            body = add(mul(X, a), b)
            val = [({"x": Fraction(v)}, Fraction(a * v + b)) for v in (1, 2, 3)]
        elif workload == "mixed":
            kind = i % 3
            if kind == 0:
                body = add(mul(X, 2), 3)
                val = [({"x": Fraction(v)}, Fraction(2 * v + 3)) for v in (1, 2, 3)]
            elif kind == 1:
                a = 2 + (i % 4)
                b = 1 + (i % 5)
                body = add(mul(X, a), b)
                val = [({"x": Fraction(v)}, Fraction(a * v + b)) for v in (1, 2, 3)]
            else:
                k = i + 10
                body = sub(mul(X, k), i % 11)
                val = [({"x": Fraction(v)}, Fraction(k * v - (i % 11))) for v in (1, 2, 3)]
        else:  # independent
            a = 2 + i
            b = 1 + (i * 3)
            body = add(mul(X, a), b)
            val = [({"x": Fraction(v)}, Fraction(a * v + b)) for v in (1, 2, 3)]
        g.add_source(f"s_{i}", body, "number", f"src:{workload}", val)

    if workload in ("parameterized", "mixed"):
        g.factor(min_support=3, max_new=3)

    # Naive independent source JSON (no sharing, no journal)
    naive_rows = {}
    for sid, s in g.sources.items():
        naive_rows[sid] = {
            "body": s.original.to_dict() if hasattr(s.original, "to_dict") else s.original,
            "domain": s.domain,
            "provenance": s.provenance,
            "evidence": s.evidence,
            "validation": [[{k: [v.numerator, v.denominator] if isinstance(v, Fraction) else v for k, v in env.items()},
                            [y.numerator, y.denominator] if isinstance(y, Fraction) else y]
                           for env, y in s.validation],
        }
    naive_bytes = len(serialize(naive_rows).encode("utf-8"))
    return g, naive_bytes


def run_storage_autopsy() -> dict[str, Any]:
    """Exact byte-level breakdown of Cycle 30 complete representation at 300 sources."""
    rows: dict[str, Any] = {}
    for wl in ("repeated", "parameterized", "mixed"):
        g, naive_b = _build_storage_graph(wl, 300)
        p = g.payload(compact=True)
        a, ar = split(g)
        c30_env = {"active": a, "archive": ar}
        nodes_b = len(serialize(p["nodes"]).encode("utf-8"))
        src_body_dom_b = len(serialize({k: {"body": v["body"], "domain": v["domain"]} for k, v in p["sources"].items()}).encode("utf-8"))
        src_original_b = len(serialize({k: v["original"] for k, v in p["sources"].items()}).encode("utf-8"))
        src_validation_b = len(serialize({k: v["validation"] for k, v in p["sources"].items()}).encode("utf-8"))
        src_prov_ev_b = len(serialize({k: {"provenance": v["provenance"], "evidence": v["evidence"]} for k, v in p["sources"].items()}).encode("utf-8"))
        tokens_b = len(serialize(p["tokens"]).encode("utf-8"))
        journal_b = len(serialize(p["journal"]).encode("utf-8"))
        events_b = len(serialize(p["events"]).encode("utf-8"))
        c30_complete_b = len(serialize(c30_env).encode("utf-8"))

        pkg = pack_recursive_library(g, share_evidence=True, incremental_history=True)
        rt = verify_dag_roundtrip(g, pkg)
        rows[wl] = {
            "volume": 300,
            "naive_bytes": naive_b,
            "c30_active_bytes": len(serialize(a).encode("utf-8")),
            "c30_archive_bytes": len(serialize(ar).encode("utf-8")),
            "c30_complete_bytes": c30_complete_b,
            "breakdown": {
                "nodes_bytes": nodes_b,
                "source_body_and_domain_bytes": src_body_dom_b,
                "source_original_duplicate_bytes": src_original_b,
                "source_validation_inline_bytes": src_validation_b,
                "source_provenance_and_evidence_count_bytes": src_prov_ev_b,
                "tokens_bytes": tokens_b,
                "journal_bytes": journal_b,
                "events_bytes": events_b,
            },
            "c31_canonical_dag_complete_bytes": pkg.stats["complete_bytes"],
            "c31_canonical_dag_gzip_bytes": pkg.stats["complete_gzip_bytes"],
            "reduction_vs_c30_pct": round(100.0 * (1.0 - pkg.stats["complete_bytes"] / c30_complete_b), 2),
            "reduction_vs_naive_pct": round(100.0 * (1.0 - pkg.stats["complete_bytes"] / naive_b), 2),
            "unique_nodes": pkg.stats["unique_nodes"],
            "unique_evidences": pkg.stats["unique_evidences"],
            "roundtrip_ok": rt["ok"],
        }
    return {"autopsy": "cycle31_storage_autopsy_at_300", "workloads": rows}


def run_storage_tournament() -> dict[str, Any]:
    """Compare A (Naive), B (Cycle 29), C (Cycle 30), D (Canonical DAG), E (Canonical DAG + shared ev/hist)."""
    volumes = (10, 30, 100, 300, 1000)
    workloads_list = ("repeated", "parameterized", "mixed", "independent")
    rows = []
    for wl in workloads_list:
        for vol in volumes:
            g, naive_b = _build_storage_graph(wl, vol)
            c29_txt = g.serialized(True)
            c29_b = len(c29_txt.encode("utf-8"))
            c29_gz = len(gzip.compress(c29_txt.encode("utf-8"), compresslevel=9))
            c30_sz = sizes(g)
            a, ar = split(g)
            c30_txt = serialize({"active": a, "archive": ar})
            c30_gz = len(gzip.compress(c30_txt.encode("utf-8"), compresslevel=9))

            pkg_d = pack_recursive_library(g, share_evidence=False, incremental_history=True)
            pkg_e = pack_recursive_library(g, share_evidence=True, incremental_history=True)
            rt_e = verify_dag_roundtrip(g, pkg_e)
            rows.append({
                "workload": wl,
                "volume": vol,
                "A_naive_bytes": naive_b,
                "B_c29_bytes": c29_b,
                "B_c29_gzip": c29_gz,
                "C_c30_active_bytes": c30_sz["active_bytes"],
                "C_c30_complete_bytes": c30_sz["complete_bytes"],
                "C_c30_gzip": c30_gz,
                "D_dag_bytes": pkg_d.stats["complete_bytes"],
                "D_dag_gzip": pkg_d.stats["complete_gzip_bytes"],
                "E_dag_shared_bytes": pkg_e.stats["complete_bytes"],
                "E_dag_shared_gzip": pkg_e.stats["complete_gzip_bytes"],
                "E_active_bytes": pkg_e.stats["active_bytes"],
                "E_ev_hist_bytes": pkg_e.stats["evidence_history_bytes"],
                "E_unique_nodes": pkg_e.stats["unique_nodes"],
                "E_total_refs": pkg_e.stats["total_refs"],
                "E_unique_evidences": pkg_e.stats["unique_evidences"],
                "E_reduction_vs_c30_pct": round(100.0 * (1.0 - pkg_e.stats["complete_bytes"] / c30_sz["complete_bytes"]), 2),
                "E_reduction_vs_naive_pct": round(100.0 * (1.0 - pkg_e.stats["complete_bytes"] / naive_b), 2),
                "roundtrip_ok": rt_e["ok"],
            })

    rep300 = next(r for r in rows if r["workload"] == "repeated" and r["volume"] == 300)
    return {
        "tournament": "cycle31_storage_tournament",
        "volumes": list(volumes),
        "workloads": list(workloads_list),
        "rows": rows,
        "repeated_300_reduction_vs_c30_pct": rep300["E_reduction_vs_c30_pct"],
        "repeated_300_gate_50pct_passed": rep300["E_reduction_vs_c30_pct"] >= 50.0,
        "all_roundtrips_ok": all(r["roundtrip_ok"] for r in rows),
    }


def _solve_with_reserve(state: ConsolidatingLearner, task: Task, demos, held, excluded, recent_reserve: int):
    t0 = time.perf_counter()
    planner = Constructor(state.graph.lib, state.graph.domains, index=state.index, recent_reserve=recent_reserve)
    expr, w = planner.solve(demos, task.names, task.domain, Work(1200, 100000), excluded)
    calls: list[str] = []
    try:
        ok = expr is not None and all(execute(expr, e, state.graph.lib, task.domain, w, calls) == y for e, y in held)
    except Exception:
        ok = False
    return {
        "correct": ok,
        "calls": calls,
        "depth": depth(expr, state.graph.lib),
        "seconds": time.perf_counter() - t0,
        "work": {k: v for k, v in w.snapshot().items() if k != "trace"},
    }, expr


def run_causal_autopsy_and_marginal_experiment() -> tuple[dict[str, Any], dict[str, Any]]:
    """Diagnose Cycle 30's REAL saved ckpt-100 states (75 forks across 3 suites × 3 seeds)."""
    suite_specs = [
        ("primary", [3001, 3002, 3003], workloads()[3], "concept_cycle30_state_primary_{seed}.json"),
        ("confirmation", [3101, 3102, 3103], confirmation()[1], "concept_cycle30_state_confirmation_{seed}.json"),
        ("confirmation_v2", [3201, 3202, 3203], confirmation_v2()[1], "concept_cycle30_state_confirmation_v2_{seed}.json"),
    ]

    reserve_configs = [0, 8, 16]
    per_config: dict[str, Any] = {}
    storage_compare: list[dict[str, Any]] = []

    for reserve in reserve_configs:
        diag_counts: Counter[str] = Counter()
        by_suite: dict[str, dict[str, Any]] = {}
        tot_contrib = 0
        tot_forks = 0
        tot_fork_s = 0.0
        tot_ctrl_s = 0.0

        for sname, seeds, challenges, pat in suite_specs:
            s_diag: Counter[str] = Counter()
            s_contrib = 0
            s_forks = 0
            for seed in seeds:
                path = DOCS_DIR / pat.format(seed=seed)
                raw_txt = path.read_text(encoding="utf-8")
                state = ConsolidatingLearner.restore(raw_txt)
                if reserve == 0:
                    pkg = pack_recursive_library(state.graph, share_evidence=True, incremental_history=True)
                    storage_compare.append({
                        "suite": sname,
                        "seed": seed,
                        "c30_state_bytes": len(raw_txt.encode("utf-8")),
                        "c31_dag_bytes": pkg.stats["complete_bytes"],
                        "reduction_pct": round(100.0 * (1.0 - pkg.stats["complete_bytes"] / len(raw_txt.encode("utf-8"))), 2),
                    })
                for i, (level, first, second) in enumerate(challenges):
                    fork, control = deepcopy(state), deepcopy(state)
                    before = set(fork.graph.lib.tokens)
                    d, h = first.samples(seed * 100 + i)
                    a, ae = _solve_with_reserve(fork, first, d, h, frozenset(), reserve)
                    token = acquire(fork, first, ae, h) if a["correct"] else None
                    if token:
                        fork.consolidate()
                    added = frozenset(set(fork.graph.lib.tokens) - before)
                    dd, hh = second.samples(seed * 100 + i + 50)
                    p, _ = _solve_with_reserve(fork, second, dd, hh, frozenset(), reserve)
                    ab, _ = _solve_with_reserve(fork, second, dd, hh, added, reserve)
                    co, _ = _solve_with_reserve(control, second, dd, hh, frozenset(), reserve)
                    tot_fork_s += p["seconds"]
                    tot_ctrl_s += co["seconds"]
                    linked = sorted(set(p["calls"]) & added & {token}) if token else []
                    def cheaper(x, y):
                        return x["correct"] and (not y["correct"] or x["work"]["evaluated"] < y["work"]["evaluated"]
                                                 or x["work"]["primitives"] < y["work"]["primitives"])
                    contrib = bool(token and linked and cheaper(p, co) and cheaper(p, ab))
                    if not a["correct"]:
                        diag = "initial_verification_or_search_failed"
                    elif not token:
                        diag = "no_new_implementation"
                    elif not linked and not (set(p["work"]["retrieved_ids"]) & added):
                        diag = "new_definition_not_retrieved"
                    elif not linked:
                        diag = "retrieved_without_execution"
                    elif not p["correct"]:
                        diag = "downstream_verification_failed"
                    elif not cheaper(p, co):
                        diag = "no_measured_gain_over_control"
                    elif not cheaper(p, ab):
                        diag = "no_measured_gain_over_ablation"
                    else:
                        diag = "contribution"
                    s_diag[diag] += 1
                    diag_counts[diag] += 1
                    s_forks += 1
                    tot_forks += 1
                    if contrib:
                        s_contrib += 1
                        tot_contrib += 1
            by_suite[sname] = {"contributions": s_contrib, "forks": s_forks, "diagnoses": dict(s_diag)}
        per_config[f"recent_reserve_{reserve}"] = {
            "recent_reserve": reserve,
            "total_contributions": tot_contrib,
            "total_forks": tot_forks,
            "contribution_rate": round(tot_contrib / max(1, tot_forks), 4),
            "diagnoses": dict(diag_counts),
            "by_suite": by_suite,
            "mean_fork_ms": round(1000.0 * tot_fork_s / max(1, tot_forks), 3),
            "mean_ctrl_ms": round(1000.0 * tot_ctrl_s / max(1, tot_forks), 3),
        }

    autopsy = {
        "autopsy": "cycle31_causal_autopsy_checkpoint_100",
        "baseline_recent_reserve_0": per_config["recent_reserve_0"],
        "interventions": per_config,
        "state_storage_comparison": storage_compare,
        "retrieval_crowding_confirmed": (
            per_config["recent_reserve_8"]["diagnoses"].get("new_definition_not_retrieved", 0)
            < per_config["recent_reserve_0"]["diagnoses"].get("new_definition_not_retrieved", 0)
        ),
    }
    marginal = {
        "experiment": "cycle31_marginal_learning_checkpoint_100",
        "total_forks": 75,
        "c30_contributions": per_config["recent_reserve_0"]["total_contributions"],
        "c31_reserve_8_contributions": per_config["recent_reserve_8"]["total_contributions"],
        "c31_reserve_16_contributions": per_config["recent_reserve_16"]["total_contributions"],
        "improved_over_c30": (
            max(per_config["recent_reserve_8"]["total_contributions"],
                per_config["recent_reserve_16"]["total_contributions"])
            > per_config["recent_reserve_0"]["total_contributions"]
        ),
        "per_config": per_config,
    }
    return autopsy, marginal


def main() -> None:
    print("Running Cycle 31 Storage Autopsy...")
    st_autopsy = run_storage_autopsy()
    _write_json("concept_cycle31_storage_autopsy.json", st_autopsy)

    print("Running Cycle 31 Storage Tournament (10..1000)...")
    st_tourn = run_storage_tournament()
    _write_json("concept_cycle31_storage_tournament.json", st_tourn)

    print("Running Cycle 31 Causal Autopsy & Marginal Experiment on saved Cycle 30 states...")
    causal_autopsy, marginal_exp = run_causal_autopsy_and_marginal_experiment()
    _write_json("concept_cycle31_causal_autopsy.json", causal_autopsy)
    _write_json("concept_cycle31_marginal_experiment.json", marginal_exp)

    master = {
        "cycle": 31,
        "baseline": "96f3e06",
        "title": "Foundational Architecture Consolidation",
        "storage_repeated_300": st_autopsy["workloads"]["repeated"],
        "storage_parameterized_300": st_autopsy["workloads"]["parameterized"],
        "storage_mixed_300": st_autopsy["workloads"]["mixed"],
        "storage_gate_50pct_repeated_300": st_tourn["repeated_300_gate_50pct_passed"],
        "all_storage_roundtrips_ok": st_tourn["all_roundtrips_ok"],
        "causal_contributions_ckpt100": {
            "c30_reserve_0": marginal_exp["c30_contributions"],
            "c31_reserve_8": marginal_exp["c31_reserve_8_contributions"],
            "c31_reserve_16": marginal_exp["c31_reserve_16_contributions"],
            "total_forks": marginal_exp["total_forks"],
            "improved_over_c30": marginal_exp["improved_over_c30"],
        },
        "retrieval_crowding_confirmed": causal_autopsy["retrieval_crowding_confirmed"],
    }
    _write_json("concept_autoresearch_cycle31.json", master)

    print("\n=== Cycle 31 Summary ===")
    for wl, row in st_autopsy["workloads"].items():
        print(f"Storage {wl:14s} @300: naive={row['naive_bytes']:7d} B | c30={row['c30_complete_bytes']:7d} B | c31_dag={row['c31_canonical_dag_complete_bytes']:6d} B (vs c30: -{row['reduction_vs_c30_pct']:.1f}%, vs naive: -{row['reduction_vs_naive_pct']:.1f}%) | rt={row['roundtrip_ok']}")
    print(f"Storage Tournament 50% gate (repeated @300): {st_tourn['repeated_300_gate_50pct_passed']} (-{st_tourn['repeated_300_reduction_vs_c30_pct']:.1f}%) | all_rt={st_tourn['all_roundtrips_ok']}")
    print("Causal ckpt-100 (75 forks across 3 suites × 3 seeds):")
    for k, v in marginal_exp["per_config"].items():
        print(f"  {k:18s}: {v['total_contributions']:2d}/{v['total_forks']} | diagnoses={v['diagnoses']}")


if __name__ == "__main__":
    main()
