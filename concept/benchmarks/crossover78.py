"""Run via python3 -m concept.benchmarks.crossover78 [index|depth]."""

import itertools
import json
import random
import subprocess
import sys
from pathlib import Path
from time import perf_counter as clock

from concept.benchmarks import autoresearch_cycle78 as c
from concept.tokens import relations as rel
from concept.tokens.constructive_reasoner import ConsolidatingLearner

E = c.E
OUT = Path("docs/crossover78")
HIGH = [
    "sym dense",
    "sym corefl",
    "dense corefl",
    "sym dense corefl",
    "dense trans",
    "sym trans",
    "sym dense",
    "sym dense corefl",
]
R = E("REL", ("R",))
atoms = {k[6:]: v for k, v in c._base_preds()}
atoms.update(c._extra_preds())
atoms["trans"] = E("SUBSET", (E("COMP", (R, R)), R))


def tasks(depth, seed):
    graphs = c._all_3node_graphs()
    labels = {}
    stream = []
    for i in range(24 if depth else 128):
        name = " ".join(["r3", "w", "x"][:depth]) if depth else HIGH[i % 8]
        if name not in labels:
            labels[name] = [
                all(c.eval_rel_expr(atoms[k], {"R": e}, n) for k in name.split())
                for n, e in graphs
            ]
        pos, neg = [], []
        for g, ok in zip(graphs, labels[name]):
            (pos if ok else neg).append(g)
        rng = random.Random(seed + i)
        rng.shuffle(pos)
        rng.shuffle(neg)
        cap = 512 if depth else 160
        stream.append((name, pos[:cap], neg[:cap]))
    return stream


def segment(arm, stream, snapshot):
    start = clock()
    lr = ConsolidatingLearner.restore(snapshot) if snapshot else c._make_rich_learner(9)
    ready = clock()
    scalar = rel.eval_rel_expr
    cache = {}

    def cached(expr, env, nodes):
        # All fixture graph objects stay alive, immutable and bound to R only.
        key = (id(nodes), id(env["R"]), expr)
        if key not in cache:
            cache[key] = scalar(expr, env, nodes)
        return cache[key]

    if "cache" in arm:
        rel.eval_rel_expr = cached
    records = []
    try:
        for name, pos, neg in stream:
            t = clock()
            ans = rel._synthesize_conjunction_guided(
                lr,
                pos,
                neg,
                max_arity=3,
                pos_prefilter=True,
                early_neg_reject=True,
                use_witness_cache=True,
                dedup_canonical=True,
                max_proof_attempts=16,
                use_implication_pruning=False,
                promote=arm.startswith("retain"),
                discover_after_promote=False,
            )
            records.append(
                [name, ans["conjunction"], ans["candidate_exams"], (clock() - t) * 1000]
            )
    finally:
        rel.eval_rel_expr = scalar
    end = clock()
    text = lr.serialize()
    saved = clock()
    return dict(
        setup=(ready - start) * 1000,
        solve=(end - ready) * 1000,
        save=(saved - end) * 1000,
        total=(saved - start) * 1000,
        entries=len(cache),
        tokens=len(lr.graph.lib.tokens),
        bytes=len(text.encode()),
        records=records,
        snapshot=text,
    )


def truth(expr, nodes, edges):
    # Independent set comprehension, outside Concept's evaluator.
    if expr.op == "REL":
        return edges
    if expr.op == "ID":
        return {(x, x) for x in nodes}
    if expr.op == "TOP":
        return set(itertools.product(nodes, repeat=2))
    if expr.op == "EMPTY":
        return set()
    a = truth(expr.args[0], nodes, edges)
    if expr.op == "CONV":
        return {(y, x) for x, y in a}
    b = truth(expr.args[1], nodes, edges)
    if expr.op == "SUBSET":
        return a <= b
    if expr.op == "INTER":
        return a & b
    assert expr.op == "COMP"
    return {(x, z) for x, y in a for v, z in b if y == v}


def audit(runs):
    graphs = []
    pairs = list(itertools.permutations(range(4), 2))
    for mask in range(4096):
        graphs.append((range(4), {p for i, p in enumerate(pairs) if mask >> i & 1}))
    rng = random.Random(78190)
    for _ in range(512):
        graphs.append(
            (
                range(5),
                {
                    p
                    for p in itertools.product(range(5), repeat=2)
                    if rng.random() < 0.4
                },
            )
        )
    lookup = {
        rel.canon_rel_expr(t.template).pretty(): rel.canon_rel_expr(t.template)
        for t in c._make_rich_learner(9).graph.lib.tokens.values()
    }
    for run in runs:
        restored = ConsolidatingLearner.restore(run.pop("snapshot"))
        for t in restored.graph.lib.tokens.values():
            lookup[t.template.pretty()] = t.template
    masks = {}

    def mask(expr):
        if expr not in masks:
            masks[expr] = sum(1 << i for i, g in enumerate(graphs) if truth(expr, *g))
        return masks[expr]

    for run in runs:
        for seg in run["segments"]:
            for rec in seg["records"]:
                if not rec[1]:
                    rec.append(None)
                    continue
                want = got = -1
                for k in rec[0].split():
                    want &= mask(atoms[k])
                for k in rec[1]:
                    got &= mask(lookup[k])
                rec.append((want ^ got).bit_count())


def tournament(depths):
    runs = []
    for depth in depths:
        for trial in range(3):
            arms = ["primitive", "retain", "primitive_cache", "retain_cache"]
            if not depth:
                arms += ["primitive_live", "retain_live"]
            for arm in arms[:: (-1) ** trial]:
                snapshot = ""
                segments = []
                for lo, hi in (
                    [(0, 24)]
                    if depth
                    else [(0, 128)] if arm.endswith("live") else [(0, 64), (64, 128)]
                ):
                    t = clock()
                    out = json.loads(
                        subprocess.check_output(
                            [
                                sys.executable,
                                "-m",
                                __spec__.name,
                                "worker",
                                arm,
                                str(depth),
                                str(2000 if not depth else 79000 + 100 * trial),
                                str(lo),
                                str(hi),
                            ],
                            text=True,
                            input=snapshot,
                        )
                    )
                    out["process_wall"] = (clock() - t) * 1000
                    snapshot = out.pop("snapshot")
                    segments.append(out)
                runs.append(
                    dict(
                        depth=depth,
                        trial=trial,
                        arm=arm,
                        segments=segments,
                        snapshot=snapshot,
                    )
                )
                print(
                    depth,
                    trial,
                    arm,
                    round(sum(s["total"] for s in segments)),
                    flush=True,
                )
    audit(runs)
    (OUT / ("depth.json" if depths[0] else "high.json")).write_text(json.dumps(runs))


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        a, d, s, l, h = sys.argv[2:]
        print(
            json.dumps(
                segment(a, tasks(int(d), int(s))[int(l) : int(h)], sys.stdin.read())
            )
        )
    else:
        tournament([1, 2, 3] if sys.argv[1:] else [0])
