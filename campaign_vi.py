"""Quark Core — Campaign VI: Architecture Confirmation, V4 Audit & V5 Selection."""

import argparse
import json
import math
import statistics
import time
from pathlib import Path

import torch

from config import architecture_fingerprint, validate_config
from eval_reasoning import evaluate_model
from model import GPTLanguageModel
from muon import configure_muon_optimizer
from param_solver import estimate_params
from tokenizer import load_tokenizer
from tournament import run_config_experiment, sample_batch_starts, sha256_file
from train import encode_with_cache, get_lr


PROJECT_DIR = Path(__file__).resolve().parent


def build_campaign_vi_configs(vocab_size: int = 4096, block_size: int = 512, dropout: float = 0.0) -> dict[str, dict]:
    base = dict(vocab_size=vocab_size, block_size=block_size, n_embd=256, n_head=8, n_kv_head=4, n_layer=6, dropout=dropout)
    mem = dict(use_ngram_emb=True, ngram_buckets=2053, ngram_rank=64, use_engram=True, engram_slots=4099, engram_dim=64)
    return {
        "reference": {**base},
        "parallel_resid": {**base, "use_parallel_resid": True},
        "xsa": {**base, "use_xsa": True},
        "parallel_xsa": {**base, "use_parallel_resid": True, "use_xsa": True},
        "parallel_memory": {**base, "use_parallel_resid": True, **mem},
        "parallel_xsa_memory": {**base, "use_parallel_resid": True, "use_xsa": True, **mem},
        "parallel_memory_recur": {
            **base,
            "use_parallel_resid": True,
            **mem,
            "layer_schedule": [0, 1, 2, 3, 2, 3, 4, 5],
        },
        "v4_efficient": {
            **base,
            "use_gated_attn": True,
            "use_value_emb": True,
            "use_resid_scale": True,
        },
        "golf_combined": {
            **base,
            "use_smear_gate": True,
            "use_xsa": True,
            "use_gated_attn": True,
            "use_qk_gain": True,
            "use_resid_scale": True,
            "rope_frac": 0.5,
            **mem,
        },
    }


def _load_data_and_tokenizer():
    ckpt = torch.load(PROJECT_DIR / "artifacts/quark-micro-v4-edu.pt", map_location="cpu", weights_only=False)
    tokenizer = load_tokenizer(ckpt["tokenizer"])
    tr_path = PROJECT_DIR / "data/fineweb-edu-train.txt"
    va_path = PROJECT_DIR / "data/fineweb-edu-val.txt"
    tr_text = tr_path.read_text(encoding="utf-8")
    va_text = va_path.read_text(encoding="utf-8")
    tr_tokens = encode_with_cache([tr_path], tr_text, tokenizer, PROJECT_DIR / "data/.cache")
    va_tokens = encode_with_cache([va_path], va_text, tokenizer, PROJECT_DIR / "data/.cache")
    va_bytes = len(va_text.encode("utf-8"))
    return tokenizer, tr_tokens, va_tokens, va_bytes, sha256_file(tr_path), sha256_file(va_path)


def stage_screen(device_str: str = "mps", amp: bool = True) -> dict:
    """400-step 2-seed screening of 5 new variants, merging 4 matched Campaign V baselines."""
    device = torch.device(device_str)
    tokenizer, tr_tokens, va_tokens, va_bytes, tr_hash, va_hash = _load_data_and_tokenizer()
    configs = build_campaign_vi_configs(vocab_size=tokenizer.vocab_size, block_size=512, dropout=0.0)

    # Load exact matched 400-step 2-seed results from docs/tournament_golf_mps.json
    golf_path = PROJECT_DIR / "docs/tournament_golf_mps.json"
    reused = []
    if golf_path.exists():
        raw_golf = json.loads(golf_path.read_text(encoding="utf-8"))
        for row in raw_golf:
            if row["profile"] in ("reference", "parallel_resid", "xsa", "golf_combined"):
                reused.append({**row, "source": "reused_tournament_golf_mps"})

    new_variants = ["parallel_xsa", "parallel_memory", "parallel_xsa_memory", "parallel_memory_recur", "v4_efficient"]
    new_rows = []
    for seed in (1337, 1338):
        starts = sample_batch_starts(len(tr_tokens), 512, 16, 400, seed)
        for name in new_variants:
            res = run_config_experiment(
                name=name,
                cfg=configs[name],
                train_tokens=tr_tokens,
                val_tokens=va_tokens,
                val_bytes=va_bytes,
                batch_starts=starts,
                tokenizer=tokenizer,
                optimizer_kind="muon",
                device=device,
                seed=seed,
                lr=3e-4,
                use_amp=amp,
                val_blocks=64,
            )
            res["source"] = "campaign_vi_screen"
            new_rows.append(res)
            print(f"[{name:<22} seed={seed}] params={res['total_params']:,} bpb={res['val_bpb']:.4f} tok/s={res['tok_per_s']:,.0f} ({res['seconds']}s)", flush=True)

    all_rows = reused + new_rows
    grouped: dict[str, list[dict]] = {}
    for r in all_rows:
        grouped.setdefault(r["profile"], []).append(r)

    summary = {}
    for name, rows in grouped.items():
        bpbs = [r["val_bpb"] for r in rows]
        tps = [r["tok_per_s"] for r in rows]
        summary[name] = {
            "total_params": rows[0]["total_params"],
            "active_params": rows[0]["active_params"],
            "effective_depth": rows[0]["effective_depth"],
            "est_train_flops": rows[0]["est_train_flops"],
            "val_bpb_mean": round(statistics.mean(bpbs), 4),
            "val_bpb_std": round(statistics.pstdev(bpbs), 4) if len(bpbs) > 1 else 0.0,
            "tok_per_s_mean": round(statistics.mean(tps), 1),
            "seeds": [r["seed"] for r in rows],
            "source": rows[0]["source"],
        }

    out = {
        "stage": "screen_400_steps_2_seeds",
        "dataset_train_hash": tr_hash,
        "dataset_val_hash": va_hash,
        "device": device_str,
        "amp": amp,
        "raw": all_rows,
        "summary": summary,
    }
    Path("docs/core_v5_confirmation.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Campaign VI — Stage 1 Screening Summary (400 steps, 2 seeds, FineWeb-Edu) ===")
    print(f"{'Variant':<24} {'Params':>10} {'BPB':>14} {'tok/s':>10} {'Depth':>6}")
    print("-" * 68)
    for name, s in sorted(summary.items(), key=lambda kv: kv[1]["val_bpb_mean"]):
        print(f"{name:<24} {s['total_params']:>10,} {s['val_bpb_mean']:>7.4f}±{s['val_bpb_std']:.4f} {s['tok_per_s_mean']:>10,.0f} {s['effective_depth']:>6}")
    return out


