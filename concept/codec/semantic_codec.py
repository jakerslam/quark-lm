"""Quark Semantic Codec v0 — lightweight bidirectional English <-> Concept translator.

Zero LLM dependency. Strictly optional interface sitting OUTSIDE the core reasoning engine:
  - English -> PersistentRule / facts / query
  - NanoReasoningResult -> calibrated English preserving TRUE / FALSE / UNKNOWN / DISPUTED
"""

import re

from concept.architecture.nano import NanoReasoningResult, PersistentRule
from concept.ontology.schema import TruthStatus


_RULE_RE = re.compile(r"^if\s+(.+?)\s+then\s+([a-zA-Z0-9_:]+)\.?$", re.IGNORECASE)
_QUERY_RE = re.compile(r"^(?:is|does|can)\s+([a-zA-Z0-9_:]+)(?:\s+hold|\s+true)?\??$", re.IGNORECASE)
_CONTAINS_RE = re.compile(r"^([a-zA-Z0-9_:]+)\s+contains\s+([a-zA-Z0-9_:]+)\.?$", re.IGNORECASE)


def parse_rule_en(sentence: str, rule_id: str) -> PersistentRule | None:
    """Parse controlled English conditional rule into a PersistentRule (positive + negated literals)."""
    m = _RULE_RE.match(sentence.strip())
    if not m:
        return None
    antecedent_raw, conseq = m.group(1), m.group(2).strip()
    parts = [p.strip() for p in re.split(r"\band\b", antecedent_raw, flags=re.IGNORECASE) if p.strip()]
    pos: set[str] = set()
    neg: set[str] = set()
    for part in parts:
        if part.lower().startswith("not "):
            neg.add(part[4:].strip())
        else:
            pos.add(part)
    return PersistentRule(
        rule_id=rule_id,
        name=f"en_{rule_id}",
        pos_preconditions=frozenset(pos),
        neg_preconditions=frozenset(neg),
        consequence=conseq,
        provenance="semantic_codec_en",
    )


def parse_relation_en(sentence: str) -> tuple[str, str, str] | None:
    m = _CONTAINS_RE.match(sentence.strip())
    if not m:
        return None
    return (m.group(1), "contains", m.group(2))


def parse_query_en(sentence: str) -> str | None:
    m = _QUERY_RE.match(sentence.strip())
    return m.group(1) if m else None


def render_rule_en(rule: PersistentRule) -> str:
    lits = sorted(rule.pos_preconditions) + [f"not {n}" for n in sorted(rule.neg_preconditions)]
    body = " and ".join(lits) if lits else "always"
    exc = f" unless {' and '.join(sorted(rule.exception_conditions))}" if rule.exception_conditions else ""
    return f"If {body} then {rule.consequence}{exc}."


def render_result_en(target: str, res: NanoReasoningResult) -> str:
    if res.status == TruthStatus.TRUE:
        return f"Yes, {target} is true ({len(res.proof)} step(s))."
    if res.status == TruthStatus.FALSE:
        return f"No, {target} is explicitly false."
    if res.status == TruthStatus.DISPUTED:
        return f"Disputed: {target} is both derived and explicitly negated."
    return f"Unknown: insufficient evidence to determine {target}."
