"""Cycle 62 audit regressions."""

from .pressure import parity
from .integrity import relational, revision, numeric
from .autonomy import challenge


def test_revision_controls():
    a = revision()["after"]
    assert a["B"] == a["C"] == a["cycle1"] == "invalidated"
    assert a["D"] == a["independent"] == a["discover"] == "valid"


def test_ordinary_trust_boundary():
    a = numeric()
    assert a["initial"] == "37"
    assert "untrusted_token" in a["uncached"] and "untrusted_token" in a["restored"]


def test_metadata_roundtrip():
    a = parity(121)
    assert a["before"] == a["after"]


def test_search_roundtrip():
    a = parity(121)
    assert a["live"]["valid"] == a["cold"]["valid"]


def test_evidence_permutation():
    assert challenge(121, 1, "suffix")["exact_fit"]
    assert challenge(121, 1, "prefix")["exact_fit"]


def test_all_labels():
    assert not relational()["partial"]["status"].startswith("resolved")


def test_nonempty_grounding():
    assert revision()["empty_evidence"]["C"] == "invalidated"


def test_duplicate():
    assert numeric()["duplicate_identity"]["status"] != "duplicate_verified"
