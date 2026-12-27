"""Tiny JSON-exportable neural search-ranker for compositional synthesis (zero PyTorch at inference!).

Learns P(op | observable demo_diff_features) purely from self-supervised synthetic tasks
generated from `SPATIAL_PRIMITIVES` — zero ARC leakage!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import random
from typing import Any

from concept.perception.objects import Grid, extract_objects
from concept.perception.spatial_ops import InvalidOperation, SPATIAL_PRIMITIVES

OP_NAMES: tuple[str, ...] = (
    "rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose",
    "crop_nonzero", "tile_2x2", "concat_h_flip", "concat_v_flip",
    "shift_down_1", "shift_up_1", "shift_right_1", "shift_left_1",
    "gravity_down", "extract_largest", "extract_smallest", "extract_unique_color",
)

FEATURE_DIM = 16


def _fg_centroid(g: Grid) -> tuple[float, float]:
    pts = [(r, c) for r, row in enumerate(g) for c, v in enumerate(row) if v != 0]
    if not pts:
        return (0.0, 0.0)
    return (sum(r for r, _ in pts) / len(pts), sum(c for _, c in pts) / len(pts))


def _color_hist(g: Grid) -> dict[int, int]:
    h: dict[int, int] = {}
    for row in g:
        for v in row:
            if v != 0:
                h[v] = h.get(v, 0) + 1
    return h


def extract_demo_features(demos: list[tuple[Grid, Grid]]) -> list[float]:
    """Observable input->output summary features (zero oracle, never reads test outputs)."""
    if not demos:
        return [0.0] * FEATURE_DIM
    acc = [0.0] * FEATURE_DIM
    n = float(len(demos))
    for inp, out in demos:
        hi, wi = len(inp), len(inp[0])
        ho, wo = len(out), len(out[0])
        same_dims = 1.0 if (hi == ho and wi == wo) else 0.0
        swapped_hw = 1.0 if (hi == wo and wi == ho and hi != wi) else 0.0
        is_2x_h = 1.0 if ho == 2 * hi else 0.0
        is_2x_w = 1.0 if wo == 2 * wi else 0.0
        is_smaller = 1.0 if (ho <= hi and wo <= wi and (ho < hi or wo < wi)) else 0.0
        h_ratio = min(ho / max(hi, 1), 3.0) / 3.0
        w_ratio = min(wo / max(wi, 1), 3.0) / 3.0

        chi = _color_hist(inp)
        cho = _color_hist(out)
        same_hist = 1.0 if chi == cho else 0.0
        fg_i = sum(chi.values())
        fg_o = sum(cho.values())
        fg_ratio = min(fg_o / max(fg_i, 1), 4.0) / 4.0

        ci_r, ci_c = _fg_centroid(inp)
        co_r, co_c = _fg_centroid(out)
        dr = max(-1.0, min(1.0, (co_r - ci_r) / max(hi, 1)))
        dc = max(-1.0, min(1.0, (co_c - ci_c) / max(wi, 1)))

        sym_h_out = 1.0 if all(row == tuple(reversed(row)) for row in out) else 0.0
        sym_v_out = 1.0 if out == tuple(reversed(out)) else 0.0

        # Check whether output matches a single-color subset/box size
        area_decreased = 1.0 if fg_o < fg_i else 0.0
        area_increased = 1.0 if fg_o > fg_i else 0.0

        feats = [
            same_dims, swapped_hw, is_2x_h, is_2x_w, is_smaller,
            h_ratio, w_ratio, same_hist, fg_ratio, dr, dc,
            sym_h_out, sym_v_out, area_decreased, area_increased,
            1.0 if len(cho) == 1 else 0.0,
        ]
        for k in range(FEATURE_DIM):
            acc[k] += feats[k]
    return [v / n for v in acc]


class PurePythonRanker:
    """Tiny 2-layer MLP loaded from JSON — zero PyTorch required at inference."""

    def __init__(self, w1: list[list[float]], b1: list[float], w2: list[list[float]], b2: list[float], op_names: tuple[str, ...] = OP_NAMES) -> None:
        self.w1 = w1
        self.b1 = b1
        self.w2 = w2
        self.b2 = b2
        self.op_names = op_names

    def score_ops(self, features: list[float]) -> dict[str, float]:
        # Hidden ReLU layer
        hid = [0.0] * len(self.b1)
        for i in range(len(self.b1)):
            s = self.b1[i]
            wi = self.w1[i]
            for j, x in enumerate(features):
                s += wi[j] * x
            hid[i] = s if s > 0.0 else 0.0
        # Output logits
        logits: dict[str, float] = {}
        for i, name in enumerate(self.op_names):
            s = self.b2[i]
            wi = self.w2[i]
            for j, h in enumerate(hid):
                s += wi[j] * h
            logits[name] = s
        return logits

    def rank_ops(self, demos: list[tuple[Grid, Grid]]) -> list[str]:
        scores = self.score_ops(extract_demo_features(demos))
        return [name for name, _ in sorted(scores.items(), key=lambda kv: -kv[1])]

    def save_json(self, path: str | Path) -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps({
            "schema_version": 1,
            "op_names": list(self.op_names),
            "feature_dim": len(self.w1[0]),
            "hidden_dim": len(self.b1),
            "w1": self.w1,
            "b1": self.b1,
            "w2": self.w2,
            "b2": self.b2,
        })
        p.write_text(text, encoding="utf-8")
        return len(text.encode("utf-8"))

    @classmethod
    def load_json(cls, path: str | Path) -> "PurePythonRanker":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(d["w1"], d["b1"], d["w2"], d["b2"], tuple(d["op_names"]))


def _random_synthetic_grid(rng: random.Random) -> Grid:
    h = rng.randint(3, 6)
    w = rng.randint(3, 6)
    g = [[0] * w for _ in range(h)]
    # Place 1-2 distinct colored shapes
    n_objs = rng.randint(1, 2)
    cols = rng.sample(range(1, 10), n_objs)
    for idx, col in enumerate(cols):
        cells = rng.randint(1, 4) if idx == 0 else rng.randint(1, 2)
        r = rng.randrange(h)
        c = rng.randrange(w)
        g[r][c] = col
        for _ in range(cells - 1):
            dr, dc = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w:
                r, c = nr, nc
                g[r][c] = col
    return tuple(tuple(row) for row in g)


def generate_synthetic_dataset(n_samples: int = 2000, seed: int = 1337) -> tuple[list[list[float]], list[int]]:
    """Self-supervised synthetic (demo_features -> op_index) dataset with zero ARC leakage."""
    rng = random.Random(seed)
    xs: list[list[float]] = []
    ys: list[int] = []
    attempts = 0
    while len(xs) < n_samples and attempts < n_samples * 5:
        attempts += 1
        op_idx = rng.randrange(len(OP_NAMES))
        op_name = OP_NAMES[op_idx]
        fn = SPATIAL_PRIMITIVES[op_name]
        demos: list[tuple[Grid, Grid]] = []
        valid = True
        for _ in range(2):
            inp = _random_synthetic_grid(rng)
            out = fn(inp)
            if isinstance(out, InvalidOperation) or out == inp:
                valid = False
                break
            demos.append((inp, out))
        if valid:
            xs.append(extract_demo_features(demos))
            ys.append(op_idx)
    return xs, ys


def train_and_export_ranker(
    output_path: str | Path = "artifacts/search_ranker.json",
    *,
    n_samples: int = 2500,
    hidden_dim: int = 48,
    epochs: int = 60,
    lr: float = 0.02,
    seed: int = 1337,
) -> dict[str, Any]:
    """Train the tiny MLP with PyTorch and export pure-JSON weights for PyTorch-free inference."""
    import torch
    import torch.nn as nn

    torch.manual_seed(seed)
    xs, ys = generate_synthetic_dataset(n_samples=n_samples, seed=seed)
    split = int(0.85 * len(xs))
    X_tr = torch.tensor(xs[:split], dtype=torch.float32)
    y_tr = torch.tensor(ys[:split], dtype=torch.long)
    X_va = torch.tensor(xs[split:], dtype=torch.float32)
    y_va = torch.tensor(ys[split:], dtype=torch.long)

    model = nn.Sequential(
        nn.Linear(FEATURE_DIM, hidden_dim),
        nn.ReLU(),
        nn.Linear(hidden_dim, len(OP_NAMES)),
    )
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    for ep in range(1, epochs + 1):
        model.train()
        opt.zero_grad()
        logits = model(X_tr)
        loss = loss_fn(logits, y_tr)
        loss.backward()
        opt.step()
        if ep == 1 or ep % 15 == 0 or ep == epochs:
            model.eval()
            with torch.no_grad():
                vlogits = model(X_va)
                vloss = loss_fn(vlogits, y_va).item()
                top1 = (vlogits.argmax(dim=-1) == y_va).float().mean().item()
                top3 = (vlogits.topk(3, dim=-1).indices == y_va.unsqueeze(-1)).any(dim=-1).float().mean().item()
            print(f"epoch {ep:3d}/{epochs} | train_loss {loss.item():.3f} | val_loss {vloss:.3f} | top1 {top1:.3f} | top3 {top3:.3f}")

    w1 = [[round(v, 5) for v in row] for row in model[0].weight.detach().tolist()]
    b1 = [round(v, 5) for v in model[0].bias.detach().tolist()]
    w2 = [[round(v, 5) for v in row] for row in model[2].weight.detach().tolist()]
    b2 = [round(v, 5) for v in model[2].bias.detach().tolist()]

    ranker = PurePythonRanker(w1, b1, w2, b2, OP_NAMES)
    n_bytes = ranker.save_json(output_path)
    return {
        "output_path": str(output_path),
        "params": n_params,
        "json_bytes": n_bytes,
        "samples": len(xs),
        "val_top1": round(top1, 4),
        "val_top3": round(top3, 4),
    }
