"""Unit tests for Cycle 87: 4-Gen Compositional Capability Frontier & Strong Macro Competitor."""
from __future__ import annotations

from concept.benchmarks.autoresearch_cycle87 import (
    _build_chain,
    _compose_chain_concept,
    _conventional_direct_macro,
)
from concept.tokens.relations import E, derive_implication_proof, verify_proof


def test_conventional_macro_and_concept_compose_both_verify_4gen():
    ch = _build_chain("R")
    for k in ("B", "C", "D", "E"):
        pf = _conventional_direct_macro(ch, k)
        assert pf is not None
        assert verify_proof(ch["A"], ch[k], pf)[0] is True

    comp = _compose_chain_concept(ch, max_steps=160)
    assert comp["final_proof"] is not None
    assert comp["reached_E"] is True
    assert verify_proof(ch["A"], ch["E"], comp["final_proof"])[0] is True


def test_invalid_conclusion_rejected():
    ch = _build_chain("R")
    r = E("REL", ("R",))
    bad = E("SUBSET", (r, E("EMPTY", ())))
    assert derive_implication_proof(ch["A"], bad, max_steps=160) is None
    # 2-cycle counterexample: R <= R^3 does NOT imply R <= R^4
    rr = E("COMP", (r, r))
    assert derive_implication_proof(ch["C"], E("SUBSET", (r, E("COMP", (rr, rr)))), max_steps=160) is None
