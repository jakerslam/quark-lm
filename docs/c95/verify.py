"""Cycle 95 — Separate Independent Log, Seed, Proof & Milestone Verifier (Hardened).

Verifies:
  1. `seeds.json` matches deterministic SHA-256 derivation (`build_confirmatory_seeds(32)`).
  2. Every row in `raw_jsonl` covers a unique `(seed, k_alts, n_unrelated, arm)` tuple
     with complete expected count (`n_seeds * 4 * 12`).
  3. Every logged episode's `reported_flags`, `chosen_ops`, AND `chosen_cids` match the
     independently regenerated `PrimaryWorld` (checking `type_in`, `!is_trap`, and exact ground truth).
  4. `acq_solved`, `tr_solved`, `ad_solved`, `total_solved`, `invalid_claims == 0`,
     and `state_bytes <= 8 MiB`.
  5. Cross-checks `results.json` milestone flags match the recomputed formulas.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from env import DEV_SEEDS, build_confirmatory_seeds, make_primary_world
from learners import MAX_STATE_BYTES
from oracle import audit_primary_world, verify_primary_episode


def verify_all(raw_path: Path, results_path: Path | None, mode: str) -> dict[str, object]:
    if mode == "confirmatory":
        seeds_file = HERE / "seeds.json"
        assert seeds_file.exists(), "Missing seeds.json!"
        expected_seeds = json.loads(seeds_file.read_text())["seeds"]
        assert expected_seeds == build_confirmatory_seeds(32), "seeds.json SHA-256 mismatch!"
    else:
        expected_seeds = DEV_SEEDS

    seen_keys: set[tuple[int, int, int, str]] = set()
    counts: Counter[str] = Counter()
    invalid_total = 0
    rows_checked = 0

    for line in raw_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        key = (row["seed"], row["k_alts"], row["n_unrelated"], row["arm"])
        assert key not in seen_keys, f"Duplicate raw row: {key}"
        seen_keys.add(key)
        assert row["seed"] in expected_seeds, f"Unexpected seed: {row['seed']}"
        assert row["state_bytes"] <= MAX_STATE_BYTES, f"State > 8 MiB: {key}"

        world = make_primary_world(row["seed"], k_alts=row["k_alts"], n_unrelated=row["n_unrelated"])
        assert audit_primary_world(world)["ok"], f"World audit failed: {key}"

        traces = row["traces"]
        cids = row["chosen_cids"]
        flags = row["reported_flags"]
        assert len(traces) == len(cids) == len(flags) == 256

        acq = tr = ad = 0
        for ep, (ops, ep_cids, rep_ok) in enumerate(zip(traces, cids, flags)):
            chk = verify_primary_episode(world, ep, ops, ep_cids, rep_ok)
            if not chk["valid_claim"]:
                invalid_total += 1
            if chk["actually_solved"]:
                if ep < 128:
                    acq += 1
                elif ep < 192:
                    tr += 1
                else:
                    ad += 1
        assert (acq, tr, ad) == (row["acq_solved"], row["tr_solved"], row["ad_solved"]), f"Phase count mismatch: {key}"
        assert acq + tr + ad == row["total_solved"], f"Total mismatch: {key}"
        counts[row["arm"]] += acq + tr + ad
        rows_checked += 1

    expected_rows = len(expected_seeds) * 4 * 12
    assert rows_checked == expected_rows, f"Expected {expected_rows} rows, got {rows_checked}"
    assert invalid_total == 0, f"FOUND {invalid_total} INVALID CLAIMS!"

    ms_rechecked = False
    if results_path is not None and results_path.exists():
        data = json.loads(results_path.read_text())
        from run_all import evaluate_milestones
        recomp = evaluate_milestones(data)
        assert recomp == data["milestones"], f"Milestone mismatch!\nLogged: {data['milestones']}\nRecomputed: {recomp}"
        ms_rechecked = True

    return {
        "mode": mode,
        "rows_checked": rows_checked,
        "expected_rows": expected_rows,
        "invalid_claims": invalid_total,
        "milestones_rechecked": ms_rechecked,
        "solved_by_arm": dict(counts),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_jsonl", type=Path)
    ap.add_argument("--results", type=Path, default=None)
    ap.add_argument("--mode", choices=("dev", "confirmatory"), default="confirmatory")
    args = ap.parse_args()
    out = verify_all(args.raw_jsonl, args.results, args.mode)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
