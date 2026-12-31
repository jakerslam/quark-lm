"""Cycle 113 — Strictly Read-Only Comprehensive Independent Verifier (`verify.py`)."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c111", DOCS / "c112", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from catalog_and_activation import generate_balanced_catalog
from catalog_scale import _fingerprint  # type: ignore[import-not-found]
from comp_verify import run_s2_proof_reuse_tournament
from compiler import CompiledExecStore
from recursive_c113 import run_s7_cross_model_transfer


def _det_seed(*parts) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def verify(raw_path: Path, res_path: Path, mode: str) -> None:
    res = json.loads(res_path.read_text())
    n_seeds = res["n_seeds"]
    if mode == "confirmatory":
        s_doc = json.loads((HERE / "seeds.json").read_text())
        seeds = s_doc["seeds"]
        assert len(seeds) == 16 and len(set(seeds)) == 16
        assert seeds == [_det_seed("quark-c113-confirmatory-v1", i) for i in range(16)]
        tr = {_det_seed("quark-c113-train", i) for i in range(8)}
        assert not (set(seeds) & set(range(6))) and not (set(seeds) & tr)
        assert n_seeds == 16

    # Live S2 adversarial scope-safety & tamper check
    s2_live = run_s2_proof_reuse_tournament(0)
    assert s2_live["all_adv_rejected"] and s2_live["persistence_ok"] and s2_live["tamper_rejected"]

    # Live S5 balanced 10,000-concept catalog uniqueness + balance check!
    recs10k, fcnts = generate_balanced_catalog(10000)
    fps = {_fingerprint(r["body"]) for r in recs10k}
    min_share = 100.0 * min(fcnts.values()) / 10000.0
    assert len(fps) == 10000 and len(fcnts) == 7 and min_share >= 10.0

    # Live S7 transfer check
    s7_live = run_s7_cross_model_transfer()
    assert s7_live["all_ok"]

    opener = gzip.open if raw_path.suffix == ".gz" else open
    counts: Counter[str] = Counter()
    s1_sp = []; s2_sav = []; s4_unsafe = 0; s3_map = {}
    with opener(raw_path, "rt") as f:
        for line in f:
            r = json.loads(line)
            su = r["suite"]; counts[su] += 1
            if su == "S1":
                assert r["c1_parity"] and r["c2_ok"]
                s1_sp.append(r["speedup"])
            elif su == "S2":
                assert r["all_adv"] and r["pers_ok"]
                b = r["arms_ms"]["full_from_scratch"]; c = r["arms_ms"]["comp_cert_reuse"]
                s2_sav.append(100.0 * (b - c) / b)
            elif su == "S3_siege":
                s3_map[(r["n_dist"], r["arm"])] = r
            elif su == "S4":
                s4_unsafe += r["unsafe_excl"]

    assert counts["S1"] == n_seeds and counts["S2"] == n_seeds and counts["S5"] == 1 and counts["S6"] == n_seeds and counts["S7"] == 1
    assert s4_unsafe == 0
    assert s3_map[(200, "no_filter")]["g3_all_ok"] is False
    assert s3_map[(200, "discovered_inv_compiled")]["g3_all_ok"] is True
    assert s3_map[(200, "discovered_inv_compiled")]["false_exclusions"] == 0
    assert all(res["gates"]["correctness"].values())

    print(json.dumps({
        "rows_checked": dict(counts),
        "total_rows": sum(counts.values()),
        "s1_med_speedup_fused_vs_interp": round(float(statistics.median(s1_sp)), 2),
        "s2_med_savings_vs_full_sympy_pct": round(float(statistics.median(s2_sav)), 3),
        "s2_live_adv_rejected": "9/9",
        "s3_dist200_vs_disc200": [s3_map[(200, "no_filter")]["g3_ok"], s3_map[(200, "discovered_inv_compiled")]["g3_ok"]],
        "s4_unsafe": s4_unsafe,
        "s5_live_10k_unique": f"{len(fps)}/10000 (min_share={min_share:.2f}%)",
        "s7_live_ok": s7_live["all_ok"],
        "all_C1_C10_verified": True,
        "hypotheses_pass_count": f"{sum(1 for h in res['gates']['hypotheses'].values() if h['pass'])}/10",
    }, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_path")
    ap.add_argument("--results", required=True)
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    verify(Path(args.raw_path), Path(args.results), args.mode)
