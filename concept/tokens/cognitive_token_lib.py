"""Persistent JSON CognitiveToken library (zero PyTorch dependency — Cycle 12, P1/P2)."""

from collections import defaultdict, deque
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from concept.tokens.anti_unify import ExprNode, ParamVar


@dataclass
class CognitiveToken:
    immutable_id: str
    template: ExprNode
    param_names: tuple[str, ...]
    provenance: str = "anti_unified"
    version: int = 1
    uses: int = 0
    dependencies: tuple[str, ...] = field(default_factory=tuple)
    epistemic_status: str = "unverified"
    validation_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "immutable_id": self.immutable_id,
            "template": self.template.to_dict(),
            "param_names": list(self.param_names),
            "provenance": self.provenance,
            "version": self.version,
            "uses": self.uses,
            "dependencies": list(self.dependencies),
            "epistemic_status": self.epistemic_status,
            "validation_count": self.validation_count,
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
            epistemic_status=d.get("epistemic_status", "unverified"),
            validation_count=int(d.get("validation_count", 0)),
        )


class CognitiveTokenLibrary:
    """Pure-JSON serializable library of acquired parameterized CognitiveTokens."""

    def __init__(self) -> None:
        self.tokens: dict[str, CognitiveToken] = {}

    def register(self, token: CognitiveToken) -> None:
        self.tokens[token.immutable_id] = token

    def fresh_id(self, prefix: str) -> str:
        """Preserve legacy numbering without overwriting live tokens after removals."""
        index = len(self.tokens)
        while f"{prefix}_{index}" in self.tokens:
            index += 1
        return f"{prefix}_{index}"

    def invalidate_dependency(self, dep_id: str) -> list[str]:
        """Transitive cascade invalidation (A -> B -> C), cycle-safe."""
        removed = [tid for tid, token in self.tokens.items() if dep_id in token.dependencies]
        for tid in removed:
            del self.tokens[tid]
        if len(removed) == 1:
            # Avoid allocating an index for a single leaf invalidation.
            child = removed[0]
            direct = [tid for tid, token in self.tokens.items() if child in token.dependencies]
            for tid in direct:
                del self.tokens[tid]
            removed.extend(direct)
            pending = direct
        else:
            pending = removed
        if not pending or not self.tokens:
            return removed
        # Build once per cascade. Direct token mutations cannot leave a stale index.
        dependents = defaultdict(list)
        for tid, token in self.tokens.items():
            for dep in token.dependencies:
                dependents[dep].append(tid)
        queue = deque(pending)
        while queue:
            for tid in dependents.pop(queue.popleft(), ()):
                if self.tokens.pop(tid, None) is not None:
                    removed.append(tid)
                    queue.append(tid)
        return removed

    def validate_integrity(self) -> list[str]:
        """Validate missing CALL references and detect dependency cycles at load time."""
        issues: list[str] = []
        # 1. Missing token dependencies (dependencies starting with 'tok:')
        for tid, tok in self.tokens.items():
            for dep in tok.dependencies:
                if dep.startswith("tok:") and dep not in self.tokens:
                    issues.append(f"missing_dep:{tid}->{dep}")
        # 2. Cycle detection via DFS
        visiting: set[str] = set()
        visited: set[str] = set()
        def _dfs(u: str) -> None:
            visiting.add(u)
            for dep in self.tokens[u].dependencies:
                if dep not in self.tokens:
                    continue
                if dep in visiting:
                    issues.append(f"cycle:{u}->{dep}")
                elif dep not in visited:
                    _dfs(dep)
            visiting.remove(u)
            visited.add(u)
        for tid in sorted(self.tokens):
            if tid not in visited:
                _dfs(tid)
        return issues

    def dependency_depth(self, token_id: str, _seen: frozenset[str] = frozenset()) -> int:
        if token_id in _seen or token_id not in self.tokens:
            return 0
        tok = self.tokens[token_id]
        tok_deps = [d for d in tok.dependencies if d in self.tokens]
        if not tok_deps:
            return 1
        return 1 + max(self.dependency_depth(d, _seen | {token_id}) for d in tok_deps)

    def retrieve_by_op(self, op_name: str | None = None, param_type: str | None = None) -> list[CognitiveToken]:
        """Contextual token retrieval without hidden oracle IDs."""
        out = []
        for tok in self.tokens.values():
            if op_name is not None and tok.template.op != op_name:
                continue
            if param_type is not None:
                vtypes = {t for _, t in tok.template.variables_typed()}
                if param_type not in vtypes:
                    continue
            out.append(tok)
        return sorted(out, key=lambda t: (-t.uses, t.immutable_id))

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


def validate_signature(token: CognitiveToken, lib: CognitiveTokenLibrary) -> list[str]:
    """Check scoped names, primitive arities and static callable dependencies."""
    issues = []
    names = set(token.param_names)
    if len(names) != len(token.param_names):
        issues.append("duplicate_parameters")
    types = {}
    arities = {"ADD": 2, "SUB": 2, "MUL": 2, "DIV": 2, "IF_GT": 4, "VAR": 1, "CONST": 1}

    def walk(node):
        if isinstance(node, ParamVar):
            if node.name not in names:
                issues.append(f"free_variable:{node.name}")
            if node.name in types and types[node.name] != node.param_type:
                issues.append(f"inconsistent_type:{node.name}")
            types[node.name] = node.param_type
        elif isinstance(node, ExprNode):
            if node.op in arities and len(node.args) != arities[node.op]:
                issues.append(f"arity:{node.op}")
                return
            if node.op == "VAR":
                if str(node.args[0]) not in names:
                    issues.append(f"free_variable:{node.args[0]}")
                return
            if node.op == "CALL":
                if not node.args or node.args[0] not in lib.tokens:
                    issues.append("missing_callable")
                elif lib.tokens[node.args[0]].epistemic_status != "validated":
                    issues.append(f"unvalidated_callable:{node.args[0]}")
                elif len(node.args) - 1 != len(lib.tokens[node.args[0]].param_names):
                    issues.append(f"call_arity:{node.args[0]}")
                for arg in node.args[1:]:
                    walk(arg)
                return
            if node.op == "INVOKE" and (len(node.args) != 2 or not isinstance(node.args[0], ParamVar)
                                      or node.args[0].param_type != "callable"):
                issues.append("invalid_dynamic_callable")
                return
            if node.op not in arities and node.op != "INVOKE":
                issues.append(f"unsupported_op:{node.op}")
            for arg in node.args:
                walk(arg)
    walk(token.template)
    return issues
