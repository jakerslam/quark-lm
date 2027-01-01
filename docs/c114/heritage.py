"""Validate prior packs under their native interpreters and check ID compatibility."""

import json, sys, time
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(DOCS / "synthetic" / "cumulative"),
    str(DOCS / "synthetic"),
    str(DOCS / "c111"),
]
from model import load
from library import Library
from exec_lib import ExecLibrary


def main():
    root = DOCS / "synthetic" / "cumulative"
    manifest = json.loads((root / "manifest.json").read_text())
    groups = [json.loads((root / p).read_text()) for p in manifest["heritage"]]
    old = Library()
    old.import_records([r for block in groups[:-1] for r in block])
    latter = ExecLibrary()
    latter.import_records(groups[-1])
    new = set(load().records)
    old_names = set(old.records)
    typed_names = {r["id"] for r in groups[-1]}
    assert not new & (old_names | typed_names)
    print(
        "legacy portable expression records",
        len(old_names),
        "Cycle 111 typed records",
        len(typed_names),
        "overlap across legacy formats",
        sorted(old_names & typed_names),
    )
    print("validated in original runtimes. No cross-format substitution was attempted.")


if __name__ == "__main__":
    main()
