"""Persistent JSON CognitiveToken library (zero PyTorch dependency — Cycle 12, P1/P2)."""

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
    _owner_lib: Any = field(default=None, init=False, repr=False, compare=False)

    def __setattr__(self, name: str, value: Any) -> None:
        object.__setattr__(self, name, value)
        if name in ("template", "param_names", "epistemic_status", "dependencies", "immutable_id"):
            owner = self.__dict__.get("_owner_lib")
            if owner is not None and hasattr(owner, "bump_rev"):
                owner.bump_rev()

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


class TrackedDict(dict):
    """Lightweight dict subclass that notifies `on_change()` on mutating operations (Cycle 71)."""

    def __init__(self, on_change: Any, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._on_change = on_change

    def __setitem__(self, key: Any, value: Any) -> None:
        if self._on_change is not None and hasattr(self._on_change, "__self__"):
            owner = self._on_change.__self__
            if hasattr(owner, "_bind_owner") and isinstance(value, CognitiveToken):
                owner._bind_owner(value)
        super().__setitem__(key, value)
        self._on_change()

    def __delitem__(self, key: Any) -> None:
        super().__delitem__(key)
        self._on_change()

    def pop(self, key: Any, *args: Any) -> Any:
        had = key in self
        out = super().pop(key, *args)
        if had:
            self._on_change()
        return out

    def popitem(self) -> Any:
        out = super().popitem()
        self._on_change()
        return out

    def clear(self) -> None:
        if self:
            super().clear()
            self._on_change()

    def update(self, *args: Any, **kwargs: Any) -> None:
        super().update(*args, **kwargs)
        self._on_change()

    def setdefault(self, key: Any, default: Any = None) -> Any:
        had = key in self
        out = super().setdefault(key, default)
        if not had:
            self._on_change()
        return out

    def __deepcopy__(self, memo: dict[int, Any]) -> "TrackedDict":
        import copy
        # Copy owner callback WITHOUT triggering `_on_change()` while owner state is half-copied.
        cls = type(self)
        new = cls.__new__(cls)
        memo[id(self)] = new
        for k, v in self.items():
            dict.__setitem__(new, copy.deepcopy(k, memo), copy.deepcopy(v, memo))
        new._on_change = copy.deepcopy(self._on_change, memo)
        return new


class CognitiveTokenLibrary:
    """Pure-JSON serializable library of acquired parameterized CognitiveTokens."""

    def __init__(self) -> None:
        self._rev: int = 0
        self.tokens: dict[str, CognitiveToken] = TrackedDict(self.bump_rev)
        self.ledger = None

    def bump_rev(self) -> None:
        self._rev = getattr(self, "_rev", 0) + 1

    def _bind_owner(self, token: CognitiveToken) -> None:
        object.__setattr__(token, "_owner_lib", self)

    def register(self, token: CognitiveToken) -> bool:
        if token.immutable_id in self.tokens:
            return False
        self._bind_owner(token)
        self.tokens[token.immutable_id] = token
        return True

    def authorized(self, tid: str) -> bool:
        tok = self.tokens.get(tid)
        if tok is None or tok.epistemic_status in ("invalidated", "refuted", "contradicted"):
            return False
        if self.ledger is None:
            return True
        return tok.epistemic_status == "validated" and self.ledger.items.get(tid) == "valid"

    def fresh_id(self, prefix: str) -> str:
        """Preserve legacy numbering without overwriting live tokens after removals."""
        index = len(self.tokens)
        while f"{prefix}_{index}" in self.tokens:
            index += 1
        return f"{prefix}_{index}"

    def invalidate_dependency(self, dep_id: str) -> list[str]:
        """Transitive cascade invalidation (A -> B -> C), cycle-safe and O(V + E) via reverse index."""
        from collections import deque
        rev: dict[str, list[str]] = {}
        for tid, tok in self.tokens.items():
            for d in tok.dependencies:
                rev.setdefault(d, []).append(tid)
        queue = deque([dep_id])
        seen_deps = {dep_id}
        removed: list[str] = []
        while queue:
            cur_dep = queue.popleft()
            for tid in rev.get(cur_dep, ()):
                if self.tokens.pop(tid, None) is not None:
                    removed.append(tid)
                if tid not in seen_deps:
                    seen_deps.add(tid)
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
