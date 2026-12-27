"""Lightweight canonical-ID acquisition lineage tracker (Cycle 35).

Records causal acquisition dependencies without duplicating AST histories:
  - structural_deps: token IDs referenced inside the token body
  - execution_deps:  token IDs actually invoked via runtime `_on_call` during discovery/eval
  - causal_parents:  prior acquired tokens whose removal eliminates or degrades discovery
  - downstream_uses: tasks and later acquisitions enabled by this token
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LineageRecord:
    token_id: str
    task_name: str
    stage: int
    acq_evals: int
    acq_ms: float
    execution_deps: list[str] = field(default_factory=list)
    causal_parents: list[str] = field(default_factory=list)
    downstream_uses: list[str] = field(default_factory=list)
    enabled_acquisitions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "token_id": self.token_id,
            "task_name": self.task_name,
            "stage": self.stage,
            "acq_evals": self.acq_evals,
            "acq_ms": round(self.acq_ms, 3),
            "execution_deps": list(self.execution_deps),
            "causal_parents": list(self.causal_parents),
            "downstream_uses": list(self.downstream_uses),
            "enabled_acquisitions": list(self.enabled_acquisitions),
        }


class LineageTracker:
    def __init__(self) -> None:
        self.records: dict[str, LineageRecord] = {}

    def record(self, rec: LineageRecord) -> None:
        self.records[rec.token_id] = rec
        for pid in rec.causal_parents:
            if pid in self.records and rec.token_id not in self.records[pid].enabled_acquisitions:
                self.records[pid].enabled_acquisitions.append(rec.token_id)

    def mark_use(self, token_id: str, task_name: str) -> None:
        if token_id in self.records and task_name not in self.records[token_id].downstream_uses:
            self.records[token_id].downstream_uses.append(task_name)

    def chain_depth(self, token_id: str, _seen: frozenset[str] = frozenset()) -> int:
        if token_id in _seen or token_id not in self.records:
            return 0
        parents = self.records[token_id].causal_parents
        if not parents:
            return 1
        return 1 + max(self.chain_depth(p, _seen | {token_id}) for p in parents)

    def to_dict(self) -> dict[str, Any]:
        return {tid: r.to_dict() for tid, r in self.records.items()}
