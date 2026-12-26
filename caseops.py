"""Lossless CaseOps capitalization encoding for parameter-efficient vocabularies."""

import re


ESC_TOK = "\ue000"
CAP_TOK = "\ue001"
UPPER_TOK = "\ue002"

_WORD_RE = re.compile(r"[A-Za-z]+|[^A-Za-z]+")


def encode_caseops_text(text: str) -> str:
    """Convert mixed-case ASCII words into lowercase + reversible CaseOps markers."""
    if not text:
        return text
    # Escape any literal private-use sentinel characters first for 100% lossless round-trip.
    safe = text.replace(ESC_TOK, ESC_TOK + ESC_TOK).replace(CAP_TOK, ESC_TOK + CAP_TOK).replace(UPPER_TOK, ESC_TOK + UPPER_TOK)
    out: list[str] = []
    for chunk in _WORD_RE.findall(safe):
        if chunk.isalpha() and chunk.isascii():
            if chunk.islower():
                out.append(chunk)
            elif len(chunk) > 1 and chunk.isupper():
                out.append(UPPER_TOK + chunk.lower())
            elif chunk[0].isupper() and chunk[1:].islower():
                out.append(CAP_TOK + chunk.lower())
            else:
                # Mixed case (e.g., camelCase, iPhone): mark individual uppercase letters.
                pieces = []
                for ch in chunk:
                    pieces.append((CAP_TOK + ch.lower()) if ch.isupper() else ch)
                out.append("".join(pieces))
        else:
            out.append(chunk)
    return "".join(out)


def decode_caseops_text(encoded: str) -> str:
    """Losslessly invert `encode_caseops_text` back to the exact original string."""
    if not encoded:
        return encoded
    out: list[str] = []
    i = 0
    n = len(encoded)
    while i < n:
        ch = encoded[i]
        if ch == ESC_TOK and i + 1 < n:
            out.append(encoded[i + 1])
            i += 2
        elif ch == CAP_TOK and i + 1 < n:
            out.append(encoded[i + 1].upper())
            i += 2
        elif ch == UPPER_TOK:
            i += 1
            start = i
            while i < n and encoded[i].isalpha() and encoded[i].isascii():
                i += 1
            out.append(encoded[start:i].upper())
        else:
            out.append(ch)
            i += 1
    return "".join(out)
