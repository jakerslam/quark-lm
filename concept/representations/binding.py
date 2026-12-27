"""Vector Symbolic Architecture (HRR) and explicit role-filler entity binding."""

import torch
from torch import nn


def hrr_bind(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """Circular convolution binding via real FFT."""
    fa = torch.fft.rfft(a, dim=-1)
    fb = torch.fft.rfft(b, dim=-1)
    return torch.fft.irfft(fa * fb, n=a.size(-1), dim=-1)


def hrr_unbind(bound: torch.Tensor, key: torch.Tensor) -> torch.Tensor:
    """Approximate unbinding via circular correlation (conjugate in frequency domain)."""
    fb = torch.fft.rfft(bound, dim=-1)
    fk = torch.fft.rfft(key, dim=-1)
    return torch.fft.irfft(fb * torch.conj(fk), n=bound.size(-1), dim=-1)


class SlotBindingEncoder(nn.Module):
    """Encodes multiple entities with bound role/attribute slots (no bag-of-words collapse)."""

    def __init__(self, dim: int):
        super().__init__()
        self.dim = dim
        self.entity_proj = nn.Linear(dim, dim, bias=False)
        self.attr_proj = nn.Linear(dim, dim, bias=False)
        self.bind_mlp = nn.Sequential(
            nn.Linear(2 * dim, dim),
            nn.SiLU(),
            nn.Linear(dim, dim),
        )
        self.norm = nn.LayerNorm(dim)

    def encode_entities(
        self,
        shape_vecs: torch.Tensor,     # (B, E, D)
        attr_vecs: torch.Tensor,      # (B, E, K, D)
        attr_mask: torch.Tensor,      # (B, E, K)
    ) -> torch.Tensor:
        """Bind each entity's attributes cleanly to its own entity slot via HRR + MLP."""
        masked_attrs = (attr_vecs * attr_mask.unsqueeze(-1)).sum(dim=2)
        entity_repr = self.entity_proj(shape_vecs)
        attr_repr = self.attr_proj(masked_attrs)
        bound = hrr_bind(entity_repr, attr_repr)
        joint = self.bind_mlp(torch.cat((entity_repr, attr_repr), dim=-1))
        return self.norm(entity_repr + attr_repr + bound + joint)
