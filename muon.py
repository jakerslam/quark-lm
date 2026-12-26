"""Muon optimizer with Newton-Schulz orthogonalization for 2D hidden weights."""

import torch
from torch.optim import Optimizer


def zeropower_via_newtonschulz5(G: torch.Tensor, steps: int = 5) -> torch.Tensor:
    """Compute an approximate orthogonalization of matrix G via Newton-Schulz iteration."""
    if G.ndim != 2:
        raise ValueError("zeropower_via_newtonschulz5 expects a 2D tensor")
    a, b, c = (3.4445, -4.7750, 2.0315)
    X = G.bfloat16() if G.dtype == torch.float32 and G.device.type != "cpu" else G.float()
    transposed = X.size(0) > X.size(1)
    if transposed:
        X = X.T
    X = X / (X.norm() + 1e-7)
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * (A @ A)
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X.to(G.dtype)


class MuonAdamW(Optimizer):
    """Hybrid optimizer: Muon for 2D hidden matrices, AdamW for everything else."""

    def __init__(
        self,
        muon_params: list[torch.nn.Parameter],
        adamw_decay_params: list[torch.nn.Parameter],
        adamw_nodecay_params: list[torch.nn.Parameter],
        lr: float = 3e-4,
        muon_lr_scale: float = 10.0,
        momentum: float = 0.95,
        ns_steps: int = 5,
        betas: tuple[float, float] = (0.9, 0.95),
        eps: float = 1e-8,
        weight_decay: float = 0.1,
        muon_weight_decay: float = 0.0,
    ):
        param_groups = [
            {"params": muon_params, "kind": "muon", "lr": lr * muon_lr_scale, "weight_decay": muon_weight_decay},
            {"params": adamw_decay_params, "kind": "adamw", "lr": lr, "weight_decay": weight_decay},
            {"params": adamw_nodecay_params, "kind": "adamw", "lr": lr, "weight_decay": 0.0},
        ]
        defaults = dict(
            lr=lr,
            muon_lr_scale=muon_lr_scale,
            momentum=momentum,
            ns_steps=ns_steps,
            betas=betas,
            eps=eps,
            weight_decay=weight_decay,
        )
        super().__init__(param_groups, defaults)

    @torch.no_grad()
    def step(self, closure=None):
        loss = None
        if closure is not None:
            with torch.enable_grad():
                loss = closure()

        for group in self.param_groups:
            kind = group["kind"]
            lr = group["lr"]
            if kind == "muon":
                momentum = group["momentum"]
                ns_steps = group["ns_steps"]
                wd = group["weight_decay"]
                for p in group["params"]:
                    if p.grad is None:
                        continue
                    if wd != 0.0:
                        p.mul_(1.0 - lr * wd)
                    g = p.grad
                    state = self.state[p]
                    if "momentum_buffer" not in state:
                        state["momentum_buffer"] = torch.zeros_like(g)
                    buf = state["momentum_buffer"]
                    buf.mul_(momentum).add_(g)
                    # Nesterov momentum
                    update = g + momentum * buf
                    ortho = zeropower_via_newtonschulz5(update, steps=ns_steps)
                    scale = max(1.0, p.size(0) / p.size(1)) ** 0.5
                    p.add_(ortho, alpha=-lr * scale)
            else:
                beta1, beta2 = group["betas"]
                eps = group["eps"]
                wd = group["weight_decay"]
                for p in group["params"]:
                    if p.grad is None:
                        continue
                    g = p.grad
                    if wd != 0.0:
                        p.mul_(1.0 - lr * wd)
                    state = self.state[p]
                    if "step" not in state:
                        state["step"] = 0
                        state["exp_avg"] = torch.zeros_like(p)
                        state["exp_avg_sq"] = torch.zeros_like(p)
                    state["step"] += 1
                    t = state["step"]
                    exp_avg = state["exp_avg"]
                    exp_avg_sq = state["exp_avg_sq"]
                    exp_avg.mul_(beta1).add_(g, alpha=1.0 - beta1)
                    exp_avg_sq.mul_(beta2).addcmul_(g, g, value=1.0 - beta2)
                    bc1 = 1.0 - beta1**t
                    bc2 = 1.0 - beta2**t
                    denom = (exp_avg_sq.sqrt() / (bc2**0.5)).add_(eps)
                    p.addcdiv_(exp_avg, denom, value=-lr / bc1)

        return loss


def configure_muon_optimizer(
    model: torch.nn.Module,
    lr: float,
    weight_decay: float,
    muon_lr_scale: float = 10.0,
    muon_weight_decay: float = 0.0,
    embed_lr_scale: float = 1.0,
    head_lr_scale: float = 1.0,
    memory_lr_scale: float = 1.0,
) -> MuonAdamW:
    muon_params = []
    adamw_decay = []
    adamw_nodecay = []
    embed_params = []
    head_params = []
    memory_params = []
    seen = set()
    for name, p in model.named_parameters():
        if not p.requires_grad or id(p) in seen:
            continue
        seen.add(id(p))
        if p.ndim == 2 and name.startswith("blocks.") and "router" not in name:
            muon_params.append(p)
        elif "ngram_embedding" in name or "engram_memory" in name:
            memory_params.append(p)
        elif "token_embedding" in name or "value_embedding" in name or "emb_proj" in name:
            embed_params.append(p)
        elif "language_model_head" in name or "mtp_head" in name or "lm_head_proj" in name:
            head_params.append(p)
        elif p.ndim >= 2:
            adamw_decay.append(p)
        else:
            adamw_nodecay.append(p)
    opt = MuonAdamW(
        muon_params,
        adamw_decay,
        adamw_nodecay,
        lr=lr,
        muon_lr_scale=muon_lr_scale,
        weight_decay=weight_decay,
        muon_weight_decay=muon_weight_decay,
    )
    opt.param_groups[0]["lr_scale"] = muon_lr_scale
    opt.param_groups[1]["lr_scale"] = 1.0
    opt.param_groups[2]["lr_scale"] = 1.0
    for extra_params, scale, wd in (
        (embed_params, embed_lr_scale, 0.0),
        (head_params, head_lr_scale, weight_decay),
        (memory_params, memory_lr_scale, 0.0),
    ):
        if extra_params:
            opt.add_param_group(
                {"params": extra_params, "kind": "adamw", "lr": lr * scale, "lr_scale": scale, "weight_decay": wd}
            )
    return opt


def set_muon_momentum(optimizer: MuonAdamW, step: int, warmup_steps: int = 300, start: float = 0.85, end: float = 0.95) -> float:
    """Linearly warm up Muon momentum from `start` to `end`."""
    frac = min(1.0, max(0.0, step / max(1, warmup_steps)))
    mom = start + (end - start) * frac
    for group in optimizer.param_groups:
        if group.get("kind") == "muon":
            group["momentum"] = mom
    return mom
