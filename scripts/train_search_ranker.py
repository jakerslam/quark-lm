"""Terminal CLI: train the tiny neural search-ranker & benchmark vs blind BFS.

Example:
    python3 scripts/train_search_ranker.py --samples 2500 --epochs 60 --output artifacts/search_ranker.json --eval-arc
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from concept.perception.objects import Grid
from concept.perception.spatial_ops import InvalidOperation, SearchBudget
from concept.tokens.compositional_solver import eval_expr_strict, synthesize_compositional
from concept.tokens.anti_unify import ExprNode
from concept.tokens.neural_ranker import (
    OP_NAMES,
    PurePythonRanker,
    _random_synthetic_grid,
    train_and_export_ranker,
)


def _to_grid(mat: list[list[int]]) -> Grid:
    return tuple(tuple(int(v) for v in row) for row in mat)


def _bench_synthetic(ranker: PurePythonRanker, n_tasks: int = 40, seed: int = 999) -> None:
    rng = random.Random(seed)
    blind_cands = guided_cands = 0
    blind_ok = guided_ok = 0
    tested = 0
    attempts = 0
    while tested < n_tasks and attempts < n_tasks * 10:
        attempts += 1
        op1, op2 = rng.sample(OP_NAMES, 2)
        expr = ExprNode("SEQ", (ExprNode("PRIM", (op1,)), ExprNode("PRIM", (op2,))))
        demos = []
        valid = True
        for _ in range(2):
            inp = _random_synthetic_grid(rng)
            out = eval_expr_strict(expr, inp)
            if isinstance(out, InvalidOperation) or out == inp:
                valid = False
                break
            demos.append((inp, out))
        if not valid:
            continue
        tested += 1
        ti = demos[0][0]
        rb = synthesize_compositional(demos, ti, prim_names=OP_NAMES, include_masked=False, max_depth=2, budget=SearchBudget(max_candidates=400))
        ranked_ops = tuple(ranker.rank_ops(demos))
        rg = synthesize_compositional(demos, ti, prim_names=ranked_ops, include_masked=False, max_depth=2, budget=SearchBudget(max_candidates=400))
        blind_cands += rb.budget.candidates_evaluated
        guided_cands += rg.budget.candidates_evaluated
        if rb.predicted == demos[0][1]:
            blind_ok += 1
        if rg.predicted == demos[0][1]:
            guided_ok += 1
    speedup = blind_cands / max(guided_cands, 1)
    print(f"\n=== Synthetic Depth-2 Benchmark ({tested} tasks) ===")
    print(f"Blind BFS      : {blind_ok}/{tested} solved | {blind_cands} total candidates")
    print(f"Neural-Guided  : {guided_ok}/{tested} solved | {guided_cands} total candidates ({speedup:.2f}x fewer cands)")


def _bench_arc(ranker: PurePythonRanker, task_dir: Path, label: str, max_candidates: int = 1000) -> None:
    if not task_dir.exists():
        return
    files = sorted(task_dir.glob("*.json"))
    blind_ok = guided_ok = 0
    blind_cands = guided_cands = 0
    t0 = time.perf_counter()
    for fp in files:
        task = json.loads(fp.read_text(encoding="utf-8"))
        demos = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["train"]]
        test_pairs = [(_to_grid(p["input"]), _to_grid(p["output"])) for p in task["test"]]
        ranked_ops = tuple(ranker.rank_ops(demos))
        bb = SearchBudget(max_candidates=max_candidates)
        bg = SearchBudget(max_candidates=max_candidates)
        ok_b = all((synthesize_compositional(demos, ti, prim_names=OP_NAMES, max_depth=2, budget=bb).predicted == to) for ti, to in test_pairs)
        ok_g = all((synthesize_compositional(demos, ti, prim_names=ranked_ops, max_depth=2, budget=bg).predicted == to) for ti, to in test_pairs)
        blind_cands += bb.candidates_evaluated
        guided_cands += bg.candidates_evaluated
        blind_ok += int(ok_b)
        guided_ok += int(ok_g)
    dt = time.perf_counter() - t0
    print(f"\n=== ARC {label} ({len(files)} tasks, b={max_candidates}, {dt:.2f}s) ===")
    print(f"Blind BFS      : {blind_ok}/{len(files)} solved | {blind_cands} cands")
    print(f"Neural-Guided  : {guided_ok}/{len(files)} solved | {guided_cands} cands")


def main() -> None:
    ap = argparse.ArgumentParser(description="Train tiny JSON-exportable neural search-ranker for Quark Concept.")
    ap.add_argument("--samples", type=int, default=2500)
    ap.add_argument("--hidden-dim", type=int, default=48)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--lr", type=float, default=0.02)
    ap.add_argument("--seed", type=int, default=1337)
    ap.add_argument("--output", type=str, default="artifacts/search_ranker.json")
    ap.add_argument("--eval-arc", action="store_true")
    args = ap.parse_args()

    print(f"Training search ranker ({args.samples} synthetic self-supervised tasks, zero ARC leakage)...")
    stats = train_and_export_ranker(
        args.output,
        n_samples=args.samples,
        hidden_dim=args.hidden_dim,
        epochs=args.epochs,
        lr=args.lr,
        seed=args.seed,
    )
    print(f"Saved {stats['output_path']} ({stats['params']} params, {stats['json_bytes']} B JSON, top1={stats['val_top1']:.3f}, top3={stats['val_top3']:.3f})")
    ranker = PurePythonRanker.load_json(args.output)
    _bench_synthetic(ranker)
    if args.eval_arc:
        _bench_arc(ranker, Path("data/arc_agi_1_sample50"), "Dev 50")
        _bench_arc(ranker, Path("data/arc_agi_1_heldout_v2_50"), "Held-Out V2 50")


if __name__ == "__main__":
    main()
