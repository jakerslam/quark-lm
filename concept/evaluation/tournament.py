"""Controlled Genesis Compositional Generalization Tournament.

Compares Pure Symbolic Control, Matched-Budget Quark Core Transformer Control,
Flat Concept, Hierarchical Concept, and Bound Compositional Concept across
multiple seeds with strict train / IID / OOD isolation.
"""

import argparse
import json
import statistics
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from concept.architecture.concept_model import (
    BoundConceptModel,
    FactorizedBoundConceptModel,
    FlatConceptModel,
    HierarchicalConceptModel,
)
from concept.environments.logic_spatial import BoundSceneSample, generate_binding_dataset
from concept.environments.objects import ObjectReasoningSample, QUERIES, generate_object_dataset
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import ConceptEntry, SemanticClass
from model import GPTLanguageModel
from tokenizer import BPETokenizer


QUERY_TO_ID = {q[0]: i for i, q in enumerate(QUERIES)}


def _count_params(model: torch.nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def _eval_symbolic_objects(samples: list[ObjectReasoningSample]) -> float:
    reg = build_genesis_registry()
    query_to_prim = {
        "bounce": "prim:rebound_capable",
        "roll": "prim:rollable",
        "stack": "prim:stackable",
        "fracture": "prim:fragile_impact",
        "float": "prim:buoyant",
    }
    hits = 0
    for i, s in enumerate(samples):
        cid = f"eval_tmp:{i}"
        reg.concepts[cid] = ConceptEntry(
            uid=cid,
            name=s.entity_name,
            address=f"9.{i}",
            semantic_class=SemanticClass.ENTITY,
            primitive_ids=set(s.primitives),
        )
        reg._invalidate()
        facts = reg.derive_for_concept(cid, set(s.context_primitives))
        derived_set = {f.conclusion for f in facts}
        pred = int(query_to_prim[s.query_name] in derived_set)
        hits += int(pred == s.label)
        del reg.concepts[cid]
    return hits / max(1, len(samples))


def _train_eval_transformer_text(
    pairs_train: list[tuple[str, str]],
    pairs_eval: dict[str, list[tuple[str, str]]],
    steps: int,
    seed: int,
    n_embd: int = 48,
    n_head: int = 4,
    n_layer: int = 2,
) -> dict:
    torch.manual_seed(seed)
    corpus = "\n".join(f"{p} {a}" for p, a in pairs_train)
    tok = BPETokenizer.train(corpus, vocab_size=384, byte_fallback=True)
    cfg = dict(vocab_size=tok.vocab_size, block_size=64, n_embd=n_embd, n_head=n_head, n_kv_head=2, n_layer=n_layer, dropout=0.0)
    model = GPTLanguageModel(**cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.05)

    encoded = []
    for p, a in pairs_train:
        pids = tok.encode(p)
        aids = tok.encode(f" {a}\n")
        seq = (pids + aids)[-65:]
        x = torch.tensor(seq[:-1], dtype=torch.long)
        y = torch.tensor(seq[1:], dtype=torch.long)
        y[: max(0, len(pids) - 1)] = -100
        encoded.append((x, y))

    gen = torch.Generator().manual_seed(seed + 100)
    t0 = time.perf_counter()
    model.train()
    for _ in range(steps):
        idxs = torch.randint(0, len(encoded), (16,), generator=gen).tolist()
        ml = max(encoded[i][0].numel() for i in idxs)
        bx = torch.zeros((16, ml), dtype=torch.long)
        by = torch.full((16, ml), -100, dtype=torch.long)
        for r, idx in enumerate(idxs):
            xi, yi = encoded[idx]
            bx[r, : xi.numel()] = xi
            by[r, : yi.numel()] = yi
        opt.zero_grad(set_to_none=True)
        _, loss = model(bx, by)
        loss.backward()
        opt.step()
    elapsed = time.perf_counter() - t0

    model.eval()
    yes_toks = tok.encode(" YES\n")
    no_toks = tok.encode(" NO\n")

    def _seq_logprob(prompt_ids: list[int], ans_ids: list[int]) -> float:
        seq = torch.tensor([prompt_ids + ans_ids], dtype=torch.long)
        logits, _ = model(seq[:, :-1])
        lp = F.log_softmax(logits[0], dim=-1)
        start = len(prompt_ids) - 1
        return sum(lp[start + i, tid].item() for i, tid in enumerate(ans_ids))

    scores = {}
    with torch.no_grad():
        for split_name, split_pairs in pairs_eval.items():
            hits = 0
            for p, a in split_pairs:
                pids = tok.encode(p)
                pred = "YES" if _seq_logprob(pids, yes_toks) > _seq_logprob(pids, no_toks) else "NO"
                hits += int(pred == a)
            scores[split_name] = round(hits / max(1, len(split_pairs)), 4)
    return {"params": _count_params(model), "seconds": round(elapsed, 2), **scores}


def _train_eval_concept_objects(
    kind: str,
    train_s: list[ObjectReasoningSample],
    iid_s: list[ObjectReasoningSample],
    ood_s: list[ObjectReasoningSample],
    steps: int,
    seed: int,
    dim: int = 64,
) -> dict:
    torch.manual_seed(seed)
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    if kind == "flat":
        model = FlatConceptModel(len(uid_to_idx), len(QUERIES), dim=dim)
    else:
        model = HierarchicalConceptModel(reg.primitives, uid_to_idx, len(QUERIES), dim=dim, recur_steps=3)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)

    def _pack(samples: list[ObjectReasoningSample]):
        rows = []
        for s in samples:
            pids = [uid_to_idx[p] for p in (*s.primitives, *s.context_primitives) if p in uid_to_idx]
            rows.append((pids, QUERY_TO_ID[s.query_name], s.label))
        return rows

    tr_rows = _pack(train_s)
    gen = torch.Generator().manual_seed(seed + 100)
    t0 = time.perf_counter()
    model.train()
    for _ in range(steps):
        idxs = torch.randint(0, len(tr_rows), (16,), generator=gen).tolist()
        max_p = max(len(tr_rows[i][0]) for i in idxs)
        bp = torch.zeros((16, max_p), dtype=torch.long)
        bm = torch.zeros((16, max_p), dtype=torch.float32)
        bq = torch.zeros(16, dtype=torch.long)
        by = torch.zeros(16, dtype=torch.long)
        for r, idx in enumerate(idxs):
            pids, qid, lbl = tr_rows[idx]
            bp[r, : len(pids)] = torch.tensor(pids, dtype=torch.long)
            bm[r, : len(pids)] = 1.0
            bq[r] = qid
            by[r] = lbl
        opt.zero_grad(set_to_none=True)
        logits = model(bp, bm, bq)
        loss = F.cross_entropy(logits, by)
        loss.backward()
        opt.step()
    elapsed = time.perf_counter() - t0

    model.eval()
    scores = {}
    with torch.no_grad():
        for name, sub in (("train", train_s), ("iid", iid_s), ("ood", ood_s)):
            rows = _pack(sub)
            max_p = max(len(r[0]) for r in rows)
            bp = torch.zeros((len(rows), max_p), dtype=torch.long)
            bm = torch.zeros((len(rows), max_p), dtype=torch.float32)
            bq = torch.zeros(len(rows), dtype=torch.long)
            by = torch.zeros(len(rows), dtype=torch.long)
            for r, (pids, qid, lbl) in enumerate(rows):
                bp[r, : len(pids)] = torch.tensor(pids, dtype=torch.long)
                bm[r, : len(pids)] = 1.0
                bq[r] = qid
                by[r] = lbl
            preds = model(bp, bm, bq).argmax(dim=-1)
            scores[name] = round((preds == by).float().mean().item(), 4)
    return {"params": _count_params(model), "seconds": round(elapsed, 2), **scores}


