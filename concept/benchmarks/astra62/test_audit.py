"""Strict expected failures signal when an audited baseline defect changes."""

import pytest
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


@pytest.mark.xfail(
    strict=True, reason="Schema v32 substitutes CALL references for relation provenance"
)
def test_metadata_roundtrip():
    a = parity(121)
    assert a["before"] == a["after"]


@pytest.mark.xfail(strict=True, reason="A restart changes eligibility")
def test_search_roundtrip():
    a = parity(121)
    assert a["live"]["valid"] == a["cold"]["valid"]


@pytest.mark.xfail(
    strict=True, reason="A prefix collision discards a separating witness"
)
def test_evidence_permutation():
    assert challenge(121, 1, "suffix")["exact_fit"]
    assert challenge(121, 1, "prefix")["exact_fit"]


@pytest.mark.xfail(
    strict=True, reason="A reused predicate can satisfy a negative observation"
)
def test_all_labels():
    assert not relational()["partial"]["status"].startswith("resolved")


@pytest.mark.xfail(strict=True, reason="Empty independent evidence revives a chain")
def test_nonempty_grounding():
    assert revision()["empty_evidence"]["C"] == "invalidated"


@pytest.mark.xfail(
    strict=True, reason="Identity collision misclassified as verification"
)
def test_duplicate():
    assert numeric()["duplicate_identity"]["status"] != "duplicate_verified"
