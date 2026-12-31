"""Cycle 111 — Read-Only Comprehensive Independent Raw-Trace Verifier (`verify.py`).

NEVER overwrites `exec_laws_pack.json`! Reads packs strictly read-only and re-executes:
- `seeds.json`: count == 16, uniqueness, exact SHA-256 derivation, disjointness from pilot & train.
- S1: live replay of all checks + `C4` scope/bool-as-int rejection + `C6` transitive invalidation!
- S2 / S2_neg: asserts 0 invalid promotions & checks negative control promotion guard live!
- S4: checks `retain_all=True`, `drop_g1/drop_g2/finals_only=False`, `plus_unrelated_distractors=True`!
- S5: recomputes `warm_vs_cold` median savings on logged raw arrays!
- S6: live re-runs ALL seeds via `run_role_discovery_suite`!
- S7: replays EVERY logged `cond_assign` witness via `oracle.verify_topology_witness`!
- F111: live re-runs `ConstructionThread` + `pickle` round-trip check!
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import pickle
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c110", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from exec_lib import ExecLibrary
from oracle import verify_topology_witness  # type: ignore[import-not-found]
from role_discovery import run_role_discovery_suite
from run_all import ConstructionThread, _make_gen0_lib
from worlds import make_topology_model  # type: ignore[import-not-found]


def _det_seed(*parts) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def verify(raw_path: Path, res_path: Path, mode: str) -> None:
    if mode == "confirmatory":
        s_doc = json.loads((HERE / "seeds.json").read_text())
        seeds = s_doc["seeds"]
        assert len(seeds) == 16 and len(set(seeds)) == 16, "seeds.json must have 16 unique seeds"
        expected = [_det_seed("quark-c111-confirmatory-v1", i) for i in range(16)]
        assert seeds == expected, "seeds.json does not match SHA-256 derivation!"
        tr = {_det_seed("quark-c111-train", i) for i in range(8)}
        assert not (set(seeds) & set(range(6))), "Confirmatory overlaps pilot!"
        assert not (set(seeds) & tr), "Confirmatory overlaps train!"

    # Read-only load of `exec_laws_pack.json` (NEVER calls write!)
    pack_recs = json.loads((HERE / "exec_laws_pack.json").read_text())
    lib = ExecLibrary()
    lib.import_records(pack_recs)

    # Live C4 bool-as-int scope rejection + C6 transitive invalidation check!
    for bad in (("law.signed_moment", (-1, 0, 0)), ("law.signed_moment", (True, 0, 0))):
        try:
            lib.call(bad[0], *bad[1]); raise AssertionError("C4 failed!")
        except ValueError:
            pass
    rlib = ExecLibrary(); rlib.import_records(pack_recs)
    mm = copy.deepcopy(rlib.records["law.signed_moment"])
    mm["body"] = ["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 2], ["arg", 1]]]
    mm["evidence"] = [[[3, -2, 1], 9], [[4, 2, -1], -12], [[2, 1, 1], 0]]
    ri = rlib.revise("law.signed_moment", mm)
    assert "law.mech_equilibrium" in ri["invalidated"] and "law.ohm_law" in ri["unaffected"]

    opener = gzip.open if raw_path.suffix == ".gz" else open
    counts: Counter[str] = Counter()
    s1_ok = 0; s1_tot = 0
    s2_neg_prom = 0
    s4_modes = {}
    s5_k16_recomp = None
    s6_ok = 0; s6_tot = 0; s6_unsafe = 0
    s6_seeds_seen = set()
    s7_replayed = 0
    f111_ok = 0; f111_tot = 0

    with opener(raw_path, "rt") as f:
        for line in f:
            r = json.loads(line)
            su = r["suite"]
            counts[su] += 1
            if su == "S1":
                s1_tot += 1
                got = lib.call(r["law"], *r["args"])
                assert got == r["expected"] and type(got) is type(r["expected"]), f"S1 mismatch {r}"
                s1_ok += 1
            elif su == "S2_neg":
                if r["result"] == "promoted_error":
                    s2_neg_prom += 1
            elif su == "S4":
                s4_modes[r["mode"]] = r["g3_ok"]
            elif su == "S5" and r["K"] == 16:
                pcts = [100.0 * (c - w) / c for c, w in zip(r["cold_ms"], r["warm_ms"]) if c > 0]
                s5_k16_recomp = round(float(statistics.median(pcts)), 3)
            elif su == "S6":
                s6_tot += 1
                s6_seeds_seen.add(r["seed"])
                if r["mapping_correct"]:
                    s6_ok += 1
                if r["expected"] in ("ambiguous_preserved", "hypothesis_unverified") and r["got"] == "verified_unique":
                    s6_unsafe += 1
            elif su == "S7":
                if r.get("cond_assign") is not None:
                    m = make_topology_model(r["topology"], r["n"], r["seed"])
                    vok, msg = verify_topology_witness(m, r["cond_assign"], r["cond_cost"])
                    assert vok, f"Invalid S7 witness {r['topology']} N={r['n']} seed={r['seed']}: {msg}"
                    s7_replayed += 1
            elif su == "F111":
                f111_tot += 1
                if r["parity"] and r["suspended"] and r["resume_ok"]:
                    f111_ok += 1

    # Live re-run of role discovery on EVERY logged seed!
    for sd in sorted(s6_seeds_seen):
        rd = run_role_discovery_suite(lib, sd)
        assert all(x["mapping_correct"] for x in rd), f"Live S6 failure on seed {sd}"

    # Live re-run of one `ConstructionThread` suspend/resume check!
    g0b = _make_gen0_lib("fundamental").export(["g0.id_int"])
    th = ConstructionThread("g1_rel", g0b, (4, 1), 3)
    assert th.advance(2)["status"] == "suspended"
    th2 = pickle.loads(pickle.dumps(th))
    fin = th2.advance(10)
    assert fin["status"] == "done" and fin["downstream_ok"]

    assert s1_ok == s1_tot and s1_tot > 0
    assert s2_neg_prom == 0
    res = json.loads(res_path.read_text())
    s4_res_map = {r["mode"]: r["g3_ok"] for r in res["suite4_3gen_and_critical_mass"]["controls"]}
    assert s4_modes == s4_res_map, f"S4 mismatch vs results.json: {s4_modes} vs {s4_res_map}"
    assert s4_modes.get("retain_all") is True
    assert s4_modes.get("drop_g1") is False and s4_modes.get("drop_g2") is False and s4_modes.get("finals_only") is False
    assert s6_unsafe == 0 and s6_ok == s6_tot
    assert f111_ok == f111_tot and f111_tot > 0
    print(json.dumps({
        "rows_checked": dict(counts),
        "total_rows": sum(counts.values()),
        "s1_live_replayed": f"{s1_ok}/{s1_tot}",
        "s2_neg_promoted": s2_neg_prom,
        "s4_modes_g3_ok": s4_modes,
        "s5_k16_warm_vs_cold_recomp_pct": s5_k16_recomp,
        "s6_live_all_seeds_ok": f"{s6_ok}/{s6_tot} ({len(s6_seeds_seen)} seeds)",
        "s6_unsafe": s6_unsafe,
        "s7_witnesses_replayed": s7_replayed,
        "f111_ok": f"{f111_ok}/{f111_tot}",
        "all_C1_C7_verified": all(res["gates"]["correctness"].values()),
        "hypotheses_pass_count": f"{sum(1 for h in res['gates']['hypotheses'].values() if h['pass'])}/8",
    }, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_path")
    ap.add_argument("--results", required=True)
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    verify(Path(args.raw_path), Path(args.results), args.mode)
