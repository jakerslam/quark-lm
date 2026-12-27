"""Continuous autonomous cognitive learner with pure-JSON interrupt/resume (Cycle 20, Gates A/C).

Closes the full learning feedback loop inside one persistent pure-Python object (zero PyTorch):
    observe(demos) -> retrieve relevant capabilities -> discover program (live CALLs!)
    -> cluster & typed anti-unify -> independent semantic validation -> promote to library
    -> immediately available to subsequent episodes AND persistable across processes!

Also exposes a minimal practical interface:
    teach(demos) / solve(demos, test_in) / explain(expr) / save(path) / load(path)
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES, SearchBudget, apply_object_masked
from concept.tokens.anti_unify import ExprNode, execute_expr, expanded_prim_cost
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.compositional_solver import eval_expr_strict, promote_fortified
from concept.tokens.selective_activation import SelectiveCognitiveIndex, solve_selective


@dataclass
class LearnResult:
    episode: int
    discovered: str | None
    used_tokens: list[str]
    promoted_tokens: list[str]
    candidates_evaluated: int
    expanded_depth: int


class ContinuousLearner:
    """Persistent experience-assisted learner operating over ONE unified CognitiveTokenLibrary."""

    def __init__(self, library: CognitiveTokenLibrary | None = None) -> None:
        self.lib: CognitiveTokenLibrary = library if library is not None else CognitiveTokenLibrary()
        self.index: SelectiveCognitiveIndex = SelectiveCognitiveIndex(self.lib)
        self.discovered_history: list[ExprNode] = []
        self.lineage: list[dict[str, Any]] = []
        self.episode_count: int = 0
        self.total_acq_candidates: int = 0

    def observe_and_learn(
        self,
        demos: list[tuple[Grid, Grid]],
        *,
        val_demos: list[tuple[Grid, Grid]] | None = None,
        max_depth: int = 2,
        budget_n: int = 400,
        gen_prefix: str = "tok:c",
        interleave_tokens: bool = True,
        max_retrieved: int = 4,
    ) -> LearnResult:
        """Discover a program using prior acquired tokens, validate, and promote if reusable."""
        self.episode_count += 1
        ti = demos[0][0]
        b = SearchBudget(max_candidates=budget_n)
        res, _, _ = solve_selective(
            demos, ti, self.index,
            max_depth=max_depth, budget=b,
            interleave_tokens=interleave_tokens,
            max_retrieved=max_retrieved,
        )
        self.total_acq_candidates += b.candidates_evaluated
        promoted: list[str] = []
        if res.program is not None:
            self.discovered_history.append(res.program)
            rep = promote_fortified(
                self.discovered_history, self.lib,
                min_support=2, max_vars=1, prefix=gen_prefix,
            )
            # Independent semantic validation check on promoted tokens (when val_demos supplied)
            for tid in list(rep.promoted):
                tok = self.lib.tokens[tid]
                if val_demos is not None:
                    ok_val = True
                    for vi, vo in val_demos:
                        # Try binding observed changed color if 1 color param
                        from concept.tokens.acquisition_loop import infer_changed_colors
                        cols = infer_changed_colors([(vi, vo)])
                        if len(tok.param_names) == 1 and cols:
                            matched = any(
                                eval_expr_strict(ExprNode("CALL", (tid, c)), vi, self.lib) == vo
                                for c in cols
                            )
                            if not matched:
                                ok_val = False
                                break
                    if not ok_val:
                        self.lib.tokens.pop(tid, None)
                        continue
                promoted.append(tid)
                self.lineage.append({
                    "token_id": tid,
                    "episode": self.episode_count,
                    "template": tok.template.pretty(),
                    "params": list(tok.param_names),
                    "dependencies": list(tok.dependencies),
                    "depth": self.lib.dependency_depth(tid),
                    "expanded_cost": expanded_prim_cost(tok.template, self.lib),
                })
            if promoted:
                self.index.rebuild()

        return LearnResult(
            episode=self.episode_count,
            discovered=res.program.pretty() if res.program else None,
            used_tokens=res.used_tokens,
            promoted_tokens=promoted,
            candidates_evaluated=b.candidates_evaluated,
            expanded_depth=res.expanded_depth,
        )

    # --- Minimal Practical Usability Interface (zero Core, zero PyTorch!) ---

    def teach(self, examples: list[list[tuple[Grid, Grid]]], *, max_depth: int = 2, budget_n: int = 400) -> list[str]:
        """Teach from worked demonstration sets; returns newly promoted token IDs."""
        newly_promoted: list[str] = []
        for demos in examples:
            lr = self.observe_and_learn(demos, max_depth=max_depth, budget_n=budget_n, gen_prefix="tok:taught")
            newly_promoted.extend(lr.promoted_tokens)
        return newly_promoted

    def solve(self, demos: list[tuple[Grid, Grid]], test_in: Grid, *, max_depth: int = 2, budget_n: int = 250) -> tuple[Grid | None, ExprNode | None, int]:
        """Solve an unseen input using acquired intelligence; returns (grid, program, cands)."""
        b = SearchBudget(max_candidates=budget_n)
        res, _, _ = solve_selective(demos, test_in, self.index, max_depth=max_depth, budget=b, interleave_tokens=True, max_retrieved=4)
        return res.predicted, res.program, b.candidates_evaluated

    def explain(self, expr: ExprNode, sample_grid: Grid) -> dict[str, Any]:
        """Return an inspectable live execution trace for `expr` on `sample_grid`."""
        trace: list[tuple[str, str]] = []
        out = execute_expr(
            expr, sample_grid, SPATIAL_PRIMITIVES, apply_object_masked,
            token_lib=self.lib, _invalid_cls=InvalidOperation, _trace=trace,
        )
        return {
            "program": expr.pretty(),
            "expanded_prim_cost": expanded_prim_cost(expr, self.lib),
            "trace": trace,
            "valid": not isinstance(out, InvalidOperation),
        }

    def save(self, path: str | Path) -> int:
        """Persist complete learner state (library + discovered history + lineage) to pure JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "episode_count": self.episode_count,
            "total_acq_candidates": self.total_acq_candidates,
            "tokens": [t.to_dict() for t in self.lib.tokens.values()],
            "discovered_history": [e.to_dict() for e in self.discovered_history],
            "lineage": self.lineage,
        }
        txt = json.dumps(payload, indent=2)
        p.write_text(txt, encoding="utf-8")
        return len(txt.encode("utf-8"))

    @classmethod
    def load(cls, path: str | Path) -> "ContinuousLearner":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        lib = CognitiveTokenLibrary()
        for td in raw.get("tokens", ()):
            lib.register(CognitiveToken.from_dict(td))
        learner = cls(lib)
        learner.episode_count = int(raw.get("episode_count", 0))
        learner.total_acq_candidates = int(raw.get("total_acq_candidates", 0))
        learner.discovered_history = [ExprNode.from_dict(e) for e in raw.get("discovered_history", ())]
        learner.lineage = list(raw.get("lineage", ()))
        return learner
