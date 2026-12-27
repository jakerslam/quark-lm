"""Fetch & freeze disjoint ARC-AGI-1 held-out v3 (50 tasks, excluding all 150 prior dev+v1+v2 IDs)."""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
import urllib.request

UPSTREAM_REPO = "fchollet/ARC-AGI"
UPSTREAM_BRANCH = "master"
UPSTREAM_SPLIT = "data/training"
PRIOR_MANIFESTS = (
    Path("docs/arc_dev_manifest_v1.json"),
    Path("docs/arc_heldout_manifest_v1.json"),
    Path("docs/arc_heldout_manifest_v2.json"),
)
HELDOUT_V3_DIR = Path("data/arc_agi_1_heldout_v3_50")
HELDOUT_V3_MANIFEST = Path("docs/arc_heldout_manifest_v3.json")
SEED = 2029
SAMPLE_SIZE = 50


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    excluded: set[str] = set()
    for mp in PRIOR_MANIFESTS:
        excluded |= {t["task_id"] for t in json.loads(mp.read_text())["tasks"]}
    assert len(excluded) == 150, f"Expected 150 excluded IDs, got {len(excluded)}"

    HELDOUT_V3_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(HELDOUT_V3_DIR.glob("*.json"))
    if len(existing) != SAMPLE_SIZE:
        api_url = f"https://api.github.com/repos/{UPSTREAM_REPO}/contents/{UPSTREAM_SPLIT}?ref={UPSTREAM_BRANCH}"
        req = urllib.request.Request(api_url, headers={"User-Agent": "quark-lm-research"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            items = json.loads(resp.read().decode("utf-8"))
        all_names = sorted(it["name"] for it in items if it["name"].endswith(".json"))
        candidates = [n for n in all_names if Path(n).stem not in excluded]
        chosen = sorted(random.Random(SEED).sample(candidates, SAMPLE_SIZE))
        for name in chosen:
            dst = HELDOUT_V3_DIR / name
            if dst.exists():
                continue
            raw_url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{UPSTREAM_BRANCH}/{UPSTREAM_SPLIT}/{name}"
            r = urllib.request.Request(raw_url, headers={"User-Agent": "quark-lm-research"})
            with urllib.request.urlopen(r, timeout=30) as resp:
                dst.write_bytes(resp.read())
        print(f"Downloaded {len(chosen)} disjoint held-out v3 tasks to {HELDOUT_V3_DIR}")

    files = sorted(HELDOUT_V3_DIR.glob("*.json"))
    entries = [
        {"task_id": fp.stem, "filename": fp.name, "sha256": sha256_file(fp), "bytes": fp.stat().st_size}
        for fp in files
    ]
    ids = {e["task_id"] for e in entries}
    assert not (ids & excluded), "Overlap detected with prior 150 IDs!"
    manifest = {
        "schema_version": 1,
        "upstream_repo": UPSTREAM_REPO,
        "upstream_branch": UPSTREAM_BRANCH,
        "upstream_split": UPSTREAM_SPLIT,
        "license": "Apache-2.0",
        "split_role": "held_out_cycle15_frozen",
        "selection_seed": SEED,
        "excluded_count": len(excluded),
        "task_count": len(entries),
        "tasks": entries,
    }
    HELDOUT_V3_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {HELDOUT_V3_MANIFEST} ({len(entries)} tasks, 0 overlap with 150 prior IDs)")


if __name__ == "__main__":
    main()
