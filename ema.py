"""Exponential Moving Average (EMA) and Stochastic Weight Averaging (SWA)."""

import torch
from torch import nn


class ExponentialMovingAverage:
    """FP32 shadow-weight EMA with configurable start step, decay, and eval swap."""

    def __init__(self, model: nn.Module, decay: float = 0.999, start_step: int = 0):
        if not (0.0 < decay < 1.0):
            raise ValueError("EMA decay must be in (0, 1)")
        self.decay = decay
        self.start_step = start_step
        self.updates = 0
        self.shadow: dict[str, torch.Tensor] = {
            name: p.detach().float().clone()
            for name, p in model.named_parameters()
            if p.requires_grad
        }
        self._backup: dict[str, torch.Tensor] = {}

    @torch.no_grad()
    def update(self, model: nn.Module, step: int) -> None:
        if step < self.start_step:
            return
        self.updates += 1
        d = self.decay
        for name, p in model.named_parameters():
            if not p.requires_grad:
                continue
            src = p.detach().float()
            if self.updates == 1 and self.start_step > 0:
                self.shadow[name].copy_(src)
            else:
                self.shadow[name].mul_(d).add_(src, alpha=1.0 - d)

    @torch.no_grad()
    def apply_to(self, model: nn.Module) -> None:
        self._backup = {}
        for name, p in model.named_parameters():
            if name in self.shadow:
                self._backup[name] = p.detach().clone()
                p.data.copy_(self.shadow[name].to(p.dtype))

    @torch.no_grad()
    def restore(self, model: nn.Module) -> None:
        for name, p in model.named_parameters():
            if name in self._backup:
                p.data.copy_(self._backup[name])
        self._backup.clear()

    def state_dict(self) -> dict:
        return {"decay": self.decay, "start_step": self.start_step, "updates": self.updates, "shadow": self.shadow}

    def load_state_dict(self, state: dict) -> None:
        self.decay = state["decay"]
        self.start_step = state["start_step"]
        self.updates = state["updates"]
        self.shadow = {k: v.clone() for k, v in state["shadow"].items()}


class StochasticWeightAveraging:
    """Running uniform weight averaging over late-training snapshots."""

    def __init__(self) -> None:
        self.count = 0
        self.avg: dict[str, torch.Tensor] = {}

    @torch.no_grad()
    def update(self, model: nn.Module) -> None:
        self.count += 1
        for name, p in model.named_parameters():
            if not p.requires_grad:
                continue
            src = p.detach().float()
            if self.count == 1:
                self.avg[name] = src.clone()
            else:
                self.avg[name].add_(src - self.avg[name], alpha=1.0 / self.count)

    @torch.no_grad()
    def apply_to(self, model: nn.Module) -> None:
        if self.count == 0:
            return
        for name, p in model.named_parameters():
            if name in self.avg:
                p.data.copy_(self.avg[name].to(p.dtype))
