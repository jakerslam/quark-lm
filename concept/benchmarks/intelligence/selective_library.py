"""Selective Knowledge Activation & Structured Operator Descriptors (Cycle 9, Phase II).

Eliminates library-bloat regressions by:
  1. Representing every operator with an explicit `OperatorDescriptor` (effects, invariants, cost).
  2. Extracting a `ProblemSignature` purely from input-output demonstrations (never from `test_out`).
  3. Retrieving a bounded, signature-relevant active subset (`k`) via effect indexing,
     with adaptive fallback expansion so required intermediate operators are never permanently excluded.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS, Grid
from concept.benchmarks.intelligence.cognitive_dsl import OpCounter, solve_bfs_instrumented


@dataclass(frozen=True)
class OperatorDescriptor:
    op_id: str
    name: str
    changes_colors: bool       # does it alter the global color multiset?
    changes_geometry: bool     # does it alter spatial cell coordinates?
    is_primitive: bool = True
    expanded_depth: int = 1
    domain_tag: str = "grid"
    fn: Callable[[Grid], Grid] = field(compare=False, repr=False, default=lambda g: g)


@dataclass(frozen=True)
class ProblemSignature:
    colors_changed: bool
    geometry_changed: bool
    is_identity: bool


def extract_problem_signature(demos: tuple[tuple[Grid, Grid], ...]) -> ProblemSignature:
    """Derive observed transformation effects strictly from input-output demonstrations."""
    colors_changed = False
    geometry_changed = False
    is_identity = True
    for inp, out in demos:
        if inp != out:
            is_identity = False
            geometry_changed = True
        c_in = Counter(v for r in inp for v in r)
        c_out = Counter(v for r in out for v in r)
        if c_in != c_out:
            colors_changed = True
    # Pure recolor preserves positions of zero/non-zero structure
    if colors_changed and not is_identity:
        only_recolor = True
        for inp, out in demos:
            if len(inp) != len(out) or len(inp[0]) != len(out[0]):
                only_recolor = False
                break
            for ri in range(len(inp)):
                for ci in range(len(inp[0])):
                    if (inp[ri][ci] == 0) != (out[ri][ci] == 0):
                        only_recolor = False
                        break
        if only_recolor:
            geometry_changed = False
    return ProblemSignature(colors_changed=colors_changed, geometry_changed=geometry_changed, is_identity=is_identity)


def build_base_descriptors() -> list[OperatorDescriptor]:
    color_ops = {"swap_12", "swap_23"}
    geom_ops = {"rot90", "flip_h", "flip_v", "shift_r", "shift_d", "gravity"}
    return [
        OperatorDescriptor(
            op_id=f"prim:{n}",
            name=n,
            changes_colors=(n in color_ops),
            changes_geometry=(n in geom_ops),
            is_primitive=True,
            expanded_depth=1,
            fn=fn,
        )
        for n, fn in PRIMITIVE_OPS.items()
    ]


class SelectiveOperatorLibrary:
    """Effect-indexed operator library with adaptive staged activation."""

    def __init__(self, initial: list[OperatorDescriptor] | None = None) -> None:
        self.ops: dict[str, OperatorDescriptor] = {}
        # Inverted effect index: (changes_colors, changes_geometry) -> list[op_id]
        self.effect_index: dict[tuple[bool, bool], list[str]] = {}
        self.primitives: list[str] = []
        if initial:
            for op in initial:
                self.add(op)

    def add(self, op: OperatorDescriptor) -> None:
        self.ops[op.op_id] = op
        key = (op.changes_colors, op.changes_geometry)
        self.effect_index.setdefault(key, []).append(op.op_id)
        if op.is_primitive and op.op_id not in self.primitives:
            self.primitives.append(op.op_id)

    def retrieve(
        self,
        sig: ProblemSignature,
        max_active: int = 12,
        include_primitives: bool = True,
    ) -> list[OperatorDescriptor]:
        """Retrieve relevant operators matching `sig` without scanning all stored operators."""
        selected_ids: list[str] = []
        seen: set[str] = set()

        def _push(oid: str) -> None:
            if oid not in seen and len(selected_ids) < max_active:
                seen.add(oid)
                selected_ids.append(oid)

        # 1. Always preserve foundational primitives first so macros can NEVER starve L1-L3!
        if include_primitives:
            for pid in self.primitives:
                _push(pid)

        # 2. Exact effect-signature bucket
        for oid in self.effect_index.get((sig.colors_changed, sig.geometry_changed), ()):
            _push(oid)

        # 3. Partial-effect neighbors (multi-step intermediates)
        if sig.colors_changed and sig.geometry_changed:
            for key in ((True, False), (False, True)):
                for oid in self.effect_index.get(key, ()):
                    _push(oid)

        return [self.ops[oid] for oid in selected_ids]

    def solve_adaptive(
        self,
        demos: tuple[tuple[Grid, Grid], ...],
        test_in: Grid,
        max_depth: int = 3,
        max_evals: int = 700,
    ) -> tuple[Grid | None, tuple[str, ...] | None, OpCounter, dict]:
        """Adaptive staged activation:
          Stage 1: Foundational primitives only (prevents macro bloat regression on L1-L3!)
          Stage 2: Signature-retrieved relevant subset (primitives + matching macros, k<=16)
          Stage 3: Bounded wider retrieval (k<=32)
        """
        sig = extract_problem_signature(demos)
        total = OpCounter()

        # Stage 1: primitives only (fast & immune to macro library bloat!)
        prim_lib = {self.ops[pid].name: (self.ops[pid].fn, 1) for pid in self.primitives}
        p1, prog1, c1 = solve_bfs_instrumented(demos, test_in, prim_lib, max_depth=max_depth, max_evals=max_evals)
        total.programs_evaluated += c1.programs_evaluated
        total.primitive_ops_executed += c1.primitive_ops_executed
        if p1 is not None:
            return p1, prog1, total, {"stage_used": 1, "active_ops": len(prim_lib), "stored_ops": len(self.ops)}

        # Stage 2: signature-indexed relevant operators (includes matching macros!)
        rel_ops = self.retrieve(sig, max_active=16, include_primitives=True)
        rel_lib = {op.name: (op.fn, op.expanded_depth) for op in rel_ops}
        p2, prog2, c2 = solve_bfs_instrumented(demos, test_in, rel_lib, max_depth=2, max_evals=max_evals)
        total.programs_evaluated += c2.programs_evaluated
        total.primitive_ops_executed += c2.primitive_ops_executed
        if p2 is not None:
            return p2, prog2, total, {"stage_used": 2, "active_ops": len(rel_lib), "stored_ops": len(self.ops)}

        # Stage 3: wider signature retrieval
        wide_ops = self.retrieve(sig, max_active=32, include_primitives=True)
        wide_lib = {op.name: (op.fn, op.expanded_depth) for op in wide_ops}
        p3, prog3, c3 = solve_bfs_instrumented(demos, test_in, wide_lib, max_depth=2, max_evals=max_evals)
        total.programs_evaluated += c3.programs_evaluated
        total.primitive_ops_executed += c3.primitive_ops_executed
        return p3, prog3, total, {"stage_used": 3, "active_ops": len(wide_lib), "stored_ops": len(self.ops)}
