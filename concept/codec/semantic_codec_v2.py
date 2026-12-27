"""Quark Semantic Codec V2 — canonical concept IDs & grounded bilingual EN/ES lexicon (zero LLM).

Eliminates untranslated English identifiers inside Spanish output by mapping all concepts
through canonical IDs (e.g., `motion.rebound` -> EN 'rebound' / ES 'rebote').
Strictly rejects unsupported syntax instead of silently mis-parsing.
"""

import re

from concept.architecture.nano import NanoReasoningResult, PersistentRule
from concept.ontology.schema import TruthStatus


# Grounded canonical concept lexicon: canonical_id -> {"en": word, "es": word}
LEXICON: dict[str, dict[str, str]] = {
    "mat.elastic": {"en": "elastic", "es": "elástico"},
    "mat.rigid": {"en": "rigid", "es": "rígido"},
    "mat.brittle": {"en": "brittle", "es": "frágil"},
    "state.frozen": {"en": "frozen", "es": "congelado"},
    "state.collision": {"en": "collision", "es": "colisión"},
    "motion.rebound": {"en": "rebound", "es": "rebote"},
    "motion.roll": {"en": "roll", "es": "rodar"},
    "motion.float": {"en": "float", "es": "flotar"},
    "shape.sphere": {"en": "sphere", "es": "esfera"},
    "shape.cube": {"en": "cube", "es": "cubo"},
}

WORD_TO_CANON: dict[str, str] = {}
for cid, langs in LEXICON.items():
    for lang, word in langs.items():
        WORD_TO_CANON[word.lower()] = cid

_RULE_EN_RE = re.compile(r"^if\s+(.+?)\s+then\s+([a-zA-Z0-9_áéíóúÁÉÍÓÚñÑ:]+)(?:\s+unless\s+(.+?))?\.?$", re.IGNORECASE)
_RULE_ES_RE = re.compile(r"^si\s+(.+?)\s+entonces\s+([a-zA-Z0-9_áéíóúÁÉÍÓÚñÑ:]+)(?:\s+a\s+menos\s+que\s+(.+?))?\.?$", re.IGNORECASE)


def _to_canon(token: str) -> str | None:
    t = token.strip().lower()
    if t in LEXICON:
        return t
    return WORD_TO_CANON.get(t)


def parse_rule_bilingual(sentence: str, rule_id: str, lang: str = "en") -> tuple[PersistentRule | None, str]:
    """Parse EN or ES conditional rule into canonical concept IDs.

    Returns `(rule, status)` where status is one of:
      'ok', 'unsupported', 'unknown_vocab'.
    """
    s = sentence.strip()
    # Explicitly reject unsupported disjunction (' or ' / ' o ') instead of silently mangling!
    if " or " in s.lower() or " o " in s.lower():
        return None, "unsupported"

    if lang == "es":
        m = _RULE_ES_RE.match(s)
        conj_pat, neg_prefix = r"\by\b", "no "
    else:
        m = _RULE_EN_RE.match(s)
        conj_pat, neg_prefix = r"\band\b", "not "
    if not m:
        return None, "unsupported"

    ant_raw, conseq_raw, exc_raw = m.group(1), m.group(2), m.group(3)
    conseq = _to_canon(conseq_raw)
    if conseq is None:
        return None, "unknown_vocab"

    pos, neg = set(), set()
    for part in re.split(conj_pat, ant_raw, flags=re.IGNORECASE):
        p = part.strip()
        if not p:
            continue
        is_neg = p.lower().startswith(neg_prefix)
        word = p[len(neg_prefix):].strip() if is_neg else p
        cid = _to_canon(word)
        if cid is None:
            return None, "unknown_vocab"
        (neg if is_neg else pos).add(cid)

    exc = set()
    if exc_raw:
        for part in re.split(conj_pat, exc_raw, flags=re.IGNORECASE):
            ec = _to_canon(part)
            if ec is None:
                return None, "unknown_vocab"
            exc.add(ec)

    rule = PersistentRule(
        rule_id=rule_id,
        name=f"canon_{rule_id}",
        pos_preconditions=frozenset(pos),
        neg_preconditions=frozenset(neg),
        exception_conditions=frozenset(exc),
        consequence=conseq,
        provenance=f"semantic_codec_v2_{lang}",
    )
    return rule, "ok"


def render_result_bilingual(canonical_target: str, res: NanoReasoningResult, lang: str = "en") -> str:
    label = LEXICON.get(canonical_target, {}).get(lang, canonical_target)
    if lang == "es":
        if res.status == TruthStatus.TRUE:
            return f"Sí, {label} es verdadero ({len(res.proof)} paso(s))."
        if res.status == TruthStatus.FALSE:
            return f"No, {label} es explícitamente falso."
        if res.status == TruthStatus.DISPUTED:
            return f"En disputa: {label} se deriva y también está negado."
        return f"Desconocido: evidencia insuficiente para determinar {label}."
    if res.status == TruthStatus.TRUE:
        return f"Yes, {label} is true ({len(res.proof)} step(s))."
    if res.status == TruthStatus.FALSE:
        return f"No, {label} is explicitly false."
    if res.status == TruthStatus.DISPUTED:
        return f"Disputed: {label} is both derived and explicitly negated."
    return f"Unknown: insufficient evidence to determine {label}."
