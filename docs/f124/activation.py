"""Isolated demand experiment over canonical calls and exact guarded postings."""

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from itertools import chain

from kernel import OutsideScope
from model import validate_value


@dataclass(frozen=True, slots=True)
class Rule:
    output: str
    context: int | None
    inputs: tuple
    operation: str


class Catalog:
    def __init__(self, model, rules, strategy):
        self.model = model
        self.rules = tuple(rules)
        self.strategy = strategy
        self.index = defaultdict(list)
        self.guarded = set()
        self.outputs = set()
        self.kinds = {}
        for row in self.rules:
            if row.context is not None and type(row.context) is not int:
                raise ValueError("context must be an exact integer identity")
            if row.operation not in model.records or len(row.inputs) != len(
                    model.records[row.operation]["inputs"]):
                raise ValueError("invalid producer")
            signature = model.records[row.operation]
            self.outputs.add(row.output)
            for role, kind in zip((row.output, *row.inputs),
                                  (signature["output"], *signature["inputs"])):
                if self.kinds.setdefault(role, kind) != kind:
                    raise ValueError("role type mismatch")
            if row.context is not None:
                self.guarded.add(row.output)
            if strategy == "role":
                self.index[row.output].append(row)
            elif strategy in ("composite", "incremental"):
                self.index[row.output, row.context].append(row)

    def retrieve(self, role, context, cost):
        cost["retrievals"] += 1
        if self.strategy == "scan":
            rows = self.rules
        elif self.strategy == "role":
            rows = self.index.get(role, ())
        else:
            always = self.index.get((role, None), ())
            selected = self.index.get((role, context), ()) if context is not None else ()
            rows = chain(always, selected)
        for row in rows:
            cost["examined"] += 1
            if row.output != role:
                cost["unrelated"] += 1
            elif row.context is not None and row.context != context:
                cost["gate_rejects"] += 1
            else:
                cost["activated"] += 1
                yield row


class Investigation:
    def __init__(self, catalog, *, trace=False):
        self.catalog = catalog
        self.incremental = catalog.strategy == "incremental"
        self.facts = {}
        self.context = None
        self.memory = {}
        self.reverse = defaultdict(set)
        self.active = set()
        self.cost = Counter()
        self.trace = [] if trace else None

    def update(self, facts, context):
        if context is not None and type(context) is not int:
            raise ValueError("context must be an exact integer identity")
        if self.catalog.outputs & facts.keys():
            raise ValueError("observations cannot replace derived values")
        for role, value in facts.items():
            if role in self.catalog.kinds:
                validate_value(self.catalog.kinds[role], value)
        changed = [key for key in self.facts.keys() | facts.keys()
                   if self.facts.get(key) != facts.get(key)]
        if not self.incremental or self.context != context:
            self.cost["evictions"] += len(self.memory)
            self.memory.clear()
            self.reverse.clear()
        else:
            work = deque(changed)
            visited = set(changed)
            while work:
                source = work.popleft()
                for target in self.reverse.get(source, ()):
                    self.cost["revision_edges"] += 1
                    if target in self.memory:
                        self.cost["evictions"] += 1
                        del self.memory[target]
                    if target not in visited:
                        visited.add(target)
                        work.append(target)
        self.context = context
        self.facts = facts.copy()

    def need(self, role):
        if role in self.memory:
            self.cost["memo_hits"] += 1
            return self.memory[role]
        if role in self.facts:
            return ("value", self.facts[role])
        if role in self.active:
            raise ValueError("cyclic experiment")
        self.active.add(role)
        values, issues = [], set()
        if self.context is None and role in self.catalog.guarded:
            issues.add("unknown_scope")
        for producer in self.catalog.retrieve(role, self.context, self.cost):
            inputs = []
            for key in producer.inputs:
                self.cost["requirement_edges"] += 1
                if self.incremental:
                    self.reverse[key].add(role)
                inputs.append(self.need(key))
            failures = {status for status, _ in inputs if status != "value"}
            if failures:
                issues.update(failures)
                continue
            try:
                self.cost["executed"] += 1
                result = self.catalog.model.call(producer.operation, *[value for _, value in inputs])
            except OutsideScope:
                issues.add("blocked")
                continue
            values.append(result)
            if self.trace is not None:
                self.trace.append((role, producer.operation, result))
        self.active.remove(role)
        if "inconsistent" in issues or (values and (
                "blocked" in issues or any(v != values[0] for v in values[1:]))):
            result = ("inconsistent", None)
        elif "unknown_scope" in issues:
            result = ("unknown_scope", None)
        elif values:
            result = ("value", values[0])
        else:
            result = ("blocked" if "blocked" in issues else "unknown", None)
        self.memory[role] = result
        return result
