"""Cycle 112 — Strictly Read-Only Comprehensive Independent Verifier (`verify.py`).

Post-audit hardened:
- Verifies `seeds.json` SHA-256 & disjointness in confirmatory mode.
- Live-verifies `C1`, `C9`, `S1` (6/6), `S4` full `10,000/10,000` behavioral uniqueness,
  `S6` (`n_queries=64` triggering `slow_every_32` + `periodic_16` + selective reverification `C5`!),
  `S7` real domain-shift transfer + 8-property parity, `S8` live 8-gen build, and `F112` `pickle` resume.
- Asserts exact raw row counts & recomputes `S5`, `S8 K=64` warm-vs-cold and warm-vs-memo vs `results.json`!
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util as _ilu
import json
import pickle
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c111", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from acquire_app import _eval_atom_ast, build_six_families, learn_concept_app_synth, make_verified_app_record
from applicability_lib import AppMetadata, IndexedExecStore
from catalog_scale import _fingerprint, generate_diverse_catalog
from drift_and_transfer import run_s6_drift_and_revision, run_s7_cross_domain_transfer
from recursive_c112 import _construct_gen_with_templates, _make_8gen_definitions

_c112_ra_spec = _ilu.spec_from_file_location("c112_run_all", HERE / "run_all.py")
assert _c112_ra_spec is not None and _c112_ra_spec.loader is not None
_c112_ra = _ilu.module_from_spec(_c112_ra_spec)
sys.modules["c112_run_all"] = _c112_ra
_c112_ra_spec.loader.exec_module(_c112_ra)
ContextualActivationThread = _c112_ra.ContextualActivationThread


def _det_seed(*parts) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def verify(raw_path: Path, res_path: Path, mode: str) -> None:
    res = json.loads(res_path.read_text())
    n_seeds = res["n_seeds"]
    if mode == "confirmatory":
        s_doc = json.loads((HERE / "seeds.json").read_text())
        seeds = s_doc["seeds"]
        assert len(seeds) == 16 and len(set(seeds)) == 16, "seeds.json must have 16 unique seeds"
        expected = [_det_seed("quark-c112-confirmatory-v1", i) for i in range(16)]
        assert seeds == expected, "seeds.json SHA-256 mismatch!"
        tr = {_det_seed("quark-c112-train", i) for i in range(8)}
        assert not (set(seeds) & set(range(6))), "Confirmatory overlaps pilot!"
        assert not (set(seeds) & tr), "Confirmatory overlaps train!"
        assert n_seeds == 16

    fams = build_six_families()
    for fam in fams:
        r = learn_concept_app_synth(fam.feature_specs, list(fam.all_inputs), [fam.true_fn(x) for x in fam.all_inputs])
        assert all(_eval_atom_ast(r["ast"], x) == fam.true_fn(x) for x in fam.all_inputs), f"S1 live fail {fam.name}"

    bad_s = IndexedExecStore()
    brec, bmeta = make_verified_app_record("app.bad", fams[0], ["literal", True], target_concept="t", provenance="observational_applicability_hypothesis", scope_complete=False)
    for call_fn in (
        lambda: bad_s.register_applicability(brec, bmeta, authoritative=True),
        lambda: AppMetadata("app.c9a", "t", "computational_utility", "necessary", "empirical_economic_preference").validate(),
        lambda: AppMetadata("app.c9b", "t", "computational_utility", "sufficient", "empirical_economic_preference").validate(),
        lambda: AppMetadata("app.c1o", "t", "semantic_applicability", "necessary", "observational_applicability_hypothesis").validate(),
    ):
        try:
            call_fn(); raise AssertionError("Guard bypass!")
        except ValueError:
            pass

    # Live check of duplicate/incomplete bulk_load_fast rejection & bundle validation!
    dup_rec = {"id": "d.1", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical", "inputs": [[-2, 2]], "input_units": ["m"], "output_type": "int", "output_unit": "m", "dependencies": [], "body": ["arg", 0], "evidence": [[[1], 1]], "verification": {"method": "exhaustive_finite", "checked_cases": 5, "scope_complete": True}}
    st_dup = IndexedExecStore()
    try:
        st_dup.bulk_load_fast([dup_rec, dup_rec]); raise AssertionError("bulk_load_fast allowed duplicate!")
    except ValueError:
        pass
    assert len(st_dup.lib.records) == 0, "bulk_load_fast mutated state on error!"

    # Live uniqueness verification at FULL N=10,000!
    recs10k, fcnts10k = generate_diverse_catalog(10000)
    fps10k = {_fingerprint(r["body"]) for r in recs10k}
    assert len(fps10k) == 10000 and len(fcnts10k) == 7, f"10K uniqueness fail: {len(fps10k)}/10000"

    s7 = run_s7_cross_domain_transfer()
    assert s7["all_ok"], "Live S7 transfer failed!"

    s6_live = run_s6_drift_and_revision(0, n_queries=64)
    assert s6_live["revision"]["c5_ok"] and s6_live["revision"]["reverify_ok"] and s6_live["ctx_preserves_general"], "Live C5 failed!"

    defs = _make_8gen_definitions()
    st8 = IndexedExecStore()
    for g in defs:
        ok, _, _, _ = _construct_gen_with_templates(st8, g, require_app=True)
        assert ok, f"Live 8-gen failed at {g['id']}"
    # Verify full C1-compliant JSON round-trip of 8-gen store!
    st8_rt = IndexedExecStore.from_json_bundle(st8.to_json_bundle(), skip_reverify=False)
    assert "app.gen8_dispatch_ok" in st8_rt.by_verified_app.get("gen7.dispatch_margin", set())

    th = ContextualActivationThread(0, 0)
    assert th.advance(2)["status"] == "suspended"
    th2 = pickle.loads(pickle.dumps(th))
    fin = th2.advance(10)
    assert fin["status"] == "done" and fin["downstream_ok"], "Live F112 failed!"

    opener = gzip.open if raw_path.suffix == ".gz" else open
    counts: Counter[str] = Counter()
    s3_unsafe = 0; s6_unsafe = 0; s8_cold_pcts = []; s8_memo_pcts = []
    f112_ok = 0; f112_tot = 0; s5_map = {}; s2_active_ok = 0; s2_active_tot = 0
    with opener(raw_path, "rt") as f:
        for line in f:
            r = json.loads(line)
            su = r["suite"]; counts[su] += 1
            if su == "S2_active":
                s2_active_tot += 1
                if r["identified_unique"]: s2_active_ok += 1
            elif su == "S3":
                s3_unsafe += r["unsafe_excl"]
            elif su == "S5":
                s5_map[r["mode"]] = r
            elif su == "S6":
                s6_unsafe += r["unsafe_excl"]
            elif su == "S8":
                c = r["K64"]["cold_ms"]; w = r["K64"]["warm_ms"]; m = r["K64"]["conv_memo_lambda_ms"]
                if c > 0: s8_cold_pcts.append(100.0 * (c - w) / c)
                if m > 0: s8_memo_pcts.append(100.0 * (m - w) / m)
            elif su == "F112":
                f112_tot += 1
                if r["parity"] and r["suspended"] and r["resume_ok"]: f112_ok += 1

    # Strict raw completeness & cross-checks against `results.json`!
    assert counts["S1"] == 6 * n_seeds * 5
    assert counts["S2_cegis"] == 12
    assert counts["S2_ambig"] == 6
    assert counts["S3"] == n_seeds * 6
    assert counts["S5"] == 11
    assert counts["S6"] == n_seeds * 7 * 4
    assert counts["S8"] == n_seeds
    assert counts["F112"] == 6
    assert s3_unsafe == 0 and s6_unsafe == 0
    assert s2_active_ok == s2_active_tot
    assert f112_ok == f112_tot
    assert s5_map["plus_unrelated_200"]["g3_all_ok"] is False
    assert s5_map["acquired_app_on_200"]["g3_all_ok"] is True
    assert s5_map["acquired_app_on_200"]["false_exclusions"] == 0
    assert s5_map["plus_stale_relevant"]["total_evals"] != s5_map["plus_unrelated_10"]["total_evals"]
    re_cold = round(float(statistics.median(s8_cold_pcts)), 3)
    re_memo = round(float(statistics.median(s8_memo_pcts)), 3)
    assert abs(re_cold - res["gates"]["hypotheses"]["H8_intellectual_compounding"]["K64_warm_vs_cold"]["median_savings_pct"]) < 0.05
    assert abs(re_memo - res["gates"]["hypotheses"]["H8_intellectual_compounding"]["K64_warm_vs_conv_memo_lambda"]["median_savings_pct"]) < 0.05
    assert all(res["gates"]["correctness"].values())

    print(json.dumps({
        "rows_checked": dict(counts),
        "total_rows": sum(counts.values()),
        "s1_live_families_exact": "6/6",
        "s2_active_identified": f"{s2_active_ok}/{s2_active_tot}",
        "s4_live_10k_unique_fps": f"{len(fps10k)}/10000 ({len(fcnts10k)} families)",
        "s3_unsafe": s3_unsafe,
        "s5_dist200_vs_app200_g3": [s5_map["plus_unrelated_200"]["g3_ok"], s5_map["acquired_app_on_200"]["g3_ok"]],
        "s6_unsafe": s6_unsafe,
        "s7_live_ok": s7["all_ok"],
        "s8_live_8gen_ok": True,
        "s8_k64_warm_vs_cold_recomp_pct": re_cold,
        "s8_k64_warm_vs_memo_recomp_pct": re_memo,
        "f112_ok": f"{f112_ok}/{f112_tot}",
        "all_C1_C9_verified": True,
        "hypotheses_pass_count": f"{sum(1 for h in res['gates']['hypotheses'].values() if h['pass'])}/9",
    }, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_path")
    ap.add_argument("--results", required=True)
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    verify(Path(args.raw_path), Path(args.results), args.mode)
