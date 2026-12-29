"""Research-only Cycle 84 controls. Run as a module."""

import json
import random
import time
from pathlib import Path

from concept.benchmarks.autoresearch_cycle77 import _make_learner
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens import relations as rel
from concept.tokens.relations import E, canon_rel_expr

OUT = Path("docs/depth84")
ARMS = ["bounded", "atomic", "learned", "macro", "rewrite", "signature"]
LIMIT = 250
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


def request(lr, p, arm, train, cut="all"):
    start = time.process_time_ns()
    wall = time.perf_counter_ns()
    rows = lr.dep_ledger.strategy_records
    selected = rows if cut == "all" else rows[:-1] if cut == "drop" else rows[-1:]
    ops, pf, calls = solve(p, G, arm, selected)
    valid = bool(pf and rel.verify_proof(p, G, pf)[0])
    trace = effective(p, ops)
    learned = trace if arm == "macro" else ops
    new = False
    if (
        train
        and valid
        and arm not in ("atomic", "rewrite", "reverse")
        and learned
        and not any(row["ops"] == learned for row in rows)
    ):
        rows.append(
            dict(
                sig=str(rel.proof_strategy_signature(p, G)), ops=learned, succ=1, att=1
            )
        )
        new = True
    text = lr.serialize()
    restored = lr.restore(text)
    assert restored.dep_ledger.strategy_records == rows
    if new:
        rows.pop()
    cpu = (time.process_time_ns() - start) / 1e6
    return (restored if cpu <= LIMIT else lr), dict(
        cpu=cpu,
        wall=(time.perf_counter_ns() - wall) / 1e6,
        verified=valid,
        ok=valid and cpu <= LIMIT,
        new=new and cpu <= LIMIT,
        trace=trace,
        ops=ops,
        calls=calls,
        size=len(text),
        available=len(selected),
        proof=len(pf or []),
    )


def run():
    data = []
    for seed in range(8401, 8406):
        states = {arm: _make_learner() for arm in ARMS}
        for level in range(1, 6):
            p, q = task(seed, level, False), task(seed, level, True)
            shift = (seed + level) % len(ARMS)
            for arm in ARMS[shift:] + ARMS[:shift]:
                lr = states[arm]
                after, a = request(lr, p, arm, True)
                _, b = request(after, q, arm, False)
                row = dict(
                    seed=seed,
                    level=level,
                    arm=arm,
                    train=a,
                    transfer=b,
                    p=p.pretty(),
                    q=q.pretty(),
                )
                if level > 1 and arm in ("bounded", "learned", "macro", "signature"):
                    for cut in ("drop", "last"):
                        _, row[cut] = request(lr, p, arm, True, cut)
                states[arm] = after
                data.append(row)
        print(seed, flush=True)
    (OUT / "runs.json").write_text(json.dumps(data))


if __name__ == "__main__":
    run()