def _train_eval_bound_scenes(
    train_s: list[BoundSceneSample],
    ood_s: list[BoundSceneSample],
    steps: int,
    seed: int,
    dim: int = 64,
    factorized: bool = False,
) -> dict:
    torch.manual_seed(seed)
    reg = build_genesis_registry()
    prims = reg.primitives.all_primitives()
    uid_to_idx = {p.uid: i for i, p in enumerate(prims)}
    if factorized:
        model = FactorizedBoundConceptModel(reg.primitives, uid_to_idx, dim=dim)
    else:
        model = BoundConceptModel(reg.primitives, uid_to_idx, dim=dim, recur_steps=2)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)

    def _pack(samples: list[BoundSceneSample]):
        B = len(samples)
        shapes = torch.zeros((B, 2), dtype=torch.long)
        attrs = torch.zeros((B, 2, 2), dtype=torch.long)
        mask = torch.ones((B, 2, 2), dtype=torch.float32)
        q = torch.zeros((B, 2), dtype=torch.long)
        y = torch.zeros(B, dtype=torch.long)
        for i, s in enumerate(samples):
            shapes[i, 0] = uid_to_idx[s.entity1[0]]
            shapes[i, 1] = uid_to_idx[s.entity2[0]]
            attrs[i, 0, 0] = uid_to_idx[s.entity1[1]]
            attrs[i, 0, 1] = uid_to_idx[s.entity1[2]]
            attrs[i, 1, 0] = uid_to_idx[s.entity2[1]]
            attrs[i, 1, 1] = uid_to_idx[s.entity2[2]]
            q[i, 0] = uid_to_idx[s.query_shape]
            q[i, 1] = uid_to_idx[s.query_color]
            y[i] = s.label
        return shapes, attrs, mask, q, y

    sh_tr, at_tr, mk_tr, q_tr, y_tr = _pack(train_s)
    gen = torch.Generator().manual_seed(seed + 100)
    t0 = time.perf_counter()
    model.train()
    for _ in range(steps):
        idxs = torch.randint(0, len(train_s), (16,), generator=gen)
        opt.zero_grad(set_to_none=True)
        logits = model(sh_tr[idxs], at_tr[idxs], mk_tr[idxs], q_tr[idxs])
        loss = F.cross_entropy(logits, y_tr[idxs])
        loss.backward()
        opt.step()
    elapsed = time.perf_counter() - t0

    model.eval()
    with torch.no_grad():
        tr_acc = round((model(sh_tr, at_tr, mk_tr, q_tr).argmax(dim=-1) == y_tr).float().mean().item(), 4)
        sh_o, at_o, mk_o, q_o, y_o = _pack(ood_s)
        ood_acc = round((model(sh_o, at_o, mk_o, q_o).argmax(dim=-1) == y_o).float().mean().item(), 4)
    return {"params": _count_params(model), "seconds": round(elapsed, 2), "train": tr_acc, "ood": ood_acc}


