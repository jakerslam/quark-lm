"""Persistent JSON CognitiveToken library (zero PyTorch dependency — Cycle 12, P1/P2)."""

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from concept.tokens.anti_unify import ExprNode


@dataclass
class CognitiveToken:
    immutable_id: str
    template: ExprNode
    param_names: tuple[str, ...]
    provenance: str = "anti_unified"
    version: int = 1
    uses: int = 0
    dependencies: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "immutable_id": self.immutable_id,
            "template": self.template.to_dict(),
            "param_names": list(self.param_names),
            "provenance": self.provenance,
            "version": self.version,
            "uses": self.uses,
            "dependencies": list(self.dependencies),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "CognitiveToken":
        return cls(
            immutable_id=d["immutable_id"],
            template=ExprNode.from_dict(d["template"]),
            param_names=tuple(d["param_names"]),
            provenance=d.get("provenance", "anti_unified"),
            version=d.get("version", 1),
            uses=d.get("uses", 0),
            dependencies=tuple(d.get("dependencies", ())),
        )


class CognitiveTokenLibrary:
    """Pure-JSON serializable library of acquired parameterized CognitiveTokens."""

    def __init__(self) -> None:
        self.tokens: dict[str, CognitiveToken] = {}

    def register(self, token: CognitiveToken) -> None:
        self.tokens[token.immutable_id] = token

    def invalidate_dependency(self, dep_id: str) -> list[str]:
        removed = [tid for tid, tok in self.tokens.items() if dep_id in tok.dependencies]
        for tid in removed:
            self.tokens.pop(tid, None)
        return removed

    def save_json(self, path: str | Path) -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "tokens": [t.to_dict() for t in self.tokens.values()]}
        text = json.dumps(payload, indent=2)
        p.write_text(text, encoding="utf-8")
        return len(text.encode("utf-8"))

    @classmethod
    def load_json(cls, path: str | Path) -> "CognitiveTokenLibrary":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        lib = cls()
        for td in raw.get("tokens", ()):
            lib.register(CognitiveToken.from_dict(td))
        return lib