def stage_eval_v4(device_str: str = "mps") -> dict:
    """Audit preserved artifacts/quark-micro-v4-edu.pt under uniform evaluation & latency protocol."""
    device = torch.device(device_str)
    ckpt_path = PROJECT_DIR / "artifacts/quark-micro-v4-edu.pt"
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    tokenizer = load_tokenizer(ckpt["tokenizer"])
    cfg = ckpt["model_config"]
    model = GPTLanguageModel(**cfg).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    va_path = PROJECT_DIR / "data/fineweb-edu-val.txt"
    va_text = va_path.read_text(encoding="utf-8")
    va_tokens = encode_with_cache([va_path], va_text, tokenizer, PROJECT_DIR / "data/.cache")
    va_bytes = len(va_text.encode("utf-8"))
    block_size = cfg["block_size"]

    # Deterministic 64-block strided validation
    max_val_start = max(1, len(va_tokens) - block_size)
    n_eval = min(64, max(1, max_val_start // block_size))
    stride = max(1, max_val_start // n_eval)
    losses = []
    with torch.no_grad():
        for i in range(0, min(max_val_start, n_eval * stride), stride):
            x = va_tokens[i : i + block_size].unsqueeze(0).to(device)
            y = va_tokens[i + 1 : i + block_size + 1].unsqueeze(0).to(device)
            _, vloss = model(x, y)
            losses.append(vloss.item())
    val_loss = sum(losses) / len(losses)
    val_bpb = (val_loss / math.log(2.0)) * (len(va_tokens) / max(1, va_bytes))

    # Latency: prefill (128 tok) & decode (32 tok)
    prompt = torch.randint(0, tokenizer.vocab_size, (1, 128), device=device)
    if device.type == "mps":
        torch.mps.synchronize()
    t0 = time.perf_counter()
    with torch.no_grad():
        for _ in range(5):
            model(prompt)
    if device.type == "mps":
        torch.mps.synchronize()
    prefill_ms = ((time.perf_counter() - t0) / 5.0) * 1000.0

    t1 = time.perf_counter()
    with torch.no_grad():
        model.generate(prompt[:, :16], max_new_tokens=32, temperature=1.0)
    if device.type == "mps":
        torch.mps.synchronize()
    decode_tok_s = 32.0 / max(1e-6, time.perf_counter() - t1)

    # Zero-shot reasoning evaluation
    reasoning_scores = evaluate_model(model, tokenizer, device, max_new_tokens=None)

    result = {
        "checkpoint": str(ckpt_path.relative_to(PROJECT_DIR)),
        "unique_params": sum(p.numel() for p in model.parameters()),
        "serialized_bytes": ckpt_path.stat().st_size,
        "best_step": ckpt.get("step", 13400),
        "val_blocks_evaluated": len(losses),
        "val_loss_64blk": round(val_loss, 4),
        "val_bpb_64blk": round(val_bpb, 4),
        "perplexity_64blk": round(math.exp(val_loss), 2),
        "prefill_128_ms": round(prefill_ms, 2),
        "decode_tok_per_s": round(decode_tok_s, 1),
        "zero_shot_reasoning": {k: round(v, 4) for k, v in reasoning_scores.items()},
    }
    Path("docs/core_v4_baseline_eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("\n=== V4 Baseline Evaluation (artifacts/quark-micro-v4-edu.pt) ===")
    print(f"Unique params   : {result['unique_params']:,} | size={result['serialized_bytes'] / (1024*1024):.1f} MiB")
    print(f"64-block val    : loss={result['val_loss_64blk']:.4f} bpb={result['val_bpb_64blk']:.4f} ppl={result['perplexity_64blk']:.2f}")
    print(f"Latency         : prefill_128={result['prefill_128_ms']:.2f}ms | decode={result['decode_tok_per_s']:.1f} tok/s")
    print(f"Zero-shot reas  : {result['zero_shot_reasoning']}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("screen", "eval_v4"), required=True)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--amp", action="store_true")
    args = parser.parse_args()
    if args.stage == "screen":
        stage_screen(device_str=args.device, amp=args.amp)
    elif args.stage == "eval_v4":
        stage_eval_v4(device_str=args.device)


if __name__ == "__main__":
    main()