def run_genesis_tournament(steps: int = 200, seeds: list[int] = [1337, 1338, 1339], out_json: Path | None = None) -> dict:
    obj_data = generate_object_dataset(n_train=320, n_iid=128, n_ood=160, seed=42)
    tr_obj = [s for s in obj_data if s.split == "train"]
    iid_obj = [s for s in obj_data if s.split == "iid"]
    ood_obj = [s for s in obj_data if s.split == "ood"]

    bind_data = generate_binding_dataset(n_train=240, n_ood=120, seed=7)
    tr_bind = [s for s in bind_data if s.split == "train"]
    ood_bind = [s for s in bind_data if s.split == "ood"]

    # 1. Pure Symbolic Control (Objects)
    sym_res = {
        "train": round(_eval_symbolic_objects(tr_obj), 4),
        "iid": round(_eval_symbolic_objects(iid_obj), 4),
        "ood": round(_eval_symbolic_objects(ood_obj), 4),
    }

    # 2. Multi-seed neural runs on Unseen-Object Reasoning
    obj_results: dict[str, list[dict]] = {"QuarkCoreTransformer": [], "FlatConcept": [], "HierarchicalConcept": []}
    bind_results: dict[str, list[dict]] = {"QuarkCoreTransformer": [], "BoundConcept": [], "FactorizedBound": []}
    for s in seeds:
        obj_results["QuarkCoreTransformer"].append(
            _train_eval_transformer_text(
                [x.to_text_pair() for x in tr_obj],
                {"train": [x.to_text_pair() for x in tr_obj], "iid": [x.to_text_pair() for x in iid_obj], "ood": [x.to_text_pair() for x in ood_obj]},
                steps=steps, seed=s,
            )
        )
        obj_results["FlatConcept"].append(_train_eval_concept_objects("flat", tr_obj, iid_obj, ood_obj, steps=steps, seed=s))
        obj_results["HierarchicalConcept"].append(_train_eval_concept_objects("hierarchical", tr_obj, iid_obj, ood_obj, steps=steps, seed=s))

        bind_results["QuarkCoreTransformer"].append(
            _train_eval_transformer_text(
                [x.to_text_pair() for x in tr_bind],
                {"train": [x.to_text_pair() for x in tr_bind], "ood": [x.to_text_pair() for x in ood_bind]},
                steps=steps, seed=s,
            )
        )
        bind_results["BoundConcept"].append(_train_eval_bound_scenes(tr_bind, ood_bind, steps=steps, seed=s, factorized=False))
        bind_results["FactorizedBound"].append(_train_eval_bound_scenes(tr_bind, ood_bind, steps=steps, seed=s, factorized=True))

    def _agg(runs: list[dict], key: str) -> str:
        vals = [r[key] for r in runs]
        std = statistics.pstdev(vals) if len(vals) > 1 else 0.0
        return f"{statistics.mean(vals):.3f}±{std:.3f}"

    print(f"=== Genesis Task 1: Unseen-Object Reasoning (ZORB_*, {len(seeds)} seeds, {steps} steps) ===")
    print(f"SymbolicControl (exact rules): train={sym_res['train']:.3f} iid={sym_res['iid']:.3f} ood={sym_res['ood']:.3f}")
    for name, runs in obj_results.items():
        print(
            f"{name:<22} params={runs[0]['params']:>7,} | "
            f"train={_agg(runs, 'train')} iid={_agg(runs, 'iid')} ood={_agg(runs, 'ood')}"
        )

    print(f"\n=== Genesis Task 2: Role-Bound Anti-Bag-of-Words ({len(seeds)} seeds, {steps} steps) ===")
    for name, runs in bind_results.items():
        print(
            f"{name:<22} params={runs[0]['params']:>7,} | "
            f"train={_agg(runs, 'train')} ood={_agg(runs, 'ood')}"
        )

    payload = {"symbolic_objects": sym_res, "objects": obj_results, "binding": bind_results}
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"\nSaved Genesis Tournament results to {out_json}")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1337, 1338, 1339])
    parser.add_argument("--out-json", type=Path, default=Path("docs/concept_genesis_tournament.json"))
    args = parser.parse_args()
    run_genesis_tournament(steps=args.steps, seeds=args.seeds, out_json=args.out_json)
