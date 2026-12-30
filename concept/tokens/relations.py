"""Unified relational knowledge, `ExprNode` relational algebra, and discovery-vs-logical dependency revision.

Cycle 60 — Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Consolidates the validated findings from Cycles 58–59 into one compact production module:
  - `eval_rel_expr` / `subst_rel` / `synthesize_rel_properties` / `select_relevant_properties`:
    pure `ExprNode` relational algebra (`REL`, `ID`, `CONV`, `COMP`, `INTER`, `SUBSET`),
    ZERO predefined transitivity/symmetry detectors!
  - `RelationalPropertyStore`: persistent JSON store of acquired relational properties
    with episode-ID deduplication, strict epistemic status (`hypothesis | refuted | unknown`),
    and revision tracking.
  - `DependencyLedger`: explicitly separates:
      * **discovery dependencies** (`A --helped_discover--> B`): B survives if A is contradicted!
      * **logical justifications** (`A --logically_supports--> B`): B is reconsidered/invalidated
        ONLY if NO independent alternative justification or verification remains!
    Full JSON persistence and lossless revision reports.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import json
from typing import Any

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import TrackedDict
from concept.tokens.recursive_library import decode, encode


# ---------------------------------------------------------------------------
# Cycle 71 — Minimal Pure-Python Tarski Proof Representation & Independent Verifier
# (Promoted from Cycle 66 so production restore() and semantic indexing need ZERO benchmark imports!)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProofStep:
    rule: str
    conclusion: E  # Always SUBSET(lhs, rhs)
    refs: tuple[int, ...] = ()


def verify_proof(premise: E, goal: E, steps: list[ProofStep]) -> tuple[bool, str]:
    """Independent proof checker over general Tarski relation-algebra axioms.

    Does NOT recognize any target theorem string! Checks every single step locally.
    """
    if not steps:
        return False, "empty_proof"
    proved: list[E] = []
    for idx, st in enumerate(steps):
        c = st.conclusion
        if c.op != "SUBSET" or len(c.args) != 2:
            return False, f"step_{idx}_not_subset"
        l, r = c.args
        if any(ref < 0 or ref >= idx for ref in st.refs):
            return False, f"step_{idx}_circular_or_invalid_ref"
        rl = st.rule
        ok = False
        if rl == "PREMISE":
            ok = (c == premise and not st.refs)
        elif rl == "REFL":
            ok = (l == r and not st.refs)
        elif rl == "ID_LE_TOP":
            ok = (l == E("ID", ()) and r == E("TOP", ()))
        elif rl == "ANY_LE_TOP":
            ok = (r == E("TOP", ()))
        elif rl == "EMPTY_LE_ANY":
            ok = (l == E("EMPTY", ()))
        elif rl == "COMP_EMPTY_L":
            ok = (l.op == "COMP" and l.args[0] == E("EMPTY", ()) and r == E("EMPTY", ()))
        elif rl == "COMP_EMPTY_R":
            ok = (l.op == "COMP" and l.args[1] == E("EMPTY", ()) and r == E("EMPTY", ()))
        elif rl == "CONV_EMPTY":
            ok = (l == E("CONV", (E("EMPTY", ()),)) and r == E("EMPTY", ()))
        elif rl == "COMP_ID_R_INTRO":
            ok = (r.op == "COMP" and r.args[0] == l and r.args[1] == E("ID", ()))
        elif rl == "COMP_ID_R_ELIM":
            ok = (l.op == "COMP" and l.args[1] == E("ID", ()) and r == l.args[0])
        elif rl == "COMP_ID_L_ELIM":
            ok = (l.op == "COMP" and l.args[0] == E("ID", ()) and r == l.args[1])
        elif rl == "COMP_ASSOC_L2R":
            ok = (
                l.op == "COMP" and l.args[0].op == "COMP"
                and r == E("COMP", (l.args[0].args[0], E("COMP", (l.args[0].args[1], l.args[1]))))
            )
        elif rl == "COMP_ASSOC_R2L":
            ok = (
                l.op == "COMP" and l.args[1].op == "COMP"
                and r == E("COMP", (E("COMP", (l.args[0], l.args[1].args[0])), l.args[1].args[1]))
            )
        elif rl == "TOP_IDEMP":
            ok = (l == E("COMP", (E("TOP", ()), E("TOP", ()))) and r == E("TOP", ()))
        elif rl == "TOP_ABSORB_L":
            ok = (r == E("TOP", ()))
        elif rl == "COMP_MONO" and len(st.refs) == 2:
            p1, p2 = proved[st.refs[0]], proved[st.refs[1]]
            ok = (l == E("COMP", (p1.args[0], p2.args[0])) and r == E("COMP", (p1.args[1], p2.args[1])))
        elif rl == "CONV_MONO" and len(st.refs) == 1:
            p1 = proved[st.refs[0]]
            ok = (l == E("CONV", (p1.args[0],)) and r == E("CONV", (p1.args[1],)))
        elif rl == "TRANS" and len(st.refs) == 2:
            p1, p2 = proved[st.refs[0]], proved[st.refs[1]]
            ok = (p1.args[1] == p2.args[0] and l == p1.args[0] and r == p2.args[1])
        elif rl == "INTER_LE_L":
            ok = (l.op == "INTER" and r == l.args[0])
        elif rl == "INTER_LE_R":
            ok = (l.op == "INTER" and r == l.args[1])
        if not ok:
            return False, f"step_{idx}_invalid_{rl}"
        proved.append(c)
    if proved[-1] != goal:
        return False, "conclusion_mismatch"
    return True, "verified"


import copy


def _rel_ast_size(e: E) -> int:
    return 1 + sum(_rel_ast_size(a) for a in e.args if isinstance(a, E))


ATOMIC_STRATEGY_OPS: tuple[str, ...] = (
    "identity", "reassoc_left", "reassoc_right", "inter_proj_l", "inter_proj_r",
)


def reassoc_proof_transform(premise: E, direction: str) -> tuple[E, list[ProofStep]]:
    """Apply a single proof-producing transformation using ONLY existing `verify_proof()` axioms.

    Supported atomic ops: `"identity" | "reassoc_left" | "reassoc_right" | "inter_proj_l" | "inter_proj_r"`.
    Always returns `(transformed_premise, prefix_steps)` where `prefix_steps` starts from `premise`.
    """
    steps: list[ProofStep] = [ProofStep("PREMISE", premise)]
    if direction == "identity" or premise.op != "SUBSET":
        return premise, steps
    lhs = premise.args[0]
    term = premise.args[1]
    if direction == "inter_proj_l" and term.op == "INTER":
        nxt = term.args[0]
        steps.append(ProofStep("INTER_LE_L", E("SUBSET", (term, nxt))))
        steps.append(ProofStep("TRANS", E("SUBSET", (lhs, nxt)), (0, 1)))
        return steps[-1].conclusion, steps
    if direction == "inter_proj_r" and term.op == "INTER":
        nxt = term.args[1]
        steps.append(ProofStep("INTER_LE_R", E("SUBSET", (term, nxt))))
        steps.append(ProofStep("TRANS", E("SUBSET", (lhs, nxt)), (0, 1)))
        return steps[-1].conclusion, steps
    if term.op != "COMP":
        return premise, steps
    if direction == "reassoc_left":
        # COMP_ASSOC_R2L exposes the rightmost/trailing factor of a COMP chain.
        while term.op == "COMP" and term.args[1].op == "COMP":
            left, right = term.args
            u, v = right.args
            nxt = E("COMP", (E("COMP", (left, u)), v))
            i = len(steps)
            steps.append(ProofStep("COMP_ASSOC_R2L", E("SUBSET", (term, nxt))))
            steps.append(ProofStep("TRANS", E("SUBSET", (lhs, nxt)), (i - 1, i)))
            term = nxt
    elif direction == "reassoc_right":
        # COMP_ASSOC_L2R exposes the leftmost/leading factor of a COMP chain.
        while term.op == "COMP" and term.args[0].op == "COMP":
            left, right = term.args
            u, v = left.args
            nxt = E("COMP", (u, E("COMP", (v, right))))
            i = len(steps)
            steps.append(ProofStep("COMP_ASSOC_L2R", E("SUBSET", (term, nxt))))
            steps.append(ProofStep("TRANS", E("SUBSET", (lhs, nxt)), (i - 1, i)))
            term = nxt
    return steps[-1].conclusion, steps


def goal_conditioned_reassoc_direction(goal: E) -> str:
    """Strong conventional baseline: inspect goal TOP placement directly (zero training!)."""
    if goal.op == "SUBSET" and len(goal.args) == 2 and goal.args[1].op == "COMP":
        if goal.args[1].args[0].op == "TOP":
            return "reassoc_left"
    return "identity"


def apply_strategy_seq(premise: E, ops: tuple[str, ...]) -> tuple[E, list[ProofStep]]:
    """Compose a sequence of proof-producing atomic ops into one valid prefix proof."""
    cur = premise
    full: list[ProofStep] = [ProofStep("PREMISE", premise)]
    for op in ops:
        nxt, stps = reassoc_proof_transform(cur, op)
        if nxt == cur:
            continue
        offset = len(full) - 1
        full.extend(
            ProofStep(s.rule, s.conclusion, tuple(ref + offset for ref in s.refs))
            for s in stps[1:]
        )
        cur = nxt
    return cur, full


def derive_with_strategy_seq(
    premise: E,
    goal: E,
    ops: tuple[str, ...],
    *,
    max_steps: int = 200,
) -> tuple[list[ProofStep] | None, int]:
    """Execute a multi-op strategy sequence and verify end-to-end from ORIGINAL premise.

    Returns `(verified_steps_or_None, ops_applied_count)`.
    """
    transformed, prefix = apply_strategy_seq(premise, ops)
    tail = derive_implication_proof(transformed, goal, max_steps=max_steps)
    if tail is None:
        return None, len(ops)
    offset = len(prefix) - 1
    full = list(prefix)
    full.extend(
        ProofStep(s.rule, s.conclusion, tuple(ref + offset for ref in s.refs))
        for s in tail[1:]
    )
    ok, _ = verify_proof(premise, goal, full)
    return (full if ok else None), len(ops)


def _normalize_single_rel_var(expr: E, target: str = "__R") -> E:
    """Consistently rename the single free `REL` variable in `expr` to `target`."""
    found: str | None = None
    def _find(n: Any) -> str | None:
        if isinstance(n, E):
            if n.op == "REL":
                return str(n.args[0])
            for a in n.args:
                r_ = _find(a)
                if r_ is not None:
                    return r_
        return None
    found = _find(expr)
    if found is None or found == target:
        return expr
    return subst_rel(expr, found, E("REL", (target,)))


def _truncate_rel_expr(expr: Any, max_depth: int = 3) -> Any:
    """Uniformly truncate AST subtrees below `max_depth` to `ParamVar` for pattern matching only."""
    from concept.tokens.anti_unify import ParamVar
    if not isinstance(expr, E):
        return expr
    if max_depth <= 0:
        return ParamVar("?t", "any")
    return E(expr.op, tuple(_truncate_rel_expr(a, max_depth - 1) for a in expr.args))


def _rel_pattern_matches(pattern: Any, target: Any, env: dict[str, Any] | None = None) -> bool:
    """Match an `ExprNode`/`ParamVar` pattern against a concrete expression with consistent bindings."""
    from concept.tokens.anti_unify import ParamVar
    if isinstance(pattern, ParamVar):
        if pattern.name == "?t":
            return True
        if env is None:
            return True
        if pattern.name in env:
            return env[pattern.name] == target
        env[pattern.name] = target
        return True
    if isinstance(pattern, E) and isinstance(target, E):
        if pattern.op != target.op or len(pattern.args) != len(target.args):
            return False
        for pa, ta in zip(pattern.args, target.args):
            if not _rel_pattern_matches(pa, ta, env):
                return False
        return True
    return pattern == target


def induce_verification_patterns(
    observations: list[tuple[str, E, E, bool]],
    *,
    max_depth: int = 3,
    min_episodes: int = 2,
    max_patterns: int = 8,
) -> list[tuple[Any, Any]]:
    """Induce compact variable-normalized verification-handoff patterns from reflective observations.

    Uses EXISTING `concept.tokens.anti_unify.anti_unify()`. Rejects any pattern that matches an
    observed negative verification outcome or lacks `min_episodes` distinct supporting episodes.
    Strictly non-authoritative scheduling metadata — NEVER bypasses `verify_proof()`.
    """
    from concept.tokens.anti_unify import anti_unify
    pos_obs = [
        (ep, _truncate_rel_expr(_normalize_single_rel_var(p), max_depth), _truncate_rel_expr(_normalize_single_rel_var(g), max_depth))
        for ep, p, g, ok in observations if ok
    ]
    neg_obs = [
        (_truncate_rel_expr(_normalize_single_rel_var(p), max_depth), _truncate_rel_expr(_normalize_single_rel_var(g), max_depth))
        for _, p, g, ok in observations if not ok
    ]
    if not pos_obs:
        return []

    cand_support: dict[tuple[Any, Any], set[str]] = defaultdict(set)
    # Pairwise anti-unification over truncated positive state/goal pairs
    unique_pos = list({(p, g) for _, p, g in pos_obs})
    for i in range(len(unique_pos)):
        p1, g1 = unique_pos[i]
        # Direct truncated form as candidate
        pair1 = (p1, g1)
        for ep, pp, gp in pos_obs:
            if _rel_pattern_matches(p1, pp, {}) and _rel_pattern_matches(g1, gp, {}):
                cand_support[pair1].add(ep)
        for j in range(i + 1, len(unique_pos)):
            p2, g2 = unique_pos[j]
            if not (isinstance(p1, E) and isinstance(p2, E) and isinstance(g1, E) and isinstance(g2, E)):
                continue
            if p1.op != p2.op or g1.op != g2.op:
                continue
            try:
                ap = anti_unify(p1, p2)
                ag = anti_unify(g1, g2)
            except Exception:
                continue
            # Unify variable names consistently so matching works reliably
            ap_pair = (ap[0] if isinstance(ap, tuple) else ap)
            ag_pair = (ag[0] if isinstance(ag, tuple) else ag)
            key = (ap_pair, ag_pair)
            if key in cand_support:
                continue
            # Count distinct episodes supported & reject if matches ANY negative observation!
            if any(_rel_pattern_matches(ap_pair, np_, {}) and _rel_pattern_matches(ag_pair, ng_, {}) for np_, ng_ in neg_obs):
                continue
            eps = {
                ep for ep, pp, gp in pos_obs
                if _rel_pattern_matches(ap_pair, pp, {}) and _rel_pattern_matches(ag_pair, gp, {})
            }
            if len(eps) >= min_episodes:
                cand_support[key] = eps

    # Keep only negative-clean patterns with >= min_episodes distinct episodes; greedy set cover!
    clean: list[tuple[tuple[Any, Any], set[str]]] = []
    for key, eps in cand_support.items():
        if len(eps) < min_episodes:
            continue
        if any(_rel_pattern_matches(key[0], np_, {}) and _rel_pattern_matches(key[1], ng_, {}) for np_, ng_ in neg_obs):
            continue
        clean.append((key, eps))
    clean.sort(key=lambda item: (-len(item[1]), str(item[0])))

    selected: list[tuple[Any, Any]] = []
    covered: set[str] = set()
    all_eps = {ep for ep, _, _ in pos_obs}
    for key, eps in clean:
        if len(selected) >= max_patterns:
            break
        if eps - covered:
            selected.append(key)
            covered |= eps
        if covered == all_eps:
            break
    return selected


def discover_strategy_guided(
    premise: E,
    goal: E,
    *,
    atomic_ops: tuple[str, ...] = ("inter_proj_l", "inter_proj_r", "reassoc_left", "reassoc_right"),
    verification_patterns: list[tuple[Any, Any]] | tuple[tuple[Any, Any], ...] = (),
    guidance_mode: str = "soft_protected",
    max_states: int = 40,
    reserved_native: int = 8,
    max_steps: int = 64,
    collect_observations: bool = False,
    episode_id: str = "",
) -> dict[str, Any]:
    """Bounded strategy BFS with variable-normalized verification-handoff guidance & protected fallback.

    Modes:
      - `"native"`: unmodified BFS verifying every dequeued state.
      - `"hard"`: verify ONLY states matching `verification_patterns` (never falls back).
      - `"interleaved"`: retain a native prefix and periodically verify without guidance.
      - `"soft_protected"`: verify original premise directly first, then prioritize pattern matches
        while explicitly reserving `reserved_native` verification budget for skipped states.
    """
    from collections import deque

    def _matches_any(st_expr: E) -> bool:
        if not verification_patterns:
            return False
        ns = _normalize_single_rel_var(st_expr)
        ng = _normalize_single_rel_var(goal)
        return any(_rel_pattern_matches(pp, ns, {}) and _rel_pattern_matches(gp, ng, {}) for pp, gp in verification_patterns)

    obs: list[tuple[str, E, E, bool]] = []
    proof_attempts = 0
    states_popped = 0
    fallback_used = False
    skipped_for_fallback: list[tuple[E, tuple[str, ...]]] = []

    def _try_verify(cur: E, seq: tuple[str, ...]) -> list[ProofStep] | None:
        nonlocal proof_attempts
        proof_attempts += 1
        pf, _ = derive_with_strategy_seq(premise, goal, seq, max_steps=max_steps)
        ok = pf is not None
        if collect_observations:
            obs.append((episode_id, cur, goal, ok))
        return pf

    # Always test original premise directly first in soft_protected (zero cost for direct proofs!)
    if guidance_mode == "soft_protected" and max_states > 0:
        pf0 = _try_verify(premise, ())
        if pf0 is not None:
            return {
                "found": True, "ops": [], "proof_attempts": proof_attempts,
                "states_popped": 1, "fallback_used": False, "steps": pf0, "observations": obs,
            }

    q: deque[tuple[E, tuple[str, ...]]] = deque([(premise, ())])
    seen: set[E] = {premise}
    primary_cap = max(1, max_states - reserved_native) if guidance_mode == "soft_protected" else max_states

    while q and states_popped < primary_cap:
        cur, seq = q.popleft()
        states_popped += 1
        should_verify = (
            guidance_mode == "native"
            or (guidance_mode == "interleaved" and
                (states_popped <= reserved_native or states_popped % 4 == 0))
            or (seq != () and _matches_any(cur))
            or (guidance_mode == "hard" and _matches_any(cur))
        )
        if should_verify:
            pf = _try_verify(cur, seq)
            if pf is not None:
                return {
                    "found": True, "ops": list(seq), "proof_attempts": proof_attempts,
                    "states_popped": states_popped, "fallback_used": False, "steps": pf, "observations": obs,
                }
        elif guidance_mode == "interleaved" or (guidance_mode == "soft_protected" and seq != ()):
            skipped_for_fallback.append((cur, seq))
        for op in atomic_ops:
            nxt, _ = reassoc_proof_transform(cur, op)
            if nxt != cur and nxt not in seen:
                seen.add(nxt)
                q.append((nxt, seq + (op,)))

    # Phase 2: Explicitly protected foundational fallback over skipped states!
    if skipped_for_fallback and guidance_mode in ("soft_protected", "interleaved"):
        fallback_used = True
        fallback_cap = (max_states - proof_attempts if guidance_mode == "interleaved" else reserved_native)
        fb_used = 0
        for cur, seq in skipped_for_fallback:
            if fb_used >= fallback_cap:
                break
            fb_used += 1
            if guidance_mode == "soft_protected":
                states_popped += 1
            pf = _try_verify(cur, seq)
            if pf is not None:
                return {
                    "found": True, "ops": list(seq), "proof_attempts": proof_attempts,
                    "states_popped": states_popped, "fallback_used": True, "steps": pf, "observations": obs,
                }

    return {
        "found": False, "ops": None, "proof_attempts": proof_attempts,
        "states_popped": states_popped, "fallback_used": fallback_used, "steps": None, "observations": obs,
    }


def discover_strategy_seq(
    premise: E,
    goal: E,
    *,
    atomic_ops: tuple[str, ...] = ("reassoc_left", "reassoc_right", "inter_proj_l", "inter_proj_r"),
    acquired_macros: tuple[tuple[str, ...], ...] = (),
    max_depth: int = 2,
    max_steps: int = 200,
    max_prover_calls: int = 40,
) -> dict[str, Any]:
    """Bounded BFS over atomic ops (+ previously acquired macro sequences) with ZERO hardcoded solutions."""
    from collections import deque
    prover_calls = 0
    seen_terms: set[E] = set()
    # Queue holds (transformed_expr, atomic_op_sequence, macro_steps_used)
    q: deque[tuple[E, tuple[str, ...], int]] = deque()
    q.append((premise, (), 0))
    seen_terms.add(premise)

    # Available transitions: acquired macros FIRST (when provided), then atomic ops
    transitions: list[tuple[str, ...]] = list(acquired_macros) + [(op,) for op in atomic_ops]
    while q and prover_calls < max_prover_calls:
        cur, seq, depth = q.popleft()
        prover_calls += 1
        pf, _ = derive_with_strategy_seq(premise, goal, seq, max_steps=max_steps)
        if pf is not None:
            return {
                "found": True,
                "ops": list(seq),
                "depth": depth,
                "prover_calls": prover_calls,
                "proof_steps": len(pf),
                "steps": pf,
            }
        if depth >= max_depth:
            continue
        for trans in transitions:
            nxt, _ = apply_strategy_seq(cur, trans)
            if nxt == cur or nxt in seen_terms:
                continue
            seen_terms.add(nxt)
            q.append((nxt, seq + trans, depth + 1))
    return {"found": False, "ops": None, "depth": max_depth, "prover_calls": prover_calls, "proof_steps": 0, "steps": None}


def proof_strategy_signature(premise: E, goal: E) -> tuple[str, str, bool, bool]:
    """Observable structural configuration key (NO premise IDs, NO hardcoded target strings)."""
    p_op = premise.args[1].op if (premise.op == "SUBSET" and len(premise.args) == 2) else ""
    if goal.op == "SUBSET" and len(goal.args) == 2:
        gr = goal.args[1]
        g_op = gr.op
        g_lt = (gr.op == "COMP" and gr.args[0].op == "TOP")
        g_rt = (gr.op == "COMP" and gr.args[1].op == "TOP")
    else:
        g_op, g_lt, g_rt = "", False, False
    return (p_op, g_op, g_lt, g_rt)


def replay_proof_template(
    template_steps: list[ProofStep],
    var_name: str,
    replacement: E,
    concrete_premise: E,
    goal: E,
) -> list[ProofStep] | None:
    """Instantiate a parameterized proof template and INDEPENDENTLY verify via `verify_proof()`."""
    if not template_steps:
        return None
    inst = [
        ProofStep(s.rule, subst_rel(s.conclusion, var_name, replacement), s.refs)
        for s in template_steps
    ]
    if inst[0].conclusion != concrete_premise:
        return None
    ok, _ = verify_proof(concrete_premise, goal, inst)
    return inst if ok else None


def derive_with_strategy(
    premise: E,
    goal: E,
    direction: str = "identity",
    *,
    max_steps: int = 200,
    template_steps: list[ProofStep] | None = None,
    template_var: str = "__X",
    template_slot: str = "left",
) -> tuple[list[ProofStep] | None, bool]:
    """Run proof search after a proof-producing transform; verify end-to-end from ORIGINAL premise.

    Returns `(verified_steps_or_None, used_template_replay)`.
    """
    transformed, prefix = reassoc_proof_transform(premise, direction)
    used_replay = False
    tail: list[ProofStep] | None = None
    if (
        template_steps is not None
        and transformed.op == "SUBSET"
        and transformed.args[1].op == "COMP"
    ):
        repl = transformed.args[1].args[0] if template_slot == "left" else transformed.args[1].args[1]
        tail = replay_proof_template(template_steps, template_var, repl, transformed, goal)
        if tail is not None:
            used_replay = True
    if tail is None:
        tail = derive_implication_proof(transformed, goal, max_steps=max_steps)
    if tail is None:
        return None, False
    offset = len(prefix) - 1
    full = list(prefix)
    full.extend(
        ProofStep(s.rule, s.conclusion, tuple(ref + offset for ref in s.refs))
        for s in tail[1:]
    )
    ok, _ = verify_proof(premise, goal, full)
    return (full if ok else None), used_replay


def derive_implication_proof(premise: E, goal: E, *, max_steps: int = 200) -> list[ProofStep] | None:
    """General forward-chaining proof searcher over Tarski axioms (NO theorem-string matching!).

    Promoted from Cycle 66 into production `relations.py` in Cycle 72 so ordinary `resolve()`
    can discover, verify, retain, and compose implications with ZERO benchmark imports.
    """
    steps: list[ProofStep] = [ProofStep("PREMISE", premise)]
    known: dict[E, int] = {premise: 0}

    class _FoundGoal(Exception):
        def __init__(self, idx: int) -> None:
            self.idx = idx

    def add(rule: str, conc: E, refs: tuple[int, ...] = ()) -> int:
        if conc in known:
            return known[conc]
        idx = len(steps)
        steps.append(ProofStep(rule, conc, refs))
        known[conc] = idx
        if conc == goal:
            raise _FoundGoal(idx)
        return idx

    def close_trans() -> None:
        changed = True
        while changed:
            changed = False
            snap = list(steps)
            for i, s1 in enumerate(snap):
                for j, s2 in enumerate(snap):
                    if s1.conclusion.args[1] == s2.conclusion.args[0]:
                        c = E("SUBSET", (s1.conclusion.args[0], s2.conclusion.args[1]))
                        if c not in known and len(steps) < max_steps:
                            add("TRANS", c, (i, j))
                            changed = True

    def extract_terms(e: E) -> set[E]:
        out = {e}
        for a in e.args:
            if isinstance(a, E):
                out |= extract_terms(a)
        return out

    try:
        if goal == premise:
            return steps
        terms = extract_terms(premise) | extract_terms(goal)
        r_id = E("ID", ())
        r_top = E("TOP", ())
        r_empty = E("EMPTY", ())
        has_top = r_top in terms
        has_empty = r_empty in terms
        id_top = add("ID_LE_TOP", E("SUBSET", (r_id, r_top))) if has_top else -1

        for t in sorted(terms, key=lambda x: (_rel_ast_size(x), x.pretty())):
            add("REFL", E("SUBSET", (t, t)))
            if has_top:
                add("ANY_LE_TOP", E("SUBSET", (t, r_top)))
            if has_empty:
                add("EMPTY_LE_ANY", E("SUBSET", (r_empty, t)))
            if t.op == "CONV" and t.args[0] == r_empty:
                add("CONV_EMPTY", E("SUBSET", (t, r_empty)))
            if t.op == "COMP" and t.args[0] == r_empty:
                add("COMP_EMPTY_L", E("SUBSET", (t, r_empty)))
            if t.op == "COMP" and t.args[1] == r_empty:
                add("COMP_EMPTY_R", E("SUBSET", (t, r_empty)))
            if t.op == "COMP" and t.args[1] == r_id:
                add("COMP_ID_R_ELIM", E("SUBSET", (t, t.args[0])))
            if t.op == "COMP" and t.args[0] == r_id:
                add("COMP_ID_L_ELIM", E("SUBSET", (t, t.args[1])))
            if t.op == "COMP" and t.args[0].op == "COMP":
                add("COMP_ASSOC_L2R", E("SUBSET", (t, E("COMP", (t.args[0].args[0], E("COMP", (t.args[0].args[1], t.args[1])))))))
            if t.op == "COMP" and t.args[1].op == "COMP":
                add("COMP_ASSOC_R2L", E("SUBSET", (t, E("COMP", (E("COMP", (t.args[0], t.args[1].args[0])), t.args[1].args[1])))))
            if t.op == "INTER":
                add("INTER_LE_L", E("SUBSET", (t, t.args[0])))
                add("INTER_LE_R", E("SUBSET", (t, t.args[1])))

        # Goal-directed bounded RHS size cap (Cycle 75: fixes Astra's loop74 length-3/4 proof cutoff!)
        max_rhs_size = min(12, max(6, _rel_ast_size(goal.args[1]) + 2))
        for _round in range(4):
            close_trans()
            snap = list(steps)
            for t in sorted(terms, key=lambda x: (_rel_ast_size(x), x.pretty())):
                if t.op == "CONV":
                    a = t.args[0]
                    for i, s in enumerate(snap):
                        if s.conclusion.args[0] == a:
                            c = E("SUBSET", (t, E("CONV", (s.conclusion.args[1],))))
                            if c not in known and len(steps) < max_steps:
                                add("CONV_MONO", c, (i,))
                                if s.conclusion.args[1] == r_empty:
                                    add("CONV_EMPTY", E("SUBSET", (c.args[1], r_empty)))
                if t.op == "COMP":
                    a, b = t.args
                    if has_top and a.op == "REL" and b.op == "REL" and a == b:
                        ri = add("COMP_ID_R_INTRO", E("SUBSET", (a, E("COMP", (a, r_id)))))
                        ra = add("REFL", E("SUBSET", (a, a)))
                        add("COMP_MONO", E("SUBSET", (t, E("COMP", (E("COMP", (a, r_id)), a)))), (ri, ra))
                        add("COMP_ASSOC_L2R", E("SUBSET", (E("COMP", (E("COMP", (a, r_id)), a)), E("COMP", (a, E("COMP", (r_id, a)))))))
                        s3 = add("COMP_MONO", E("SUBSET", (E("COMP", (r_id, a)), E("COMP", (r_top, a)))), (id_top, ra))
                        add("COMP_MONO", E("SUBSET", (E("COMP", (a, E("COMP", (r_id, a)))), E("COMP", (a, E("COMP", (r_top, a)))))), (ra, s3))
                    for i, s1 in enumerate(snap):
                        if s1.conclusion.args[0] != a:
                            continue
                        for j, s2 in enumerate(snap):
                            if s2.conclusion.args[0] != b:
                                continue
                            rhs = E("COMP", (s1.conclusion.args[1], s2.conclusion.args[1]))
                            if _rel_ast_size(rhs) > max_rhs_size:
                                continue
                            c = E("SUBSET", (t, rhs))
                            if c not in known and len(steps) < max_steps:
                                add("COMP_MONO", c, (i, j))
                                if rhs.args[0] == r_empty:
                                    add("COMP_EMPTY_L", E("SUBSET", (rhs, r_empty)))
                                if rhs.args[1] == r_empty:
                                    add("COMP_EMPTY_R", E("SUBSET", (rhs, r_empty)))
                                if rhs.args[1] == r_id:
                                    add("COMP_ID_R_ELIM", E("SUBSET", (rhs, rhs.args[0])))
                                if rhs.args[0] == r_id:
                                    add("COMP_ID_L_ELIM", E("SUBSET", (rhs, rhs.args[1])))
        close_trans()
    except _FoundGoal as fg:
        used: set[int] = set()
        def _mark(k: int) -> None:
            if k in used:
                return
            used.add(k)
            for ref in steps[k].refs:
                _mark(ref)
        _mark(fg.idx)
        remap = {old: new for new, old in enumerate(sorted(used))}
        return [ProofStep(steps[old].rule, steps[old].conclusion, tuple(remap[r] for r in steps[old].refs)) for old in sorted(used)]
    return None


def compose_implication_proof(
    premise: E,
    mid: E,
    goal: E,
    steps_a_b: list[ProofStep],
    steps_b_c: list[ProofStep],
) -> list[ProofStep] | None:
    """Genuine recursive proof composition (NOT a transitive lookup table!).

    Splices verified `steps_b_c` (proving `mid -> goal`) onto verified `steps_a_b` (proving
    `premise -> mid`), replacing `PREMISE mid` refs with the proved index of `mid`, and
    independently checks the full composed proof via `verify_proof(premise, goal, composed)`.
    """
    if not steps_a_b or not steps_b_c:
        return None
    if steps_a_b[-1].conclusion != mid or steps_b_c[0].conclusion != mid or steps_b_c[0].rule != "PREMISE":
        return None
    if steps_b_c[-1].conclusion != goal:
        return None
    ok1, _ = verify_proof(premise, mid, steps_a_b)
    ok2, _ = verify_proof(mid, goal, steps_b_c)
    if not ok1 or not ok2:
        return None
    composed = list(steps_a_b)
    mid_idx = len(composed) - 1
    offset = len(composed) - 1
    for st in steps_b_c[1:]:
        new_refs = tuple(mid_idx if r == 0 else r + offset for r in st.refs)
        composed.append(ProofStep(st.rule, st.conclusion, new_refs))
    ok_all, _ = verify_proof(premise, goal, composed)
    return composed if ok_all else None


def _enumerate_candidate_goals(rel_name: str = "R", max_size: int = 5, *, include_rel_lhs: bool = False) -> list[E]:
    """Generic bounded candidate consequence generator over `{REL, ID, TOP, EMPTY, CONV, COMP}`.

    ZERO hardcoded target properties (`TRANS`, `RECT`, `SYM`, etc.)!
    """
    by_size: dict[int, list[E]] = {1: [E("REL", (rel_name,)), E("ID", ()), E("TOP", ()), E("EMPTY", ())]}
    seen = {e.pretty() for e in by_size[1]}
    all_terms = list(by_size[1])

    def _simp(e: E) -> E:
        if e.op == "CONV":
            a = e.args[0]
            if a.op in ("ID", "TOP", "EMPTY"):
                return a
            if a.op == "CONV":
                return a.args[0]
        if e.op == "COMP":
            a, b = e.args
            if a.op == "EMPTY" or b.op == "EMPTY":
                return E("EMPTY", ())
            if a.op == "ID":
                return b
            if b.op == "ID":
                return a
            if a.op == "TOP" and b.op == "TOP":
                return E("TOP", ())
        return e

    for sz in range(2, max_size + 1):
        bucket: list[E] = []
        for a in by_size.get(sz - 1, ()):
            c = _simp(E("CONV", (a,)))
            k = c.pretty()
            if k not in seen:
                seen.add(k)
                bucket.append(c)
        for s1 in range(1, sz - 1):
            s2 = sz - 1 - s1
            for a in by_size.get(s1, ()):
                for b in by_size.get(s2, ()):
                    c = _simp(E("COMP", (a, b)))
                    k = c.pretty()
                    if k not in seen:
                        seen.add(k)
                        bucket.append(c)
        by_size[sz] = bucket
        all_terms.extend(bucket)

    goals: list[E] = []
    seen_g: set[str] = set()
    rhs_pool = [E("REL", (rel_name,)), E("ID", ()), E("EMPTY", ())]
    for lhs in all_terms:
        for rhs in rhs_pool:
            if lhs == rhs or lhs.op == "EMPTY" or rhs.op == "TOP":
                continue
            if lhs.op == "TOP" and rhs.op == "EMPTY":
                continue
            g = canon_rel_expr(E("SUBSET", (lhs, rhs)))
            gk = g.pretty()
            if gk not in seen_g:
                seen_g.add(gk)
                goals.append(g)
    if include_rel_lhs:
        r_var = E("REL", (rel_name,))
        for rhs in all_terms:
            if rhs == r_var or rhs.op in ("TOP", "ID", "EMPTY"):
                continue
            g = canon_rel_expr(E("SUBSET", (r_var, rhs)))
            gk = g.pretty()
            if gk not in seen_g:
                seen_g.add(gk)
                goals.append(g)
    goals.sort(key=lambda e: (_rel_ast_size(e), e.pretty()))
    return goals


class ContextGuardEstimator:
    """Minimal bounded conventional context-conditioned marginal estimator (Cycle 72).

    Engineering baseline (NOT acquired intelligence): observes actual `guard_eval_ops`,
    `covered_eval_ops`, and actual `guard_rejected_groups` keyed strictly by observable
    `(scope, group_size)`. May ONLY toggle optional `use_guards` — NEVER authorizes exclusion!
    """

    MAX_CONTEXTS = 64

    def __init__(self, alpha: float = 0.12, eps: float = 0.05, seed: int = 7200) -> None:
        from random import Random
        self.alpha = alpha
        self.eps = eps
        self._rng = Random(seed)
        self.states: dict[tuple[str, int], dict[str, float]] = {}

    def choose_use_guard(self, ctx: tuple[str, int]) -> bool:
        st = self.states.get(ctx)
        if st is None:
            if len(self.states) >= self.MAX_CONTEXTS:
                return True
            self.states[ctx] = {"p": 0.5, "g": 15.0, "s": 25.0}
            return True
        if self._rng.random() < self.eps:
            return self._rng.random() < 0.5
        return (st["p"] * st["s"]) > st["g"]

    def observe(self, ctx: tuple[str, int], *, used_guard: bool, rejected: bool, guard_ops: int, covered_ops: int) -> None:
        st = self.states.get(ctx)
        if st is None:
            return
        a = self.alpha
        if used_guard:
            st["p"] = (1.0 - a) * st["p"] + a * (1.0 if rejected else 0.0)
            st["g"] = (1.0 - a) * st["g"] + a * float(guard_ops)
        else:
            st["s"] = (1.0 - a) * st["s"] + a * float(covered_ops)


def _obs_collection_key(
    graphs: list[tuple[set[Any], set[tuple[Any, Any]]]],
    rel_var: str,
) -> str:
    """Exact collision-proof SHA-256 identity over the complete ordered observation collection.

    Cycle 76 fix: eliminates Cycle 75's sampled `(first_8, last_4)` node/edge-count collision bug.
    """
    import hashlib
    h = hashlib.sha256()
    h.update(repr(rel_var).encode("utf-8"))
    h.update(b"\x00")
    h.update(str(len(graphs)).encode("utf-8"))
    for ns, es in graphs:
        h.update(b"\x01")
        h.update(",".join(sorted(repr(n) for n in ns)).encode("utf-8"))
        h.update(b"\x02")
        h.update(",".join(sorted(f"{repr(s)}>{repr(d)}" for s, d in es)).encode("utf-8"))
    return h.hexdigest()


def discover_semantic_prerequisites(
    learner: Any,
    *,
    scope: str = "",
    strategy: str = "requirement_conditioned",
    counterexample_graphs: list[tuple[set[Any], set[tuple[Any, Any]]]] | None = None,
    candidate_goals: list[E] | None = None,
    max_goals: int = 40,
    max_proof_attempts: int = 80,
    max_internal_prover_calls: int | None = None,
    max_direct_steps: int = 200,
    proof_strategy: str = "helper_first",
    min_group_size: int = 2,
    rng_seed: int = 7201,
    use_retained_composition: bool = True,
    use_bridge_filtering: bool = True,
    use_bitmask_signatures: bool = True,
    use_failed_proof_memory: bool = True,
    use_preflight: bool = True,
    lazy_signatures: bool = True,
    include_converse_orientations: bool = False,
    match_live_atoms_only: bool = False,
    include_rel_lhs: bool = False,
    promote_discovered_goals: bool = False,
    retain: bool = True,
    discovery_only_deps: bool = False,
    reflective_mode: str = "off",
) -> dict[str, Any]:
    """Autonomously discover, verify & retain shared semantic prerequisites (ZERO hardcoded `TRANS`!).

    Cycle 73-77 additions:
      - Strictly enforces `max_internal_prover_calls` across ALL nested probes and primitive calls.
      - Persists unresolved proof failures in `dep_ledger.failed_proofs` (scheduling info ONLY —
        never authorizes mathematical exclusion!) with selective reconsideration on increased
        budget or new helpers for the target goal.
      - Supports `include_converse_orientations` and `match_live_atoms_only` for demand-driven,
        representation-independent goal matching without exploding the goal grammar.
    """
    from random import Random

    empty_out = {
        "status": "unresolved", "strategy": strategy, "proof_strategy": proof_strategy, "goals_considered": 0,
        "proof_attempts": 0, "internal_prover_calls": 0, "helper_probes_failed": 0,
        "helper_probes_filtered": 0, "helper_exams": 0, "signature_evals": 0,
        "signature_cache_hits": 0, "skipped_known_failed": 0, "verification_calls": 0,
        "failed_attempts": 0, "budget_exhausted": False, "verified_certs": 0, "composed_reuses": 0,
        "primitive_proofs": 0, "groups_formed": [], "composition_links": [],
        "selected_goal": None, "preflight_skipped": False, "unresolved_pairs_preflight": 0,
    }
    if strategy == "none":
        return empty_out

    lib = learner.graph.lib
    ledger = learner.dep_ledger
    if ledger is None:
        return empty_out

    internal_cap = max_proof_attempts if max_internal_prover_calls is None else max_internal_prover_calls

    if reflective_mode not in ("off", "native", "learned"):
        raise ValueError("Unknown reflective_mode")
    # Different schedules can reach different states under the same budget.
    # Legacy failed-proof records cannot suppress these investigations.
    if reflective_mode != "off":
        use_failed_proof_memory = False
    observations = ledger.reflective_observations.get(scope, [])
    patterns = ()
    guidance_uses = 0
    reflective_induction = False

    toks = []
    canonical = {}
    for tid in sorted(lib.tokens):
        if learner.graph.domains.get(tid) != "relation":
            continue
        if ledger.scopes.get(tid, "") != scope or not lib.authorized(tid):
            continue
        tok = lib.tokens[tid]
        if len(tok.param_names) == 1:
            toks.append((tid, canon_rel_expr(tok.template, canonical), tok.param_names[0]))

    if len(toks) < min_group_size:
        return empty_out

    rel_var = toks[0][2]
    same_var_toks = [(tid, ct) for tid, ct, pv in toks if pv == rel_var]
    tok_exprs = {ct for _, ct in same_var_toks}

    if candidate_goals is not None:
        pool = [canon_rel_expr(g) for g in candidate_goals]
    elif match_live_atoms_only:
        pool_set: dict[str, E] = {}
        for _, ct in same_var_toks:
            pool_set[ct.pretty()] = ct
            if include_converse_orientations and ct.op == "SUBSET":
                conv_g = canon_rel_expr(E("SUBSET", (E("CONV", (ct.args[0],)), E("CONV", (ct.args[1],)))))
                pool_set[conv_g.pretty()] = conv_g
        pool = [pool_set[k] for k in sorted(pool_set)]
    else:
        pool = _enumerate_candidate_goals(rel_var, max_size=5, include_rel_lhs=include_rel_lhs)
        if include_converse_orientations:
            seen_p = {p.pretty() for p in pool}
            for _, ct in same_var_toks:
                if ct.op == "SUBSET":
                    conv_g = canon_rel_expr(E("SUBSET", (E("CONV", (ct.args[0],)), E("CONV", (ct.args[1],)))))
                    ck = conv_g.pretty()
                    if ck not in seen_p:
                        seen_p.add(ck)
                        pool.append(conv_g)

    # Avoid upfront O(N_competitors * N_graphs) signature precomputation in `direct_first`/`direct_only`!
    skip_upfront_vecs = proof_strategy in ("direct_first", "direct_only") and candidate_goals is not None
    # Cycle 78 Gate 1: build certificate, helper & failure metadata BEFORE any graph evaluation!
    retained_by_prem: dict[E, list[tuple[E, list[ProofStep], str]]] = defaultdict(list)
    if use_retained_composition and getattr(ledger, "proof_certs", None):
        for c in ledger.proof_certs:
            if c.get("status", "verified") != "verified" or c.get("scope", "") != scope:
                continue
            pid = c.get("premise_id")
            if pid not in lib.tokens or not lib.authorized(pid):
                continue
            try:
                p_expr = canon_rel_expr(decode(c["canon_premise"])) if "canon_premise" in c else canon_rel_expr(lib.tokens[pid].template)
                g_expr = canon_rel_expr(decode(c["goal"]))
                stps = [ProofStep(s["rule"], decode(s["conclusion"]), tuple(s["refs"])) for s in c["steps"]]
                retained_by_prem[p_expr].append((g_expr, stps, pid))
            except Exception:
                continue

    helpers_by_goal: dict[E, list[tuple[E, list[ProofStep], str]]] = defaultdict(list)
    if use_retained_composition and proof_strategy != "direct_only":
        for m_expr, m_list in retained_by_prem.items():
            for g_ret, stps, h_pid in m_list:
                helpers_by_goal[g_ret].append((m_expr, stps, h_pid))

    helper_sigs: dict[E, str] = {}
    def _hsig(g: E) -> str:
        s = helper_sigs.get(g)
        if s is None:
            s = _goal_helper_sig(helpers_by_goal.get(g, ())) if (use_retained_composition and proof_strategy != "direct_only") else ""
            helper_sigs[g] = s
        return s

    eff_strategy = "direct_only" if (proof_strategy == "direct_only" or not use_retained_composition) else proof_strategy

    # Derived only for this synchronous discovery. The ledger remains authoritative.
    failures = None
    already_proved: set[tuple[str, str]] = {
        (c["premise_id"], canon_rel_expr(decode(c["goal"])).pretty())
        for c in getattr(ledger, "proof_certs", ())
        if c.get("status", "verified") == "verified" and c.get("scope", "") == scope
    }

    # Compute exact collision-proof observation key once if needed (Cycle 76 fix!)
    obs_key: str | None = (
        _obs_collection_key(counterexample_graphs, rel_var)
        if (counterexample_graphs and use_bitmask_signatures)
        else None
    )
    warm_preflight_bits = (
        getattr(learner, "_rel_sig_cache", {}).get(obs_key, {})
        if (obs_key is not None and not skip_upfront_vecs)
        else {}
    )

    skipped_known_failed = 0
    preflight_skipped = False
    unresolved_pairs_preflight = 0
    unresolved_by_goal: dict[E, list[tuple[str, E]]] | None = None
    active_pool = pool
    if use_preflight:
        pool_keys = {g.pretty() for g in pool}
        if use_failed_proof_memory and type(ledger) is DependencyLedger and ledger.failed_proofs:
            failures = ledger._failure_index(scope, pool_keys)
        unresolved_by_goal = {}
        preflight_groups: list[dict[str, Any]] = []
        for g in pool:
            gk = g.pretty()
            g_warm = warm_preflight_bits.get(g) if warm_preflight_bits else None
            cur_hcnt = len(helpers_by_goal.get(g, ())) if use_retained_composition and proof_strategy != "direct_only" else 0
            cur_hs = _hsig(g)
            proved_for_g: list[str] = []
            unres_for_g: list[tuple[str, E]] = []
            for tid, ct in same_var_toks:
                if ct == g:
                    continue
                if (tid, gk) in already_proved:
                    proved_for_g.append(tid)
                    continue
                # O(1) warm counterexample skip: (ct_bits & ~g_bits) != 0 disproves ct => g soundly!
                if g_warm is not None:
                    ct_warm = warm_preflight_bits.get(ct)
                    if ct_warm is not None and (ct_warm & ~g_warm) != 0:
                        continue
                skip = False
                if use_failed_proof_memory and hasattr(ledger, "should_skip_failed_proof"):
                    if type(ledger) is DependencyLedger and (failures is not None or ledger.failed_proofs):
                        if failures is None:
                            failures = ledger._failure_index(scope, pool_keys)
                        skip = _failed_at_budget(
                            failures.get((ct.pretty(), gk), ()),
                            max_direct_steps, cur_hcnt,
                            proof_strategy=eff_strategy, cur_helper_sig=cur_hs,
                        )
                    else:
                        skip = ledger.should_skip_failed_proof(
                            ct.pretty(), gk, scope, max_direct_steps, cur_hcnt,
                            proof_strategy=eff_strategy, cur_helper_sig=cur_hs,
                        )
                if skip:
                    skipped_known_failed += 1
                    continue
                unres_for_g.append((tid, ct))
            if unres_for_g:
                unresolved_by_goal[g] = unres_for_g
                unresolved_pairs_preflight += len(unres_for_g)
            elif len(proved_for_g) >= min_group_size:
                preflight_groups.append({
                    "goal": gk,
                    "members": sorted(proved_for_g),
                    "est_rejects": 0,
                    "score": len(proved_for_g),
                })
        if not unresolved_by_goal:
            preflight_groups.sort(key=lambda x: (-x["score"], len(x["goal"]), x["goal"]))
            return {
                **empty_out,
                "goals_considered": len(pool),
                "skipped_known_failed": skipped_known_failed,
                "groups_formed": preflight_groups,
                "selected_goal": preflight_groups[0]["goal"] if preflight_groups else None,
                "preflight_skipped": True,
                "unresolved_pairs_preflight": 0,
            }
        if lazy_signatures:
            active_pool = [g for g in pool if g in unresolved_by_goal]

    signatures: dict[E, int] = {}
    tok_bits: dict[str, int] = {}
    universe = (1 << len(counterexample_graphs)) - 1 if counterexample_graphs else 0
    if counterexample_graphs and not skip_upfront_vecs:
        warm = getattr(learner, "_rel_sig_cache", {}).get(obs_key, {}) if obs_key is not None else {}
        if use_preflight and lazy_signatures and unresolved_by_goal is not None:
            sig_exprs: list[E] = list(active_pool)
            needed_toks = {ct for g in active_pool for _, ct in unresolved_by_goal[g]}
            sig_exprs.extend(needed_toks)
            # Also include already-proved members of active_pool only if needed for group size check
            for g in active_pool:
                gk = g.pretty()
                for tid, ct in same_var_toks:
                    if (tid, gk) in already_proved:
                        sig_exprs.append(ct)
            signatures = _graph_signatures(sig_exprs, counterexample_graphs, rel_var, warm)
            tok_bits = {tid: signatures[ct] for tid, ct in same_var_toks if ct in signatures}
        else:
            signatures = _graph_signatures([ct for _, ct in same_var_toks] + active_pool,
                                           counterexample_graphs, rel_var, warm)
            tok_bits = {tid: signatures[ct] for tid, ct in same_var_toks}
        if use_bitmask_signatures and obs_key is not None and signatures:
            all_sc = getattr(learner, "_rel_sig_cache", None)
            if all_sc is None:
                all_sc = {}
                learner._rel_sig_cache = all_sc
            all_sc.setdefault(obs_key, {}).update(signatures)

    filtered: list[tuple[E, int, int]] = []
    for g in active_pool:
        est_cov = len(same_var_toks)
        est_rej = 0
        if counterexample_graphs and not skip_upfront_vecs:
            gv = signatures[g]
            if gv == universe or not gv:
                continue
            missing = universe ^ gv
            est_cov = sum(not (tok_bits[tid] & missing) for tid, _ in same_var_toks if tid in tok_bits)
            if est_cov < min_group_size:
                continue
            est_rej = missing.bit_count()
        elif g in tok_exprs and candidate_goals is None:
            # Allow existing token expressions as shared goals for OTHER tokens (Cycle 74 fix!)
            # only skipping exact self-implication inside the proof loop below.
            pass
        filtered.append((g, est_cov, est_rej))

    if strategy == "exhaustive":
        ranked = filtered
    elif strategy == "random":
        rng = Random(rng_seed)
        ranked = list(filtered)
        rng.shuffle(ranked)
    elif strategy == "structural_similarity":
        def _sim_score(g: E) -> int:
            gops = {n for n in g.pretty().split("(")}
            return sum(1 for _, ct in same_var_toks if any(op in ct.pretty() for op in gops))
        ranked = sorted(filtered, key=lambda x: (-_sim_score(x[0]), _rel_ast_size(x[0]), x[0].pretty()))
    elif strategy == "economic":
        ranked = sorted(filtered, key=lambda x: (-(x[1] * max(x[2], 1)) / max(_rel_ast_size(x[0]), 1), _rel_ast_size(x[0]), x[0].pretty()))
    else:  # requirement_conditioned (default)
        ranked = sorted(filtered, key=lambda x: (-(x[1] * max(x[2], 1)), _rel_ast_size(x[0]), x[0].pretty()))

    ranked = ranked[:max_goals]

    proof_attempts = 0
    internal_prover_calls = 0
    helper_probes_failed = 0
    helper_probes_filtered = 0
    helper_exams = 0
    signature_evals = 0
    signature_cache_hits = 0
    verification_calls = 0
    failed_attempts = 0
    budget_exhausted = False
    verified_certs = 0
    composed_reuses = 0
    primitive_proofs = 0
    groups_formed: list[dict[str, Any]] = []
    composition_links: list[dict[str, str]] = []

    # Derived packed integer bitmask signature cache (non-authoritative; exact SHA-256 obs key!)
    derived_bits_cache: dict[E, int] = {}
    if obs_key is not None:
        all_sig_caches = getattr(learner, "_rel_sig_cache", None)
        if all_sig_caches is None:
            all_sig_caches = {}
            learner._rel_sig_cache = all_sig_caches
        derived_bits_cache = all_sig_caches.setdefault(obs_key, {})

    def _bits_of(e: E) -> int:
        nonlocal signature_evals, signature_cache_hits
        if use_bitmask_signatures and obs_key is not None:
            hit = derived_bits_cache.get(e)
            if hit is not None:
                signature_cache_hits += 1
                return hit
        signature_evals += 1
        b = 0
        for i, (ns, es) in enumerate(counterexample_graphs or ()):
            if eval_rel_expr(e, {rel_var: es}, ns):
                b |= (1 << i)
        if use_bitmask_signatures and obs_key is not None:
            derived_bits_cache[e] = b
        return b

    if use_bitmask_signatures and obs_key is not None:
        for tid, ct in same_var_toks:
            if tid in tok_bits:
                derived_bits_cache.setdefault(ct, tok_bits[tid])

    def _helper_conjunct_overlap(ct: E, mid_expr: E) -> tuple[int, int]:
        if ct == mid_expr:
            return (1, 10**6)
        if ct.op == "SUBSET" and mid_expr.op == "SUBSET" and ct.args[0] == mid_expr.args[0]:
            c_set = {c.pretty() for c in _extract_conjuncts(ct.args[1])}
            m_set = {c.pretty() for c in _extract_conjuncts(mid_expr.args[1])}
            if m_set and m_set.issubset(c_set):
                return (1, len(m_set))
            return (0, len(c_set & m_set))
        return (0, 0)

    def _try_direct(premise, goal):
        nonlocal internal_prover_calls, patterns, guidance_uses, reflective_induction, observations
        if reflective_mode == "off":
            internal_prover_calls += 1
            return derive_implication_proof(premise, goal, max_steps=max_direct_steps)

        # Induce only after observed repeated work. A single request performs
        # at most one induction. All labels describe bounded proof outcomes.
        if reflective_mode == "learned" and not reflective_induction:
            positives = {ep for ep, _, _, ok in observations if ok}
            failures = sum(not ok for _, _, _, ok in observations)
            if len(positives) >= 2 and failures >= 8:
                reflective_induction = True
                patterns = induce_verification_patterns(observations, max_depth=3, max_patterns=8)
        result = discover_strategy_guided(
            premise, goal, max_steps=max_direct_steps, reserved_native=2,
            max_states=min(12, internal_cap - internal_prover_calls),
            verification_patterns=patterns,
            guidance_mode="interleaved" if patterns else "native",
            collect_observations=retain and reflective_mode == "learned",
            episode_id=premise.pretty() + " => " + goal.pretty(),
        )
        internal_prover_calls += result["proof_attempts"]
        guidance_uses += bool(patterns)
        if result["observations"]:
            observations.extend(result["observations"])
            # A long run of failures should not erase every verified example.
            # Preserve the latest outcome for each observed episode/state.
            latest = {(ep, p, g): ok for ep, p, g, ok in observations}
            samples = [(*key, ok) for key, ok in latest.items()]
            observations = ([item for item in samples if item[3]][-16:]
                            + [item for item in samples if not item[3]][-48:])
            ledger.reflective_observations[scope] = observations
        return result["steps"]

    def _try_helpers(ct: E, g: E) -> tuple[list[ProofStep] | None, bool, str | None]:
        nonlocal internal_prover_calls, helper_probes_failed, helper_probes_filtered, helper_exams, verification_calls, budget_exhausted
        if not (use_retained_composition and g in helpers_by_goal):
            return None, False, None
        raw_helpers = list(helpers_by_goal[g])
        # 1. Exact premise match requires ZERO prover calls!
        for mid_expr, steps_mid_g, h_pid in raw_helpers:
            helper_exams += 1
            if ct == mid_expr:
                return steps_mid_g, True, h_pid
        # 2. Packed bitmask counterexample filter: (ct_bits & ~mid_bits) != 0 disproves ct => mid!
        ct_bits = _bits_of(ct) if (use_bridge_filtering and counterexample_graphs) else None
        compatible_helpers = []
        for mid_expr, steps_mid_g, h_pid in raw_helpers:
            helper_exams += 1
            if use_bridge_filtering and ct_bits is not None:
                mid_bits = _bits_of(mid_expr)
                if (ct_bits & ~mid_bits) != 0:
                    helper_probes_filtered += 1
                    continue
            compatible_helpers.append((mid_expr, steps_mid_g, h_pid))
        if use_bridge_filtering:
            compatible_helpers.sort(key=lambda item: _helper_conjunct_overlap(ct, item[0]), reverse=True)
        for mid_expr, steps_mid_g, h_pid in compatible_helpers:
            if internal_prover_calls >= internal_cap:
                budget_exhausted = True
                break
            internal_prover_calls += 1
            pf_pre = derive_implication_proof(ct, mid_expr, max_steps=max_direct_steps)
            if pf_pre is not None:
                verification_calls += 1
                comp_pf = compose_implication_proof(ct, mid_expr, g, pf_pre, steps_mid_g)
                if comp_pf is not None:
                    return comp_pf, True, h_pid
            helper_probes_failed += 1
        return None, False, None

    for g, est_cov, est_rej in ranked:
        if proof_attempts >= max_proof_attempts or internal_prover_calls >= internal_cap:
            if internal_prover_calls >= internal_cap:
                budget_exhausted = True
            break
        gk = g.pretty()
        if counterexample_graphs and not skip_upfront_vecs:
            missing = universe ^ signatures[g]
            eligible = [(tid, ct) for tid, ct in same_var_toks if tid in tok_bits and not (tok_bits[tid] & missing)]
        else:
            eligible = list(same_var_toks)
        if len(eligible) < min_group_size:
            continue

        proved_members: list[str] = []
        for tid, ct in eligible:
            if ct == g:
                # Never record trivial self-implication `A => A` as a redundant organizing cert!
                continue
            if proof_attempts >= max_proof_attempts or internal_prover_calls >= internal_cap:
                if internal_prover_calls >= internal_cap:
                    budget_exhausted = True
                break
            if (tid, gk) in already_proved:
                proved_members.append(tid)
                continue
            cur_helper_cnt = len(helpers_by_goal.get(g, ())) if use_retained_composition and proof_strategy != "direct_only" else 0
            cur_hs = _hsig(g)
            skip = False
            if use_failed_proof_memory and hasattr(ledger, "should_skip_failed_proof"):
                if use_preflight and unresolved_by_goal is not None:
                    # Preflight already checked initial failure state; recheck only if helper_sig changed mid-loop
                    if (tid, ct) not in unresolved_by_goal.get(g, ()):
                        skip = True
                elif type(ledger) is DependencyLedger and (failures is not None or ledger.failed_proofs):
                    if failures is None:
                        failures = ledger._failure_index(scope, {goal.pretty() for goal, _, _ in ranked})
                    skip = _failed_at_budget(
                        failures.get((ct.pretty(), gk), ()),
                        max_direct_steps, cur_helper_cnt,
                        proof_strategy=eff_strategy, cur_helper_sig=cur_hs,
                    )
                else:
                    skip = ledger.should_skip_failed_proof(
                        ct.pretty(), gk, scope, max_direct_steps, cur_helper_cnt,
                        proof_strategy=eff_strategy, cur_helper_sig=cur_hs,
                    )
                if skip:
                    if not (use_preflight and unresolved_by_goal is not None):
                        skipped_known_failed += 1
                    continue
            proof_attempts += 1
            pf: list[ProofStep] | None = None
            used_comp = False
            helper_pid: str | None = None

            if proof_strategy == "direct_only":
                if internal_prover_calls >= internal_cap:
                    budget_exhausted = True
                    break
                pf = _try_direct(ct, g)
            elif proof_strategy == "direct_first":
                # Free exact match check first, then cheap direct proof, then helper fallback!
                if use_retained_composition and g in helpers_by_goal:
                    for mid_expr, steps_mid_g, h_pid in helpers_by_goal[g]:
                        if ct == mid_expr:
                            pf, used_comp, helper_pid = steps_mid_g, True, h_pid
                            break
                if pf is None:
                    if internal_prover_calls >= internal_cap:
                        budget_exhausted = True
                        break
                    pf = _try_direct(ct, g)
                if pf is None and internal_prover_calls < internal_cap:
                    pf, used_comp, helper_pid = _try_helpers(ct, g)
            else:  # "helper_first" (default for Cycle 72-73 compatibility)
                pf, used_comp, helper_pid = _try_helpers(ct, g)
                if pf is None and internal_prover_calls < internal_cap:
                    pf = _try_direct(ct, g)
                elif pf is None and internal_prover_calls >= internal_cap:
                    budget_exhausted = True
                    break

            if pf is not None:
                verification_calls += 1
                v_ok, _ = verify_proof(ct, g, pf)
            else:
                v_ok = False
            if pf is not None and v_ok:
                if retain:
                    ok_rec = ledger.record_proof_cert(tid, g, pf, verify_proof, scope=scope)
                    if ok_rec:
                        verified_certs += 1
                        already_proved.add((tid, gk))
                        retained_by_prem[ct].append((g, pf, tid))
                        helpers_by_goal[g].append((ct, pf, tid))
                        helper_sigs.pop(g, None)
                        if used_comp and helper_pid and discovery_only_deps:
                            ledger.record_discovery(helper_pid, tid)
                else:
                    verified_certs += 1
                if used_comp:
                    composed_reuses += 1
                    if helper_pid:
                        composition_links.append({"helper": helper_pid, "member": tid, "goal": gk})
                else:
                    primitive_proofs += 1
                proved_members.append(tid)
            else:
                failed_attempts += 1
                if retain and use_failed_proof_memory and not budget_exhausted and hasattr(ledger, "record_failed_proof"):
                    ledger.record_failed_proof(
                        ct.pretty(), gk, scope, max_direct_steps, cur_helper_cnt,
                        proof_strategy=eff_strategy, helper_sig=cur_hs,
                    )
                    if failures is not None:
                        failures[ct.pretty(), gk] = [ledger.failed_proofs[-1]]

        if len(proved_members) >= min_group_size:
            if retain and promote_discovered_goals and g not in tok_exprs:
                from concept.tokens.recursive_library import digest
                ptid = "tok:org:" + digest((gk, rel_var, scope) if scope else (gk, rel_var))
                if ptid not in lib.tokens:
                    _register_relation(learner, ptid, g, (rel_var,), "autonomous_org_discovery", 1, scope, ())
                    tok_exprs.add(g)
            groups_formed.append({
                "goal": gk,
                "members": sorted(proved_members),
                "est_rejects": est_rej,
                "score": len(proved_members) * max(est_rej, 1),
            })

    groups_formed.extend(preflight_groups) if (use_preflight and unresolved_by_goal is not None) else None
    groups_formed.sort(key=lambda x: (-x["score"], len(x["goal"]), x["goal"]))
    epistemic_status = (
        "verified" if verified_certs > 0
        else ("budget_exhausted" if budget_exhausted else "unresolved")
    )
    return {
        "status": epistemic_status,
        "strategy": strategy,
        "proof_strategy": proof_strategy,
        "goals_considered": len(ranked),
        "proof_attempts": proof_attempts,
        "internal_prover_calls": internal_prover_calls,
        "helper_probes_failed": helper_probes_failed,
        "helper_probes_filtered": helper_probes_filtered,
        "helper_exams": helper_exams,
        "signature_evals": signature_evals,
        "signature_cache_hits": signature_cache_hits,
        "skipped_known_failed": skipped_known_failed,
        "verification_calls": verification_calls,
        "failed_attempts": failed_attempts,
        "budget_exhausted": budget_exhausted,
        "verified_certs": verified_certs,
        "composed_reuses": composed_reuses,
        "primitive_proofs": primitive_proofs,
        "groups_formed": groups_formed,
        "composition_links": composition_links,
        **({"reflective_patterns": len(patterns), "reflective_guidance_uses": guidance_uses,
            "reflective_induction": reflective_induction} if reflective_mode != "off" else {}),
        "selected_goal": groups_formed[0]["goal"] if groups_formed else None,
        "preflight_skipped": preflight_skipped,
        "unresolved_pairs_preflight": unresolved_pairs_preflight,
    }


def _graph_signatures(expressions, graphs, role, warm):
    """Pack predicate columns, sharing pure intermediate relations only within one graph."""
    result = dict.fromkeys(expressions, 0)
    pending = []
    for expr in result:
        if expr in warm:
            result[expr] = warm[expr] & ((1 << len(graphs)) - 1)
        else:
            pending.append(expr)
    if not pending:
        return result
    masks = [0] * len(pending)
    for i, (nodes, edges) in enumerate(graphs):
        memo = {}
        env = {role: edges}
        bit = 1 << i
        for j, expr in enumerate(pending):
            if _eval_rel(expr, env, nodes, memo, None):
                masks[j] |= bit
    result.update(zip(pending, masks))
    return result


def eval_rel_expr(expr: E, env: dict[str, set[tuple[str, str]]], nodes: set[str],
                  shared: bool = True, stats=None) -> set[tuple[str, str]] | bool:
    """Pure algebra only. A memo belongs to exactly one synchronous invocation.

    Bindings and the domain must stay fixed during the call. No cached value
    crosses a graph, scope, trust boundary or token authorization check.
    """
    return _eval_rel(expr, env, nodes, {} if shared else None, stats)


def _eval_rel(expr, env, nodes, memo, stats):
    if memo is not None and expr in memo:
        if stats is not None:
            stats["hits"] += 1
        return memo[expr]
    if stats is not None:
        stats[expr.op] += 1
    result = _rel_operation(expr, env, nodes, memo, stats)
    if memo is not None and expr.op != "SUBSET":
        memo[expr] = result
    return result


def _rel_operation(expr, env, nodes, memo, stats):
    op = expr.op
    if op == "REL":
        return set(env[expr.args[0]])
    if op == "ID":
        return {(n, n) for n in nodes}
    if op == "TOP":
        return {(a, b) for a in nodes for b in nodes}
    if op == "EMPTY":
        return set()
    if op == "CONV":
        r = _eval_rel(expr.args[0], env, nodes, memo, stats)
        return {(b, a) for a, b in r}
    if op == "COMP":
        l = _eval_rel(expr.args[0], env, nodes, memo, stats)
        r = _eval_rel(expr.args[1], env, nodes, memo, stats)
        by_first: dict[str, list[str]] = {}
        for x, y in r:
            by_first.setdefault(x, []).append(y)
        out: set[tuple[str, str]] = set()
        for a, b in l:
            for c in by_first.get(b, ()):
                out.add((a, c))
        return out
    if op == "INTER":
        l = _eval_rel(expr.args[0], env, nodes, memo, stats)
        r = _eval_rel(expr.args[1], env, nodes, memo, stats)
        return l & r
    if op == "SUBSET":
        l = _eval_rel(expr.args[0], env, nodes, memo, stats)
        r = _eval_rel(expr.args[1], env, nodes, memo, stats)
        return l.issubset(r)
    raise ValueError(f"unknown_rel_op:{op}")


def subst_rel(expr: E, target_name: str, replacement: E) -> E:
    """Substitute all occurrences of `REL(target_name)` inside `expr`."""
    if expr.op == "REL" and expr.args[0] == target_name:
        return replacement
    return E(expr.op, tuple(subst_rel(a, target_name, replacement) if isinstance(a, E) else a for a in expr.args))


def canon_rel_expr(expr: E, _memo: dict[E, E] | None = None) -> E:
    """Sound memoized canonical normalizer over Tarski relation-algebra identities (preserves noncommutativity!).

    Applies only universally valid laws:
      - Associativity of `COMP` (right-associated flat chain)
      - `ID` left/right identity elimination
      - `EMPTY` left/right annihilation & `CONV(EMPTY) = EMPTY`
      - Double `CONV` elimination & `CONV(ID)=ID`, `CONV(TOP)=TOP`
      - `CONV(COMP(A, B)) = COMP(CONV(B), CONV(A))`
      - `COMP(TOP, TOP) = TOP`
      - Commutativity & idempotence of `INTER`
    """
    memo = {} if _memo is None else _memo
    cached = memo.get(expr)
    if cached is not None:
        return cached
    op = expr.op
    if op in ("REL", "ID", "TOP", "EMPTY"):
        memo[expr] = expr
        return expr
    if op == "SUBSET":
        res = E("SUBSET", (canon_rel_expr(expr.args[0], memo), canon_rel_expr(expr.args[1], memo)))
    elif op == "CONV":
        a = canon_rel_expr(expr.args[0], memo)
        if a.op in ("ID", "TOP", "EMPTY"):
            res = a
        elif a.op == "CONV":
            res = a.args[0]
        elif a.op == "COMP":
            # Reverses order: (A o B)^-1 = B^-1 o A^-1
            res = canon_rel_expr(E("COMP", (E("CONV", (a.args[1],)), E("CONV", (a.args[0],)))), memo)
        else:
            res = E("CONV", (a,))
    elif op == "COMP":
        # Flatten associative chain preserving strict left-to-right order (already normalized!)
        def _flat(n: E) -> list[E]:
            cn = canon_rel_expr(n, memo)
            if cn.op == "COMP":
                return _flat(cn.args[0]) + _flat(cn.args[1])
            return [cn]
        parts: list[E] = []
        for p in _flat(expr.args[0]) + _flat(expr.args[1]):
            if p.op == "EMPTY":
                memo[expr] = E("EMPTY", ())
                return memo[expr]
            if p.op == "ID":
                continue
            if parts and parts[-1].op == "TOP" and p.op == "TOP":
                continue
            parts.append(p)
        if not parts:
            res = E("ID", ())
        else:
            acc = parts[-1]
            for p in reversed(parts[:-1]):
                acc = E("COMP", (p, acc))
            res = acc
    elif op == "INTER":
        def _flat_i(n: E) -> list[E]:
            cn = canon_rel_expr(n, memo)
            if cn.op == "INTER":
                return _flat_i(cn.args[0]) + _flat_i(cn.args[1])
            return [cn]
        uniq = {p.pretty(): p for p in _flat_i(expr.args[0]) + _flat_i(expr.args[1])}
        if any(p.op == "EMPTY" for p in uniq.values()):
            memo[expr] = E("EMPTY", ())
            return memo[expr]
        items = [p for p in uniq.values() if p.op != "TOP"]
        if not items:
            res = E("TOP", ())
        else:
            items.sort(key=lambda e: e.pretty())
            acc = items[-1]
            for p in reversed(items[:-1]):
                acc = E("INTER", (p, acc))
            res = acc
    else:
        res = expr
    memo[expr] = res
    return res


def active_disambiguate(
    hypotheses: list[Any],
    candidate_inputs: list[Any],
    eval_fn: Any,
    oracle_fn: Any,
    *,
    strategy: str = "max_discrimination",
    max_queries: int = 8,
    obs_cost_fn: Any = None,
) -> dict[str, Any]:
    """Domain-general active disambiguation loop shared across Boolean, Arithmetic, and Relational domains."""
    if not hypotheses:
        return {"status": "no_compatible_hypothesis", "queries": 0, "remaining": 0, "chosen_inputs": [], "obs_cost": 0}

    live = list(hypotheses)
    remaining_inputs = list(candidate_inputs)
    chosen: list[Any] = []
    total_obs_cost = 0
    from random import Random
    rng = Random(6801)

    while len(live) > 1 and remaining_inputs and len(chosen) < max_queries:
        if strategy == "fixed_order":
            pick = remaining_inputs[0]
        elif strategy == "random":
            pick = remaining_inputs[rng.randrange(len(remaining_inputs))]
        elif strategy == "first_disagreement":
            pick = None
            for inp in remaining_inputs:
                if len({eval_fn(h, inp) for h in live}) > 1:
                    pick = inp
                    break
            if pick is None:
                return {"status": "indistinguishable", "queries": len(chosen), "remaining": len(live), "chosen_inputs": chosen, "obs_cost": total_obs_cost}
        else:
            best_score = None
            pick = None
            for inp in remaining_inputs:
                counts: dict[Any, int] = defaultdict(int)
                for h in live:
                    counts[eval_fn(h, inp)] += 1
                if len(counts) <= 1:
                    continue
                worst_bucket = max(counts.values())
                elim = len(live) - worst_bucket
                cost = obs_cost_fn(inp) if (obs_cost_fn and strategy == "cost_aware") else 1
                score = (elim / cost, -cost)
                if best_score is None or score > best_score:
                    best_score = score
                    pick = inp
            if pick is None:
                return {"status": "indistinguishable", "queries": len(chosen), "remaining": len(live), "chosen_inputs": chosen, "obs_cost": total_obs_cost}

        remaining_inputs.remove(pick)
        chosen.append(pick)
        total_obs_cost += obs_cost_fn(pick) if obs_cost_fn else 1
        label = oracle_fn(pick)
        live = [h for h in live if eval_fn(h, pick) == label]

    if not live:
        return {"status": "contradictory_evidence", "queries": len(chosen), "remaining": 0, "chosen_inputs": chosen, "obs_cost": total_obs_cost}
    if len(live) == 1:
        return {"status": "uniquely_identified", "hypothesis": live[0], "queries": len(chosen), "remaining": 1, "chosen_inputs": chosen, "obs_cost": total_obs_cost}
    return {"status": "multiple_compatible_hypotheses", "remaining_hypotheses": live, "queries": len(chosen), "remaining": len(live), "chosen_inputs": chosen, "obs_cost": total_obs_cost}



def _checked_steps(learner, tid, scope):
    """Prove exact unary substitutions for this read only. Edges alone prove nothing."""
    graph = learner.graph
    lib = graph.lib
    ledger = learner.dep_ledger

    def eligible(key):
        return (
            ledger is not None and lib.ledger is ledger
            and graph.domains.get(key) == "relation"
            and lib.authorized(key)
            and ledger.scopes.get(key, "") == scope
            and len(lib.tokens[key].param_names) == 1
            and lib.tokens[key].validation_count > 0
        )

    if not eligible(tid):
        raise ValueError(f"untrusted_relation:{tid}")
    current = lib.tokens[tid]
    seen = set()
    steps = []
    while len(current.dependencies) == 2:
        seen.add(current.immutable_id)
        parent_id, constructor_id = current.dependencies
        if parent_id in seen or not eligible(parent_id) or not eligible(constructor_id):
            break
        parent, constructor = lib.tokens[parent_id], lib.tokens[constructor_id]
        if (parent.template.op != "SUBSET" or constructor.template.op == "SUBSET"
                or constructor.param_names != current.param_names):
            break
        expanded = subst_rel(parent.template, parent.param_names[0], constructor.template)
        if expanded != current.template:
            break
        steps.append(constructor)
        current = parent
    return (*steps, current)


def eval_rel_token(learner, tid, edges, nodes, *, scope="", shared=True, stats=None):
    """Trusted unary evaluation. Use eval_rel_expr for hypothetical raw expressions.

    The caller must serialize mutations with this read, as for learner snapshots.
    No authorization decision, compiled path or result survives the call.
    """
    value = edges
    for token in _checked_steps(learner, tid, scope):
        if stats is not None:
            stats["steps"] += 1
        value = eval_rel_expr(token.template, {token.param_names[0]: value}, nodes,
                              shared=shared, stats=stats)
    return value


def _generic_rel_terms(rel_name: str = "R", max_depth: int = 1, *, max_nodes: int = 5) -> list[E]:
    """Generate unique relational terms over `{REL, ID, CONV, COMP}` without task-specific templates."""
    def _nodes(expr: E) -> int:
        return 1 + sum(_nodes(a) for a in expr.args if isinstance(a, E))

    level0: list[E] = [E("REL", (rel_name,)), E("ID", ())]
    all_terms = list(level0)
    seen = {t.pretty() for t in all_terms}
    frontier = list(level0)
    for _ in range(max_depth):
        nxt: list[E] = []
        for t in frontier:
            if t.op not in ("CONV", "ID"):
                c = E("CONV", (t,))
                if _nodes(c) <= max_nodes and c.pretty() not in seen:
                    seen.add(c.pretty())
                    nxt.append(c)
        cur_pool = list(all_terms)
        for a in cur_pool:
            for b in frontier:
                if a.op == "ID" or b.op == "ID":
                    continue
                for comp in (E("COMP", (a, b)), E("COMP", (b, a))):
                    if _nodes(comp) <= max_nodes and comp.pretty() not in seen:
                        seen.add(comp.pretty())
                        nxt.append(comp)
        all_terms.extend(nxt)
        frontier = nxt
    return all_terms


@dataclass
class AcquiredRelProperty:
    """First-class persistent relational property represented as an executable `ExprNode`."""
    prop_id: str
    expr: E
    role_var: str = "R"
    status: str = "hypothesis"  # "hypothesis" | "refuted" | "unknown"
    support_graphs: int = 0
    counterexamples: int = 0
    seen_episodes: set[str] = field(default_factory=set)
    provenance: str = "autonomous_synthesis"

    def to_dict(self) -> dict[str, Any]:
        return {
            "prop_id": self.prop_id,
            "expr": encode(self.expr),
            "role_var": self.role_var,
            "status": self.status,
            "support_graphs": self.support_graphs,
            "counterexamples": self.counterexamples,
            "seen_episodes": sorted(self.seen_episodes),
            "provenance": self.provenance,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcquiredRelProperty":
        return cls(
            prop_id=data["prop_id"],
            expr=decode(data["expr"]),
            role_var=data.get("role_var", "R"),
            status=data.get("status", "hypothesis"),
            support_graphs=data.get("support_graphs", 0),
            counterexamples=data.get("counterexamples", 0),
            seen_episodes=set(data.get("seen_episodes", ())),
            provenance=data.get("provenance", "autonomous_synthesis"),
        )


class RelationalPropertyStore:
    """Persistent store for autonomously synthesized `ExprNode` relational properties."""

    def __init__(self) -> None:
        self.properties: dict[str, AcquiredRelProperty] = {}
        self.by_expr: dict[str, str] = {}

    def synthesize_and_add(
        self,
        pos_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        neg_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        *,
        rel_name: str = "R",
        max_depth: int = 1,
        episode_id: str | None = None,
    ) -> tuple[list[AcquiredRelProperty], int]:
        """Synthesize non-trivial `SUBSET(lhs, REL(rel_name))` properties with ZERO predefined detectors!"""
        target = E("REL", (rel_name,))
        tk = target.pretty()
        candidates = [
            E("SUBSET", (t, target))
            for t in _generic_rel_terms(rel_name, max_depth=max_depth)
            if t.pretty() != tk and t.op != "ID"
        ]
        added: list[AcquiredRelProperty] = []
        exams = 0
        for pred in candidates:
            exams += 1
            all_pos = all(eval_rel_expr(pred, {rel_name: es}, ns) for ns, es in pos_graphs)
            any_neg = any(not eval_rel_expr(pred, {rel_name: es}, ns) for ns, es in neg_graphs)
            if not (all_pos and any_neg):
                continue
            ek = pred.pretty()
            if ek in self.by_expr:
                existing = self.properties[self.by_expr[ek]]
                if episode_id is None or episode_id not in existing.seen_episodes:
                    existing.support_graphs += len(pos_graphs)
                    if episode_id is not None:
                        existing.seen_episodes.add(episode_id)
                added.append(existing)
                continue
            pid = f"relprop:{len(self.properties) + 1}"
            prop = AcquiredRelProperty(
                prop_id=pid, expr=pred, role_var=rel_name, status="hypothesis",
                support_graphs=len(pos_graphs),
                seen_episodes={episode_id} if episode_id is not None else set(),
            )
            self.properties[pid] = prop
            self.by_expr[ek] = pid
            added.append(prop)
        return added, exams

    def select_for_derived(
        self,
        target_rel_expr: E,
        pos_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        neg_graphs: list[tuple[str, set[tuple[str, str]]]] | list[tuple[set[str], set[tuple[str, str]]]],
        *,
        input_rel_name: str = "B",
    ) -> tuple[list[AcquiredRelProperty], int]:
        """Autonomously select and test active acquired properties on a derived relationship (NO target ID!)."""
        active = [p for p in self.properties.values() if p.status == "hypothesis"]
        has_2hop = any(
            len(eval_rel_expr(E("COMP", (target_rel_expr, target_rel_expr)), {input_rel_name: es}, ns)) > 0
            for ns, es in pos_graphs[:2]
        )
        ordered = sorted(
            active,
            key=lambda p: (
                -(1 if (has_2hop and p.expr.args[0].op == "COMP") else 0),
                -(1 if p.expr.args[1].op == "REL" else 0),
                -p.support_graphs,
                p.prop_id,
            ),
        )
        matched: list[AcquiredRelProperty] = []
        exams = 0
        for p in ordered:
            inst = subst_rel(p.expr, p.role_var, target_rel_expr)
            exams += 1
            if all(eval_rel_expr(inst, {input_rel_name: es}, ns) for ns, es in pos_graphs) and any(
                not eval_rel_expr(inst, {input_rel_name: es}, ns) for ns, es in neg_graphs
            ):
                matched.append(p)
        return matched, exams

    def record_counterexample(self, prop_id: str, *, episode_id: str | None = None) -> bool:
        """Refute universal applicability of `prop_id` on contradictory evidence."""
        prop = self.properties.get(prop_id)
        if prop is None:
            return False
        if episode_id is not None and episode_id in prop.seen_episodes:
            return False
        if episode_id is not None:
            prop.seen_episodes.add(episode_id)
        prop.counterexamples += 1
        prop.status = "refuted"
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "properties": [p.to_dict() for p in sorted(self.properties.values(), key=lambda x: x.prop_id)],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RelationalPropertyStore":
        st = cls()
        for item in data.get("properties", ()):
            p = AcquiredRelProperty.from_dict(item)
            st.properties[p.prop_id] = p
            st.by_expr[p.expr.pretty()] = p.prop_id
        return st


BLOCKED_EPISTEMIC_STATUSES = frozenset({"contradicted", "refuted", "invalidated"})


def _goal_helper_sig(helpers_for_goal: list[tuple[E, list[Any], str]] | tuple[Any, ...]) -> str:
    """Stable canonical digest of authorized helper identities & premises for a goal."""
    if not helpers_for_goal:
        return ""
    import hashlib
    h = hashlib.sha256()
    for pid, prem_s in sorted((str(h_pid), m_expr.pretty()) for m_expr, _, h_pid in helpers_for_goal):
        h.update(pid.encode("utf-8"))
        h.update(b"\x00")
        h.update(prem_s.encode("utf-8"))
        h.update(b"\x01")
    return h.hexdigest()[:16]


def _failed_at_budget(rows, max_steps, cur_helper_count, *, proof_strategy=None, cur_helper_sig=None):
    """Scheduling-only check: True iff an unresolved attempt already covered this budget & helper state.

    Never establishes mathematical falsity. If `helper_sig` is present in a record for a
    helper-using strategy, exact authorized helper-set identity must match (so replacing,
    revoking, or restoring a helper at unchanged cardinality triggers reconsideration).
    """
    for row in rows:
        try:
            if int(row.get("max_steps", 0)) < max_steps:
                continue
            r_strat = row.get("proof_strategy")
            if proof_strategy is not None and r_strat:
                # A direct_only failure never suppresses helper-assisted search.
                if r_strat == "direct_only" and proof_strategy != "direct_only":
                    continue
                if r_strat != proof_strategy and proof_strategy == "direct_only":
                    continue
            if proof_strategy == "direct_only":
                return True
            r_hsig = row.get("helper_sig")
            if r_hsig is not None and cur_helper_sig is not None:
                if r_hsig == cur_helper_sig:
                    return True
                continue
            if cur_helper_count <= int(row.get("helper_count", 0)):
                return True
        except (TypeError, ValueError):
            continue
    return False


class DependencyLedger:
    """Authoritative grounding ledger separating discovery, execution, logical & evidence edges.

    Invariants:
      - Discovery link `A --discovered--> B`: if A is contradicted, B is PRESERVED (provenance kept).
      - Execution link `A --executes--> B`: recorded automatically from `CALL` AST references.
      - Logical link `A --supports--> B`: well-founded least-fixed-point grounding eliminates cyclic
        self-justification and invalidated alternative justifications. Empty premise sets are rejected.
      - Independent evidence: adding independent evidence to an `invalidated` (not `contradicted`)
        claim triggers grounded recovery automatically.
      - Single authority sync: when attached to a `CognitiveTokenLibrary`, every status change
        synchronizes `token.epistemic_status` immediately so execution and restoration agree.
    """

    def __init__(self) -> None:
        self._rev: int = 0
        self.items: dict[str, str] = {}  # item_id -> "valid" | "contradicted" | "invalidated"
        self.discovery_edges: dict[str, set[str]] = defaultdict(set)  # src -> {dst}
        self.execution_edges: dict[str, set[str]] = defaultdict(set)  # caller -> {callee}
        # conclusion -> list of set(premise_ids) (multiple independent conjunctive justifications!)
        self.justifications: dict[str, list[set[str]]] = defaultdict(list)
        self.independent_evidence: dict[str, set[str]] = defaultdict(set)
        self.scopes: dict[str, str] = TrackedDict(self._bump_rev)
        self.proof_certs: list[dict[str, Any]] = []
        # Cycle 80-81: derived O(1) certificate identity index & bounded org delta journal
        # (non-authoritative, never persisted; conservative fallback on overflow or unsupported ops)
        self._cert_key_to_idx: dict[tuple[str, str], int] | None = None
        self._certs_by_tid: dict[str, list[dict[str, Any]]] | None = None
        self._certs_by_prem_str: dict[str, list[dict[str, Any]]] | None = None
        self._org_deltas: list[dict[str, Any]] = []
        self._org_overflow: bool = False
        # Cycle 77: persistent failed-investigation scheduling memory (NEVER epistemic authority!)
        self.failed_proofs: list[dict[str, Any]] = []
        # Cycle 84: persistent acquired strategy records (STRICTLY scheduling metadata — NEVER bypasses verify_proof!)
        self.strategy_records: list[dict[str, Any]] = []
        # Scoped scheduling evidence. Never used to authorize a proof.
        self.reflective_observations: dict[str, list[tuple[str, E, E, bool]]] = {}
        self._authority_lib: Any = None

    def _bump_rev(self) -> None:
        self._rev += 1

    def attach_library(self, lib: Any) -> None:
        """Bind a `CognitiveTokenLibrary` as the synchronized runtime execution view."""
        self._authority_lib = lib
        lib.ledger = self
        self.sync_to_lib(lib)

    def sync_to_lib(self, lib: Any) -> None:
        """Push authoritative ledger status into `lib.tokens[*].epistemic_status` (never reviving refuted)."""
        if lib is None:
            return
        changed = False
        for iid, st in self.items.items():
            tok = lib.tokens.get(iid)
            if tok is None:
                continue
            prev_st = tok.epistemic_status
            if st == "contradicted":
                tok.epistemic_status = "refuted" if tok.epistemic_status == "refuted" else "contradicted"
            elif st == "invalidated":
                tok.epistemic_status = "invalidated"
            elif st == "valid" and tok.epistemic_status in ("contradicted", "invalidated"):
                tok.epistemic_status = "validated"
            if tok.epistemic_status != prev_st:
                changed = True
        if changed and hasattr(lib, "bump_rev"):
            lib.bump_rev()

    def register(self, item_id: str, status: str = "valid") -> None:
        if self.items.get(item_id) in ("contradicted", "invalidated") and status == "valid":
            return
        previous = self.items.get(item_id)
        self.items[item_id] = status
        if previous != status:
            self._bump_rev()
        if self._authority_lib is not None and (previous or status != "valid"):
            self.sync_to_lib(self._authority_lib)

    def record_discovery(self, helper_id: str, discovered_id: str) -> None:
        self.items.setdefault(helper_id, "valid")
        self.items.setdefault(discovered_id, "valid")
        self.discovery_edges[helper_id].add(discovered_id)

    def record_execution_dep(self, caller_id: str, callee_id: str) -> None:
        self.items.setdefault(caller_id, "valid")
        self.items.setdefault(callee_id, "valid")
        self.execution_edges[caller_id].add(callee_id)

    def record_logical_support(self, premises: list[str] | set[str], conclusion_id: str) -> None:
        pset = set(premises)
        if not pset:
            raise ValueError("empty_logical_justification")
        for p in pset:
            self.items.setdefault(p, "valid")
        self.items.setdefault(conclusion_id, "valid")
        if pset not in self.justifications[conclusion_id]:
            self.justifications[conclusion_id].append(pset)
            self._apply_grounding([])

    def add_independent_evidence(self, item_id: str, evidence_id: str) -> None:
        if not evidence_id or not evidence_id.strip() or evidence_id == item_id:
            return
        prev = self.items.setdefault(item_id, "valid")
        self.independent_evidence[item_id].add(evidence_id)
        # Automatically reconsider invalidated (non-contradicted) conclusions when new evidence arrives!
        if prev == "invalidated":
            self._apply_grounding([])

    def _compute_well_founded_grounding(self, contradicted: set[str]) -> set[str]:
        """Least-fixed-point grounding: cyclic or empty justifications CANNOT manufacture support!"""
        grounded: set[str] = set()
        for iid in self.items:
            if iid in contradicted:
                continue
            jlist = self.justifications.get(iid)
            # Base axiom (no logical justifications) OR independently verified conclusion
            if not jlist:
                grounded.add(iid)
        changed = True
        while changed:
            changed = False
            for iid, jlist in self.justifications.items():
                if iid in grounded or iid in contradicted or not jlist:
                    continue
                evidence = self.independent_evidence.get(iid, ())
                if any(e not in self.items or e in grounded for e in evidence) or any(
                    bool(j) and all(p in grounded for p in j) for j in jlist
                ):
                    grounded.add(iid)
                    changed = True
        return grounded

    def _apply_grounding(self, contradicted_ids: list[str]) -> dict[str, list[str]]:
        contradicted = {iid for iid, st in self.items.items() if st == "contradicted"} | set(contradicted_ids)
        for iid in contradicted_ids:
            self.items[iid] = "contradicted"

        grounded = self._compute_well_founded_grounding(contradicted)
        invalidated: list[str] = []
        preserved_alt: list[str] = []
        preserved_indep: list[str] = []
        preserved_discovery: list[str] = []
        revalidated: list[str] = []

        for cid in sorted(contradicted_ids):
            for dst in sorted(self.discovery_edges.get(cid, ())):
                if dst in grounded and (
                    dst not in self.justifications or all(cid not in j for j in self.justifications[dst])
                ):
                    if dst not in preserved_discovery:
                        preserved_discovery.append(dst)

        for iid in sorted(self.items):
            if iid in contradicted:
                continue
            prev = self.items[iid]
            jlist = self.justifications.get(iid)
            if iid in grounded:
                self.items[iid] = "valid"
                if prev == "invalidated":
                    revalidated.append(iid)
                if jlist:
                    uses_bad = any(any(p not in grounded for p in j) for j in jlist)
                    if uses_bad:
                        has_grounded_alt = any(bool(j) and all(p in grounded for p in j) for j in jlist)
                        if has_grounded_alt:
                            preserved_alt.append(iid)
                        elif self.independent_evidence.get(iid):
                            preserved_indep.append(iid)
            else:
                self.items[iid] = "invalidated"
                invalidated.append(iid)

        if self._authority_lib is not None:
            self.sync_to_lib(self._authority_lib)
        if contradicted_ids or invalidated or revalidated:
            self._bump_rev()

        unaffected = sorted(
            iid for iid, st in self.items.items()
            if st == "valid"
            and iid not in preserved_alt
            and iid not in preserved_indep
            and iid not in preserved_discovery
            and iid not in revalidated
        )
        return {
            "contradicted": sorted(contradicted_ids),
            "invalidated": sorted(invalidated),
            "preserved_alt_justification": sorted(preserved_alt),
            "preserved_independent_evidence": sorted(preserved_indep),
            "preserved_discovery_only": sorted(preserved_discovery),
            "revalidated": sorted(revalidated),
            "unaffected": unaffected,
        }

    def revise_on_contradiction(self, contradicted_id: str) -> dict[str, list[str]]:
        """Propagate contradiction via well-founded grounding (eliminates cyclic self-justification)."""
        return self._apply_grounding([contradicted_id])

    def revalidate(self, item_id: str | None = None) -> dict[str, list[str]]:
        """Restore `item_id` (if given) from contradicted state and recompute well-founded support."""
        restored = False
        if item_id is not None and item_id in self.items and self.items[item_id] == "contradicted":
            self.items[item_id] = "valid"
            restored = True
            if self._authority_lib and item_id in self._authority_lib.tokens:
                self._authority_lib.tokens[item_id].epistemic_status = "validated"
                if hasattr(self._authority_lib, "bump_rev"):
                    self._authority_lib.bump_rev()
        if restored:
            self._bump_rev()
        return self._apply_grounding([])

    def record_proof_cert(
        self,
        premise_id: str,
        goal: E,
        steps: list[Any],
        verify_fn: Any,
        *,
        scope: str | None = None,
        proof_deps: tuple[str, ...] = (),
    ) -> bool:
        """Verify and retain a rich proof certificate inside the authoritative ledger (v32 persisted).

        Separates: (1) mathematical implication validity, (2) premise availability,
        (3) premise authorization (`lib.authorized`), and (4) scope validity.
        """
        if self._authority_lib is None or premise_id not in self._authority_lib.tokens:
            return False
        tok = self._authority_lib.tokens[premise_id]
        tok_scope = self.scopes.get(premise_id, "")
        cert_scope = tok_scope if scope is None else scope
        if cert_scope != tok_scope:
            return False
        # Require all declared proof dependencies to exist
        if any(d not in self._authority_lib.tokens for d in proof_deps):
            return False
        orig_prem = tok.template
        prem_expr = canon_rel_expr(orig_prem)
        goal_c = canon_rel_expr(goal)
        ok, _ = verify_fn(prem_expr, goal_c, steps)
        if not ok:
            return False
        cert = copy.deepcopy({
            "premise_id": premise_id,
            "orig_premise": encode(orig_prem),
            "canon_premise": encode(prem_expr),
            "orig_goal": encode(goal),
            "goal": encode(goal_c),
            "param_names": list(tok.param_names),
            "scope": cert_scope,
            "proof_deps": list(proof_deps),
            "steps": [{"rule": s.rule, "conclusion": encode(s.conclusion), "refs": list(s.refs)} for s in steps],
            "status": "verified" if self._authority_lib.authorized(premise_id) else "valid_math_unauthorized",
        })
        goal_key_s = json.dumps(cert["goal"], sort_keys=True, separators=(",", ":"))
        idx_map = self._cert_key_to_idx
        if idx_map is None or len(idx_map) != len(self.proof_certs):
            idx_map = {}
            for i_c, c_old in enumerate(self.proof_certs):
                pid_old = c_old.get("premise_id")
                g_old = c_old.get("goal")
                if isinstance(pid_old, str) and g_old is not None:
                    idx_map[(pid_old, json.dumps(g_old, sort_keys=True, separators=(",", ":")))] = i_c
            self._cert_key_to_idx = idx_map
        ck = (premise_id, goal_key_s)
        prev_i = idx_map.get(ck)
        if prev_i is not None and prev_i < len(self.proof_certs) and self.proof_certs[prev_i].get("premise_id") == premise_id:
            self.proof_certs[prev_i] = cert
            self._certs_by_tid = None
            self._certs_by_prem_str = None
        else:
            idx_map[ck] = len(self.proof_certs)
            self.proof_certs.append(cert)
            if self._certs_by_tid is not None:
                self._certs_by_tid.setdefault(premise_id, []).append(cert)
            if self._certs_by_prem_str is not None:
                pk_s = json.dumps(cert["canon_premise"], sort_keys=True, separators=(",", ":"))
                self._certs_by_prem_str.setdefault(pk_s, []).append(cert)
            if not self._org_overflow:
                if len(self._org_deltas) < 256:
                    self._org_deltas.append({"kind": "cert_add", "tid": premise_id, "scope": cert_scope, "cert": cert})
                else:
                    self._org_overflow = True
                    self._org_deltas.clear()
        self._bump_rev()
        return True

    def _ensure_cert_lookup_indexes(self) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[dict[str, Any]]]]:
        if self._certs_by_tid is None or self._certs_by_prem_str is None:
            by_t: dict[str, list[dict[str, Any]]] = defaultdict(list)
            by_p: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for c in self.proof_certs:
                pid = c.get("premise_id")
                if isinstance(pid, str):
                    by_t[pid].append(c)
                cp = c.get("canon_premise")
                if cp is not None:
                    by_p[json.dumps(cp, sort_keys=True, separators=(",", ":"))].append(c)
            self._certs_by_tid = by_t
            self._certs_by_prem_str = by_p
        return self._certs_by_tid, self._certs_by_prem_str

    def verify_proof_certs(self, verify_fn: Any, step_cls: Any) -> dict[str, list[str]]:
        """Re-verify every retained proof certificate on restore or on demand.

        - Mathematically invalid / tampered / mismatched-premise / wrong-param / missing-dep certs
          are permanently DROPPED from `self.proof_certs`.
        - Mathematically valid certs whose premise is currently unauthorized/contradicted are NOT
          executed as active guards (`valid_math_unauthorized`, also listed in `dropped` for audit).
        """
        retained: list[dict[str, Any]] = []
        valid_premises: list[str] = []
        math_valid_unauth: list[str] = []
        dropped: list[str] = []
        prev_sig = [(c.get("premise_id"), c.get("status")) for c in self.proof_certs]
        for c in self.proof_certs:
            pid = c.get("premise_id")
            if self._authority_lib is None or pid not in self._authority_lib.tokens:
                dropped.append(str(pid))
                continue
            tok = self._authority_lib.tokens[pid]
            tok_scope = self.scopes.get(pid, "")
            cert_scope = c.get("scope", tok_scope)
            if cert_scope != tok_scope:
                dropped.append(str(pid))
                continue
            if "param_names" in c and tuple(c["param_names"]) != tuple(tok.param_names):
                dropped.append(str(pid))
                continue
            pdeps = tuple(c.get("proof_deps", ()))
            if any(d not in self._authority_lib.tokens or not self._authority_lib.authorized(d) for d in pdeps):
                dropped.append(str(pid))
                continue
            try:
                prem_expr = canon_rel_expr(tok.template)
                # Ensure stored premise matches live token template (prevents premise-swap attacks!)
                if "canon_premise" in c and decode(c["canon_premise"]) != prem_expr:
                    dropped.append(str(pid))
                    continue
                if "orig_premise" in c and decode(c["orig_premise"]) != tok.template:
                    dropped.append(str(pid))
                    continue
                goal_expr = decode(c["goal"])
                steps = [step_cls(s["rule"], decode(s["conclusion"]), tuple(s["refs"])) for s in c["steps"]]
                ok, _ = verify_fn(prem_expr, goal_expr, steps)
            except Exception:
                ok = False
            if not ok:
                dropped.append(str(pid))
                continue
            if not self._authority_lib.authorized(pid):
                c = {**c, "status": "valid_math_unauthorized"}
                retained.append(c)
                math_valid_unauth.append(str(pid))
                dropped.append(str(pid))
                continue
            c = {**c, "status": "verified"}
            retained.append(c)
            valid_premises.append(str(pid))
        self.proof_certs = retained
        self._cert_key_to_idx = None
        self._certs_by_tid = None
        self._certs_by_prem_str = None
        self._org_deltas.clear()
        self._org_overflow = False
        new_sig = [(c.get("premise_id"), c.get("status")) for c in self.proof_certs]
        if new_sig != prev_sig:
            self._bump_rev()
        return {
            "valid_premises": valid_premises,
            "mathematically_valid_unauthorized": math_valid_unauth,
            "dropped": dropped,
        }

    def record_failed_proof(
        self,
        premise_key: str,
        goal_key: str,
        scope: str,
        max_steps: int,
        helper_count: int,
        *,
        proof_strategy: str = "",
        helper_sig: str | None = None,
    ) -> None:
        """Record an unresolved bounded proof attempt strictly for scheduling (NOT mathematical falsity!)."""
        entry: dict[str, Any] = {
            "premise_key": str(premise_key),
            "goal_key": str(goal_key),
            "scope": str(scope),
            "max_steps": int(max_steps),
            "helper_count": int(helper_count),
        }
        if proof_strategy:
            entry["proof_strategy"] = str(proof_strategy)
        if helper_sig is not None:
            entry["helper_sig"] = str(helper_sig)
        self.failed_proofs = [
            f for f in self.failed_proofs
            if not (
                f.get("premise_key") == entry["premise_key"]
                and f.get("goal_key") == entry["goal_key"]
                and f.get("scope") == entry["scope"]
                and f.get("proof_strategy", "") == entry.get("proof_strategy", "")
            )
        ]
        self.failed_proofs.append(entry)

    def should_skip_failed_proof(
        self,
        premise_key: str,
        goal_key: str,
        scope: str,
        max_steps: int,
        cur_helper_count: int,
        *,
        proof_strategy: str | None = None,
        cur_helper_sig: str | None = None,
    ) -> bool:
        """Return True ONLY when the same (premise, goal, scope) already failed at >= max_steps with unchanged helpers."""
        rows = (f for f in self.failed_proofs if isinstance(f, dict)
                and f.get("premise_key") == premise_key and f.get("goal_key") == goal_key
                and f.get("scope") == scope)
        return _failed_at_budget(
            rows, max_steps, cur_helper_count,
            proof_strategy=proof_strategy, cur_helper_sig=cur_helper_sig,
        )

    def _failure_index(self, scope, goals):
        index = defaultdict(list)
        for row in self.failed_proofs:
            if isinstance(row, dict) and row.get("scope") == scope:
                key = row.get("premise_key"), row.get("goal_key")
                if isinstance(key[0], str) and isinstance(key[1], str) and key[1] in goals:
                    index[key].append(row)
        return index

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "items": dict(self.items),
            "scopes": dict(self.scopes),
            "discovery_edges": {k: sorted(v) for k, v in sorted(self.discovery_edges.items())},
            "execution_edges": {k: sorted(v) for k, v in sorted(self.execution_edges.items())},
            "justifications": {k: [sorted(j) for j in v] for k, v in sorted(self.justifications.items())},
            "independent_evidence": {k: sorted(v) for k, v in sorted(self.independent_evidence.items())},
        }
        if self.proof_certs:
            out["proof_certs"] = copy.deepcopy(self.proof_certs)
        if self.failed_proofs:
            out["failed_proofs"] = copy.deepcopy(self.failed_proofs)
        if self.strategy_records:
            out["strategy_records"] = copy.deepcopy(self.strategy_records)
        if self.reflective_observations:
            out["reflective_observations"] = {
                scope: [[ep, encode(p), encode(g), ok] for ep, p, g, ok in rows]
                for scope, rows in self.reflective_observations.items()
            }
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DependencyLedger":
        dl = cls()
        dl.items = dict(data.get("items", {}))
        dl.scopes = TrackedDict(dl._bump_rev, data.get("scopes", {}))
        dl.proof_certs = copy.deepcopy(list(data.get("proof_certs", ())))
        raw_fp = data.get("failed_proofs", ())
        cleaned_fp: list[dict[str, Any]] = []
        if isinstance(raw_fp, list):
            for f in raw_fp:
                if not (isinstance(f, dict) and {"premise_key", "goal_key", "scope", "max_steps"}.issubset(f.keys())):
                    continue
                if not (isinstance(f["premise_key"], str) and isinstance(f["goal_key"], str) and isinstance(f["scope"], str)):
                    continue
                try:
                    ms = int(f["max_steps"])
                except (TypeError, ValueError):
                    continue
                rec: dict[str, Any] = {
                    "premise_key": f["premise_key"],
                    "goal_key": f["goal_key"],
                    "scope": f["scope"],
                    "max_steps": ms,
                    "helper_count": int(f["helper_count"]) if isinstance(f.get("helper_count"), (int, float)) else 0,
                }
                if isinstance(f.get("proof_strategy"), str) and f["proof_strategy"]:
                    rec["proof_strategy"] = f["proof_strategy"]
                if isinstance(f.get("helper_sig"), str):
                    rec["helper_sig"] = f["helper_sig"]
                cleaned_fp.append(rec)
        dl.failed_proofs = cleaned_fp
        raw_sr = data.get("strategy_records", ())
        cleaned_sr: list[dict[str, Any]] = []
        if isinstance(raw_sr, list):
            for sr in raw_sr:
                if not isinstance(sr, dict):
                    continue
                ops = sr.get("ops")
                sig = sr.get("sig")
                if not (isinstance(sig, str) and isinstance(ops, list) and all(isinstance(o, str) and o in ATOMIC_STRATEGY_OPS for o in ops)):
                    continue
                cleaned_sr.append({
                    "sig": sig,
                    "ops": list(ops),
                    "succ": int(sr["succ"]) if isinstance(sr.get("succ"), (int, float)) else 0,
                    "att": int(sr["att"]) if isinstance(sr.get("att"), (int, float)) else 0,
                })
        dl.strategy_records = cleaned_sr
        reflected = data.get("reflective_observations")
        if isinstance(reflected, dict):
            from concept.tokens.recursive_library import RecursiveLibrary
            validator = RecursiveLibrary()
            for scope, rows in reflected.items():
                if not isinstance(scope, str) or not isinstance(rows, list):
                    continue
                valid = []
                for row in rows[-64:]:
                    if not isinstance(row, list) or len(row) != 4:
                        continue
                    ep, p, g, ok = row
                    if not isinstance(ep, str) or type(ok) is not bool:
                        continue
                    try:
                        p, g = decode(p), decode(g)
                        if all(isinstance(expr, E) and expr.op == "SUBSET"
                               and len(expr.args) == 2 for expr in (p, g)):
                            validator.validate_tree(p, "relation")
                            validator.validate_tree(g, "relation")
                            valid.append((ep, p, g, ok))
                    except (KeyError, TypeError, ValueError, RecursionError):
                        continue
                if valid:
                    dl.reflective_observations[scope] = valid
        for k, v in data.get("discovery_edges", {}).items():
            dl.discovery_edges[k] = set(v)
        for k, v in data.get("execution_edges", {}).items():
            dl.execution_edges[k] = set(v)
        for k, v in data.get("justifications", {}).items():
            dl.justifications[k] = [set(j) for j in v]
        for k, v in data.get("independent_evidence", {}).items():
            dl.independent_evidence[k] = set(v)
        return dl


# ---------------------------------------------------------------------------
# Cycle 61: Architectural Subtraction & Autonomous Requirement Dispatch
# Relational properties live as ordinary `CognitiveToken`s in `graph.lib`
# with `domain="relation"` — ZERO duplicate authoritative store required!
# ---------------------------------------------------------------------------

def sync_rel_store_to_lib(rel_store: RelationalPropertyStore, graph: Any) -> list[str]:
    """Migrate legacy `RelationalPropertyStore` entries into shared `graph.lib` (`domain='relation'`)."""
    from concept.tokens.cognitive_token_lib import CognitiveToken
    added: list[str] = []
    for p in sorted(rel_store.properties.values(), key=lambda x: x.prop_id):
        if p.prop_id in graph.lib.tokens:
            continue
        status = "refuted" if p.status == "refuted" else "validated"
        tok = CognitiveToken(
            immutable_id=p.prop_id,
            template=p.expr,
            param_names=(p.role_var,),
            provenance=p.provenance,
            epistemic_status=status,
            validation_count=p.support_graphs,
        )
        graph.lib.register(tok)
        graph.domains[p.prop_id] = "relation"
        added.append(p.prop_id)
    return added


def rel_tokens_in_lib(graph: Any, *, include_refuted: bool = False) -> list[Any]:
    """Return relational `CognitiveToken`s stored inside the unified `RecursiveLibrary`."""
    out = []
    for tid, tok in sorted(graph.lib.tokens.items()):
        if graph.domains.get(tid) != "relation":
            continue
        if not include_refuted and (not graph.lib.authorized(tid) or tok.validation_count < 1):
            continue
        out.append(tok)
    return out


def _extract_verified_implications(learner: Any, scope: str) -> dict[E, set[E]]:
    """Derive live, authorized `canon_premise -> {canon_goal, ...}` strictly from `dep_ledger.proof_certs`!

    ZERO manually supplied `known_implies` dictionaries: revoked/unauthorized/wrong-scope/stale
    certificates are automatically excluded.
    """
    lib = learner.graph.lib
    ledger = getattr(learner, "dep_ledger", None)
    implies: dict[E, set[E]] = defaultdict(set)
    if ledger is None or not getattr(ledger, "proof_certs", None):
        return implies
    for c in ledger.proof_certs:
        if c.get("status", "verified") != "verified":
            continue
        if c.get("scope", "") != scope:
            continue
        pid = c.get("premise_id")
        if pid not in lib.tokens or not lib.authorized(pid):
            continue
        if ledger.scopes.get(pid, "") != scope:
            continue
        pdeps = tuple(c.get("proof_deps", ()))
        if any(d not in lib.tokens or not lib.authorized(d) for d in pdeps):
            continue
        try:
            prem_c = canon_rel_expr(lib.tokens[pid].template)
            if "canon_premise" in c and canon_rel_expr(decode(c["canon_premise"])) != prem_c:
                continue
            goal_c = canon_rel_expr(decode(c["goal"]))
        except Exception:
            continue
        implies[prem_c].add(goal_c)
    return implies


def _construction_inter_proof(premise: E, target_leaf: E) -> list[ProofStep] | None:
    """Derive a minimal `PREMISE` -> `INTER_LE_L/R` -> `TRANS` proof for a conjunct leaf.

    Uses only existing `verify_proof()` axioms (zero proof search). Always verify with
    `verify_proof(premise, goal, steps)` before retaining.
    """
    if premise.op != "SUBSET" or target_leaf.op != "SUBSET" or premise.args[0] != target_leaf.args[0]:
        return None
    lhs = premise.args[0]
    goal_rhs = target_leaf.args[1]

    def _find_path(node: E) -> list[tuple[str, E, E]] | None:
        if node == goal_rhs:
            return []
        if node.op == "INTER":
            lp = _find_path(node.args[0])
            if lp is not None:
                return [("INTER_LE_L", node, node.args[0])] + lp
            rp = _find_path(node.args[1])
            if rp is not None:
                return [("INTER_LE_R", node, node.args[1])] + rp
        return None

    path = _find_path(premise.args[1])
    if not path:
        return None
    steps: list[ProofStep] = [ProofStep("PREMISE", premise)]
    cur_idx = 0
    for rule, parent, child in path:
        s_elim = ProofStep(rule, E("SUBSET", (parent, child)))
        elim_idx = len(steps)
        steps.append(s_elim)
        s_tr = ProofStep("TRANS", E("SUBSET", (lhs, child)), (cur_idx, elim_idx))
        cur_idx = len(steps)
        steps.append(s_tr)
    return steps


def _record_construction_inherited_certs(
    learner: Any,
    tid: str,
    comb_expr: E,
    matched_conj: tuple[E, ...],
    scope: str,
) -> tuple[int, int]:
    """Incrementally verify & retain construction-inherited certs (+ transitive compositions).

    Returns `(direct_construction_certs, composed_certs)` added to `dep_ledger.proof_certs`.
    Zero global proof search; every certificate is independently checked by `verify_proof()`.
    """
    ledger = learner.dep_ledger
    lib = learner.graph.lib
    if ledger is None or len(matched_conj) < 2 or comb_expr.op != "SUBSET":
        return 0, 0
    prem_c = canon_rel_expr(comb_expr)
    if type(ledger) is DependencyLedger:
        by_tid_idx, by_prem_idx = ledger._ensure_cert_lookup_indexes()
        existing_goals = {
            canon_rel_expr(decode(c["goal"])).pretty()
            for c in by_tid_idx.get(tid, ())
            if c.get("scope", "") == scope and c.get("status", "verified") == "verified"
        }
        leaf_set = {canon_rel_expr(leaf) for leaf in matched_conj}
        by_prem: dict[E, list[tuple[E, list[ProofStep]]]] = defaultdict(list)
        for lf in leaf_set:
            lf_s = json.dumps(encode(lf), sort_keys=True, separators=(",", ":"))
            for c in by_prem_idx.get(lf_s, ()):
                if c.get("status", "verified") != "verified" or c.get("scope", "") != scope:
                    continue
                pid = c.get("premise_id")
                if pid not in lib.tokens or not lib.authorized(pid):
                    continue
                try:
                    cp = canon_rel_expr(lib.tokens[pid].template)
                    if cp != lf:
                        continue
                    cg = canon_rel_expr(decode(c["goal"]))
                    stps = [ProofStep(s["rule"], decode(s["conclusion"]), tuple(s["refs"])) for s in c["steps"]]
                    by_prem[cp].append((cg, stps))
                except Exception:
                    continue
    else:
        existing_goals = {
            canon_rel_expr(decode(c["goal"])).pretty()
            for c in getattr(ledger, "proof_certs", ())
            if c.get("premise_id") == tid and c.get("scope", "") == scope and c.get("status", "verified") == "verified"
        }
        leaf_set = {canon_rel_expr(leaf) for leaf in matched_conj}
        leaf_enc_list = [encode(lf) for lf in leaf_set]
        by_prem = defaultdict(list)
        for c in list(getattr(ledger, "proof_certs", ())):
            if c.get("status", "verified") != "verified" or c.get("scope", "") != scope:
                continue
            pid = c.get("premise_id")
            if pid not in lib.tokens or not lib.authorized(pid):
                continue
            enc_p = c.get("canon_premise")
            if enc_p is not None and enc_p not in leaf_enc_list:
                continue
            try:
                cp = canon_rel_expr(lib.tokens[pid].template)
                if cp not in leaf_set:
                    continue
                cg = canon_rel_expr(decode(c["goal"]))
                stps = [ProofStep(s["rule"], decode(s["conclusion"]), tuple(s["refs"])) for s in c["steps"]]
                by_prem[cp].append((cg, stps))
            except Exception:
                continue

    direct_added = 0
    composed_added = 0
    for leaf in matched_conj:
        leaf_c = canon_rel_expr(leaf)
        if leaf_c == prem_c:
            continue
        lk = leaf_c.pretty()
        pf = _construction_inter_proof(prem_c, leaf_c)
        if pf is None:
            continue
        if lk not in existing_goals:
            if ledger.record_proof_cert(tid, leaf_c, pf, verify_proof, scope=scope):
                existing_goals.add(lk)
                direct_added += 1
        # Chain onto any existing verified certificate `leaf_c => super_goal` (hierarchical organization!)
        for super_g, super_steps in by_prem.get(leaf_c, ()):
            sgk = super_g.pretty()
            if sgk in existing_goals or super_g == prem_c:
                continue
            comp_pf = compose_implication_proof(prem_c, leaf_c, super_g, pf, super_steps)
            if comp_pf is not None and ledger.record_proof_cert(tid, super_g, comp_pf, verify_proof, scope=scope):
                existing_goals.add(sgk)
                composed_added += 1
    return direct_added, composed_added


def _org_atom_rank(a: E) -> tuple[int, int, str]:
    return (len(_extract_conjuncts(a.args[1])) if a.op == "SUBSET" else 1, _rel_ast_size(a), a.pretty())


def _org_family_rank(item: tuple[E, Any]) -> tuple[int, int, str]:
    g, members = item
    return (-len(members), _rel_ast_size(g), g.pretty())


def _try_incremental_org_leaf_add(
    learner: Any,
    tid: str,
    scope: str,
    in_rel: str,
    prev_org_rev: tuple[Any, ...],
) -> bool:
    """Update `_rel_org_cache[(scope, in_rel)]` locally for a single newly promoted leaf compound.

    Returns True iff updated in-place cleanly; returns False for conservative full rebuild.
    """
    from bisect import bisect_left, insort
    all_org = getattr(learner, "_rel_org_cache", None)
    if not all_org:
        return False
    entry = all_org.get((scope, in_rel))
    if entry is None or entry[0] != prev_org_rev:
        return False
    lib = learner.graph.lib
    ledger = learner.dep_ledger
    if ledger is None or getattr(ledger, "_org_overflow", False):
        return False
    if tid not in lib.tokens or not lib.authorized(tid):
        return False
    tok = lib.tokens[tid]
    if len(tok.param_names) != 1 or tok.param_names[0] != in_rel:
        return False
    if ledger.scopes.get(tid, "") != scope:
        return False
    v = entry[1]
    ids = v.get("ids")
    posts = v.get("posts")
    if ids is None or posts is None:
        return False
    a = canon_rel_expr(tok.template)
    if a in v["atom_set"] or a in posts or a.op != "SUBSET" or a.args[1].op != "INTER":
        return False
    if type(ledger) is not DependencyLedger:
        return False
    by_tid, _ = ledger._ensure_cert_lookup_indexes()
    certs = by_tid.get(tid, ())
    if not certs:
        return False
    goals: set[E] = set()
    for c in certs:
        if c.get("status", "verified") != "verified" or c.get("scope", "") != scope or c.get("proof_deps"):
            return False
        if canon_rel_expr(decode(c["canon_premise"])) != a:
            return False
        g = canon_rel_expr(decode(c["goal"]))
        if g in v["norm_implies"]:
            return False
        goals.add(g)
    # All safety invariants verified — apply strictly local update!
    i = bisect_left(ids, tid)
    ids.insert(i, tid)
    v["atom_exprs"].insert(i, a)
    insort(v["ordered_atoms"], a, key=_org_atom_rank)
    v["atom_set"].add(a)
    conjs = _extract_conjuncts(a.args[1])
    v["atom_comps_map"][a] = tuple(canon_rel_expr(E("SUBSET", (a.args[0], c))) for c in conjs) if len(conjs) >= 2 else None
    v["norm_implies"][a] = goals
    families = v["shared_prereqs"]
    for g in goals:
        members = posts.get(g)
        if members is None:
            members = set()
            posts[g] = members
        elif len(members) >= 2:
            idx = bisect_left(families, _org_family_rank((g, members)), key=_org_family_rank)
            if idx < len(families) and families[idx][0] == g:
                families.pop(idx)
            else:
                return False
        members.add(a)
        if g in v["atom_set"]:
            members.add(g)
        if len(members) >= 2:
            insort(families, (g, members), key=_org_family_rank)
    new_rev = (
        getattr(lib, "_rev", -1),
        getattr(ledger, "_rev", -1),
        getattr(learner.graph, "_domains_rev", -1),
        prev_org_rev[3], prev_org_rev[4], prev_org_rev[5],
    )
    all_org[(scope, in_rel)] = (new_rev, v)
    return True


def _try_incremental_org_cert_propagate(
    learner: Any,
    certs: list[dict[str, Any]],
    scope: str,
    in_rel: str,
) -> tuple[int, int] | None:
    """Incrementally propagate an append-only batch of verified implications inside `_rel_org_cache`.

    Returns `(changed_families, propagated_edges)` on success, or `None` for conservative rebuild.
    """
    from bisect import bisect_left, insort
    all_org = getattr(learner, "_rel_org_cache", None)
    if not all_org or (scope, in_rel) not in all_org:
        return None
    _, v = all_org[(scope, in_rel)]
    lib = learner.graph.lib
    ledger = learner.dep_ledger
    if ledger is None:
        return None
    posts = v.get("posts")
    if posts is None:
        return None
    # Build forward/reverse reachability lazily on first propagation
    forward = v.get("forward")
    reverse = v.get("reverse")
    if forward is None or reverse is None:
        forward = defaultdict(set)
        reverse = defaultdict(set)
        for src, gs in v["norm_implies"].items():
            for dst in gs:
                forward[src].add(dst)
                reverse[dst].add(src)
        # Close existing edges transitively once
        for src in list(forward.keys()):
            seen_s: set[E] = set()
            stack = list(forward[src])
            while stack:
                nxt = stack.pop()
                if nxt == src or nxt in seen_s:
                    continue
                seen_s.add(nxt)
                forward[src].add(nxt)
                reverse[nxt].add(src)
                stack.extend(forward.get(nxt, ()))
        v["forward"] = forward
        v["reverse"] = reverse

    changed: set[E] = set()
    propagated = 0
    for c in certs:
        if c.get("status", "verified") != "verified" or c.get("scope", "") != scope or c.get("proof_deps"):
            return None
        pid = c.get("premise_id")
        if pid not in lib.tokens or not lib.authorized(pid):
            return None
        a = canon_rel_expr(lib.tokens[pid].template)
        g = canon_rel_expr(decode(c["goal"]))
        if a not in v["atom_set"] or g not in v["atom_set"]:
            return None
        v["norm_implies"].setdefault(a, set()).add(g)
        parents = reverse[a] | {a}
        children = forward[g] | {g}
        for p in parents:
            for ch in children - forward[p] - {p}:
                forward[p].add(ch)
                reverse[ch].add(p)
                if p != a or ch != g:
                    propagated += 1
                changed.add(ch)
    families = v["shared_prereqs"]
    for g in changed:
        old_m = posts.get(g)
        if old_m is not None and len(old_m) >= 2:
            idx = bisect_left(families, _org_family_rank((g, old_m)), key=_org_family_rank)
            if idx < len(families) and families[idx][0] == g:
                families.pop(idx)
            else:
                # Re-sync conservatively if ranking index diverged
                families[:] = [item for item in families if item[0] != g]
        new_m = reverse[g] | {g}
        posts[g] = new_m
        if len(new_m) >= 2:
            insort(families, (g, new_m), key=_org_family_rank)
    new_rev = (
        getattr(lib, "_rev", -1),
        getattr(ledger, "_rev", -1),
        getattr(learner.graph, "_domains_rev", -1),
        True, True, True,
    )
    all_org[(scope, in_rel)] = (new_rev, v)
    return len(changed), propagated


def _synthesize_conjunction_guided(
    learner: Any,
    pos_graphs: list[tuple[set[Any], set[tuple[Any, Any]]]],
    neg_graphs: list[tuple[set[Any], set[tuple[Any, Any]]]],
    *,
    scope: str = "",
    in_rel: str = "R",
    max_arity: int = 3,
    use_implication_pruning: bool = True,
    use_prereq_screening: bool = True,
    derive_compound_bits: bool = True,
    inherit_construction_certs: bool = True,
    use_org_cache: bool = True,
    prereq_selection: str = "static",
    verify_graphs: list[tuple[set[Any], set[tuple[Any, Any]]]] | None = None,
    promote: bool = False,
    discover_after_promote: bool = False,
    counterexample_graphs: list[tuple[set[Any], set[tuple[Any, Any]]]] | None = None,
    max_proof_attempts: int = 24,
    max_internal_prover_calls: int | None = None,
    pos_prefilter: bool = True,
    early_neg_reject: bool = True,
    neg_order: str = "witness_first",
    use_witness_cache: bool = True,
    neg_seed: int = 7801,
    dedup_canonical: bool = True,
    force_discover_on_reuse: bool = False,
    match_live_atoms_only: bool = False,
    include_converse_orientations: bool = False,
) -> dict[str, Any]:
    """Ordinary production conjunction synthesis guided by ACTUAL retained `dep_ledger.proof_certs`!

    Whenever an authorized verified proof certificate establishes `A => B`, any conjunction
    containing both `A` and `B` is soundly equivalent to removing `B` (`A & B == A`).
    """
    from itertools import combinations
    lib = learner.graph.lib
    ledger = learner.dep_ledger
    lib_rev = getattr(lib, "_rev", -1)
    led_rev = getattr(ledger, "_rev", -1) if ledger is not None else -1
    dom_rev = getattr(learner.graph, "_domains_rev", -1)
    org_rev = (lib_rev, led_rev, dom_rev, bool(use_implication_pruning), bool(use_prereq_screening), bool(derive_compound_bits))
    org_cache_hit = False
    org_view = None
    if use_org_cache:
        all_org = getattr(learner, "_rel_org_cache", None)
        if all_org is None:
            all_org = {}
            learner._rel_org_cache = all_org
        cached_entry = all_org.get((scope, in_rel))
        if cached_entry is not None and cached_entry[0] == org_rev:
            org_view = cached_entry[1]
            org_cache_hit = True

    if org_view is not None:
        atom_exprs = org_view["atom_exprs"]
        atom_set = org_view["atom_set"]
        ordered_atoms = org_view["ordered_atoms"]
        atom_comps_map = org_view["atom_comps_map"]
        norm_implies = org_view["norm_implies"]
        shared_prereqs = org_view["shared_prereqs"]
    else:
        atom_exprs = []
        atom_ids: list[str] = []
        seen_atoms: set[E] = set()
        canonical: dict[E, E] = {}
        binding = E("REL", (in_rel,))
        for tid in sorted(lib.tokens):
            if learner.graph.domains.get(tid) != "relation":
                continue
            if ledger is not None and ledger.scopes.get(tid, "") != scope:
                continue
            tok = lib.tokens[tid]
            if len(tok.param_names) != 1 or not lib.authorized(tid):
                continue
            name = tok.param_names[0]
            bound = tok.template if name == in_rel else subst_rel(tok.template, name, binding)
            ex = canon_rel_expr(bound, canonical)
            if ex not in seen_atoms:
                seen_atoms.add(ex)
                atom_exprs.append(ex)
                atom_ids.append(tid)

        implies = _extract_verified_implications(learner, scope) if (use_implication_pruning or use_prereq_screening) else {}
        # Normalize implication variable names into `in_rel` (preserving exact equivalence!)
        norm_implies = {}
        if implies:
            for p_e, gs in implies.items():
                def _find_v(n: E) -> str | None:
                    if n.op == "REL":
                        return str(n.args[0])
                    for a in n.args:
                        if isinstance(a, E):
                            r_ = _find_v(a)
                            if r_ is not None:
                                return r_
                    return None
                pv = _find_v(p_e)
                if pv is None:
                    continue
                p_n = canon_rel_expr(subst_rel(p_e, pv, E("REL", (in_rel,))))
                norm_implies.setdefault(p_n, set()).update(canon_rel_expr(subst_rel(g, pv, E("REL", (in_rel,)))) for g in gs)

        atom_set = set(atom_exprs)
        shared_prereqs = []
        posts_map: dict[E, set[E]] = defaultdict(set)
        if use_prereq_screening and norm_implies:
            for a in atom_exprs:
                if a not in norm_implies:
                    continue
                seen_p: set[E] = set()
                stack = list(norm_implies[a])
                while stack:
                    p = stack.pop()
                    if p == a or p in seen_p:
                        continue
                    seen_p.add(p)
                    posts_map[p].add(a)
                    if p in atom_set:
                        posts_map[p].add(p)
                    if p in norm_implies:
                        stack.extend(norm_implies[p])
            shared_prereqs = [
                (p, members) for p, members in posts_map.items() if len(members) >= 2
            ]
            shared_prereqs.sort(key=_org_family_rank)

        ordered_atoms = (
            sorted(
                atom_exprs,
                key=lambda a: (len(_extract_conjuncts(a.args[1])) if a.op == "SUBSET" else 1, _rel_ast_size(a), a.pretty()),
            )
            if derive_compound_bits
            else list(atom_exprs)
        )
        atom_comps_map: dict[E, tuple[E, ...] | None] = {}
        if derive_compound_bits:
            for a in ordered_atoms:
                if a.op == "SUBSET" and a.args[1].op == "INTER":
                    conjs = _extract_conjuncts(a.args[1])
                    if len(conjs) >= 2:
                        atom_comps_map[a] = tuple(canon_rel_expr(E("SUBSET", (a.args[0], c))) for c in conjs)
                        continue
                atom_comps_map[a] = None
        if use_org_cache:
            if type(ledger) is DependencyLedger:
                ledger._org_overflow = False
                ledger._org_deltas.clear()
            learner._rel_org_cache[(scope, in_rel)] = (
                org_rev,
                {
                    "ids": atom_ids,
                    "posts": posts_map,
                    "atom_exprs": atom_exprs,
                    "atom_set": atom_set,
                    "ordered_atoms": ordered_atoms,
                    "atom_comps_map": atom_comps_map,
                    "norm_implies": norm_implies,
                    "shared_prereqs": shared_prereqs,
                },
            )

    # Cycle 77-79: hierarchical verified prerequisite screening + shared compound derivation
    # + positive-observation short-circuit pre-filtering + sound early negative rejection!
    n_pos = len(pos_graphs)
    full_pos_mask = (1 << n_pos) - 1
    atom_bits: dict[E, int] = {}
    filtered_atoms: list[E] = []
    atoms_eliminated_by_pos = 0
    prereqs_evaluated = 0
    atoms_excluded_by_prereq = 0
    atoms_evaluated_on_pos = 0
    atoms_derived_from_components = 0
    atoms_eliminated_by_component = 0
    early_neg_rejected = False
    neg_graphs_evaluated = 0
    witness_cache_hit = False
    witness_invalidated = False
    witness_neg_index: int | None = None
    failure_kind: str | None = None
    obs_pair_key: str | None = None
    witness_cache: dict[str, int] = {}
    if use_witness_cache and pos_graphs and neg_graphs:
        obs_pair_key = _obs_collection_key(pos_graphs, in_rel) + ":" + _obs_collection_key(neg_graphs, in_rel)
        wc = getattr(learner, "_conj_witness_cache", None)
        if wc is None:
            wc = {}
            learner._conj_witness_cache = wc
        witness_cache = wc

    if pos_prefilter:
        eliminated_atoms: set[E] = set()
        passed_prereqs: set[E] = set()

        # Gate 1 (Cycle 79-81): Evaluate shared verified prerequisites BEFORE member atoms!
        # Supports static fan-in order (`"static"`) or dynamic remaining-coverage selection (`"dynamic"`).
        if use_prereq_screening and shared_prereqs and pos_graphs:
            if prereq_selection == "dynamic":
                pending_prereqs = list(shared_prereqs)
                dirty_rank = False
                while pending_prereqs:
                    if dirty_rank:
                        # Re-select highest remaining-coverage prerequisite after a rejection!
                        best_idx = -1
                        best_key: tuple[int, int, str] | None = None
                        for pi, (pp, pm) in enumerate(pending_prereqs):
                            if pp in passed_prereqs or pp in eliminated_atoms:
                                continue
                            cov = len(pm - eliminated_atoms)
                            if cov < 2:
                                continue
                            pk = (-cov, _rel_ast_size(pp), pp.pretty())
                            if best_key is None or pk < best_key:
                                best_key = pk
                                best_idx = pi
                        if best_idx < 0:
                            break
                        p, members = pending_prereqs.pop(best_idx)
                        dirty_rank = False
                    else:
                        p, members = pending_prereqs.pop(0)
                    if p in passed_prereqs or p in eliminated_atoms:
                        continue
                    if len(members - eliminated_atoms) < 2:
                        continue
                    prereqs_evaluated += 1
                    p_ok = True
                    for ns, es in pos_graphs:
                        if not eval_rel_expr(p, {in_rel: es}, ns):
                            p_ok = False
                            break
                    if not p_ok:
                        newly_excl = (members & atom_set) - eliminated_atoms
                        atoms_excluded_by_prereq += len(newly_excl)
                        eliminated_atoms |= members
                        eliminated_atoms.add(p)
                        dirty_rank = True
                    else:
                        passed_prereqs.add(p)
            else:
                for p, members in shared_prereqs:
                    if p in passed_prereqs or p in eliminated_atoms:
                        continue
                    if len(members - eliminated_atoms) < 2:
                        continue
                    prereqs_evaluated += 1
                    p_ok = True
                    for ns, es in pos_graphs:
                        if not eval_rel_expr(p, {in_rel: es}, ns):
                            p_ok = False
                            break
                    if not p_ok:
                        newly_excl = (members & atom_set) - eliminated_atoms
                        atoms_excluded_by_prereq += len(newly_excl)
                        eliminated_atoms |= members
                        eliminated_atoms.add(p)
                    else:
                        passed_prereqs.add(p)

        # Gate 3 (Cycle 79-80): Evaluate primitive/smaller atoms first so compounds derive B(A & C) = B(A) & B(C)!
        # Skip already-excluded family members via set difference when prerequisites rejected them!
        active_ordered = (
            [a for a in ordered_atoms if a not in eliminated_atoms]
            if not eliminated_atoms
            else sorted(
                (atom_set - eliminated_atoms),
                key=lambda a: (len(_extract_conjuncts(a.args[1])) if a.op == "SUBSET" else 1, _rel_ast_size(a), a.pretty())
                if derive_compound_bits
                else (0, 0, a.pretty()),
            )
        )
        derived_comp_map: dict[E, tuple[E, ...]] = {}
        pos_survivors_set: set[E] = set()
        for a in active_ordered:
            comps = atom_comps_map.get(a) if derive_compound_bits else None
            if comps is not None:
                if any(c in eliminated_atoms for c in comps):
                    eliminated_atoms.add(a)
                    atoms_eliminated_by_component += 1
                    continue
                if all(c in pos_survivors_set for c in comps):
                    derived_comp_map[a] = comps
                    pos_survivors_set.add(a)
                    atom_bits[a] = full_pos_mask
                    filtered_atoms.append(a)
                    atoms_derived_from_components += 1
                    continue
            if a in passed_prereqs:
                pos_survivors_set.add(a)
                atom_bits[a] = full_pos_mask
                filtered_atoms.append(a)
                continue
            atoms_evaluated_on_pos += 1
            pos_ok = True
            for ns, es in pos_graphs:
                if not eval_rel_expr(a, {in_rel: es}, ns):
                    pos_ok = False
                    break
            if not pos_ok:
                eliminated_atoms.add(a)
                atoms_eliminated_by_pos += 1
                continue
            pos_survivors_set.add(a)
            atom_bits[a] = full_pos_mask
            filtered_atoms.append(a)

        # Keep primitive atoms evaluated before derived compounds during negative evaluation
        base_neg_atoms = [a for a in filtered_atoms if a not in derived_comp_map]
        derived_neg_atoms = [a for a in filtered_atoms if a in derived_comp_map]

        if not filtered_atoms:
            failure_kind = "no_positive_survivor"
        elif early_neg_reject and neg_graphs:
            # Determine negative-observation evaluation order
            neg_indices = list(range(len(neg_graphs)))
            if neg_order == "random":
                from random import Random as _Rand
                _Rand(neg_seed).shuffle(neg_indices)
            cached_w = witness_cache.get(obs_pair_key) if (use_witness_cache and obs_pair_key is not None and neg_order == "witness_first") else None
            if cached_w is not None and 0 <= cached_w < len(neg_graphs):
                neg_indices.remove(cached_w)
                neg_indices.insert(0, cached_w)
            for j in neg_indices:
                ns, es = neg_graphs[j]
                neg_graphs_evaluated += 1
                covered_by_all = True
                bit = 1 << (n_pos + j)
                for a in base_neg_atoms:
                    if eval_rel_expr(a, {in_rel: es}, ns):
                        atom_bits[a] |= bit
                    else:
                        covered_by_all = False
                # Derive compound truth value via exact bitwise AND over component bits (ZERO eval_rel_expr!)
                for a in derived_neg_atoms:
                    if all(atom_bits[c] & bit for c in derived_comp_map[a]):
                        atom_bits[a] |= bit
                    else:
                        covered_by_all = False
                if covered_by_all:
                    early_neg_rejected = True
                    witness_neg_index = j
                    failure_kind = "conjunction_witness_impossible"
                    if cached_w is not None and j == cached_w:
                        witness_cache_hit = True
                    if use_witness_cache and obs_pair_key is not None:
                        if len(witness_cache) >= 256:
                            witness_cache.pop(next(iter(witness_cache)))
                        witness_cache[obs_pair_key] = j
                    filtered_atoms = []
                    break
                elif cached_w is not None and j == cached_w:
                    # A newly acquired atom falsified the cached witness — automatically invalidate!
                    witness_invalidated = True
                    witness_cache.pop(obs_pair_key, None)
        else:
            for a in base_neg_atoms:
                b = full_pos_mask
                for j, (ns, es) in enumerate(neg_graphs):
                    if eval_rel_expr(a, {in_rel: es}, ns):
                        b |= (1 << (n_pos + j))
                atom_bits[a] = b
            for a in derived_neg_atoms:
                b = full_pos_mask
                for c in derived_comp_map[a]:
                    b &= atom_bits[c]
                atom_bits[a] = b
            neg_graphs_evaluated = len(neg_graphs)
    else:
        all_obs = list(pos_graphs) + list(neg_graphs)
        for a in atom_exprs:
            b = 0
            for i, (ns, es) in enumerate(all_obs):
                if eval_rel_expr(a, {in_rel: es}, ns):
                    b |= (1 << i)
            atom_bits[a] = b
        filtered_atoms = list(atom_exprs)
        neg_graphs_evaluated = len(neg_graphs)

    total_cands = 0
    pruned_count = 0
    candidate_exams = 0
    used_implications: list[tuple[str, str]] = []
    seen_used: set[tuple[str, str]] = set()
    matched_conj: tuple[E, ...] | None = None

    # Also check single-atom representatives (`k=1`) so pruning `A & B` NEVER hides `A` (Cycle 75-77!)
    for a in filtered_atoms:
        total_cands += 1
        candidate_exams += 1
        if (atom_bits[a] & full_pos_mask) == full_pos_mask and (atom_bits[a] >> n_pos) == 0:
            if verify_graphs is None or all(
                eval_rel_expr(a, {in_rel: es}, ns) == want
                for ns, es, want in verify_graphs
            ):
                matched_conj = (a,)
                break

    if matched_conj is None:
        for k in range(2, min(max_arity, len(filtered_atoms)) + 1):
            for comb in combinations(filtered_atoms, k):
                total_cands += 1
                if use_implication_pruning and norm_implies:
                    cset = set(comb)
                    redundant_pair = None
                    for a in comb:
                        hit_gs = norm_implies.get(a, ())
                        for b in hit_gs:
                            if b in cset and b != a:
                                redundant_pair = (a.pretty(), b.pretty())
                                break
                        if redundant_pair is not None:
                            break
                    if redundant_pair is not None:
                        pruned_count += 1
                        if redundant_pair not in seen_used:
                            seen_used.add(redundant_pair)
                            used_implications.append(redundant_pair)
                        continue
                candidate_exams += 1
                m = atom_bits[comb[0]]
                for a in comb[1:]:
                    m &= atom_bits[a]
                if (m & full_pos_mask) == full_pos_mask and (m >> n_pos) == 0:
                    if verify_graphs is None or all(
                        all(eval_rel_expr(a, {in_rel: es}, ns) for a in comb) == want
                        for ns, es, want in verify_graphs
                    ):
                        matched_conj = comb
                        break
            if matched_conj is not None:
                break

    # Real promotion into authoritative `graph.lib` + `dep_ledger` (Cycle 76 feedback loop!)
    comb_expr: E | None = None
    promoted_token_id: str | None = None
    promotion_status: str | None = None
    discovery_report: dict[str, Any] | None = None
    construction_certs_added = 0
    composed_certs_added = 0
    if matched_conj is not None and len(matched_conj) >= 1 and pos_graphs and neg_graphs:
        all_subset = all(a.op == "SUBSET" and a.args[0] == matched_conj[0].args[0] for a in matched_conj)
        if all_subset and len(matched_conj) >= 2:
            rhs_acc = matched_conj[-1].args[1]
            for a in reversed(matched_conj[:-1]):
                rhs_acc = E("INTER", (a.args[1], rhs_acc))
            comb_expr = canon_rel_expr(E("SUBSET", (matched_conj[0].args[0], rhs_acc)))
        elif len(matched_conj) == 1:
            comb_expr = matched_conj[0]
        if promote and comb_expr is not None:
            from concept.tokens.recursive_library import digest
            def _collect_vars(e: E) -> set[str]:
                if e.op == "REL":
                    return {str(e.args[0])}
                out_v: set[str] = set()
                for arg in e.args:
                    if isinstance(arg, E):
                        out_v |= _collect_vars(arg)
                return out_v
            pnames = tuple(sorted(_collect_vars(comb_expr)))
            ident = (comb_expr.pretty(), *pnames, scope) if scope else (comb_expr.pretty(), *pnames)
            tid = "tok:rel:" + digest(ident)
            existing = lib.tokens.get(tid)
            # Cycle 77 fix: prevent duplicate registration of canonically identical tokens under custom IDs!
            if existing is None and dedup_canonical:
                for etid, etok in lib.tokens.items():
                    if learner.graph.domains.get(etid) != "relation" or not lib.authorized(etid):
                        continue
                    if ledger is not None and ledger.scopes.get(etid, "") != scope:
                        continue
                    if etok.param_names == pnames and canon_rel_expr(etok.template) == comb_expr:
                        tid = etid
                        existing = etok
                        break
            if existing is not None:
                if lib.authorized(tid):
                    existing.validation_count += len(pos_graphs)
                    promoted_token_id = tid
                    promotion_status = "resolved_by_reuse"
                else:
                    promotion_status = "blocked_refuted"
            else:
                _register_relation(learner, tid, comb_expr, pnames, "conj_synthesis",
                                   len(pos_graphs), scope, ())
                ledger = learner.dep_ledger
                promoted_token_id = tid
                promotion_status = "promoted"
            if inherit_construction_certs and promoted_token_id is not None and promotion_status == "promoted" and len(matched_conj) >= 2:
                construction_certs_added, composed_certs_added = _record_construction_inherited_certs(
                    learner, promoted_token_id, comb_expr, matched_conj, scope,
                )
            if use_org_cache and promoted_token_id is not None and promotion_status == "promoted":
                _try_incremental_org_leaf_add(learner, promoted_token_id, scope, in_rel, org_rev)
            should_disc = (
                discover_after_promote
                and promoted_token_id is not None
                and promotion_status != "blocked_refuted"
                and (promotion_status == "promoted" or force_discover_on_reuse)
            )
            if should_disc:
                discovery_report = discover_semantic_prerequisites(
                    learner,
                    scope=scope,
                    strategy="requirement_conditioned",
                    counterexample_graphs=counterexample_graphs or (list(pos_graphs) + list(neg_graphs)),
                    max_goals=16,
                    max_proof_attempts=max_proof_attempts,
                    max_internal_prover_calls=max_internal_prover_calls,
                    include_converse_orientations=include_converse_orientations,
                    match_live_atoms_only=match_live_atoms_only,
                    retain=True,
                )

    if matched_conj is None and failure_kind is None:
        failure_kind = "arity_or_search_unresolved"

    out_syn: dict[str, Any] = {
        "status": "resolved_by_conjunction_synthesis" if matched_conj is not None else "unresolved",
        "failure_kind": failure_kind,
        "early_neg_rejected": early_neg_rejected,
        "neg_graphs_evaluated": neg_graphs_evaluated,
        "witness_neg_index": witness_neg_index,
        "witness_cache_hit": witness_cache_hit,
        "witness_invalidated": witness_invalidated,
        "conjunction": [a.pretty() for a in matched_conj] if matched_conj is not None else None,
        "combined_expr": comb_expr.pretty() if comb_expr is not None else None,
        "promoted_token_id": promoted_token_id,
        "promotion_status": promotion_status,
        "atoms_available": len(atom_exprs),
        "atoms_eliminated_by_pos": atoms_eliminated_by_pos,
        "prereqs_evaluated": prereqs_evaluated,
        "atoms_excluded_by_prereq": atoms_excluded_by_prereq,
        "atoms_evaluated_on_pos": atoms_evaluated_on_pos,
        "atoms_derived_from_components": atoms_derived_from_components,
        "atoms_eliminated_by_component": atoms_eliminated_by_component,
        "construction_certs_added": construction_certs_added,
        "composed_certs_added": composed_certs_added,
        "org_cache_hit": org_cache_hit,
        "total_candidates": total_cands,
        "pruned_by_implication": pruned_count,
        "candidate_exams": candidate_exams,
        "used_implications": used_implications,
        "use_implication_pruning": use_implication_pruning,
        "epistemic_basis": "empirically_supported" if verify_graphs is None else "audit_verified_empirical",
    }
    if discovery_report is not None:
        out_syn["discovery"] = discovery_report
    return out_syn


def _promote_rel_token(
    learner: Any,
    expr: E,
    rel_name: str,
    support_graphs: int,
    episode_id: str | None = None,
    dependencies: tuple[str, ...] = (),
    provenance_prefix: str = "autonomous_rel",
    scope: str = "",
) -> tuple[str | None, bool, str]:
    """Promote a relational property or construction into `learner.graph.lib`.

    Returns `(token_id_or_None, created_new, status)` where `status` is one of:
    `"created" | "existing_valid" | "blocked_refuted"`.
    Refuted/contradicted/invalidated tokens are NEVER returned as successful synthesis!
    """
    from concept.tokens.recursive_library import digest
    ek = expr.pretty()
    identity = (ek, rel_name, scope) if scope else (ek, rel_name)
    tid = f"tok:rel:{digest(identity)}"
    lib = learner.graph.lib
    tok = lib.tokens.get(tid)
    if tok is not None:
        if tok.template != expr or tok.param_names != (rel_name,) or not lib.authorized(tid):
            return None, False, "blocked_refuted"
        tok.validation_count += support_graphs
        return tid, False, "existing_valid"
    _register_relation(learner, tid, expr, (rel_name,), f"{provenance_prefix}:{episode_id or 'stream'}",
                       support_graphs, scope, dependencies)
    return tid, True, "created"


def _register_relation(learner, tid, expr, params, provenance, support_graphs, scope, dependencies):
    """Commit a new relation after the caller has resolved identity and reuse."""
    from concept.tokens.cognitive_token_lib import CognitiveToken
    lib = learner.graph.lib
    learner.graph.validate_tree(expr, "relation", set(params))
    tok = CognitiveToken(
        immutable_id=tid,
        template=expr,
        param_names=params,
        provenance=provenance,
        dependencies=dependencies,
        epistemic_status="validated",
        validation_count=support_graphs,
    )
    learner.graph.lib.register(tok)
    learner.graph.domains[tid] = "relation"
    learner.graph.record_acquisition(tid)
    if learner.dep_ledger is None:
        learner.dep_ledger = DependencyLedger()
    if lib.ledger is not learner.dep_ledger:
        learner.dep_ledger.attach_library(lib)
    if scope:
        learner.dep_ledger.scopes[tid] = scope
    learner.dep_ledger.register(tid, "valid")
    for dep in dependencies:
        learner.dep_ledger.record_execution_dep(tid, dep)



def resolve_requirement(learner: Any, req: dict[str, Any]) -> dict[str, Any]:
    """Unified requirement-driven entry point enforcing one authoritative knowledge lifecycle."""
    if learner.dep_ledger is None:
        learner.dep_ledger = DependencyLedger()
        from concept.tokens.recursive_library import references
        for tid, token in learner.graph.lib.tokens.items():
            if token.epistemic_status == "validated" and token.validation_count:
                learner.dep_ledger.register(tid)
                for dep in references(token.template):
                    learner.dep_ledger.record_execution_dep(tid, dep)
    if learner.graph.lib.ledger is not learner.dep_ledger or learner.dep_ledger._authority_lib is not learner.graph.lib:
        learner.dep_ledger.attach_library(learner.graph.lib)

    scope = req.get("scope", "")
    if not isinstance(scope, str):
        raise ValueError("invalid_scope")

    def applicable(tok):
        return learner.dep_ledger.scopes.get(tok.immutable_id, "") == scope

    # 1. Contradictory / counterexample evidence -> auto-locate refuted tokens & revise!
    if "counterexample_graphs" in req and req.get("mode") not in ("discover_prerequisites", "select_applicable") and not req.get("discover_prerequisites") and not req.get("synthesize_conjunction"):
        target_rel_expr = req.get("target_rel_expr")
        in_rel = req.get("input_rel_name", "R")
        c_graphs = req["counterexample_graphs"]
        refuted_ids: list[str] = []
        exams = 0
        for tok in rel_tokens_in_lib(learner.graph, include_refuted=False):
            if tok.template.op != "SUBSET" or not applicable(tok):
                continue
            role_var = tok.param_names[0] if tok.param_names else "R"
            if role_var != in_rel and target_rel_expr is None:
                continue
            inst = subst_rel(tok.template, role_var, target_rel_expr) if target_rel_expr is not None else tok.template
            if target_rel_expr is None and role_var != in_rel:
                inst = subst_rel(tok.template, role_var, E("REL", (in_rel,)))
            exams += 1
            if any(not eval_rel_expr(inst, {in_rel: es}, ns) for ns, es in c_graphs):
                tok.epistemic_status = "refuted"
                refuted_ids.append(tok.immutable_id)
        if not refuted_ids:
            return {"status": "no_contradiction", "refuted": [], "exams": exams}
        rev = learner.dep_ledger._apply_grounding(refuted_ids)
        return {"status": "revised", "refuted": refuted_ids, "revision": rev, "exams": exams}

    # 2. Relational requirement -> integrity checks, reuse, generalized construction, or synthesis!
    if "pos_graphs" in req or "neg_graphs" in req:
        pos_graphs = req.get("pos_graphs") or []
        neg_graphs = req.get("neg_graphs") or []
        if not pos_graphs or not neg_graphs:
            return {"status": "unknown", "reason": "insufficient_evidence", "exams": 0}
        pos_keys = {(frozenset(ns), frozenset(es)) for ns, es in pos_graphs}
        neg_keys = {(frozenset(ns), frozenset(es)) for ns, es in neg_graphs}
        conflicts = pos_keys & neg_keys
        if conflicts:
            return {
                "status": "contradictory_evidence",
                "reason": "conflicting_graph_labels",
                "conflict_count": len(conflicts),
                "exams": 0,
            }

        target_rel_expr = req.get("target_rel_expr")
        in_rel = req.get("input_rel_name", "B" if target_rel_expr is not None else "R")
        claim_id = req.get("claim_id")

        if req.get("synthesize_conjunction"):
            return _synthesize_conjunction_guided(
                learner,
                pos_graphs,
                neg_graphs,
                scope=scope,
                in_rel=in_rel,
                max_arity=req.get("max_arity", 3),
                use_implication_pruning=req.get("use_implication_pruning", True),
                use_prereq_screening=req.get("use_prereq_screening", True),
                derive_compound_bits=req.get("derive_compound_bits", True),
                inherit_construction_certs=req.get("inherit_construction_certs", True),
                use_org_cache=req.get("use_org_cache", True),
                prereq_selection=req.get("prereq_selection", "static"),
                verify_graphs=req.get("verify_graphs"),
                promote=req.get("promote", False),
                discover_after_promote=req.get("discover_after_promote", False),
                counterexample_graphs=req.get("counterexample_graphs"),
                max_proof_attempts=req.get("max_proof_attempts", 24),
                max_internal_prover_calls=req.get("max_internal_prover_calls"),
                pos_prefilter=req.get("pos_prefilter", True),
                dedup_canonical=req.get("dedup_canonical", True),
                force_discover_on_reuse=req.get("force_discover_on_reuse", False),
            )
        from concept.tokens.recursive_library import digest
        validation = req.get("validation_graphs")
        if "validation_graphs" in req:
            if not validation or any(type(label) is not bool or
                    (frozenset(ns), frozenset(es)) in pos_keys | neg_keys
                    for ns, es, label in validation):
                return {"status": "failed_verification", "reason": "invalid_validation_partition", "exams": 0}
        # A reproducible reference to the supplied batch, not an independent proof.
        def observation(ns, es, label):
            return (sorted(ns), sorted(es), label)

        fingerprint = digest((
            sorted(observation(ns, es, label) for rows, label in
                   ((pos_graphs, True), (neg_graphs, False)) for ns, es in rows),
            sorted(observation(*example) for example in validation or ()),
        ))
        episode_id = f"{req.get('episode_id') or 'stream'}:{fingerprint}"

        active = [t for t in rel_tokens_in_lib(learner.graph, include_refuted=False) if t.template.op == "SUBSET" and applicable(t)]
        unary_props = [t for t in active if len(t.param_names) == 1]

        def fits(expr, validation=False):
            if validation:
                examples = req.get("validation_graphs")
                if examples is None:
                    return "validation_graphs" not in req
                return bool(examples) and all(
                    eval_rel_expr(expr, {in_rel: es}, ns) == label
                    for ns, es, label in examples
                )
            return all(eval_rel_expr(expr, {in_rel: es}, ns) == label
                       for group, label in ((pos_graphs, True), (neg_graphs, False))
                       for ns, es in group)

        def rejected():
            return {"status": "failed_verification", "exams": exams}

        has_2hop = False
        if unary_props:
            probe_expr = target_rel_expr if target_rel_expr is not None else E("REL", (in_rel,))
            has_2hop = any(
                len(eval_rel_expr(E("COMP", (probe_expr, probe_expr)), {in_rel: es}, ns)) > 0
                for ns, es in pos_graphs[:2]
            )
        ordered = sorted(
            unary_props,
            key=lambda t: (
                -(1 if (has_2hop and t.template.args[0].op == "COMP") else 0),
                -(1 if t.template.args[1].op == "REL" else 0),
                -t.validation_count,
                t.immutable_id,
            ),
        )
        exams = 0
        matched: list[Any] = []
        selected_expr = None
        for tok in ordered:
            role_var = tok.param_names[0] if tok.param_names else "R"
            inst = subst_rel(tok.template, role_var, target_rel_expr) if target_rel_expr is not None else (
                subst_rel(tok.template, role_var, E("REL", (in_rel,))) if role_var != in_rel else tok.template
            )
            exams += 1
            if fits(inst):
                matched.append(tok)
                if len(matched) == 1:
                    selected_expr = inst
        if matched:
            chosen = matched[0]
            if "validation_graphs" in req and not fits(selected_expr, True):
                return rejected()
            if claim_id:
                learner.dep_ledger.record_logical_support([chosen.immutable_id], claim_id)
            return {
                "status": "resolved_by_reuse",
                "token_id": chosen.immutable_id,
                "expr": chosen.template.pretty(),
                "matched_ids": [t.immutable_id for t in matched],
                "exams": exams,
            }

        max_depth = req.get("max_depth", 1)

        # 2b. Autonomous relational construction when target_rel_expr is omitted!
        if target_rel_expr is None and req.get("allow_construction", True) and max_depth >= 1 and unary_props:
            base_expr = E("REL", (in_rel,))
            base_key = base_expr.pretty()
            c_depth = req.get("construct_depth", req.get("max_depth", 2))
            derived_terms = [
                t for t in _generic_rel_terms(in_rel, max_depth=c_depth, max_nodes=4)
                if t.op != "ID" and t.pretty() != base_key
            ]
            # Finite prefix agreement is not proof of equivalence.
            exact_hits: list[tuple[E, Any, E]] = []
            for dterm in derived_terms:
                for tok in ordered:
                    inst = subst_rel(tok.template, tok.param_names[0], dterm)
                    exams += 1
                    if fits(inst):
                        exact_hits.append((dterm, tok, inst))
            hits = exact_hits
            if hits:
                def _expr_size(e: E) -> int:
                    return 1 + sum(_expr_size(a) for a in e.args if isinstance(a, E))
                hits.sort(key=lambda h: (_expr_size(h[0]), h[0].pretty(), h[1].immutable_id))
                dterm0, prop0, stmt0 = hits[0]
                if not fits(stmt0, True):
                    return rejected()
                c_tid, _, _ = _promote_rel_token(
                    learner, dterm0, in_rel, len(pos_graphs),
                    episode_id=episode_id, scope=scope, provenance_prefix="autonomous_construction",
                )
                if not c_tid:
                    return {"status": "blocked_refuted", "exams": exams}
                s_deps = tuple(x for x in (prop0.immutable_id, c_tid) if x is not None)
                s_tid, _, s_st = _promote_rel_token(
                    learner, stmt0, in_rel, len(pos_graphs),
                    episode_id=episode_id, scope=scope, dependencies=s_deps,
                    provenance_prefix="derived_property",
                )
                if s_st == "blocked_refuted":
                    return {"status": "blocked_refuted", "reason": "derived_statement_refuted", "exams": exams}
                if s_tid and c_tid:
                    learner.dep_ledger.record_logical_support([prop0.immutable_id, c_tid], s_tid)
                    learner.dep_ledger.record_discovery(prop0.immutable_id, c_tid)
                    if claim_id:
                        learner.dep_ledger.record_logical_support([s_tid], claim_id)
                return {
                    "status": "resolved_by_construction",
                    "token_id": prop0.immutable_id,
                    "construction_id": c_tid,
                    "construction_expr": dterm0.pretty(),
                    "statement_id": s_tid,
                    "statement_expr": stmt0.pretty(),
                    "expr": prop0.template.pretty(),
                    "separation": "exact",
                    "competing_constructions": [
                        {"construction": h[0].pretty(), "property": h[1].template.pretty()}
                        for h in hits[1:]
                    ],
                    "exams": exams,
                }

        # 2c. No existing property resolved the requirement -> synthesize from generic ExprNode algebra!
        target_name = in_rel
        synth_base = target_rel_expr if target_rel_expr is not None else E("REL", (target_name,))
        tk = synth_base.pretty()
        cands = [
            E("SUBSET", (t, E("REL", ("R",))))
            for t in _generic_rel_terms("R", max_depth=max_depth)
            if t.pretty() != "REL('R')" and t.op != "ID"
        ]
        found: list[tuple[str, E]] = []
        blocked_hits: list[str] = []
        for pred in cands:
            exams += 1
            inst = subst_rel(pred, "R", synth_base)
            if inst.args[0].pretty() == tk:
                continue
            if fits(inst):
                if not fits(inst, True):
                    return rejected()
                tid, _, st = _promote_rel_token(learner, pred, "R", len(pos_graphs), episode_id=episode_id, scope=scope)
                if st == "blocked_refuted":
                    blocked_hits.append(pred.pretty())
                    continue
                if tid is not None:
                    found.append((tid, pred))
                    break
        if found:
            tid0, expr0 = found[0]
            if claim_id:
                learner.dep_ledger.record_logical_support([tid0], claim_id)
            return {
                "status": "resolved_by_synthesis",
                "token_id": tid0,
                "expr": expr0.pretty(),
                "promoted_ids": [tid for tid, _ in found],
                "exams": exams,
            }
        if blocked_hits:
            return {
                "status": "blocked_refuted",
                "reason": "matching_property_was_refuted",
                "refuted_exprs": blocked_hits,
                "exams": exams,
            }
        return {"status": "unknown", "reason": "no_property_matched", "exams": exams}

    # 3. Functional (number / logic) requirement -> ordinary ConsolidatingLearner.solve + strict verification!
    if "demos" in req and "names" in req:
        from concept.quantitative.engine import MathError, eval_math_expr
        from concept.tokens.recursive_library import references, run_expression

        domain = req.get("domain", "number")
        demos = req["demos"]
        names = req["names"]
        held = req.get("held")
        expr, work = learner.solve(demos, names, domain=domain, excluded=req.get("excluded", frozenset()))
        if expr is None:
            return {"status": "unknown", "reason": "search_exhausted", "work": work.spent()}
        if not held:
            return {"status": "resolved_unverified", "expr": expr.pretty(), "work": work.spent()}

        verified = True
        fail_reason: str | None = None
        for env, expected in held:
            if domain == "number":
                got = eval_math_expr(expr, env, learner.graph.lib, _max_depth=64, _trusted=True)
                if isinstance(got, MathError):
                    verified = False
                    fail_reason = got.reason
                    break
            else:
                try:
                    got = run_expression(expr, env, learner.graph.lib, domain, trusted=True)
                except ValueError as exc:
                    verified = False
                    fail_reason = str(exc)
                    break
            if got != expected:
                verified = False
                fail_reason = f"expected_{expected}_got_{got}"
                break
        if not verified:
            return {
                "status": "failed_verification",
                "reason": fail_reason,
                "expr": expr.pretty(),
                "work": work.spent(),
            }

        identity = req.get("identity") or f"auto:{domain}:{len(learner.graph.sources) + 1}"
        if identity in learner.graph.sources:
            return {"status": "identity_conflict", "expr": expr.pretty(), "work": work.spent()}
        tid = learner.promote(identity, expr, names, held, domain=domain)
        if tid is not None:
            learner.dep_ledger.register(tid, "valid")
            for dep in references(expr):
                learner.dep_ledger.record_execution_dep(tid, dep)
            return {"status": "resolved_by_synthesis", "token_id": tid, "expr": expr.pretty(), "work": work.spent()}

        refs = [r for r in references(expr) if r in learner.graph.lib.tokens]
        if any(learner.graph.lib.tokens[r].epistemic_status in BLOCKED_EPISTEMIC_STATUSES for r in refs):
            return {"status": "blocked_untrusted", "expr": expr.pretty(), "work": work.spent()}
        if learner.events and learner.events[-1].get("kind") == "blocked_untrusted" and learner.events[-1].get("source") == identity:
            return {
                "status": "blocked_untrusted",
                "token_id": learner.events[-1]["token"],
                "expr": expr.pretty(),
                "work": work.spent(),
            }
        # Cycle 67 fix: canonical reuse emitted by `promote()` (e.g. ADD/MUL/OR expressions, not only CALL)
        if learner.events and learner.events[-1].get("kind") == "reused" and learner.events[-1].get("source") == identity:
            reused_tid = learner.events[-1]["token"]
            if learner.graph.lib.authorized(reused_tid):
                return {"status": "resolved_by_reuse", "token_id": reused_tid, "expr": expr.pretty(), "work": work.spent()}
        if expr.op == "CALL" and refs and learner.graph.lib.authorized(refs[0]):
            return {"status": "resolved_by_reuse", "token_id": refs[0], "expr": expr.pretty(), "work": work.spent()}
        return {"status": "rejected", "reason": "promotion_declined", "expr": expr.pretty(), "work": work.spent()}

    # 4. Autonomous prerequisite discovery + derived prerequisite-indexed selection (Cycle 69-73)
    if req.get("mode") == "discover_prerequisites":
        return discover_semantic_prerequisites(
            learner,
            scope=scope,
            strategy=req.get("strategy", "requirement_conditioned"),
            counterexample_graphs=req.get("counterexample_graphs"),
            candidate_goals=req.get("candidate_goals"),
            max_goals=req.get("max_goals", 40),
            max_proof_attempts=req.get("max_proof_attempts", 80),
            max_internal_prover_calls=req.get("max_internal_prover_calls"),
            max_direct_steps=req.get("max_direct_steps", 200),
            proof_strategy=req.get("proof_strategy", "helper_first"),
            min_group_size=req.get("min_group_size", 2),
            rng_seed=req.get("rng_seed", 7201),
            use_retained_composition=req.get("use_retained_composition", True),
            use_bridge_filtering=req.get("use_bridge_filtering", True),
            use_bitmask_signatures=req.get("use_bitmask_signatures", True),
            use_failed_proof_memory=req.get("use_failed_proof_memory", True),
            include_converse_orientations=req.get("include_converse_orientations", False),
            match_live_atoms_only=req.get("match_live_atoms_only", False),
            include_rel_lhs=req.get("include_rel_lhs", False),
            promote_discovered_goals=req.get("promote_discovered_goals", False),
            retain=req.get("retain", True),
            discovery_only_deps=req.get("discovery_only_deps", False),
            reflective_mode=req.get("reflective_mode", "off"),
        )

    if req.get("mode") == "select_applicable" or ("target_edges" in req and "env" in req and "nodes" in req):
        disc_report = None
        if req.get("discover_prerequisites"):
            disc_report = discover_semantic_prerequisites(
                learner,
                scope=scope,
                strategy=req.get("discovery_strategy", "requirement_conditioned"),
                counterexample_graphs=req.get("counterexample_graphs"),
                candidate_goals=req.get("candidate_goals"),
                max_goals=req.get("max_goals", 40),
                max_proof_attempts=req.get("max_proof_attempts", 80),
                max_internal_prover_calls=req.get("max_internal_prover_calls"),
                use_retained_composition=req.get("use_retained_composition", True),
                use_bridge_filtering=req.get("use_bridge_filtering", True),
                retain=req.get("retain", True),
            )
        use_fp = bool(req.get("use_fingerprint_validation", False))
        idx = get_cached_prereq_index(learner, scope=scope, use_fingerprint=use_fp)
        use_guards = req.get("use_guards", True)
        econ_est = None
        econ_ctx = None
        if req.get("adaptive_guard") and idx.get("semantic_groups"):
            econ_est = getattr(learner, "_guard_econ_est", None)
            if econ_est is None:
                econ_est = ContextGuardEstimator()
                learner._guard_econ_est = econ_est
            econ_ctx = (scope, sum(len(g["members"]) for g in idx["semantic_groups"]))
            use_guards = econ_est.choose_use_guard(econ_ctx)
        res = query_prereq_index(
            idx,
            learner.graph.lib,
            req["target_edges"],
            req["env"],
            req["nodes"],
            target_var=req.get("target_var", "X"),
            ledger=learner.dep_ledger,
            scope=scope,
            use_guards=use_guards,
            goal=req.get("goal"),
            strict_bindings=req.get("strict_bindings", True),
            shared_eval=req.get("shared_eval", True),
        )
        # Gate 4: Autonomous bounded discovery triggered by recurring observed selection cost (zero explicit call!)
        if (
            req.get("auto_discover_on_cost")
            and not req.get("disable_auto_discovery", False)
            and disc_report is None
            and not idx.get("semantic_groups")
            and idx.get("token_count", 0) >= 3
        ):
            ad_state = getattr(learner, "_auto_disc_state", None)
            if ad_state is None:
                ad_state = {}
                learner._auto_disc_state = ad_state
            st_key = scope
            rec = ad_state.setdefault(st_key, {"cum_ops": 0, "last_rev": -1})
            rec["cum_ops"] += (
                res.get("covered_eval_ops", 0)
                + res.get("uncovered_eval_ops", 0)
                + (res.get("leaf_checks", 0) if req.get("count_leaf_checks_in_cost", True) else 0)
            )
            thresh = req.get("discovery_cost_threshold", 150)
            cur_rev = getattr(learner.graph.lib, "_rev", 0)
            if rec["cum_ops"] >= thresh and rec["last_rev"] != cur_rev:
                rec["last_rev"] = cur_rev
                disc_report = discover_semantic_prerequisites(
                    learner,
                    scope=scope,
                    strategy="requirement_conditioned",
                    counterexample_graphs=req.get("observed_graphs"),
                    reflective_mode=req.get("reflective_mode", "off"),
                    max_goals=req.get("max_goals", 16),
                    max_proof_attempts=req.get("max_proof_attempts", 24),
                    max_internal_prover_calls=req.get("max_internal_prover_calls", 24),
                    include_rel_lhs=req.get("include_rel_lhs", False),
                    promote_discovered_goals=req.get("promote_discovered_goals", False),
                    retain=True,
                )
                res["auto_discovery_triggered"] = True
        if econ_est is not None and econ_ctx is not None:
            econ_est.observe(
                econ_ctx,
                used_guard=use_guards,
                rejected=bool(res.get("guard_rejected_groups")),
                guard_ops=res.get("guard_eval_ops", 0),
                covered_ops=res.get("covered_eval_ops", 0),
            )
            res["adaptive_used_guard"] = use_guards
        if disc_report is not None:
            res["discovery"] = disc_report
        return res

    return {"status": "unknown", "reason": "unrecognized_requirement"}


# ---------------------------------------------------------------------------
# Cycle 69 — Derived, Non-Authoritative Prerequisite Decomposition & Trie
# ZERO hardcoded `X <= ID` guards; ZERO researcher-supplied `rule_words`!
# ---------------------------------------------------------------------------

def _extract_conjuncts(expr: E) -> list[E]:
    if expr.op == "INTER":
        return _extract_conjuncts(expr.args[0]) + _extract_conjuncts(expr.args[1])
    return [expr]


def _flatten_comp(expr: E) -> list[E]:
    if expr.op == "COMP":
        return _flatten_comp(expr.args[0]) + _flatten_comp(expr.args[1])
    return [expr]


def _is_step_atom(e: E) -> bool:
    return e.op == "REL" or (e.op == "CONV" and e.args[0].op == "REL")


def _prereq_index_fingerprint(graph: Any, scope: str) -> tuple[Any, ...]:
    """Exact lightweight state fingerprint so cached derived index never goes stale."""
    ledger = getattr(graph.lib, "ledger", None)
    items = []
    for tid in sorted(graph.lib.tokens):
        if graph.domains.get(tid) != "relation":
            continue
        tok = graph.lib.tokens[tid]
        sc = ledger.scopes.get(tid, "") if ledger is not None else ""
        if sc != scope:
            continue
        items.append((tid, tok.epistemic_status, graph.lib.authorized(tid), tok.template.pretty(), tok.param_names))
    return (scope, tuple(items))


def _prereq_index_rev_key(learner: Any, scope: str) -> tuple[Any, ...]:
    """O(1) revision-gated cache key using existing authoritative mutation counters (Cycle 71)."""
    lib = learner.graph.lib
    ledger = getattr(learner, "dep_ledger", None)
    return (
        scope,
        getattr(lib, "_rev", -1),
        getattr(ledger, "_rev", -1) if ledger is not None else -1,
        getattr(learner.graph, "_domains_rev", -1),
    )


def get_cached_prereq_index(learner: Any, *, scope: str = "", use_fingerprint: bool = False) -> dict[str, Any]:
    """Reuse derived `build_prereq_index()` in O(1) via authoritative mutation counters.

    Pass `use_fingerprint=True` strictly for Cycle 70 O(N) ablation comparisons.
    """
    key = _prereq_index_fingerprint(learner.graph, scope) if use_fingerprint else _prereq_index_rev_key(learner, scope)
    cache = getattr(learner, "_prereq_index_cache", None)
    if cache is None:
        cache = {}
        learner._prereq_index_cache = cache
    cache_slot = (scope, use_fingerprint)
    hit = cache.get(cache_slot)
    if hit is not None and hit[0] == key:
        return hit[1]
    idx = build_prereq_index(learner.graph, scope=scope)
    cache[cache_slot] = (key, idx)
    return idx


def _build_semantic_groups(
    all_candidates: list[tuple[str, E, tuple[str, ...]]],
    lib: Any,
    ledger: Any,
    scope: str,
) -> tuple[list[dict[str, Any]], set[str], dict[str, set[E]]]:
    """Automatically derive disjoint semantic guard groups from verified retained `proof_certs`!

    ZERO hardcoded `TRANS` group: groups are formed strictly from retained verified implications.
    Also returns `(groups, grouped_tids, implies_map)` where `implies_map[tid] = {canon_goal, ...}`
    covers ALL authorized relation tokens for goal-relevance separation.
    """
    implies_map: dict[str, set[E]] = defaultdict(set)
    if ledger is None or not getattr(ledger, "proof_certs", None):
        return [], set(), implies_map

    cand_by_tid = {tid: (tid, ct, pnames) for tid, ct, pnames in all_candidates}
    by_goal_var: dict[tuple[E, str], list[str]] = defaultdict(list)

    for c in ledger.proof_certs:
        if c.get("status", "verified") != "verified":
            continue
        pid = c.get("premise_id")
        if pid not in cand_by_tid or not lib.authorized(pid):
            continue
        if c.get("scope", "") != scope or ledger.scopes.get(pid, "") != scope:
            continue
        pdeps = tuple(c.get("proof_deps", ()))
        if any(d not in lib.tokens or not lib.authorized(d) for d in pdeps):
            continue
        try:
            goal_c = canon_rel_expr(decode(c["goal"]))
            _, ct, pnames = cand_by_tid[pid]
            if "canon_premise" in c and canon_rel_expr(decode(c["canon_premise"])) != ct:
                continue
        except Exception:
            continue
        implies_map[pid].add(goal_c)
        if len(pnames) == 1:
            gvar = pnames[0]
            if pid not in by_goal_var[(goal_c, gvar)]:
                by_goal_var[(goal_c, gvar)].append(pid)

    # Greedily select largest disjoint semantic groups (min 2 members), smallest goal AST on ties
    used: set[str] = set()
    groups: list[dict[str, Any]] = []
    ranked = sorted(
        by_goal_var.items(),
        key=lambda kv: (-len(kv[1]), len(kv[0][0].pretty()), kv[0][0].pretty()),
    )
    for (goal_c, gvar), tids in ranked:
        avail = [t for t in tids if t not in used]
        if len(avail) >= 2:
            groups.append({
                "goal": goal_c,
                "goal_var": gvar,
                "members": [cand_by_tid[t] for t in avail],
            })
            used.update(avail)

    return groups, used, implies_map


def build_prereq_index(graph: Any, *, scope: str = "") -> dict[str, Any]:
    """Automatically derive common guards + prefix trie + proof-backed semantic groups + fallback.

    Cycle 70-71: NEVER silently drop authorized relational predicates; derive semantic guard groups
    automatically from verified `ledger.proof_certs` (ZERO hardcoded `TRANS`!).
    """
    memo: dict[E, E] = {}
    chain_entries: list[tuple[str, str, list[E]]] = []  # (tid, lhs_var, conjuncts)
    fallback_full: list[tuple[str, E, tuple[str, ...]]] = []  # (tid, canon_template, param_names)
    all_auth_rel: list[tuple[str, E, tuple[str, ...]]] = []
    ledger = getattr(graph.lib, "ledger", None)
    for tid, tok in sorted(graph.lib.tokens.items()):
        if graph.domains.get(tid) != "relation":
            continue
        if not graph.lib.authorized(tid):
            continue
        if ledger is not None and ledger.scopes.get(tid, "") != scope:
            continue
        ct = canon_rel_expr(tok.template, memo)
        all_auth_rel.append((tid, ct, tok.param_names))
        if ct.op == "SUBSET" and ct.args[0].op == "REL":
            conjs = _extract_conjuncts(ct.args[1])
            chain_entries.append((tid, ct.args[0].args[0], conjs))
        else:
            fallback_full.append((tid, ct, tok.param_names))

    total_count = len(all_auth_rel)
    if not total_count:
        return {
            "common_guards": [], "trie": {}, "fallback": [], "fallback_full": [],
            "semantic_groups": [], "uncovered_fallback_full": [], "implies_map": {},
            "token_count": 0, "lhs_var": "X",
        }

    # Build proof-backed semantic groups over ALL authorized relation tokens (incl. bare REL(R)
    # predicates like empty/corefl when they carry verified proof certificates!)
    sem_groups, grouped_tids, implies_map = _build_semantic_groups(all_auth_rel, graph.lib, ledger, scope)
    chain_entries = [e for e in chain_entries if e[0] not in grouped_tids]
    uncovered_fb = [e for e in fallback_full if e[0] not in grouped_tids]

    if not chain_entries:
        return {
            "common_guards": [], "trie": {}, "fallback": [], "fallback_full": fallback_full,
            "semantic_groups": sem_groups, "uncovered_fallback_full": uncovered_fb, "implies_map": implies_map,
            "token_count": total_count, "lhs_var": "R",
        }

    # Only derive common guards across `chain_entries` sharing the same lhs_var!
    lhs_var = chain_entries[0][1]
    same_lhs = [(tid, lv, conjs) for tid, lv, conjs in chain_entries if lv == lhs_var]
    other_lhs = [(tid, lv, conjs) for tid, lv, conjs in chain_entries if lv != lhs_var]

    common_keys = set.intersection(*({c.pretty() for c in conjs} for _, _, conjs in same_lhs)) if same_lhs else set()
    first_by_key = {c.pretty(): c for c in same_lhs[0][2]} if same_lhs else {}
    common_guards = [first_by_key[k] for k in sorted(common_keys)]

    trie: dict[Any, Any] = {}
    fallback: list[tuple[str, str, list[E]]] = []  # (tid, own_lhs_var, conjuncts)
    for tid, lv, conjs in same_lhs:
        rem = [c for c in conjs if c.pretty() not in common_keys]
        if len(rem) == 1:
            steps = _flatten_comp(rem[0])
            if steps and all(_is_step_atom(s) for s in steps):
                node = trie
                for s in steps:
                    node = node.setdefault(s, {})
                node.setdefault("__tids__", []).append(tid)
                continue
        fallback.append((tid, lv, rem))

    # Any chain entry with a DIFFERENT lhs_var goes cleanly to general fallback (never inherits first lhs_var!)
    for tid, lv, conjs in other_lhs:
        fallback.append((tid, lv, conjs))

    return {
        "common_guards": common_guards,
        "trie": trie,
        "fallback": fallback,
        "fallback_full": fallback_full,
        "semantic_groups": sem_groups,
        "uncovered_fallback_full": uncovered_fb,
        "implies_map": implies_map,
        "token_count": total_count,
        "lhs_var": lhs_var,
    }


def query_prereq_index(
    index: dict[str, Any],
    lib: Any,
    target_edges: set[tuple[Any, Any]],
    env: dict[str, set[tuple[Any, Any]]],
    nodes: set[Any],
    *,
    target_var: str = "X",
    ledger: Any = None,
    scope: str = "",
    use_guards: bool = True,
    goal: E | None = None,
    strict_bindings: bool = True,
    shared_eval: bool = True,
) -> dict[str, Any]:
    """Multi-source, authorization-checked progressive query over a derived prerequisite index.

    Cycle 71-72 additions:
      - Evaluates proof-derived `semantic_groups` automatically (zero hardcoded `TRANS`), tracking
        actual `guard_rejected_groups`, `semantic_excluded_count`, and isolated marginal op counts.
      - Consistent binding contract: checks conflicting `target_var`, reads `full_env` inside trie
        adjacency (fixes self-referential prerequisite bug), and reports missing bindings explicitly
        instead of silently treating unresolved bindings as False.
      - When `goal` is supplied, separates `relevant` from `applicable_but_irrelevant` without
        dropping full `applicable` parity.
    """
    if strict_bindings and target_var in env and env[target_var] != target_edges:
        return {
            "status": "conflicting_binding",
            "applicable": [],
            "vacuous": not target_edges,
            "guard_checks": 0, "step_evals": 0, "leaf_checks": 0, "auth_checks": 0,
            "semantic_excluded_count": 0, "guard_rejected_groups": [],
            "missing_bindings": [],
        }
    if not index["token_count"]:
        out0: dict[str, Any] = {
            "applicable": [], "vacuous": not target_edges,
            "guard_checks": 0, "step_evals": 0, "leaf_checks": 0, "auth_checks": 0,
            "semantic_excluded_count": 0, "guard_rejected_groups": [],
        }
        if goal is not None:
            out0["relevant"] = []
            out0["applicable_but_irrelevant"] = []
        return out0

    guard_checks = 0
    step_evals = 0
    leaf_checks = 0
    auth_checks = 0
    semantic_excluded_count = 0
    guard_rejected_groups: list[str] = []
    missing_bindings: list[str] = []
    guard_eval_ops = 0
    covered_eval_ops = 0
    uncovered_eval_ops = 0
    lhs_var = index["lhs_var"]
    full_env = {**env, lhs_var: target_edges}
    if target_var != lhs_var:
        full_env[target_var] = target_edges

    def _free_rel_vars(e: E) -> set[str]:
        if e.op == "REL":
            return {str(e.args[0])}
        out_v: set[str] = set()
        for a in e.args:
            if isinstance(a, E):
                out_v |= _free_rel_vars(a)
        return out_v

    # 1. Check automatically derived common guards ONLY for trie/same-lhs entries — NEVER drop fallback_full!
    common_guards: list[E] = index["common_guards"]
    trie_rejected_by_guard: str | None = None
    if use_guards and common_guards:
        for g in common_guards:
            guard_checks += 1
            guard_eval_ops += 1
            g_pred = E("SUBSET", (E("REL", (lhs_var,)), g))
            miss = [v for v in sorted(_free_rel_vars(g_pred)) if v not in full_env]
            if miss and strict_bindings:
                missing_bindings.extend(miss)
                trie_rejected_by_guard = None
                continue
            if not eval_rel_expr(g_pred, full_env, nodes):
                trie_rejected_by_guard = g_pred.pretty()
                break

    def _authorized_ok(tid: str) -> bool:
        nonlocal auth_checks
        auth_checks += 1
        if not lib.authorized(tid):
            return False
        if ledger is not None and ledger.scopes.get(tid, "") != scope:
            return False
        return True

    def _guards_hold_all() -> bool:
        if not common_guards:
            return True
        for g in common_guards:
            if not eval_rel_expr(E("SUBSET", (E("REL", (lhs_var,)), g)), full_env, nodes):
                return False
        return True

    # Build adjacency maps per step atom lazily from `full_env` (fixes self-referential target_var bug!)
    adj_cache: dict[E, dict[Any, list[Any]]] = {}
    def _adj(atom: E) -> dict[Any, list[Any]] | None:
        cached = adj_cache.get(atom)
        if cached is not None:
            return cached
        rname = atom.args[0] if atom.op == "REL" else atom.args[0].args[0]
        if rname not in full_env:
            if strict_bindings:
                if rname not in missing_bindings:
                    missing_bindings.append(str(rname))
                return None
            edges_src: Any = ()
        else:
            edges_src = full_env[rname]
        m: dict[Any, list[Any]] = defaultdict(list)
        if atom.op == "REL":
            for s, d in edges_src:
                m[s].append(d)
        elif atom.op == "CONV":
            for s, d in edges_src:
                m[d].append(s)
        adj_cache[atom] = m
        return m

    applicable: list[str] = []
    # Track ALL (src, dst) pairs in target_edges — fixes Cycle 68's single-start-node defect!
    pairs = tuple(sorted(target_edges, key=lambda p: (repr(p[0]), repr(p[1]))))
    init_state = {p[0]: {p[0]} for p in pairs}

    def _check_node(node: dict[str, Any], state: dict[Any, set[Any]]) -> None:
        nonlocal step_evals, leaf_checks
        tids = node.get("__tids__")
        if tids:
            for tid in tids:
                leaf_checks += 1
                if not _authorized_ok(tid):
                    continue
                if not use_guards and not _guards_hold_all():
                    continue
                if all(dst in state[src] for src, dst in pairs):
                    applicable.append(tid)
        for key, child in node.items():
            if key == "__tids__":
                continue
            step_evals += 1
            if not pairs:
                _check_node(child, state)
                continue
            am = _adj(key)
            if am is None:
                continue
            nxt_state: dict[Any, set[Any]] = {}
            ok = True
            for src, cur_set in state.items():
                ns = set()
                for u in cur_set:
                    for v in am.get(u, ()):
                        ns.add(v)
                if not ns:
                    ok = False
                    break
                nxt_state[src] = ns
            if ok:
                _check_node(child, nxt_state)

    if index["trie"] and trie_rejected_by_guard is None:
        _check_node(index["trie"], init_state)

    # Check fallback tokens whose prerequisites did not fit a pure COMP chain (using EACH token's own lhs_var!)
    for tid, own_lv, rem in index["fallback"]:
        if own_lv == lhs_var and trie_rejected_by_guard is not None:
            continue
        leaf_checks += 1
        if not _authorized_ok(tid):
            continue
        if own_lv == lhs_var and not use_guards and not _guards_hold_all():
            continue
        fb_env = {**full_env, own_lv: target_edges} if own_lv not in full_env else full_env
        if all(eval_rel_expr(E("SUBSET", (E("REL", (own_lv,)), c)), fb_env, nodes) for c in rem):
            applicable.append(tid)

    # 2. Check proof-derived semantic guard groups (Cycle 71-73 — ZERO hardcoded TRANS!)
    # Synchronous single-invocation shared memo per bound variable (safe: env & nodes fixed!)
    shared_memos: dict[str | None, dict[E, Any]] = {}
    shared_envs: dict[str | None, dict[str, Any]] = {}
    shared_memo_hits = 0

    def _get_env_and_memo(bind_var: str | None) -> tuple[dict[str, Any], dict[E, Any] | None]:
        fe = shared_envs.get(bind_var)
        if fe is None:
            if bind_var is not None and bind_var not in env:
                fe = {**env, bind_var: target_edges}
            else:
                fe = env
            shared_envs[bind_var] = fe
        # Skip dict memoization overhead when target_edges is empty (Cycle 73-74 finding!)
        if not shared_eval or not target_edges:
            return fe, None
        mm = shared_memos.get(bind_var)
        if mm is None:
            mm = {}
            shared_memos[bind_var] = mm
        return fe, mm

    sem_groups = index.get("semantic_groups", ())
    uncovered_fb = index.get("uncovered_fallback_full", index.get("fallback_full", ()))
    stats_buf: dict[str, int] = defaultdict(int)

    for grp in sem_groups:
        g_expr: E = grp["goal"]
        g_var: str = grp["goal_var"]
        members = grp["members"]
        g_env, g_memo = _get_env_and_memo(g_var)
        if use_guards:
            guard_checks += 1
            stats_buf.clear()
            g_ok = bool(_eval_rel(g_expr, g_env, nodes, g_memo, stats_buf))
            shared_memo_hits += stats_buf.get("hits", 0)
            guard_eval_ops += max(1, sum(v for k, v in stats_buf.items() if k != "hits"))
            if not g_ok:
                guard_rejected_groups.append(g_expr.pretty())
                semantic_excluded_count += len(members)
                continue
        for tid, ct, pnames in members:
            leaf_checks += 1
            if not _authorized_ok(tid):
                continue
            bvar = pnames[0] if (len(pnames) == 1 and pnames[0] not in env) else (target_var if target_var not in env else None)
            f_env, f_memo = _get_env_and_memo(bvar)
            stats_buf.clear()
            ok_m = bool(_eval_rel(ct, f_env, nodes, f_memo, stats_buf))
            shared_memo_hits += stats_buf.get("hits", 0)
            covered_eval_ops += max(1, sum(v for k, v in stats_buf.items() if k != "hits"))
            if ok_m:
                applicable.append(tid)

    # 3. Always evaluate uncovered general relational predicates (e.g. sym, func, unrelated!)
    for tid, ct, pnames in uncovered_fb:
        leaf_checks += 1
        if not _authorized_ok(tid):
            continue
        bvar = pnames[0] if (len(pnames) == 1 and pnames[0] not in env) else (target_var if target_var not in env else None)
        f_env, f_memo = _get_env_and_memo(bvar)
        stats_buf.clear()
        ok_u = bool(_eval_rel(ct, f_env, nodes, f_memo, stats_buf))
        shared_memo_hits += stats_buf.get("hits", 0)
        uncovered_eval_ops += max(1, sum(v for k, v in stats_buf.items() if k != "hits"))
        if ok_u:
            applicable.append(tid)

    applicable_sorted = sorted(applicable)
    res: dict[str, Any] = {
        "applicable": applicable_sorted,
        "vacuous": not target_edges,
        "guard_checks": guard_checks,
        "step_evals": step_evals,
        "leaf_checks": leaf_checks,
        "auth_checks": auth_checks,
        "semantic_excluded_count": semantic_excluded_count,
        "guard_rejected_groups": guard_rejected_groups,
        "guard_eval_ops": guard_eval_ops,
        "covered_eval_ops": covered_eval_ops,
        "uncovered_eval_ops": uncovered_eval_ops,
        "shared_memo_hits": shared_memo_hits,
    }
    if missing_bindings:
        res["missing_bindings"] = sorted(set(missing_bindings))
    if trie_rejected_by_guard is not None:
        res["rejected_by_guard"] = trie_rejected_by_guard

    # 4. Separate goal relevance from predicate applicability when caller supplies `goal` (Cycle 71)
    if goal is not None:
        goal_c = canon_rel_expr(goal)
        implies_map = index.get("implies_map", {})
        relevant = []
        irrelevant = []
        for tid in applicable_sorted:
            tok = lib.tokens.get(tid)
            if tok is not None and (canon_rel_expr(tok.template) == goal_c or goal_c in implies_map.get(tid, ())):
                relevant.append(tid)
            else:
                irrelevant.append(tid)
        res["relevant"] = relevant
        res["applicable_but_irrelevant"] = irrelevant

    return res
