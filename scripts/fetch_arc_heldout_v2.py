"""Fetch & freeze disjoint ARC-AGI-1 held-out v2 (50 tasks, excluding all 100 prior dev+v1 IDs)."""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
import urllib.request

UPSTREAM_REPO = "fchollet/ARC-AGI"
UPSTREAM_BRANCH = "master"
UPSTREAM_SPLIT = "data/training"
DEV_MANIFEST = Path("docs/arc_dev_manifest_v1.json")
HELDOUT_V1_MANIFEST = Path("docs/arc_heldout_manifest_v1.json")
HELDOUT_V2_DIR = Path("data/arc_agi_1_heldout_v2_50")
HELDOUT_V2_MANIFEST = Path("docs/arc_heldout_manifest_v2.json")
SEED = 2028
SAMPLE_SIZE = 50


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    dev_ids = {t["task_id"] for t in json.loads(DEV_MANIFEST.read_text())["tasks"]}
    v1_ids = {t["task_id"] for t in json.loads(HELDOUT_V1_MANIFEST.read_text())["tasks"]}
    excluded = dev_ids | v1_ids
    assert len(excluded) == 100, f"Expected 100 excluded IDs, got {len(excluded)}"

    HELDOUT_V2_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(HELDOUT_V2_DIR.glob("*.json"))
    if len(existing) != SAMPLE_SIZE:
        api_url = f"https://api.github.com/repos/{UPSTREAM_REPO}/contents/{UPSTREAM_SPLIT}?ref={UPSTREAM_BRANCH}"
        req = urllib.request.Request(api_url, headers={"User-Agent": "quark-lm-research"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            items = json.loads(resp.read().decode("utf-8"))
        all_names = sorted(it["name"] for it in items if it["name"].endswith(".json"))
        candidates = [n for n in all_names if Path(n).stem not in excluded]
        chosen = sorted(random.Random(SEED).sample(candidates, SAMPLE_SIZE))
        for name in chosen:
            dst = HELDOUT_V2_DIR / name
            if dst.exists():
                continue
            raw_url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{UPSTREAM_BRANCH}/{UPSTREAM_SPLIT}/{name}"
            r = urllib.request.Request(raw_url, headers={"User-Agent": "quark-lm-research"})
            with urllib.request.urlopen(r, timeout=30) as resp:
                dst.write_bytes(resp.read())
        print(f"Downloaded {len(chosen)} disjoint held-out v2 tasks to {HELDOUT_V2_DIR}")

    files = sorted(HELDOUT_V2_DIR.glob("*.json"))
    entries = [
        {"task_id": fp.stem, "filename": fp.name, "sha256": sha256_file(fp), "bytes": fp.stat().st_size}
        for fp in files
    ]
    ids = {e["task_id"] for e in entries}
    assert not (ids & excluded), "Overlap detected with dev or held-out v1!"
    manifest = {
        "schema_version": 1,
        "upstream_repo": UPSTREAM_REPO,
        "upstream_branch": UPSTREAM_BRANCH,
        "upstream_split": UPSTREAM_SPLIT,
        "license": "Apache-2.0",
        "split_role": "held_out_cycle14_frozen",
        "selection_seed": SEED,
        "excluded_count": len(excluded),
        "task_count": len(entries),
        "tasks": entries,
    }
    HELDOUT_V2_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {HELDOUT_V2_MANIFEST} ({len(entries)} tasks, 0 overlap with 100 prior IDs)")


if __name__ == "__main__":
    main()
