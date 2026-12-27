"""Reproducible ARC-AGI-1 dataset manifest builder & held-out fetcher (Cycle 13, P0.1/P0.2).

Freezes:
  1. docs/arc_dev_manifest_v1.json     — exact Cycle 12 50-task dev sample (SHA256 verified)
  2. docs/arc_heldout_manifest_v1.json — separate disjoint 50-task held-out sample (seed=2027)

Raw task JSONs stay untracked under data/arc_agi_1_sample50/ and data/arc_agi_1_heldout50/.
Upstream: https://github.com/fchollet/ARC-AGI (Apache-2.0), split: data/training.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
import urllib.request

UPSTREAM_REPO = "fchollet/ARC-AGI"
UPSTREAM_BRANCH = "master"
UPSTREAM_SPLIT = "data/training"
LICENSE = "Apache-2.0"

DEV_DIR = Path("data/arc_agi_1_sample50")
HELDOUT_DIR = Path("data/arc_agi_1_heldout50")
DEV_MANIFEST = Path("docs/arc_dev_manifest_v1.json")
HELDOUT_MANIFEST = Path("docs/arc_heldout_manifest_v1.json")

DEV_SEED = 2026
HELDOUT_SEED = 2027
SAMPLE_SIZE = 50


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def build_manifest(task_dir: Path, seed: int, split_role: str, excluded_ids: list[str] | None = None) -> dict:
    files = sorted(task_dir.glob("*.json"))
    entries = []
    for fp in files:
        entries.append({
            "task_id": fp.stem,
            "filename": fp.name,
            "sha256": sha256_file(fp),
            "bytes": fp.stat().st_size,
        })
    return {
        "schema_version": 1,
        "upstream_repo": UPSTREAM_REPO,
        "upstream_branch": UPSTREAM_BRANCH,
        "upstream_split": UPSTREAM_SPLIT,
        "license": LICENSE,
        "split_role": split_role,
        "selection_seed": seed,
        "selection_algorithm": "random.Random(seed).sample(sorted(training_filenames), 50) excluding dev_ids for heldout",
        "excluded_count": len(excluded_ids or ()),
        "task_count": len(entries),
        "tasks": entries,
    }


def fetch_heldout(dev_ids: set[str]) -> None:
    HELDOUT_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(HELDOUT_DIR.glob("*.json"))
    if len(existing) == SAMPLE_SIZE:
        print(f"Held-out sample already present ({SAMPLE_SIZE} tasks) in {HELDOUT_DIR}")
        return

    api_url = f"https://api.github.com/repos/{UPSTREAM_REPO}/contents/{UPSTREAM_SPLIT}?ref={UPSTREAM_BRANCH}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "quark-lm-research"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        items = json.loads(resp.read().decode("utf-8"))

    all_names = sorted(it["name"] for it in items if it["name"].endswith(".json"))
    candidates = [n for n in all_names if Path(n).stem not in dev_ids]
    rng = random.Random(HELDOUT_SEED)
    chosen = sorted(rng.sample(candidates, SAMPLE_SIZE))

    for name in chosen:
        dst = HELDOUT_DIR / name
        if dst.exists():
            continue
        raw_url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{UPSTREAM_BRANCH}/{UPSTREAM_SPLIT}/{name}"
        r = urllib.request.Request(raw_url, headers={"User-Agent": "quark-lm-research"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            dst.write_bytes(resp.read())

    print(f"Downloaded {len(chosen)} disjoint held-out tasks to {HELDOUT_DIR}")


def main() -> None:
    if not DEV_DIR.exists():
        raise FileNotFoundError(f"Missing dev directory: {DEV_DIR}")
    dev_manifest = build_manifest(DEV_DIR, DEV_SEED, "development_visible_cycle12")
    DEV_MANIFEST.write_text(json.dumps(dev_manifest, indent=2), encoding="utf-8")
    print(f"Wrote {DEV_MANIFEST} ({dev_manifest['task_count']} tasks)")

    dev_ids = {t["task_id"] for t in dev_manifest["tasks"]}
    fetch_heldout(dev_ids)

    heldout_manifest = build_manifest(HELDOUT_DIR, HELDOUT_SEED, "held_out_cycle13_frozen", sorted(dev_ids))
    # Verify disjointness!
    heldout_ids = {t["task_id"] for t in heldout_manifest["tasks"]}
    assert not (dev_ids & heldout_ids), "Dev and held-out sets MUST be disjoint!"
    HELDOUT_MANIFEST.write_text(json.dumps(heldout_manifest, indent=2), encoding="utf-8")
    print(f"Wrote {HELDOUT_MANIFEST} ({heldout_manifest['task_count']} tasks, 0 overlap with dev)")


if __name__ == "__main__":
    main()
