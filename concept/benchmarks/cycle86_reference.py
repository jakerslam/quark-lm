"""Research-only Cycle 84 controls. Run as a module."""

import random
from pathlib import Path

from concept.benchmarks.autoresearch_cycle77 import _make_learner
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens import relations as rel
from concept.tokens.relations import E, canon_rel_expr

OUT = Path("docs/cycle86")
R = _path("+")
G = E("SUBSET", (R, E("COMP", (E("TOP", ()), _path("-")))))


def task(seed, level, transfer):
    rng = random.Random(100 * seed + 2 * level + transfer)
    words = [
        "-" + i + j + "+" for i in "+-" for j in ("+", "-", "++", "--", "+-", "-+")
    ]
    rng.shuffle(words)
    term = _path("++" + ("+" if transfer else "") + rng.choice("+-") + "-")
    for w in words[:level]:
        term = E("INTER", (_path(w), term))
    return canon_rel_expr(E("SUBSET", (R, term)))


def effective(p, ops):
    out = []
    for op in ops:
        q, _ = rel.reassoc_proof_transform(p, op)
        if p != q:
            out.append(op)
            p = q
    return out


def rewrite(p, g, reverse=False):
    # Standard projection traversal, normalize each leaf in the goal direction.
    stack = [(p, ())]
    calls = 0
    while stack and calls < 40:
        cur, path = stack.pop()
        if cur.args[1].op == "INTER":
            for op in (
                ("inter_proj_l", "inter_proj_r")
                if reverse
                else ("inter_proj_r", "inter_proj_l")
            ):
                nxt, _ = rel.reassoc_proof_transform(cur, op)
                stack.append((nxt, path + (op,)))
        else:
            ops = path + (rel.goal_conditioned_reassoc_direction(g),)
            calls += 1
            proof, _ = rel.derive_with_strategy_seq(p, g, ops, max_steps=64)
            if proof:
                return list(ops), proof, calls
    return [], None, calls


def solve(p, g, arm, records):
    if arm in ("rewrite", "reverse", "fallback"):
        ops, proof, calls = rewrite(p, g, arm == "reverse")
        if proof or arm != "fallback" or calls >= 40:
            return ops, proof, calls
        extra = rel.discover_strategy_seq(
            p, g, max_depth=20, max_steps=64, max_prover_calls=40 - calls
        )
        return extra["ops"] or [], extra["steps"], calls + extra["prover_calls"]
    sig = str(rel.proof_strategy_signature(p, g))
    macros = tuple(
        tuple(row["ops"]) for row in records if arm != "signature" or row["sig"] == sig
    )
    res = rel.discover_strategy_seq(
        p,
        g,
        acquired_macros=macros,
        max_depth=2 if arm == "bounded" else 20,
        max_steps=64,
        max_prover_calls=40,
    )
    return res["ops"] or [], res["steps"], res["prover_calls"]
