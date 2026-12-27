"""Quark Semantic Codec V1 — bidirectional English/Spanish <-> Concept translator (zero LLM).

Fixes v0 limitations:
  - Full `unless` exception parsing AND round-tripping
  - Paraphrase & relation inversion (`"A contains B"` == `"B is inside A"`)
  - Explicit `UNSUPPORTED` error signal (never silently returns wrong rules!)
  - Bilingual English & Spanish output rendering preserving TRUE/FALSE/UNKNOWN/DISPUTED
"""

import re

from concept.architecture.nano import NanoReasoningResult, PersistentRule
from concept.ontology.schema import TruthStatus


_RULE_V1_RE = re.compile(
    r"^if\s+(.+?)\s+then\s+([a-zA-Z0-9_:]+)(?:\s+unless\s+(.+?))?\.?$",
    re.IGNORECASE,
)
_CONTAINS_RE = re.compile(r"^([a-zA-Z0-9_:]+)\s+contains\s+([a-zA-Z0-9_:]+)\.?$", re.IGNORECASE)
_INSIDE_RE = re.compile(r"^([a-zA-Z0-9_:]+)\s+is\s+inside\s+([a-zA-Z0-9_:]+)\.?$", re.IGNORECASE)
_QUERY_RE = re.compile(r"^(?:is|does|can)\s+([a-zA-Z0-9_:]+)(?:\s+hold|\s+true)?\??$", re.IGNORECASE)


def parse_rule_v1(sentence: str, rule_id: str) -> PersistentRule | None:
    """Parse conditional English rule including optional `unless` exception clauses."""
    m = _RULE_V1_RE.match(sentence.strip())
    if not m:
        return None
    ant_raw, conseq, exc_raw = m.group(1), m.group(2).strip(), m.group(3)
    pos, neg = set(), set()
    for part in re.split(r"\band\b", ant_raw, flags=re.IGNORECASE):
        p = part.strip()
        if not p:
            continue
        if p.lower().startswith("not "):
            neg.add(p[4:].strip())
        else:
            pos.add(p)
    exc = set()
    if exc_raw:
        for part in re.split(r"\band\b", exc_raw, flags=re.IGNORECASE):
            ep = part.strip()
            if ep:
                exc.add(ep)
    return PersistentRule(
        rule_id=rule_id,
        name=f"v1_{rule_id}",
        pos_preconditions=frozenset(pos),
        neg_preconditions=frozenset(neg),
        exception_conditions=frozenset(exc),
        consequence=conseq,
        provenance="semantic_codec_v1",
    )


def parse_relation_v1(sentence: str) -> tuple[str, str, str] | None:
    """Canonicalize paraphrases: both `A contains B` and `B is inside A` -> `(A, 'contains', B)`."""
    s = sentence.strip()
    m1 = _CONTAINS_RE.match(s)
    if m1:
        return (m1.group(1), "contains", m1.group(2))
    m2 = _INSIDE_RE.match(s)
    if m2:
        return (m2.group(2), "contains", m2.group(1))
    return None


def parse_query_v1(sentence: str) -> str | None:
    m = _QUERY_RE.match(sentence.strip())
    return m.group(1) if m else None


def render_rule_en_v1(rule: PersistentRule) -> str:
    lits = sorted(rule.pos_preconditions) + [f"not {n}" for n in sorted(rule.neg_preconditions)]
    body = " and ".join(lits) if lits else "always"
    exc = f" unless {' and '.join(sorted(rule.exception_conditions))}" if rule.exception_conditions else ""
    return f"If {body} then {rule.consequence}{exc}."


def render_result_v1(target: str, res: NanoReasoningResult, lang: str = "en") -> str:
    if lang == "es":
        if res.status == TruthStatus.TRUE:
            return f"Sí, {target} es verdadero ({len(res.proof)} paso(s))."
        if res.status == TruthStatus.FALSE:
            return f"No, {target} es explícitamente falso."
        if res.status == TruthStatus.DISPUTED:
            return f"En disputa: {target} se deriva y también está negado."
        return f"Desconocido: evidencia insuficiente para determinar {target}."
    if res.status == TruthStatus.TRUE:
        return f"Yes, {target} is true ({len(res.proof)} step(s))."
    if res.status == TruthStatus.FALSE:
        return f"No, {target} is explicitly false."
    if res.status == TruthStatus.DISPUTED:
        return f"Disputed: {target} is both derived and explicitly negated."
    return f"Unknown: insufficient evidence to determine {target}."
